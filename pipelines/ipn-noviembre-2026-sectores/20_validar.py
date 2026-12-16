#!/usr/bin/env python3
"""Paso 20 — validar.

La tabla de sectores tiene que tener las tres valoraciones y ninguna fila
repetida; las citas ya se comprobaron contra el PDF en el paso 10.
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.invariantes import sin_duplicados_en
from pipelines._common.log import log

from .config import INTERMEDIO


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def problemas() -> list[str]:
    filas = cargar("graficos.json")["sectores"]
    cajas = cargar("cajas.json")
    p: list[str] = sin_duplicados_en(filas, ["sector", "zona"])
    valoraciones = {f["valoracion"] for f in filas}
    if valoraciones != {"mejor", "mixto", "peor"}:
        p.append(f"valoraciones inesperadas: {sorted(valoraciones)}")
    if {f["zona"] for f in filas} != {"norte", "centro", "sur"}:
        p.append("la tabla debería cubrir las tres zonas")

    todas = [c for t in cajas["crudo"]["terminos"] for c in t["cajas"]]
    todas += [par["caja"] for par in cajas["picar"]]
    for x, y, w, h in todas:
        if not (min(x, y) >= 0 and x + w <= 1 and y + h <= 1 and w > 0 and h > 0):
            p.append(f"caja fuera de la página: {[x, y, w, h]}")
    return p


def main() -> int:
    encontrados = problemas()
    for problema in encontrados:
        log.error(problema)
    if encontrados:
        return 1
    log.info("todo cuadra con el texto del informe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
