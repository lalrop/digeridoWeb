"""Rutas y constantes del pipeline de esta digestión."""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
CRUDO = AQUI / "raw"
INTERMEDIO = AQUI / "interim"
# Copia de Luis en Drive (Informes / INE - ENE septiembre noviembre 2026); ine.gob.cl no se alcanza.
PDF = CRUDO / "ene-nacional-338.pdf"
SLUG = "empleo-son-2026"
