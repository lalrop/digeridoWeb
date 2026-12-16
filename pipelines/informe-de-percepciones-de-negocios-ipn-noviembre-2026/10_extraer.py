#!/usr/bin/env python3
"""Paso 10 — extraer.

Saca del PDF todo lo que el artículo necesita, sin corregir nada (validar es el
paso 20):

* Las mediciones de los cuatro sellos.
* Las cajas de los términos de El crudo y de los párrafos de Picar, según lo que
  pide el frontmatter.
* Los datos de los gráficos 3, 8 y 24. El Banco Central publica una planilla con
  estas series, pero no estaba a mano: se leen de los vectores del PDF. Cada
  marcador y cada barra es una figura con coordenadas exactas, y los ejes dan la
  escala. El error es de décimas, muy por debajo de lo que el artículo afirma.
"""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Any

import pdfplumber

from pipelines._common.frontmatter import leer_frontmatter
from pipelines._common.log import log
from pipelines._common.pdf import (
    caja_de_parrafo,
    cajas_de_frase,
    texto_completo,
    texto_filtrado,
)
from pipelines._common.sellos import medir_sellos

from .config import INTERMEDIO, PDF, SLUG

# ── Texto del cuerpo ─────────────────────────────────────────────────────────
# La prosa del informe va en Frutiger Light de 10 pt (y en Roman dorado las
# frases de entrada). Fuera quedan los testimonios (itálica), el índice
# (Condensed), los títulos de gráfico (Bold dorado) y los rótulos de los ejes
# (otros tamaños). Se descartan las tres primeras páginas del PDF: portada,
# ficha del cuadro de la portada e índice.
DORADO = "(0.211, 0.307, 0.561, 0.32)"
PRIMERA_PAGINA_DEL_INFORME = 3  # índice 0: la p. 4 del PDF es "Acerca de"


def es_cuerpo(c: dict[str, Any]) -> bool:
    fuente = c["fontname"]
    if "Italic" in fuente or "LightCn" in fuente:
        return False
    if round(c["size"], 1) != 10.0:
        return False
    return not ("Bold" in fuente and str(c["non_stroking_color"]) == DORADO)


def es_prosa(c: dict[str, Any]) -> bool:
    """Texto corrido: cuerpo, testimonios y notas. Fuera títulos y rótulos."""
    if round(c["size"], 1) > 10.0 or "LightCn" in c["fontname"]:
        return False  # títulos e índice
    # Títulos de gráfico: Light 9 dorado, en mayúsculas, sin itálica.
    if round(c["size"], 1) == 9.0 and "Italic" not in c["fontname"] and str(
        c["non_stroking_color"]
    ) == DORADO:
        return False
    return not ("Bold" in c["fontname"] and str(c["non_stroking_color"]) == DORADO)


# Las portadas de cada zona llevan la ficha de un cuadro de la colección del
# Banco ("BENITO REBOLLEDO / Cabras / Óleo sobre tela / 85 x 85,3 cm") en la
# misma letra que el cuerpo. No es parte del informe.
_FICHA_DE_CUADRO = re.compile(r"^[A-ZÁÉÍÓÚÑ ]{6,}\n.*?\n.*?sobre tela\n.*?cm\.?$", re.M)


def sin_fichas(texto: str) -> str:
    return _FICHA_DE_CUADRO.sub("", texto)


# ── Gráficos vectoriales ─────────────────────────────────────────────────────
def _color(o: dict[str, Any], clave: str = "non_stroking_color") -> tuple[float, ...]:
    return tuple(round(v, 3) for v in (o.get(clave) or ()))


def _escala(px0: float, v0: float, px1: float, v1: float):
    """Conversión lineal de coordenada de página a valor del eje."""
    return lambda px: v0 + (px - px0) * (v1 - v0) / (px1 - px0)


