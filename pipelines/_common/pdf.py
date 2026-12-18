"""Lo que el recorrido "del crudo al plato" necesita sacar de un PDF.

* Texto completo y texto del cuerpo, para medir los sellos.
* La página de fondo de La pregunta, renderizada como AVIF. En el navegador no
  se carga ningún PDF.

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
                "pdftoppm",
                "-png",
                "-f",
                str(pagina),
                "-l",
                str(pagina),
                "-scale-to-x",
                str(ancho),
                "-scale-to-y",
                "-1",
                "-singlefile",
                str(pdf_path),
                str(base),
            ],
            check=True,
        )
        with Image.open(base.with_suffix(".png")) as img:
            rgb = img.convert("RGB")
            if desenfoque:
                rgb = rgb.filter(ImageFilter.GaussianBlur(desenfoque))
            rgb.save(destino, format="AVIF", quality=calidad)
            return {"ancho": rgb.width, "alto": rgb.height, "bytes": destino.stat().st_size}
