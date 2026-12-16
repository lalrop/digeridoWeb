#!/usr/bin/env python3
"""Paso 10 — extraer.

El PDF es el mismo del primer artículo del IPN de noviembre 2026, así que la
medición del original (sellos, legibilidad) y la búsqueda de cajas se reusan
de ese pipeline. Lo propio de este artículo son los gráficos de empleo:

* Gráfico 10 (p. 12): percepción de la dotación actual, trimestral 2021-2026,
  respecto de un año y de tres meses atrás.
* Gráfico 11 (p. 13): dotación esperada a un año, trimestral 2021-2026.
* Gráfico 12 (p. 14): cómo afectan las preocupaciones a las contrataciones,
  julio y octubre 2026.

Se leen de los vectores del PDF, igual que en el primer artículo.
"""

from __future__ import annotations

import importlib
import json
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

TRIMESTRES = ["01", "04", "07", "10"]


def _trimestral(p, series: dict[tuple[float, ...], str], y_rango, x_rango) -> list[dict[str, Any]]:
    """Marcadores rellenos de un gráfico trimestral con eje «ene.21 … ene.26»."""
    y = ipn._marcas_del_eje(p, ["0", "100"], y_rango)
    a_valor = ipn._escala(y["0"][1], 0, y["100"][1], 100)
    x = ipn._marcas_del_eje(p, ["ene.21", "ene.26"], x_rango)
    # Los rótulos «ene.21» están centrados bajo el primer trimestre de cada año.
    paso = (x["ene.26"][0] - x["ene.21"][0]) / 20
    # Se lee la polilínea de cada serie (un vértice por trimestre), no los
    # marcadores: en el gráfico 11 falta el marcador de enero de 2021.
    filas = []
    for c in p.curves:
        serie = series.get(ipn._color(c, "stroking_color"))
        if not serie or c["fill"] or len(c["pts"]) < 20:
            continue
        for px, py in c["pts"]:
            i = round((px - x["ene.21"][0]) / paso)
            periodo = f"{2021 + i // 4}-{TRIMESTRES[i % 4]}"
            filas.append({"serie": serie, "periodo": periodo, "valor": a_valor(py)})
    filas.sort(key=lambda f: (f["serie"], f["periodo"]))
    return filas


def grafico_10(pdf: pdfplumber.PDF) -> list[dict[str, Any]]:
    # La leyenda: verde «Respecto de un año atrás», rojo «Respecto de tres meses atrás».
    series = {(0.573, 0.816, 0.314): "anual", (0.753, 0.0, 0.0): "trimestral"}
    return _trimestral(pdf.pages[13], series, (220, 380, 245, 560), (230, 548, 480, 562))


def grafico_11(pdf: pdfplumber.PDF) -> list[dict[str, Any]]:
    series = {(0.929, 0.49, 0.192): "esperada"}
    return _trimestral(pdf.pages[14], series, (220, 300, 245, 480), (230, 465, 480, 478))


# Gráfico 12: barras verticales, de izquierda a derecha en este orden.
CATEGORIAS_G12 = [
    "Las adelantará",
    "No estaba en sus planes",
    "Las retrasará",
    "Fueron canceladas",
    "No las modificará",
]
LEVANTAMIENTOS_G12 = {(0.0, 0.396, 0.635): "2026-07", (0.796, 0.031, 0.18): "2026-10"}


def grafico_12(pdf: pdfplumber.PDF) -> list[dict[str, Any]]:
    p = pdf.pages[15]
    y = ipn._marcas_del_eje(p, ["0", "40"], (230, 150, 250, 290))
    a_valor = ipn._escala(y["0"][1], 0, y["40"][1], 40)
    barras: dict[str, list[dict[str, Any]]] = {v: [] for v in LEVANTAMIENTOS_G12.values()}
    for r in p.rects:
        lev = LEVANTAMIENTOS_G12.get(ipn._color(r))
        # Las barras se apoyan en el eje; el cuadradito de la leyenda está arriba.
        if lev and r["fill"] and r["bottom"] > 280:
            barras[lev].append(r)
    filas = []
    for lev, rs in barras.items():
        if len(rs) != len(CATEGORIAS_G12):
            raise RuntimeError(f"gráfico 12: {len(rs)} barras para {lev}, esperaba 5")
        for cat, r in zip(CATEGORIAS_G12, sorted(rs, key=lambda r: r["x0"]), strict=True):
            filas.append({"efecto": cat, "levantamiento": lev, "porcentaje": a_valor(r["top"])})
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
            "graficos.json": {
                "dotacion-actual": grafico_10(pdf),
                "dotacion-esperada": grafico_11(pdf),
                "contrataciones": grafico_12(pdf),
            },
        }

    for nombre, datos in salida.items():
        (INTERMEDIO / nombre).write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    log.info("sellos, cajas y gráficos 10, 11 y 12 extraídos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
