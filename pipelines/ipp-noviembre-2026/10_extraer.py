#!/usr/bin/env python3
"""Paso 10 — extraer.

Saca del PDF lo que el artículo necesita, sin corregir nada:

* las mediciones de los cuatro sellos (interim/sellos.json);
* las cifras que el artículo grafica (interim/graficos.json: nombre → filas).

El boletín no trae gráficos: todas las cifras están escritas en el texto
(pp. 1 a 3) o en el recuadro de la p. 1. Se leen con expresiones regulares
sobre el texto sin espacios, porque pdfplumber a veces pega las palabras.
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

# Todo el PDF es el documento: no hay portada ni índice.
PRIMERA_PAGINA = 0
# A la derecha de esta x, en la p. 1, va el recuadro con los índices.
BORDE_RECUADRO = 430

NUMEROS = {"una": 1, "uno": 1, "cuatro": 4, "once": 11, "nueve": 9, "tres": 3}


def es_cuerpo(c: dict[str, Any]) -> bool:
    """Prosa del cuerpo: Latin Modern Sans de 10 puntos, fuera del recuadro."""
    return (
        "LMSans10-Regular" in c["fontname"] and round(c["size"]) == 10 and c["x0"] < BORDE_RECUADRO
    )


def num(s: str) -> float:
    return float(s.replace(",", "."))


def entero(s: str) -> int:
    return int(s) if s.isdigit() else NUMEROS[s]


def buscar(patron: str, texto: str) -> re.Match[str]:
    m = re.search(patron, texto)
    if not m:
        raise ValueError(f"el boletín ya no dice esto: {patron}")
    return m


def cuerpo_compacto(pdf: pdfplumber.PDF, i: int) -> str:
    texto = (
        pdf.pages[i].filter(lambda o: o.get("object_type") != "char" or es_cuerpo(o)).extract_text()
    )
    # Sin espacios ni guiones de corte de línea («cua-tro»).
    return re.sub(r"-(?=[a-záéíóúñ])", "", re.sub(r"\s+", "", texto or ""))


def recuadro(pdf: pdfplumber.PDF) -> list[dict[str, Any]]:
    """Los cuatro índices del recuadro de la p. 1.

    Bajo cada encabezado vienen cuatro filas, cada una terminada en su cifra:
    índice, variación mensual, acumulada y en 12 meses.
    """
    palabras = [w for w in pdf.pages[0].extract_words() if w["x0"] > BORDE_RECUADRO]
    lineas: dict[int, list[str]] = {}
    for w in palabras:
        lineas.setdefault(round(w["top"]), []).append(w["text"])
    nombres = {
        "IPP Industrias1": "industrias",
        "IPPMan": "manufactura",
        "IPPMin": "mineria",
        "IPDEGA": "electricidadGasAgua",
    }
    cifras: dict[str, list[float]] = {}
    actual = None
    for _, v in sorted(lineas.items()):
        linea = " ".join(v)
        if linea in nombres:
            actual = nombres[linea]
            cifras[actual] = []
        elif actual and len(cifras[actual]) < 4 and re.fullmatch(r"-?\d+,\d+", v[-1]):
            cifras[actual].append(num(v[-1]))
    if sorted(cifras) != sorted(nombres.values()) or any(len(c) != 4 for c in cifras.values()):
        raise ValueError(f"el recuadro de la p. 1 cambió: {cifras}")
    claves = ("valor", "mensual", "acumulada", "doceMeses")
    return [{"indice": k, **dict(zip(claves, c, strict=True))} for k, c in cifras.items()]


def graficos(pdf: pdfplumber.PDF) -> dict[str, list[dict[str, Any]]]:
    p1, p2, p3 = (cuerpo_compacto(pdf, i) for i in range(3))

    total = buscar(r"disminuciónmensualde(\d+,\d)%,acumulando(\d+,\d)%", p1)
    mineria = buscar(r"minería,conunadisminuciónmensualde(\d+,\d)%yunaincidenciade(-[\d,]+)", p1)
    resto = buscar(
        r"electricidad,gasyaguaymanufacturapresentaronaumentosde(\d+,\d)%y(\d+,\d)%"
        r"respectoalmesanterior,contribuyendocon([\d,]+)pp\.y([\d,]+)pp\.",
        p1,
    )
    cobre = buscar(r"Cobre\((-\d+,\d)%\).*?contribuyendocon(-[\d,]+)pp", p1)
    petroleo = buscar(r"petróleo\((-\d+,\d)%\)", p1)
    sin_cobre = buscar(r"sincobrepresentóunavariaciónmensualde(-?\d+,\d)%,acumulando(\d+,\d)%", p1)

    aportes = [
        {"sector": "mineria", "variacion": -num(mineria[1]), "incidencia": num(mineria[2])},
        {"sector": "manufactura", "variacion": num(resto[2]), "incidencia": num(resto[4])},
        {"sector": "electricidadGasAgua", "variacion": num(resto[1]), "incidencia": num(resto[3])},
    ]

    man = buscar(
        r"Delas(\d+)clasesquecomponenlacanastadelIPPMan,(\d+)fueronalalza,"
        r"(\w+?)presentarondescensosensuspreciosy(\w+?)registróvariaciónnula",
        p2,
    )
    mina = buscar(
        r"Delas(\w+?)clasesquecomponenlacanastadelIPPMin,(\w+?)fueronalalza,"
        r"(\w+?)presentarondescensosensuspreciosy(\w+?)registróvariaciónnula",
        p2,
    )
    ega = buscar(r"Delas(\w+?)clasesquecomponenelíndice,(todas)anotaronalzas", p3)
    clases = [
        {
            "indice": "manufactura",
            "total": entero(man[1]),
            "suben": entero(man[2]),
            "bajan": entero(man[3]),
            "iguales": entero(man[4]),
        },
        {
            "indice": "mineria",
            "total": entero(mina[1]),
            "suben": entero(mina[2]),
            "bajan": entero(mina[3]),
            "iguales": entero(mina[4]),
        },
        {
            "indice": "electricidadGasAgua",
            "total": entero(ega[1]),
            "suben": entero(ega[1]),
            "bajan": 0,
            "iguales": 0,
        },
    ]

    # Productos y clases que el artículo nombra. La incidencia de la p. 1 es
    # sobre el índice total; las de las pp. 2 y 3, sobre el índice de su sector.
    productos = [
        {
            "producto": "cobre",
            "pagina": 1,
            "variacion": num(cobre[1]),
            "incidencia": num(cobre[2]),
            "sobre": "industrias",
        },
        {
            "producto": "petroleo",
            "pagina": 1,
            "variacion": num(petroleo[1]),
            "incidencia": None,
            "sobre": "industrias",
        },
    ]
    for producto, patron, texto, pagina, sobre in (
        (
            "piensosAnimales",
            r"piensospreparadosparaanimales\((\d+,\d)%\),con([\d,]+)pp",
            p2,
            2,
            "manufactura",
        ),
        ("papelCarton", r"pastademadera,papelycartón\((\d+,\d)%\)()", p2, 2, "manufactura"),
        ("alimentoPeces", r"alimentacióndepeces\((\d+,\d)%\),con([\d,]+)pp", p2, 2, "manufactura"),
        ("aguaPotable", r"aguapotable\((\d+,\d)%\),con([\d,]+)pp", p3, 3, "electricidadGasAgua"),
    ):
        m = buscar(patron, texto)
        productos.append(
            {
                "producto": producto,
                "pagina": pagina,
                "variacion": num(m[1]),
                "incidencia": num(m[2]) if m[2] else None,
                "sobre": sobre,
            }
        )

    indices = recuadro(pdf)
    indices.append(
        {
            "indice": "sinCobre",
            "valor": None,
            "mensual": num(sin_cobre[1]),
            "acumulada": num(sin_cobre[2]),
            "doceMeses": None,
        }
    )
    log.info("total −%s%% (acumulado %s%%)", total[1], total[2])
    # Sin cifra en el boletín, sin clave: medicion.json no admite null, y el CSV
    # deja la celda vacía.
    for filas in (indices, productos):
        for fila in filas:
            for k in [k for k, v in fila.items() if v is None]:
                del fila[k]
    return {
        "aportes-por-sector": aportes,
        "indices": indices,
        "clases-por-sector": clases,
        "productos": productos,
    }


def main() -> int:
    INTERMEDIO.mkdir(parents=True, exist_ok=True)

    with pdfplumber.open(PDF) as pdf:
        paginas = range(PRIMERA_PAGINA, len(pdf.pages))
        medicion = medir_sellos(
            texto_completo=texto_completo(pdf),
            texto_cuerpo=texto_filtrado(pdf, es_cuerpo, paginas),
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
