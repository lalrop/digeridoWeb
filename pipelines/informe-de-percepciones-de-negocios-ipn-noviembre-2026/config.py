"""Rutas y constantes del pipeline de esta digestión."""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
CRUDO = AQUI / "raw"
INTERMEDIO = AQUI / "interim"
PDF = CRUDO / "IPN-noviembre-2026.pdf"
SLUG = "informe-de-percepciones-de-negocios-ipn-noviembre-2026"
