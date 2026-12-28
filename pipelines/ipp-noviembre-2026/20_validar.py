#!/usr/bin/env python3
"""Paso 20 — validar.

Cruza lo extraído contra el documento. Si algo no cuadra, no se publica:

* las incidencias de los tres sectores suman la variación del índice total;
* la variación de cada sector del texto (p. 1) es la de su recuadro;
* las clases que suben, bajan o quedan iguales suman el total de cada canasta;
* el cobre pesa menos que toda la minería, y la mayor parte de la baja.
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.log import log

from .config import INTERMEDIO

# Lo que el boletín escribe con todas sus letras (p. 1).
TOTAL_MENSUAL = -4.3
TOTAL_ACUMULADA = 15.3


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def problemas() -> list[str]:
    p: list[str] = []
    sellos = cargar("sellos.json")
    if not any(s["activo"] for s in sellos["sellos"]):
        log.warning("ningún sello aparece: el documento no sería «difícil» según la guía")

    g = cargar("graficos.json")
    aportes = {a["sector"]: a for a in g["aportes-por-sector"]}
    indices = {i["indice"]: i for i in g["indices"]}
    productos = {x["producto"]: x for x in g["productos"]}

    if set(aportes) != {"mineria", "manufactura", "electricidadGasAgua"}:
        p.append(f"esperaba tres sectores, hay {sorted(aportes)}")
    suma = sum(a["incidencia"] for a in aportes.values())
    if abs(suma - TOTAL_MENSUAL) > 0.05:
        p.append(f"las incidencias suman {suma:.3f} y el total es {TOTAL_MENSUAL}")

    total = indices["industrias"]
    if (total["mensual"], total["acumulada"]) != (TOTAL_MENSUAL, TOTAL_ACUMULADA):
        p.append(f"el recuadro dice {total['mensual']} y {total['acumulada']}")
    for sector, a in aportes.items():
        if indices[sector]["mensual"] != a["variacion"]:
            p.append(f"{sector}: texto {a['variacion']}, recuadro {indices[sector]['mensual']}")

    for c in g["clases-por-sector"]:
        if c["suben"] + c["bajan"] + c["iguales"] != c["total"]:
            p.append(f"{c['indice']}: las clases no suman {c['total']}")

    cobre = productos["cobre"]["incidencia"]
    if not aportes["mineria"]["incidencia"] < cobre < TOTAL_MENSUAL / 2:
        p.append(f"el cobre ({cobre}) debería ser la mayor parte de la minería")
    if not indices["sinCobre"]["mensual"] > 0:
        p.append("el texto dice que sin cobre el índice subió")
    return p


def main() -> int:
    encontrados = problemas()
    for x in encontrados:
        log.error(x)
    if encontrados:
        return 1
    log.info("todo cuadra con el texto del boletín")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
