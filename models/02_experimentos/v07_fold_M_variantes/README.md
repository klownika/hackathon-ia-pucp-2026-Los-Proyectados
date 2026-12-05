# v07 · Fold M + ensamble de variantes

**Fecha:** 1–2 dic 2026 · **Notebook:** `notebook_v7.ipynb`

## Qué tiene
- **Fold M**: train hasta el 31 may, val 2–30 jun (misma distancia al train que el test)
- Variantes base, regional (red sobre toda la grilla GFS) y regional con recencia 5
- β escalar y delta en 2 partes

## Qué no tiene (o qué le faltaba)
- Selección automática; había que copiar bloques a mano

## Resultado
- **Validación:** Ensamble de 6 modelos: honesta 0.4635, final 0.4708. Más miembros = +0.009 (lo que más rindió). Regional sola no ayuda
- **LB público:** —

## Veredicto
Se mantuvo el fold M como validación oficial.
