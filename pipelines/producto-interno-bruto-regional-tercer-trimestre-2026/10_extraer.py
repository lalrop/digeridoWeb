#!/usr/bin/env python3
"""Paso 10 — extraer.

Saca del PDF lo que el artículo necesita, sin corregir nada:

* las mediciones de los cuatro sellos (interim/sellos.json);
* los datos de los gráficos (interim/graficos.json: nombre → filas).

La nota de prensa no trae planilla. Las tasas por región están escritas en los
rótulos de los gráficos 2, 3 y 4 («ANTOF (-12,0)»), así que se leen del texto.
Las incidencias (cuánto aportó cada sector o cada macrozona) solo están en las
barras: se leen de los vectores del PDF, con la escala de los rótulos del eje.
"""

from __future__ import annotations

import json
import re
from datetime import date
from typing import Any

import pdfplumber

from pipelines._common.log import log
from pipelines._common.pdf import texto_completo, texto_filtrado
from pipelines._common.sellos import medir_sellos

from .config import INTERMEDIO, PDF

# El PDF no tiene portada ni índice: la p. 1 impresa es la p. 1 del PDF.
PRIMERA_PAGINA = 0

# Página (índice 0) de cada gráfico.
P_GRAFICO_1, P_GRAFICO_2_3, P_GRAFICO_4 = 0, 4, 5

# Las 16 regiones, de norte a sur, con el código que usa el informe y su
# macrozona (nota 3, p. 9).
REGIONES = [
    ("AyP", "Arica y Parinacota", "norte"),
    ("TPCA", "Tarapacá", "norte"),
    ("ANTOF", "Antofagasta", "norte"),
    ("ATCMA", "Atacama", "norte"),
    ("COQ", "Coquimbo", "centro"),
    ("VALPO", "Valparaíso", "centro"),
    ("RM", "Metropolitana", "metropolitana"),
    ("LGBO", "O'Higgins", "centro-sur"),
    ("MAULE", "Maule", "centro-sur"),
    ("NUBLE", "Ñuble", "centro-sur"),
    ("BBIO", "Biobío", "centro-sur"),
    ("ARAUC", "La Araucanía", "sur"),
    ("RIOS", "Los Ríos", "sur"),
    ("LAGOS", "Los Lagos", "sur"),
    ("AYSEN", "Aysén", "austral"),
    ("MAG", "Magallanes", "austral"),
]

# Colores de la leyenda del Gráfico 2 (p. 5).
SECTORES = {
    (0.267, 0.447, 0.769): "mineria",
    (0.929, 0.49, 0.192): "industria",
    (0.647,): "restoDeBienes",
    (1.0, 0.753, 0.0): "comercio",
    (0.357, 0.608, 0.835): "servicios",
}

# Colores de la leyenda del Gráfico 1 (p. 1).
MACROZONAS = {
    (0.267, 0.447, 0.769): "norte",
    (0.929, 0.49, 0.192): "centro",
    (0.647,): "metropolitana",
    (1.0, 0.753, 0.0): "centro-sur",
    (0.357, 0.608, 0.835): "sur",
    (0.439, 0.678, 0.278): "austral",
    (0.149, 0.267, 0.471): "extrarregional",
}


def es_cuerpo(c: dict[str, Any]) -> bool:
    """Prosa del cuerpo: Calibri 11.

    En negrita 11 van los títulos de sección y de gráfico, y también el
    párrafo de entrada de la p. 1, que es prosa: entra solo ese, el que está
    sobre el título del Gráfico 1.
    """
    if round(c["size"], 1) != 11.0:
        return False
    if "Bold" not in c["fontname"]:
        return True
    return c["page_number"] == 1 and 150 < c["top"] < 395


def es_prosa(c: dict[str, Any]) -> bool:
    """Texto corrido para las siglas: cuerpo y notas al pie, sin rótulos.

    Fuera los rótulos de gráficos y tablas (7 pt), los títulos (negrita 11 y
    18) y el número de página (10 pt).
    """
    tam = round(c["size"], 1)
    if tam in (7.0, 10.0, 18.0):
        return False
    return not ("Bold" in c["fontname"] and tam == 11.0 and not es_cuerpo(c))


def _color(o: dict[str, Any]) -> tuple[float, ...] | None:
    c = o.get("non_stroking_color")
    if c is None:
        return None
    if isinstance(c, (int, float)):
        return (round(float(c), 3),)
    return tuple(round(v, 3) for v in c)


def _numero(texto: str) -> float:
    return float(texto.replace(",", "."))


def tasas_de_rotulos(pagina, encabezado: str) -> dict[str, float]:
    """«ANTOF (-12,0)» → {"ANTOF": -12.0}, en el gráfico que empieza en `encabezado`."""
    texto = pagina.extract_text() or ""
    inicio = texto.index(encabezado)
    siguiente = texto.find("Gráfico", inicio + len(encabezado))
    bloque = texto[inicio : siguiente if siguiente > 0 else None]
    tasas = {
        cod: _numero(v)
        for cod, v in re.findall(r"^\s*([A-Za-zÑ]+) \((-?\d+,\d)\)", bloque, re.MULTILINE)
    }
    if list(tasas) != [r[0] for r in REGIONES]:
        raise RuntimeError(f"{encabezado}: no encontré las 16 regiones en orden ({list(tasas)})")
    return tasas


