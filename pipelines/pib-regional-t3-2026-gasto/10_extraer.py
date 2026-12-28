#!/usr/bin/env python3
"""Paso 10 — extraer.

El PDF es el mismo del primer artículo del PIB Regional del tercer trimestre
2026, así que la medición del original (sellos, legibilidad) se hace con los
mismos filtros de ese pipeline. Lo propio de este artículo es
el gasto de los hogares en cada región (Gráfico 3, p. 5) y en el país (p. 1).
La producción viaja al lado solo para el cruce del validador.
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


def graficos(pdf: pdfplumber.PDF) -> dict[str, list[dict[str, Any]]]:
    p5 = pdf.pages[pibr.P_GRAFICO_2_3]
    pib = pibr.tasas_de_rotulos(p5, "Gráfico 2")
    consumo = pibr.tasas_de_rotulos(p5, "Gráfico 3")
    regiones = [
        {
            "codigo": cod,
            "region": nombre,
            "macrozona": zona,
            "pib": pib[cod],
            "consumoHogares": consumo[cod],
        }
        for cod, nombre, zona in pibr.REGIONES
    ]
    return {
        "produccion-y-gasto-por-region": regiones,
        "produccion-y-gasto-pais": [{"ambito": "pais", **pais(pdf)}],
    }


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
