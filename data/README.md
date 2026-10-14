# data/

Carpeta para videos de prueba locales. **No se versiona** (ver `.gitignore`).

- Coloca aquí tus videos, p. ej. `data/avalancha_01.mp4`, `data/negativo_ventisca.mp4`.
- Los videos nunca se modifican: el pipeline solo los lee.
- Para la validación real se necesitan al menos:
  1. un video positivo con avalancha (con inicio/fin reales anotados), y
  2. un video negativo difícil (ventisca, nevada, nube de nieve).
- Sin esos ejemplos etiquetados no se puede declarar validado el detector.