def _marcas_del_eje(pagina, numeros: list[str], cerca_de: tuple[float, float, float, float]):
    """Posición de los rótulos numéricos de un eje dentro de un rectángulo."""
    x0, top, x1, bottom = cerca_de
    pos: dict[str, tuple[float, float]] = {}
    for w in pagina.extract_words():
        if w["text"] in numeros and x0 <= w["x0"] <= x1 and top <= w["top"] <= bottom:
            pos.setdefault(w["text"], ((w["x0"] + w["x1"]) / 2, (w["top"] + w["bottom"]) / 2))
    faltan = set(numeros) - pos.keys()
    if faltan:
        raise RuntimeError(f"p. {pagina.page_number}: no encontré los rótulos {sorted(faltan)}")
    return pos


# Gráfico 3 (p. 7 del informe, p. 9 del PDF): factores de la empresa en los
# últimos tres meses. Una serie por color; los marcadores rellenos son los
# datos (el de la leyenda queda fuera del área del gráfico).
SERIES_G3 = {
    (0.0, 0.439, 0.753): "ventas",
    (0.753, 0.0, 0.0): "insumos",
    (0.573, 0.816, 0.314): "margenes",
    (0.439, 0.188, 0.627): "costos",
    (1.0, 0.753, 0.0): "precios",
}
TRIMESTRES = ["01", "04", "07", "10"]  # la encuesta se levanta en ene, abr, jul y oct


