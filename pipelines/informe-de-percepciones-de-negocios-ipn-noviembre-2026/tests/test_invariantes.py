"""Bloquean la publicación: los mismos chequeos de 20_validar.py, en pytest.

Se saltan si el pipeline no corrió (interim/ no viaja en el repo).
"""

from __future__ import annotations

import importlib

import pytest

from pipelines._common.invariantes import reportar

config = importlib.import_module(
    "pipelines.informe-de-percepciones-de-negocios-ipn-noviembre-2026.config"
)
validar = importlib.import_module(
    "pipelines.informe-de-percepciones-de-negocios-ipn-noviembre-2026.20_validar"
)

pytestmark = pytest.mark.skipif(
    not (config.INTERMEDIO / "grafico-3.json").exists(),
    reason="corre 10_extraer.py primero (interim/ no está en el repo)",
)


def test_lecturas_cuadran_con_el_informe() -> None:
    reportar(validar.problemas(), "IPN noviembre 2026")
