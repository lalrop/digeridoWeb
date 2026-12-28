"""Rutas y constantes del pipeline de esta digestión."""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
CRUDO = AQUI / "raw"
INTERMEDIO = AQUI / "interim"
# Lo subió Luis a Drive (Digerido / Informes); ine.gob.cl no se alcanza desde CI.
PDF = CRUDO / "IPP noviembre 2026.pdf"
SLUG = "ipp-noviembre-2026"
