"""Lee el frontmatter del ``index.mdx`` de una digestión.

El frontmatter es la fuente única de lo que escribe una persona (la pregunta,
las páginas que se muestran, los términos que se subrayan). El pipeline lo lee
para saber qué buscar en el PDF, y escribe lo que mide en ``medicion.json``,
nunca en el MDX: así nadie edita a mano una cifra calculada.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .publicar import RAIZ

DIR_DIGESTIONES = RAIZ / "apps" / "web" / "src" / "content" / "digestiones"


def ruta_mdx(slug: str) -> Path:
    return DIR_DIGESTIONES / slug / "index.mdx"


def leer_frontmatter(slug: str) -> dict[str, Any]:
    texto = ruta_mdx(slug).read_text(encoding="utf-8")
    if not texto.startswith("---"):
        raise ValueError(f"{slug}/index.mdx no empieza con frontmatter")
    _, bloque, _ = texto.split("---", 2)
    datos = yaml.safe_load(bloque)
    if not isinstance(datos, dict):
        raise ValueError(f"{slug}/index.mdx: frontmatter vacío o inválido")
    return datos
