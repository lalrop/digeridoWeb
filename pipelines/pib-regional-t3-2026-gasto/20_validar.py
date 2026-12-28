#!/usr/bin/env python3
"""Paso 20 — validar.

Cruza lo extraído contra el informe. Si algo no cuadra, no se publica:

* 16 regiones distintas, con el gasto de los hogares que escribe el texto;
* el gasto sube en nueve regiones y baja en siete (p. 1);
* la Araucanía es la que más bajó y Arica y Parinacota la que más subió;
* el país: 0,7% (p. 1).
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.log import log

from .config import INTERMEDIO

# Gasto de los hogares, como lo escribe el texto (pp. 2 a 4).
EN_EL_TEXTO = {
    "AyP": 2.9,
    "TPCA": 1.2,
    "ANTOF": 0.8,
    "ATCMA": 1.5,
    "COQ": -0.2,
    "VALPO": 0.7,
    "RM": 1.8,
    "LGBO": -1.0,
    "MAULE": -0.9,
    "NUBLE": 1.5,
    "BBIO": -1.7,
    "ARAUC": -2.6,
    "RIOS": -1.5,
    "LAGOS": 1.8,
    "AYSEN": -0.7,
    "MAG": 0.1,
}


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def problemas() -> list[str]:
    p: list[str] = []
    sellos = cargar("sellos.json")
    if not any(s["activo"] for s in sellos["sellos"]):
        log.warning("ningún sello aparece: el documento no sería «difícil» según la guía")
    g = cargar("graficos.json")
    regiones = g["produccion-y-gasto-por-region"]
    if [r["codigo"] for r in regiones] != list(EN_EL_TEXTO):
        p.append("esperaba las 16 regiones en orden")
    gasto = {r["codigo"]: r["consumoHogares"] for r in regiones}
    for cod, v in gasto.items():
        if v != EN_EL_TEXTO.get(cod):
            p.append(f"{cod}: el gráfico dice {v} y el texto {EN_EL_TEXTO.get(cod)}")
    suben = sum(v > 0 for v in gasto.values())
    bajan = sum(v < 0 for v in gasto.values())
    if (suben, bajan) != (9, 7):
        p.append(f"el informe dice nueve alzas (p. 1); hay {suben} y {bajan} bajas")
    if min(gasto, key=gasto.__getitem__) != "ARAUC" or max(gasto, key=gasto.__getitem__) != "AyP":
        p.append("el artículo dice que la Araucanía bajó más y Arica y Parinacota subió más")
    if g["produccion-y-gasto-pais"][0]["consumoHogares"] != 0.7:
        p.append("el país: el informe dice 0,7% (p. 1)")
    return p


def main() -> int:
    encontrados = problemas()
    for x in encontrados:
        log.error(x)
    if encontrados:
        return 1
    log.info("todo cuadra con el texto del informe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
