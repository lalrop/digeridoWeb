"""Lo que el recorrido "del crudo al plato" necesita sacar de un PDF.

* Texto completo y texto del cuerpo, para medir los sellos.
* Páginas renderizadas como AVIF, para las etapas La pregunta, El crudo y Picar.
  En el navegador no se carga ningún PDF.
* Cajas de las frases que se subrayan o se iluminan, en fracciones de la página
  (0 a 1): así no dependen de la resolución con que se renderizó.

Necesita ``pdfplumber`` (extra ``pdf`` de pyproject), ``pdftoppm`` (poppler) y
Pillow con soporte AVIF.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pdfplumber
from PIL import Image, ImageFilter

_GUION_FIN_DE_LINEA = re.compile(r"(\w)-\n(\w)")

Filtro = Callable[[dict[str, Any]], bool]


def texto_completo(pdf: pdfplumber.PDF) -> str:
    """Todo el texto del documento, página por página.

    Es lo que alguien tendría que leer: incluye títulos, gráficos y
    testimonios. Se usa para los minutos de lectura, las siglas y las
    remisiones.
    """
    return "\n\n".join(p.extract_text() or "" for p in pdf.pages)


def texto_filtrado(pdf: pdfplumber.PDF, es_cuerpo: Filtro, paginas: range | None = None) -> str:
    """Texto de los caracteres que cumplen ``es_cuerpo``, sin cortes de guion."""
    rango = paginas if paginas is not None else range(len(pdf.pages))
    partes = []
    for i in rango:
        pagina = pdf.pages[i].filter(lambda o: o.get("object_type") != "char" or es_cuerpo(o))
        partes.append(_GUION_FIN_DE_LINEA.sub(r"\1\2", pagina.extract_text() or ""))
    return "\n\n".join(partes)


def renderizar_pagina(
    pdf_path: Path,
    pagina: int,
    destino: Path,
    ancho: int = 1400,
    *,
    calidad: int = 60,
    desenfoque: float = 0,
) -> dict:
    """Renderiza la página ``pagina`` (1 = primera del PDF) como AVIF.

    1400 px de ancho alcanza para una pantalla grande con densidad 2 en la
    columna del visual (≈700 px CSS) y pesa poco en AVIF.

    ``desenfoque`` (radio en px) es para fondos: una imagen ya borrosa y chica
    pesa tan poco por píxel mostrado que Chrome no la cuenta como el elemento
    más grande de la página (LCP), y el título sigue siendo lo que se mide.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "p"
        subprocess.run(
            [
                "pdftoppm", "-png", "-f", str(pagina), "-l", str(pagina),
                "-scale-to-x", str(ancho), "-scale-to-y", "-1", "-singlefile",
                str(pdf_path), str(base),
            ],
            check=True,
        )
        with Image.open(base.with_suffix(".png")) as img:
            rgb = img.convert("RGB")
            if desenfoque:
                rgb = rgb.filter(ImageFilter.GaussianBlur(desenfoque))
            rgb.save(destino, format="AVIF", quality=calidad)
            return {"ancho": rgb.width, "alto": rgb.height, "bytes": destino.stat().st_size}


def _patron_flexible(frase: str) -> str:
    """La frase como regex que tolera saltos de línea y guiones de corte."""
    palabras = [re.escape(p) for p in frase.split()]
    return r"[\s\-]+".join(palabras)


def cajas_de_frase(pagina: pdfplumber.page.Page, frase: str) -> list[list[float]]:
    """Cajas [x, y, ancho, alto] de la PRIMERA aparición de ``frase``.

    Una frase que cruza dos líneas da dos cajas, una por línea, para que el
    subrayado siga al texto y no tape el renglón entero. Si la frase no está,
    lanza: un subrayado en el lugar equivocado es peor que ninguno.
    """
    resultados = pagina.search(_patron_flexible(frase), regex=True, return_chars=True)
    if not resultados:
        raise ValueError(f"no encontré «{frase}» en la página {pagina.page_number}")

    por_linea: dict[int, list[dict[str, Any]]] = {}
    for c in resultados[0]["chars"]:
        por_linea.setdefault(round(c["top"]), []).append(c)

    w, h = float(pagina.width), float(pagina.height)
    cajas = []
    for chars in por_linea.values():
        x0 = min(c["x0"] for c in chars)
        x1 = max(c["x1"] for c in chars)
        top = min(c["top"] for c in chars)
        bottom = max(c["bottom"] for c in chars)
        cajas.append([round(x0 / w, 4), round(top / h, 4), round((x1 - x0) / w, 4),
                      round((bottom - top) / h, 4)])
    return sorted(cajas, key=lambda c: (c[1], c[0]))


def caja_de_parrafo(pagina: pdfplumber.page.Page, inicio: str, fin: str) -> list[float]:
    """Una sola caja que cubre desde ``inicio`` hasta ``fin`` (incluidos).

    Para iluminar el párrafo que sirve en la etapa Picar.
    """
    a = cajas_de_frase(pagina, inicio)
    b = cajas_de_frase(pagina, fin)
    w, h = float(pagina.width), float(pagina.height)
    # El párrafo empieza en el borde de su columna: todo lo que está a la
    # izquierda a la misma altura (un testimonio) no es parte de él.
    izquierda = a[0][0] * w - 1
    y0 = a[0][1] * h
    y1 = max(c[1] + c[3] for c in b) * h
    chars = [
        c for c in pagina.chars
        if c["x0"] >= izquierda and c["top"] >= y0 - 1 and c["bottom"] <= y1 + 1
    ]
    x0 = min(c["x0"] for c in chars)
    x1 = max(c["x1"] for c in chars)
    return [round(x0 / w, 4), round(y0 / h, 4), round((x1 - x0) / w, 4), round((y1 - y0) / h, 4)]
