#!/usr/bin/env python3
"""Paso 10 — extraer.

El PDF es el mismo del primer artículo del PIB Regional del tercer trimestre
2026, así que la medición del original (sellos, legibilidad) se hace con los
mismos filtros de ese pipeline. Lo propio de este artículo es
el camino de cada región en 2026:

* primer y segundo trimestre: la «versión revisada» (dic-26) de la Tabla 1
  (p. 7);
* tercer trimestre: los rótulos del Gráfico 2 (p. 5).

Cada cifra compara con los mismos meses de 2025 (nota 2, p. 9).
"""

from __future__ import annotations

import importlib
import json
import re
from datetime import date
from typing import Any

import pdfplumber

from pipelines._common.log import log
from pipelines._common.pdf import texto_completo, texto_filtrado
from pipelines._common.sellos import medir_sellos

from .config import INTERMEDIO, PDF

pibr = importlib.import_module(
    "pipelines.producto-interno-bruto-regional-tercer-trimestre-2026.10_extraer"
)


def pais(pdf: pdfplumber.PDF) -> dict[str, float]:
    """El PIB y el consumo de los hogares del país, como los escribe la p. 1."""
    texto = re.sub(r"\s+", " ", pdf.pages[0].extract_text() or "")
    pib = re.search(r"anotó un retroceso de (\d+,\d)%", texto)
    consumo = re.search(r"consumo de los hogares, en tanto, creció (\d+,\d)%", texto)
    if not (pib and consumo):
        raise RuntimeError("la p. 1 ya no dice el PIB y el consumo del país")
    return {"pib": -pibr._numero(pib[1]), "consumoHogares": pibr._numero(consumo[1])}


def tabla_1(pdf: pdfplumber.PDF) -> dict[str, tuple[float, float]]:
    """Tabla 1 (p. 7): por región, la versión revisada del primer y segundo trimestre.

    Cada fila trae seis cifras: anterior, revisada y diferencia del primero, y
    lo mismo del segundo.
    """
    texto = pdf.pages[6].extract_text() or ""
    bloque = texto[texto.index("Tabla 1") :]
    filas = {}
    for cod, *cifras in re.findall(
        r"^([A-Za-zÑ]+)" + r" (-?\d+,\d)" * 6 + r"\s*$", bloque, re.MULTILINE
    ):
        v = [pibr._numero(c) for c in cifras]
        filas[cod] = (v[1], v[4])
    if list(filas) != [r[0] for r in pibr.REGIONES]:
        raise RuntimeError(f"Tabla 1: no encontré las 16 regiones en orden ({list(filas)})")
    return filas


def graficos(pdf: pdfplumber.PDF) -> dict[str, list[dict[str, Any]]]:
    revisada = tabla_1(pdf)
    t3 = pibr.tasas_de_rotulos(pdf.pages[pibr.P_GRAFICO_2_3], "Gráfico 2")
    regiones = [
        {
            "codigo": cod,
            "region": nombre,
            "macrozona": zona,
            "t1": revisada[cod][0],
            "t2": revisada[cod][1],
            "t3": t3[cod],
        }
        for cod, nombre, zona in pibr.REGIONES
    ]
    log.info("camino 2026 de %d regiones", len(regiones))
    return {"pib-trimestral-2026": regiones}


def main() -> int:
    INTERMEDIO.mkdir(parents=True, exist_ok=True)

    with pdfplumber.open(PDF) as pdf:
        paginas = range(pibr.PRIMERA_PAGINA, len(pdf.pages))
        medicion = medir_sellos(
            texto_completo=texto_completo(pdf),
            texto_cuerpo=texto_filtrado(pdf, pibr.es_cuerpo, paginas),
            texto_prosa=texto_filtrado(pdf, pibr.es_prosa, paginas),
        )
        medicion["paginasOriginal"] = len(pdf.pages)
        medicion["medidoEl"] = date.today().isoformat()
        salida = {
            "sellos.json": medicion,
            "graficos.json": graficos(pdf),
        }

    for nombre, datos in salida.items():
        (INTERMEDIO / nombre).write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    for s in medicion["sellos"]:
        log.info("%-20s %-28s %s", s["texto"], s["detalle"], "APARECE" if s["activo"] else "no")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
