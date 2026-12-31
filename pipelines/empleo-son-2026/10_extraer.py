#!/usr/bin/env python3
"""Paso 10 — extraer.

Saca del boletín lo que el artículo necesita, sin corregir nada:

* las mediciones de los cuatro sellos (interim/sellos.json);
* las cifras que el artículo grafica (interim/graficos.json: nombre → filas).

El boletín escribe todas las cifras: las tablas de trimestres móviles (pp. 1 y
3), el recuadro de la p. 1, la tabla de horas (p. 4) y el texto. Se leen con
expresiones regulares sobre el texto, que pdfplumber a veces trae sin espacios.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from datetime import date
from typing import Any

import pdfplumber

from pipelines._common.log import log
from pipelines._common.sellos import medir_sellos

from .config import INTERMEDIO, PDF

# Con la tolerancia por omisión (3), pdfplumber pega las palabras de este PDF,
# que tiene el espaciado apretado de LaTeX: «Laestimacióndelatasa…». Con 1,5
# las separa. Las funciones de _common usan la tolerancia por omisión, así que
# aquí van versiones locales con la misma lógica.
X_TOLERANCIA = 1.5
_GUION_FIN_DE_LINEA = re.compile(r"(\w)-\n(\w)")

# Todo el PDF es el boletín: no hay portada ni índice.
PRIMERA_PAGINA = 0

TRIMESTRES = [
    "sep-nov 2025", "oct-dic 2025", "nov-ene 2026", "dic-feb 2026", "ene-mar 2026",
    "feb-abr 2026", "mar-may 2026", "abr-jun 2026", "may-jul 2026", "jun-ago 2026",
    "jul-sep 2026", "ago-oct 2026", "sep-nov 2026",
]  # fmt: skip

# Los sectores que el texto nombra (p. 3), con el nombre que usa el artículo.
SECTORES = {
    "transporte": "Transporte",
    "comercio": "Comercio",
    "enseñanza": "Enseñanza",
    "construcción": "Construcción",
    "otrasactividadesdeservicios": "Otras actividades de servicios",
    "serviciosadministrativosydeapoyo": "Servicios administrativos y de apoyo",
    "agriculturaypesca": "Agricultura y pesca",
}


def es_cuerpo(c: dict[str, Any]) -> bool:
    """Prosa del cuerpo: Latin Modern Roman de 10 puntos, en negro."""
    return "LMRoman10-Regular" in c["fontname"] and round(c["size"]) == 10


def es_prosa(c: dict[str, Any]) -> bool:
    """Para las siglas: el cuerpo y las notas al pie (6,5 puntos en negro), sin
    tablas ni rótulos de gráficos, que van en gris o en blanco."""
    if es_cuerpo(c):
        return True
    color = c.get("non_stroking_color")
    return "LMRoman7-Regular" in c["fontname"] and color in ((0,), (0.0,), [0], [0.0])


def texto_completo(pdf: pdfplumber.PDF) -> str:
    return "\n\n".join(p.extract_text(x_tolerance=X_TOLERANCIA) or "" for p in pdf.pages)


def texto_filtrado(pdf: pdfplumber.PDF, filtro: Callable[[dict[str, Any]], bool],
                   paginas: range) -> str:  # fmt: skip
    partes = []
    for i in paginas:
        pagina = pdf.pages[i].filter(lambda o: o.get("object_type") != "char" or filtro(o))
        texto = pagina.extract_text(x_tolerance=X_TOLERANCIA) or ""
        partes.append(_GUION_FIN_DE_LINEA.sub(r"\1\2", texto))
    return "\n\n".join(partes)


def num(s: str) -> float:
    return float(s.replace(".", "").replace(",", ".")) if "," in s else float(s.replace(".", ""))


def buscar(patron: str, texto: str) -> re.Match[str]:
    m = re.search(patron, texto)
    if not m:
        raise ValueError(f"el boletín ya no dice esto: {patron}")
    return m


def compacto(pdf: pdfplumber.PDF, i: int) -> str:
    return re.sub(r"\s+", "", pdf.pages[i].extract_text() or "")


def serie(texto: str, rotulo: str) -> list[float]:
    """Una fila de las tablas de trimestres móviles: 13 cifras tras su rótulo."""
    m = re.search(rf"^{rotulo} ((?:\d+,\d ?){{13}})\s*$", texto, re.MULTILINE)
    if not m:
        raise ValueError(f"no encontré la fila «{rotulo}»")
    return [num(x) for x in m[1].split()]


def tabla(texto: str, desde: str) -> list[dict[str, Any]]:
    bloque = texto[texto.index(desde) :]
    filas = {k: serie(bloque, r) for k, r in (("total", "Total País"), ("mujeres", "Mujeres"),
                                             ("hombres", "Hombres"))}  # fmt: skip
    return [
        {"trimestre": t, **{k: v[i] for k, v in filas.items()}} for i, t in enumerate(TRIMESTRES)
    ]


def graficos(pdf: pdfplumber.PDF) -> dict[str, list[dict[str, Any]]]:
    t1, t3 = pdf.pages[0].extract_text() or "", pdf.pages[2].extract_text() or ""
    p1, p2, p3, p4 = (compacto(pdf, i) for i in range(4))

    desempleo = tabla(t1, "TRIMESTRES MÓVILES")
    informalidad = tabla(t3, "TRIMESTRES MÓVILES")

    ajustada = buscar(r"ajustadaestacionalmentefue(\d+,\d)%,disminuyendo(\d+,\d)pp", p1)
    fuerza = buscar(r"Fuerzadetrabajo(\d+,\d)%Ocupadas(\d+,\d)%", p1)
    nivel_ft = buscar(r"Fuerzadetrabajo(\d{1,3}(?:\.\d{3})+)", p1)
    nivel_oc = buscar(r"Ocupadas(\d{1,3}(?:\.\d{3})+)", p1)
    desocupadas = buscar(r"Desocupadas(\d{1,3}(?:\.\d{3})+)", p1)
    var_desocupadas = buscar(r"Desocupadas(\d+,\d)%Inactivas", p1)
    ocupados = buscar(r"Total\d{1,3}(?:\.\d{3})+100(\d{1,3}(?:\.\d{3})+)(\d+,\d)", p4)
    mujeres = buscar(r"situaronen(\d+,\d)%y(\d+,\d)%,incrementándose(\d+,\d)pp", p2)
    # La p. 1 lo dice también, pero en dos columnas que el texto entrevera.
    hombres = buscar(r"Loshombresocupadosseredujeron(\d+,\d)%", p3)
    mujeres_ocupadas = buscar(r"Enelcasodelasmujeres\((\d+,\d)%\)", p3)
    informales_mujeres = buscar(r"incididasúnicamenteporlasmujeres\((\d+,\d)%\)", p3)
    informal = buscar(r"Latasadeocupacióninformal†?alcanzó(\d+,\d)%aumentando(\d+,\d)pp", p1)

    # Solo el aumento de ocupados viene en personas (tabla de horas, p. 4); el de
    # la fuerza de trabajo el boletín lo da en porcentaje.
    fila = [
        {"grupo": "fuerzaDeTrabajo", "variacion12m": num(fuerza[1]), "total": num(nivel_ft[1])},
        {"grupo": "ocupados", "variacion12m": num(fuerza[2]), "total": num(nivel_oc[1]),
         "personas12m": num(ocupados[1])},
        {"grupo": "desocupados", "variacion12m": num(var_desocupadas[1]),
         "total": num(desocupadas[1])},
    ]  # fmt: skip

    sectores = []
    for clave, nombre in SECTORES.items():
        m = buscar(rf"{clave}\((-?\d+,\d)%\)", p3)
        sectores.append({"sector": nombre, "variacion12m": num(m[1])})

    resumen = [
        {"indicador": "desocupacionAjustada", "valor": num(ajustada[1]),
         "cambioTrimestreAnterior": -num(ajustada[2])},
        {"indicador": "participacionMujeres", "valor": num(mujeres[1]),
         "cambio12m": num(mujeres[3])},
        {"indicador": "ocupadasMujeres", "cambio12m": num(mujeres_ocupadas[1])},
        {"indicador": "ocupadosHombres", "cambio12m": -num(hombres[1])},
        {"indicador": "ocupacionInformal", "valor": num(informal[1]),
         "cambio12m": num(informal[2])},
        {"indicador": "informalesMujeres", "cambio12m": num(informales_mujeres[1])},
    ]  # fmt: skip
    log.info("desempleo %s → %s", desempleo[-2]["total"], desempleo[-1]["total"])
    return {
        "desempleo-trimestres-moviles": desempleo,
        "informalidad-trimestres-moviles": informalidad,
        "fila": fila,
        "sectores": sectores,
        "resumen": resumen,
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