def _escala_x(pagina, top: float, bottom: float) -> tuple[float, float]:
    """Posición del 0 y puntos por unidad, desde los rótulos -10 y 10 del eje x."""
    palabras = [w for w in pagina.extract_words() if top < w["top"] < bottom]
    marcas = {
        w["text"]: (w["x0"] + w["x1"]) / 2 for w in palabras if re.fullmatch(r"-?\d+", w["text"])
    }
    x_menos, x_mas = marcas["-10"], marcas["10"]
    return (x_menos + x_mas) / 2, (x_mas - x_menos) / 20


def incidencias_por_region(pagina) -> list[dict[str, Any]]:
    """Gráfico 2 (p. 5): una barra apilada por región, un color por sector."""
    filas_rotulo = [
        w
        for w in pagina.extract_words()
        if w["text"] in {r[0] for r in REGIONES} and w["top"] < 320
    ]
    if [w["text"] for w in filas_rotulo] != [r[0] for r in REGIONES]:
        raise RuntimeError("Gráfico 2: los rótulos de las regiones no están en el orden esperado")
    cero, por_punto = _escala_x(pagina, 315, 330)

    filas = []
    for w in filas_rotulo:
        centro = (w["top"] + w["bottom"]) / 2
        aportes = {s: 0.0 for s in SECTORES.values()}
        for r in pagina.rects:
            sector = SECTORES.get(_color(r) or ())
            if sector is None or not (r["top"] - 1 < centro < r["bottom"] + 1):
                continue
            if r["x1"] - r["x0"] > 200:  # el fondo del gráfico
                continue
            signo = 1 if (r["x0"] + r["x1"]) / 2 >= cero else -1
            aportes[sector] += signo * (r["x1"] - r["x0"]) / por_punto
        filas.append({"codigo": w["text"], **aportes})
    return filas


def incidencias_por_macrozona(pagina) -> list[dict[str, Any]]:
    """Gráfico 1 (p. 1), solo la barra del PIB: cuánto aportó cada macrozona."""
    palabras = pagina.extract_words()
    ejes = {
        w["text"]: (w["top"] + w["bottom"]) / 2
        for w in palabras
        if w["x0"] < 195 and re.fullmatch(r"-?\d", w["text"])
    }
    cero, por_punto = ejes["0"], (ejes["-5"] - ejes["5"]) / 10
    pib = next(w for w in palabras if w["text"] == "PIB" and w["top"] > 600)
    centro_barra = (pib["x0"] + pib["x1"]) / 2

    aportes = {m: 0.0 for m in MACROZONAS.values()}
    for r in pagina.rects:
        zona = MACROZONAS.get(_color(r) or ())
        if zona is None or not (r["x0"] < centro_barra < r["x1"]) or r["top"] > 600:
            continue
        signo = 1 if (r["top"] + r["bottom"]) / 2 <= cero else -1
        aportes[zona] += signo * (r["bottom"] - r["top"]) / por_punto
    return [{"macrozona": m, "incidencia": v} for m, v in aportes.items()]


def graficos(pdf: pdfplumber.PDF) -> dict[str, list[dict[str, Any]]]:
    p23, p4 = pdf.pages[P_GRAFICO_2_3], pdf.pages[P_GRAFICO_4]
    pib = tasas_de_rotulos(p23, "Gráfico 2")
    consumo = tasas_de_rotulos(p23, "Gráfico 3")
    exportaciones = tasas_de_rotulos(p4, "Gráfico 4")
    aportes = {f["codigo"]: f for f in incidencias_por_region(p23)}

    regiones = []
    for codigo, nombre, macrozona in REGIONES:
        sectores = {k: v for k, v in aportes[codigo].items() if k != "codigo"}
        regiones.append(
            {
                "codigo": codigo,
                "region": nombre,
                "macrozona": macrozona,
                "pib": pib[codigo],
                "consumoHogares": consumo[codigo],
                "exportacionesBienes": exportaciones[codigo],
                **{f"aporte_{k}": v for k, v in sectores.items()},
                # El sector que más movió la región, hacia donde se movió.
                "sectorPrincipal": max(sectores, key=lambda k: abs(sectores[k])),
            }
        )
    return {
        "pib-por-region": regiones,
        "pib-por-macrozona": incidencias_por_macrozona(pdf.pages[P_GRAFICO_1]),
    }


def main() -> int:
    INTERMEDIO.mkdir(parents=True, exist_ok=True)

    with pdfplumber.open(PDF) as pdf:
        paginas = range(PRIMERA_PAGINA, len(pdf.pages))
        medicion = medir_sellos(
            texto_completo=texto_completo(pdf),
            texto_cuerpo=texto_filtrado(pdf, es_cuerpo, paginas),
            texto_prosa=texto_filtrado(pdf, es_prosa, paginas),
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
