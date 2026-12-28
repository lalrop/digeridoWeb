#!/usr/bin/env python3
"""Paso 20 — validar.

Cruza lo extraído contra el informe. Si algo no cuadra, no se publica:

* 16 regiones distintas, con producción y gasto que escribe el texto;
* el conteo que hace el artículo: 5 regiones producen más y gastan menos, 5
  al revés, 4 suben las dos, 1 baja las dos y Aysén queda igual;
* el país: −1,1% de producción y 0,7% de gasto (p. 1).
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.log import log

from .config import INTERMEDIO

# Producción y gasto de los hogares, como los escribe el texto (pp. 2 a 4).
EN_EL_TEXTO = {
    "AyP": (-7.3, 2.9),
    "TPCA": (-3.1, 1.2),
    "ANTOF": (-12.0, 0.8),
    "ATCMA": (-10.0, 1.5),
    "COQ": (-4.2, -0.2),
    "VALPO": (-2.7, 0.7),
    "RM": (0.7, 1.8),
    "LGBO": (2.2, -1.0),
    "MAULE": (7.6, -0.9),
    "NUBLE": (1.6, 1.5),
    "BBIO": (5.0, -1.7),
    "ARAUC": (0.6, -2.6),
    "RIOS": (2.9, -1.5),
    "LAGOS": (1.8, 1.8),
    "AYSEN": (0.0, -0.7),
    "MAG": (0.1, 0.1),
}
GRUPOS = {
    "produceMasGastaMenos": ["LGBO", "MAULE", "BBIO", "ARAUC", "RIOS"],
    "produceMenosGastaMas": ["AyP", "TPCA", "ANTOF", "ATCMA", "VALPO"],
    "subenLasDos": ["RM", "NUBLE", "LAGOS", "MAG"],
    "bajanLasDos": ["COQ"],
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
    grupos: dict[str, list[str]] = {k: [] for k in GRUPOS}
    for r in regiones:
        cod, pib, gasto = r["codigo"], r["pib"], r["consumoHogares"]
        if (pib, gasto) != EN_EL_TEXTO.get(cod):
            p.append(f"{cod}: el gráfico dice {(pib, gasto)} y el texto {EN_EL_TEXTO.get(cod)}")
        if pib > 0 > gasto:
            grupos["produceMasGastaMenos"].append(cod)
        elif pib < 0 < gasto:
            grupos["produceMenosGastaMas"].append(cod)
        elif pib > 0 and gasto > 0:
            grupos["subenLasDos"].append(cod)
        elif pib < 0 and gasto < 0:
            grupos["bajanLasDos"].append(cod)
    if grupos != GRUPOS:
        p.append(f"el conteo del artículo no cuadra: {grupos}")
    pais = g["produccion-y-gasto-pais"][0]
    if (pais["pib"], pais["consumoHogares"]) != (-1.1, 0.7):
        p.append(f"el país: {pais}")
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
