#!/usr/bin/env python3
"""Paso 10 — extraer.

El PDF es el mismo del primer artículo del IPN de noviembre 2026: la medición
del original y la búsqueda de cajas se reusan de ese pipeline. Lo propio de
este artículo es la muestra de cada zona (entrevistas y empresas que
respondieron cada encuesta), que el informe escribe en la portada de cada una
(pp. 25, 30 y 34).
"""

from __future__ import annotations

import importlib
import json
import re
from datetime import date
from typing import Any

import pdfplumber

from pipelines._common.frontmatter import leer_frontmatter
from pipelines._common.log import log
from pipelines._common.pdf import texto_completo, texto_filtrado
from pipelines._common.sellos import medir_sellos

from .config import INTERMEDIO, PDF, SLUG

ipn = importlib.import_module(
    "pipelines.informe-de-percepciones-de-negocios-ipn-noviembre-2026.10_extraer"
)

# Portada de cada zona: página impresa y regiones que abarca.
ZONAS = {
    "norte": (25, "Arica y Parinacota a Coquimbo"),
    "centro": (30, "Valparaíso a Ñuble"),
    "sur": (34, "Araucanía a Magallanes"),
}


def muestra(pdf: pdfplumber.PDF, desfase: int) -> list[dict[str, Any]]:
    filas = []
    for zona, (pagina, regiones) in ZONAS.items():
        texto = pdf.pages[pagina + desfase - 1].extract_text() or ""
        entrevistas = re.search(r"realizaron (\d+) entrevistas", texto)
        encuestas = re.search(
            r"(\d+) empresas respondieron\s+la EPN y (\d+) respondieron la EDEP", texto
        )
        if not entrevistas or not encuestas:
            raise RuntimeError(f"p. {pagina}: no encontré la muestra de la zona {zona}")
        filas.append(
            {
                "zona": zona,
                "regiones": regiones,
                "pagina": pagina,
                "entrevistas": int(entrevistas.group(1)),
                "empresasEncuesta": int(encuestas.group(1)),
                "empresasPrecios": int(encuestas.group(2)),
            }
        )
    return filas


def main() -> int:
    INTERMEDIO.mkdir(parents=True, exist_ok=True)
    fm = leer_frontmatter(SLUG)

    with pdfplumber.open(PDF) as pdf:
        informe = range(ipn.PRIMERA_PAGINA_DEL_INFORME, len(pdf.pages))
        medicion = medir_sellos(
            texto_completo=texto_completo(pdf),
            texto_cuerpo=ipn.sin_fichas(texto_filtrado(pdf, ipn.es_cuerpo, informe)),
            texto_prosa=ipn.sin_fichas(texto_filtrado(pdf, ipn.es_prosa, informe)),
        )
        medicion["paginasOriginal"] = len(pdf.pages)
        medicion["medidoEl"] = date.today().isoformat()
        salida = {
            "sellos.json": medicion,
            "cajas.json": ipn.cajas(pdf, fm),
            "graficos.json": {"muestra-por-zona": muestra(pdf, fm["fuente"]["desfasePaginas"])},
        }

    for nombre, datos in salida.items():
        (INTERMEDIO / nombre).write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    log.info("sellos, cajas y muestra por zona extraídos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
