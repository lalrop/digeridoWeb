#!/usr/bin/env python3
"""Paso 20 — validar.

La muestra de las tres zonas tiene que sumar lo que el primer artículo de la
serie cita para todo el país: 867 empresas en la encuesta y 37 entrevistas.
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.log import log

from .config import INTERMEDIO


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def problemas() -> list[str]:
    zonas = cargar("graficos.json")["muestra-por-zona"]
    cajas = cargar("cajas.json")
    p: list[str] = []

    if [z["zona"] for z in zonas] != ["norte", "centro", "sur"]:
        p.append(f"zonas inesperadas: {[z['zona'] for z in zonas]}")
    encuesta = sum(z["empresasEncuesta"] for z in zonas)
    entrevistas = sum(z["entrevistas"] for z in zonas)
    if (encuesta, entrevistas) != (867, 37):
        p.append(
            f"la muestra suma {encuesta} empresas y {entrevistas} entrevistas, esperaba 867 y 37"
        )
    for z in zonas:
        if not z["empresasPrecios"] < z["empresasEncuesta"]:
            p.append(f"{z['zona']}: la encuesta de precios no puede tener más empresas que la otra")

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
