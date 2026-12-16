#!/usr/bin/env python3
"""Paso 10 — extraer.

El PDF es el mismo del primer artículo del IPN de noviembre 2026: la medición
del original y la búsqueda de cajas se reusan de ese pipeline.

Lo propio de este artículo es una tabla de sectores: cómo les va según el
informe (mejor, mixto o peor) y la frase que lo dice. El informe no trae cifras
por sector, solo lo que cuentan las empresas, así que cada fila se ata a una
cita textual: si la frase no está en esa página, el paso falla.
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

# (sector, zona, cómo le va, página impresa, cita textual del informe)
SECTORES = [
    (
        "Salmón",
        "sur",
        "mejor",
        37,
        "En la actividad salmonera, los entrevistados reportan una mejora",
    ),
    ("Ganadería", "sur", "mejor", 37, "La actividad ganadera presenta un desempeño favorable"),
    (
        "Uva de mesa, avellano europeo y olivos",
        "centro",
        "mejor",
        33,
        "permitieron a las empresas dedicadas a esas líneas de producción tener un buen desempeño",
    ),
    (
        "Comercio con Bolivia",
        "norte",
        "mejor",
        28,
        "el comercio ligado al mercado boliviano se mantiene favorable",
    ),
    (
        "Minería",
        "norte",
        "mixto",
        28,
        "el nivel de actividad se ha mantenido favorable en el sector",
    ),
    (
        "Minería",
        "centro",
        "mixto",
        33,
        "actividad acotada, aunque sostenida por el elevado precio del cobre",
    ),
    ("Venta de autos", "centro", "mixto", 33, "aun cuando los volúmenes de venta han subido"),
    ("Nueces", "centro", "mixto", 33, "los resultados fueron modestos"),
    ("Comercio minorista", "norte", "peor", 28, "el consenso apunta a una demanda débil"),
    ("Tiendas de ropa", "centro", "peor", 33, "contracción de las líneas de vestuario"),
    (
        "Comercio y restaurantes",
        "sur",
        "peor",
        37,
        "En el comercio dan cuenta de un débil desempeño",
    ),
    ("Forestal", "sur", "peor", 37, "El sector forestal sigue operando en un entorno complejo"),
]


def _plano(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.replace("—", " — ")).replace(" — ", "—")


def sectores(pdf: pdfplumber.PDF, desfase: int) -> list[dict[str, Any]]:
    filas = []
    for sector, zona, valoracion, pagina, cita in SECTORES:
        texto = _plano(pdf.pages[pagina + desfase - 1].extract_text() or "")
        if _plano(cita) not in texto:
            raise RuntimeError(f"p. {pagina}: no encontré «{cita}»")
        filas.append(
            {
                "sector": sector,
                "zona": zona,
                "valoracion": valoracion,
                "pagina": pagina,
                "cita": cita,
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
            "graficos.json": {"sectores": sectores(pdf, fm["fuente"]["desfasePaginas"])},
        }

    for nombre, datos in salida.items():
        (INTERMEDIO / nombre).write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    log.info("sellos, cajas y tabla de sectores extraídos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
