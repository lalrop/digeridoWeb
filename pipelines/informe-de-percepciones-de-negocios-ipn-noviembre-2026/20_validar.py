#!/usr/bin/env python3
"""Paso 20 — validar.

Lo que se leyó de los vectores del PDF se contrasta con lo que el propio informe
dice en el texto. Si una lectura no cuadra, no se publica nada: un eje mal
calibrado se vería bien en el gráfico y mentiría en cada cifra.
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
    g3, g8, g24 = cargar("grafico-3.json"), cargar("grafico-8.json"), cargar("grafico-24.json")
    sellos, cajas = cargar("sellos.json"), cargar("cajas.json")
    p: list[str] = []

    # Rangos y duplicados.
    p += en_rango(g3, "valor", 0, 100)
    p += en_rango(g8, "porcentaje", 0, 100)
    p += en_rango(g24, "valor", 0, 12)
    p += sin_duplicados_en(g3, ["serie", "periodo"])
    p += sin_duplicados_en(g8, ["situacion", "levantamiento"])
    p += sin_duplicados_en(g24, ["serie", "periodo"])

    # Cobertura: 24 trimestres (precios parte en el tercero) y 45 meses.
    conteo = {s: sum(1 for f in g3 if f["serie"] == s) for s in {f["serie"] for f in g3}}
    if conteo != {"ventas": 24, "insumos": 24, "margenes": 24, "costos": 24, "precios": 22}:
        p.append(f"gráfico 3: conteo de puntos inesperado {conteo}")
    if len(g24) != 90:
        p.append(f"gráfico 24: {len(g24)} puntos, esperaba 45 meses × 2 series")

    # Contraste con el texto del informe.
    ultimo = {f["serie"]: f["valor"] for f in g3 if f["periodo"] == "2026-10"}
    if not (ultimo["costos"] > 50 > ultimo["margenes"]):
        p.append("gráfico 3: el informe dice costos sobre 50 y márgenes bajo 50 (p. 7)")
    mediana = next(f["valor"] for f in g24 if f["serie"] == "mediana" and f["periodo"] == "2026-09")
    if abs(mediana - 4.0) > 0.1:
        p.append(f"gráfico 24: mediana de septiembre debería ser 4,0% (p. 22), leí {mediana:.2f}")
    oct26 = {f["situacion"]: f["porcentaje"] for f in g8 if f["levantamiento"] == "2026-10"}
    if max(oct26, key=oct26.get) != "Precio de los combustibles":
        p.append("gráfico 8: el combustible debería encabezar las preocupaciones (p. 11)")

    # Cajas dentro de la página.
    todas = [c for t in cajas["crudo"]["terminos"] for c in t["cajas"]]
    todas += [par["caja"] for par in cajas["picar"]]
    for x, y, w, h in todas:
        if not (min(x, y) >= 0 and x + w <= 1 and y + h <= 1 and w > 0 and h > 0):
            p.append(f"caja fuera de la página: {[x, y, w, h]}")

    if not any(s["activo"] for s in sellos["sellos"]):
        log.warning("ningún sello aparece: el documento no sería «difícil» según la guía")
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
