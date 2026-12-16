"""Rutas y constantes del pipeline de esta digestión."""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
CRUDO = AQUI / "raw"
INTERMEDIO = AQUI / "interim"
# El mismo PDF que el primer artículo del IPN de noviembre (mismo sha256).
PDF = CRUDO / "IPN-noviembre-2026.pdf"
SLUG = "ipn-noviembre-2026-sectores"
