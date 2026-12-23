"""Rutas y constantes del pipeline de esta digestión."""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
CRUDO = AQUI / "raw"
INTERMEDIO = AQUI / "interim"
# Descargado a mano de bcentral.cl (PIB Regional > Nota de prensa).
PDF = CRUDO / "PIB Regional Tercer Trimestre 2026.pdf"
SLUG = "producto-interno-bruto-regional-tercer-trimestre-2026"
