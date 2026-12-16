#!/usr/bin/env python3
"""Paso 20 — validar.

Lo leído de los vectores se contrasta con lo que el informe dice en el texto.
Si una lectura no cuadra, no se publica nada.
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.invariantes import en_rango, sin_duplicados_en
from pipelines._common.log import log

from .config import INTERMEDIO


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def problemas() -> list[str]:
    g = cargar("graficos.json")
    g10, g11, g12 = g["dotacion-actual"], g["dotacion-esperada"], g["contrataciones"]
    cajas = cargar("cajas.json")
    p: list[str] = []

    p += en_rango(g10, "valor", 0, 100) + en_rango(g11, "valor", 0, 100)
    p += en_rango(g12, "porcentaje", 0, 40)
    p += sin_duplicados_en(g10, ["serie", "periodo"]) + sin_duplicados_en(g11, ["serie", "periodo"])
    p += sin_duplicados_en(g12, ["efecto", "levantamiento"])
    if len(g10) != 48 or len(g11) != 24 or len(g12) != 10:
        p.append(f"conteos inesperados: {len(g10)}, {len(g11)}, {len(g12)} (esperaba 48, 24, 10)")

    # Contraste con el texto del informe.
    ult = {f["serie"]: f["valor"] for f in g10 if f["periodo"] == "2026-10"}
    if not all(40 < v < 50 for v in ult.values()):
        p.append(f"gráfico 10: dotación estable con reducciones acotadas (p. 12), leí {ult}")
    esp = {f["periodo"]: f["valor"] for f in g11}
    if not esp["2026-10"] < esp["2026-07"]:
        p.append("gráfico 11: la dotación esperada debería bajar levemente (p. 13)")
    oct26 = {f["efecto"]: f["porcentaje"] for f in g12 if f["levantamiento"] == "2026-10"}
    frenan = oct26["Las retrasará"] + oct26["Fueron canceladas"]
    if not 40 <= frenan <= 60:
        p.append(f"gráfico 12: «cerca de la mitad» retrasa o cancela (p. 13), leí {frenan:.1f}%")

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
