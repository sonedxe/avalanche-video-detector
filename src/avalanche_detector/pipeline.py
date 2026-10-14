"""Pipeline coarse-to-fine (local, sin modificar inputs)."""

from __future__ import annotations

from pathlib import Path

from . import sampling, temporal_localizer as tl
from .models.siglip import SiglipScorer
from .schemas import Segment, VideoResult
from .video_io import extract_frames_at_timestamps, get_metadata


def build_scorer_from_config(cfg: dict) -> SiglipScorer:
    return SiglipScorer(
        model_id=cfg.get("model_id", "google/siglip-base-patch16-224"),
        device=cfg.get("device", "auto"),
        batch_size=int(cfg.get("batch_size", 8)),
        positive_prompts=cfg["positive_prompts"],
        negative_prompts=cfg["negative_prompts"],
        aggregate_method=cfg.get("aggregate", "mean"),
        eps=float(cfg.get("eps", 1e-6)),
    )


def analyze_video(video_path: str | Path, cfg: dict, scorer=None) -> VideoResult:
    path = Path(video_path)
    meta = get_metadata(path)
    duration = meta.duration_seconds
    if scorer is None:
        scorer = build_scorer_from_config(cfg)

    coarse_fps = float(cfg.get("coarse_fps", 1.0))
    refine_fps = float(cfg.get("refine_fps", 5.0))
    expand = float(cfg.get("expand_seconds", 3.0))
    enter = float(cfg.get("enter_threshold", 0.6))
    exit_ = float(cfg.get("exit_threshold", 0.4))
    smooth_w = int(cfg.get("smooth_window", 5))
    gap = float(cfg.get("merge_gap_seconds", 3.0))
    min_dur = float(cfg.get("min_duration_seconds", 2.0))

    # --- Etapa gruesa a 1 FPS ---
    coarse_ts = sampling.uniform_timestamps(duration, coarse_fps)
    if not coarse_ts:
        return VideoResult(video=path.name, duration_seconds=duration,
                           classification="no_avalanche", segments=[], max_score=0.0)
    coarse_frames = extract_frames_at_timestamps(path, coarse_ts)
    coarse_res = scorer.score_images(coarse_frames)
    coarse_scores = [r["score"] for r in coarse_res]
    candidates, _ = tl.localize(coarse_ts, coarse_scores, enter, exit_,
                                smooth_w, gap, min_dur)

    # --- Refinamiento: expandir +-N s y reevaluar a 5 FPS ---
    segments: list[Segment] = []
    for cs, ce in candidates:
        ws, we = sampling.expanded_window(cs, ce, expand, duration)
        refine_ts = sampling.window_timestamps(ws, we, refine_fps)
        if not refine_ts:
            continue
        refine_frames = extract_frames_at_timestamps(path, refine_ts)
        refine_res = scorer.score_images(refine_frames)
        r_scores = [r["score"] for r in refine_res]
        sub_intervals, _ = tl.localize(refine_ts, r_scores, enter, exit_,
                                        smooth_w, gap, min_dur)
        # Conservar sub-intervalos que solapen el candidato; si ninguno, usar candidato.
        kept = [(s, e) for s, e in sub_intervals if s <= ce and e >= cs]
        if not kept:
            kept = [(cs, ce)]
        for s, e in kept:
            # score del segmento: max de scores refinados dentro del intervalo.
            inside = [r for t, r in zip(refine_ts, refine_res) if s - 1e-9 <= t <= e + 1e-9]
            if inside:
                best = max(inside, key=lambda r: r["score"])
            else:
                best = {"score": 0.0, "score_pos": 0.0, "score_neg": 0.0}
            segments.append(Segment(start_seconds=s, end_seconds=e,
                                    score=best["score"],
                                    score_pos=best.get("score_pos", 0.0),
                                    score_neg=best.get("score_neg", 0.0)))
    segments.sort(key=lambda s: s.start_seconds)
    max_score = max([s.score for s in segments], default=0.0)
    if not coarse_scores:
        max_score = 0.0
    else:
        max_score = max(max_score, max(coarse_scores))
    classification = "avalanche_detected" if segments else "no_avalanche"
    return VideoResult(video=path.name, duration_seconds=duration,
                       classification=classification, segments=segments,
                       max_score=max_score)
