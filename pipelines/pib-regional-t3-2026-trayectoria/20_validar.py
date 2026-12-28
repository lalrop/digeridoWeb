#!/usr/bin/env python3
"""Paso 20 — validar.

Cruza lo extraído contra el informe. Si algo no cuadra, no se publica:

* 16 regiones distintas, con cifras en rango;
* el tercer trimestre es el que escribe el texto (pp. 2 a 4), región por región;
* lo que el artículo afirma de los caminos: solo tres regiones crecieron en
  los tres trimestres, y Antofagasta y Arica y Parinacota cayeron cada vez más.
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.log import log

from .config import INTERMEDIO

# Tercer trimestre, como lo escribe el texto (pp. 2 a 4).
EN_EL_TEXTO = {
    "AyP": -7.3,
    "TPCA": -3.1,
    "ANTOF": -12.0,
    "ATCMA": -10.0,
    "COQ": -4.2,
    "VALPO": -2.7,
    "RM": 0.7,
    "LGBO": 2.2,
    "MAULE": 7.6,
    "NUBLE": 1.6,
    "BBIO": 5.0,
    "ARAUC": 0.6,
    "RIOS": 2.9,
    "LAGOS": 1.8,
    "AYSEN": 0.0,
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
    regiones = g["pib-trimestral-2026"]
    codigos = [r["codigo"] for r in regiones]
    if codigos != list(EN_EL_TEXTO):
        p.append(f"esperaba las 16 regiones en orden, hay {codigos}")
    por = {r["codigo"]: r for r in regiones}
    for cod, r in por.items():
        if r["t3"] != EN_EL_TEXTO.get(cod):
            p.append(f"{cod}: el gráfico dice {r['t3']} y el texto {EN_EL_TEXTO.get(cod)}")
        for t in ("t1", "t2", "t3"):
            if not -30 < r[t] < 30:
                p.append(f"{cod}: {t} = {r[t]} está fuera de rango")

    siempre_arriba = [c for c, r in por.items() if min(r["t1"], r["t2"], r["t3"]) > 0]
    if siempre_arriba != ["RM", "RIOS", "LAGOS"]:
        p.append(f"el artículo dice que solo tres crecieron siempre; son {siempre_arriba}")
    for cod in ("ANTOF", "AyP"):
        r = por[cod]
        if not 0 > r["t1"] > r["t2"] > r["t3"]:
            p.append(f"{cod}: el artículo dice que cayó cada vez más")
    for cod in ("LGBO", "MAULE", "BBIO"):
        r = por[cod]
        if not (r["t1"] < 0 < r["t3"]):
            p.append(f"{cod}: el artículo dice que pasó de caer a crecer")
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