def grafico_3(pdf: pdfplumber.PDF) -> list[dict[str, Any]]:
    p = pdf.pages[8]
    # Ejes: rótulos 0 y 100 a la izquierda; años 21 a 26 abajo.
    y = _marcas_del_eje(p, ["0", "100"], (220, 380, 245, 560))
    a_valor = _escala(y["0"][1], 0, y["100"][1], 100)
    x = _marcas_del_eje(p, ["21", "26"], (240, 550, 430, 570))
    paso = (x["26"][0] - x["21"][0]) / 20  # 5 años × 4 trimestres
    # Fin del eje X: la línea horizontal negra a la altura del cero.
    fin_eje = max(
        ln["x1"] for ln in p.lines
        if abs(ln["top"] - ln["bottom"]) < 0.1 and abs(ln["top"] - y["0"][1]) < 6
        and _color(ln, "stroking_color") == (0.0, 0.0, 0.0)
    )

    filas = []
    for c in p.curves:
        serie = SERIES_G3.get(_color(c))
        if not serie or not c["fill"]:
            continue
        cx, cy = (c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2
        if cx > fin_eje:  # marcador de la leyenda
            continue
        i = round((cx - x["21"][0]) / paso)
        anio, trim = 2021 + i // 4, TRIMESTRES[i % 4]
        filas.append({"serie": serie, "periodo": f"{anio}-{trim}", "valor": a_valor(cy)})
    filas.sort(key=lambda f: (f["serie"], f["periodo"]))
    return filas


# Gráfico 8 (p. 11 del informe, p. 13 del PDF): % de empresas «muy
# preocupadas». Barras horizontales; de arriba hacia abajo, en este orden.
CATEGORIAS_G8 = [
    "Capacidad de cubrir todos sus costos",
    "Situación política nacional",
    "Precio del dólar",
    "Situación política internacional",
    "Situación económica internacional",
    "Situación económica nacional",
    "Precio de los combustibles",
]
LEVANTAMIENTOS_G8 = {(1.0, 0.686, 0.686): "2026-07", (0.816, 0.0, 0.0): "2026-10"}


def grafico_8(pdf: pdfplumber.PDF) -> list[dict[str, Any]]:
    p = pdf.pages[12]
    x = _marcas_del_eje(p, ["0", "80"], (360, 425, 600, 440))
    a_valor = _escala(x["0"][0], 0, x["80"][0], 80)
    barras: dict[str, list[dict[str, Any]]] = {v: [] for v in LEVANTAMIENTOS_G8.values()}
    for r in p.rects:
        lev = LEVANTAMIENTOS_G8.get(_color(r))
        # Las barras arrancan en el eje; los cuadraditos de la leyenda, no.
        if lev and abs(r["x0"] - x["0"][0]) < 3 and r["top"] < 425:
            barras[lev].append(r)
    filas = []
    for lev, rs in barras.items():
        if len(rs) != len(CATEGORIAS_G8):
            raise RuntimeError(f"gráfico 8: {len(rs)} barras para {lev}, esperaba 7")
        for cat, r in zip(CATEGORIAS_G8, sorted(rs, key=lambda r: r["top"]), strict=True):
            filas.append({"situacion": cat, "levantamiento": lev, "porcentaje": a_valor(r["x1"])})
    return filas


# Gráfico 24 (p. 22 del informe, p. 24 del PDF): expectativas de inflación a
# doce meses. Dos polilíneas, un vértice por mes desde enero de 2023.
SERIES_G24 = {(1.0, 0.0, 0.0): "media", (0.573, 0.816, 0.314): "mediana"}


def grafico_24(pdf: pdfplumber.PDF) -> list[dict[str, Any]]:
    p = pdf.pages[23]
    y = _marcas_del_eje(p, ["0", "12"], (225, 535, 245, 700))
    a_valor = _escala(y["0"][1], 0, y["12"][1], 12)
    x = _marcas_del_eje(p, ["23", "26"], (235, 700, 470, 712))
    paso = (x["26"][0] - x["23"][0]) / 36  # 3 años × 12 meses
    filas = []
    for c in p.curves:
        serie = SERIES_G24.get(_color(c, "stroking_color"))
        if not serie:
            continue
        for px, py in c["pts"]:
            i = round((px - x["23"][0]) / paso)
            anio, mes = 2023 + i // 12, i % 12 + 1
            filas.append({"serie": serie, "periodo": f"{anio}-{mes:02d}", "valor": a_valor(py)})
    filas.sort(key=lambda f: (f["serie"], f["periodo"]))
    return filas


# ── Cajas para El crudo y Picar ──────────────────────────────────────────────
def cajas(pdf: pdfplumber.PDF, fm: dict[str, Any]) -> dict[str, Any]:
    desfase = fm["fuente"]["desfasePaginas"]
    crudo = fm["crudo"]
    pag_crudo = crudo["pagina"] + desfase
    p = pdf.pages[pag_crudo - 1]
    terminos = [{"texto": t, "cajas": cajas_de_frase(p, t)} for t in crudo["terminos"]]

    parrafos = []
    for par in fm["picar"]["parrafos"]:
        pag = par["pagina"] + desfase
        caja = caja_de_parrafo(pdf.pages[pag - 1], par["inicio"], par["fin"])
        parrafos.append({"pagina": par["pagina"], "caja": caja})
    return {"crudo": {"pagina": crudo["pagina"], "terminos": terminos}, "picar": parrafos}


def main() -> int:
    INTERMEDIO.mkdir(parents=True, exist_ok=True)
    fm = leer_frontmatter(SLUG)

    with pdfplumber.open(PDF) as pdf:
        completo = texto_completo(pdf)
        informe = range(PRIMERA_PAGINA_DEL_INFORME, len(pdf.pages))
        medicion = medir_sellos(
            texto_completo=completo,
            texto_cuerpo=sin_fichas(texto_filtrado(pdf, es_cuerpo, informe)),
            texto_prosa=sin_fichas(texto_filtrado(pdf, es_prosa, informe)),
        )
        medicion["paginasOriginal"] = len(pdf.pages)
        medicion["medidoEl"] = date.today().isoformat()

        salida = {
            "sellos.json": medicion,
            "cajas.json": cajas(pdf, fm),
            "grafico-3.json": grafico_3(pdf),
            "grafico-8.json": grafico_8(pdf),
            "grafico-24.json": grafico_24(pdf),
        }

    for nombre, datos in salida.items():
        (INTERMEDIO / nombre).write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    for s in medicion["sellos"]:
        log.info("%-20s %-28s %s", s["texto"], s["detalle"], "APARECE" if s["activo"] else "no")
    log.info(
        "legibilidad del cuerpo: %s palabras, %s frases, %.2f sílabas/palabra, %.1f palabras/frase",
        medicion["legibilidad"]["palabras"],
        medicion["legibilidad"]["frases"],
        medicion["legibilidad"]["silabasPorPalabra"],
        medicion["legibilidad"]["palabrasPorFrase"],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
