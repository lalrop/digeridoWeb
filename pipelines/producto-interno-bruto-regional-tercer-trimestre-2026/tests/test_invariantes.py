"""Bloquean la publicación: los chequeos de 20_validar.py, en pytest.

Se saltan si el pipeline no corrió (interim/ no viaja en el repo).
"""

from __future__ import annotations

import importlib

import pytest

from pipelines._common.invariantes import reportar

# El slug va aparte: con un slug largo, la línea pasaba de 100 caracteres.
SLUG = "producto-interno-bruto-regional-tercer-trimestre-2026"
config = importlib.import_module(f"pipelines.{SLUG}.config")
validar = importlib.import_module(f"pipelines.{SLUG}.20_validar")

pytestmark = pytest.mark.skipif(
    not (config.INTERMEDIO / "sellos.json").exists(),
    reason="corre 10_extraer.py primero (interim/ no está en el repo)",
)


def test_lo_extraido_cuadra() -> None:
    reportar(validar.problemas(), SLUG)
