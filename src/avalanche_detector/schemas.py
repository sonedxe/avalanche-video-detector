"""Esquemas de resultado. Sin dependencias externas."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Segment:
    start_seconds: float
    end_seconds: float
    score: float
    score_pos: float = 0.0
    score_neg: float = 0.0

    def to_dict(self) -> dict:
        return {
            "start_seconds": round(float(self.start_seconds), 2),
            "end_seconds": round(float(self.end_seconds), 2),
            "score": round(float(self.score), 4),
            "score_pos": round(float(self.score_pos), 4),
            "score_neg": round(float(self.score_neg), 4),
        }


@dataclass
class VideoResult:
    video: str
    duration_seconds: float
    classification: str  # "avalanche_detected" | "no_avalanche"
    segments: list[Segment] = field(default_factory=list)
    max_score: float = 0.0

    def to_dict(self) -> dict:
        return {
            "video": self.video,
            "duration_seconds": round(float(self.duration_seconds), 2),
            "classification": self.classification,
            "max_score": round(float(self.max_score), 4),
            "segments": [s.to_dict() for s in self.segments],
        }
