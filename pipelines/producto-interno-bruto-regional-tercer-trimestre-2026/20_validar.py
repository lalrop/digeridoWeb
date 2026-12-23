#!/usr/bin/env python3
"""Paso 20 — validar.

Cruza lo extraído contra el documento:

* las 16 regiones, una vez cada una;
* las barras del Gráfico 2 suman la tasa de su rótulo (con holgura: los índices
  encadenados no son aditivos, nota 8, p. 9);
* las macrozonas del Gráfico 1 suman la caída del país que el texto escribe con
  todas sus letras: «un retroceso de 1,1%» (p. 1);
* las tasas de los rótulos son las que el texto escribe por región (pp. 2 a 4).
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.log import log

from .config import INTERMEDIO

# Cifras que el texto escribe, región por región (pp. 2 a 4).
EN_EL_TEXTO = {
    "AyP": -7.3,  # «registró una caída de 7,3%»
    "TPCA": -3.1,  # «La contracción de 3,1%»
    "ANTOF": -12.0,  # «se contrajo 12,0%»
    "ATCMA": -10.0,  # «La disminución de 10,0%»
    "COQ": -4.2,  # «cayó 4,2%»
    "VALPO": -2.7,  # «una disminución de 2,7%»
    "RM": 0.7,  # «creció 0,7%»
    "LGBO": 2.2,  # «creció 2,2%»
    "MAULE": 7.6,  # «un alza de la actividad de 7,6%»
    "NUBLE": 1.6,  # «El crecimiento de 1,6%»
    "BBIO": 5.0,  # «El alza de 5,0%»
    "ARAUC": 0.6,  # «una variación de 0,6%»
    "RIOS": 2.9,  # «El aumento de 2,9%»
    "LAGOS": 1.8,  # «un incremento de 1,8%»
    "AYSEN": 0.0,  # «no registró variación»
    "MAG": 0.1,  # «una variación positiva de 0,1%»
}
PIB_PAIS = -1.1  # «anotó un retroceso de 1,1%» (p. 1)


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def problemas() -> list[str]:
    p: list[str] = []
    sellos = cargar("sellos.json")
    if not any(s["activo"] for s in sellos["sellos"]):
        log.warning("ningún sello aparece: el documento no sería «difícil» según la guía")

    g = cargar("graficos.json")
    regiones = g["pib-por-region"]
    codigos = [r["codigo"] for r in regiones]
    if len(codigos) != 16 or len(set(codigos)) != 16:
        p.append(f"esperaba 16 regiones distintas, hay {len(codigos)}: {codigos}")

    for r in regiones:
        suma = sum(v for k, v in r.items() if k.startswith("aporte_"))
        if abs(suma - r["pib"]) > 0.15:
            p.append(f"{r['codigo']}: las barras suman {suma:.2f} y el rótulo dice {r['pib']}")
        en_texto = EN_EL_TEXTO.get(r["codigo"])
        if r["pib"] != en_texto:
            p.append(f"{r['codigo']}: el rótulo dice {r['pib']} y el texto {en_texto}")
        for k in ("pib", "consumoHogares", "exportacionesBienes"):
            if not -60 < r[k] < 60:
                p.append(f"{r['codigo']}: {k} = {r[k]} está fuera de rango")

    norte = [r for r in regiones if r["macrozona"] == "norte"]
    if len(norte) != 4 or any(r["pib"] >= 0 for r in norte):
        p.append("el texto dice que las cuatro regiones del norte cayeron")

    zonas = {m["macrozona"]: m["incidencia"] for m in g["pib-por-macrozona"]}
    total = sum(zonas.values())
    if abs(total - PIB_PAIS) > 0.1:
        p.append(f"las macrozonas suman {total:.2f}, el texto dice {PIB_PAIS}")
    if min(zonas, key=zonas.get) != "norte" or max(zonas, key=zonas.get) != "centro-sur":
        p.append("el texto dice que el norte explica la caída y el centro sur la compensa (p. 1)")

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
