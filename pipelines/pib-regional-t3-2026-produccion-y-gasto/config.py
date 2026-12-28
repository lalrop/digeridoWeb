"""Rutas y constantes del pipeline de esta digestión."""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
CRUDO = AQUI / "raw"
INTERMEDIO = AQUI / "interim"
# El mismo PDF que el primer artículo del PIB Regional (mismo sha256).
PDF = CRUDO / "PIB Regional Tercer Trimestre 2026.pdf"
SLUG = "pib-regional-t3-2026-produccion-y-gasto"
