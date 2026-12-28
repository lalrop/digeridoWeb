#!/usr/bin/env python3
"""Paso 30 — publicar.

Único paso que escribe dentro de apps/web:

* public/data/<slug>/crudo/p<N>-fondo.avif: la página de fondo de La pregunta,
  renderizada desde el PDF (en el navegador no se carga PDF);
* public/data/<slug>/<grafico>.csv|json: los datos, para descargar;
* src/content/digestiones/<slug>/medicion.json: sellos, fondo y series.
  Lo lee el artículo; nadie lo edita a mano.
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.frontmatter import leer_frontmatter
from pipelines._common.log import log
from pipelines._common.pdf import renderizar_pagina
from pipelines._common.publicar import DIR_DATOS, RAIZ, publicar_csv, publicar_json, redondear

from .config import INTERMEDIO, PDF, SLUG

DECIMALES = 3


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def main() -> int:
    fm = leer_frontmatter(SLUG)
    desfase = fm["fuente"]["desfasePaginas"]
    sellos, graficos = cargar("sellos.json"), cargar("graficos.json")

    # Tres decimales: el boletín da las incidencias en milésimas de punto.
    for nombre, filas in graficos.items():
        publicar_csv(filas, f"{SLUG}/{nombre}.csv", decimales=DECIMALES)
        publicar_json({"filas": filas}, f"{SLUG}/{nombre}.json", decimales=DECIMALES)

    # El fondo de La pregunta: una página del informe, la que pide el frontmatter,
    # chica y ya desenfocada (~1 KB, 0,03 bits por píxel). Bajo 0,05 Chrome no la
    # toma como LCP.
    n = fm["fondo"]["pagina"]
    archivo = f"{SLUG}/crudo/p{n}-fondo.avif"
    info = renderizar_pagina(
        PDF, n + desfase, DIR_DATOS / archivo, ancho=500, calidad=25, desenfoque=5
    )
    fondo = {"pagina": n, "src": f"/data/{archivo}", "ancho": info["ancho"], "alto": info["alto"]}
    log.info("fondo de la pregunta → %s (%.0f KB)", archivo, info["bytes"] / 1024)

    medicion = {
        "generado": "pipelines/" + SLUG,
        "sha256": fm["fuente"]["sha256"],
        **{
            k: sellos[k]
            for k in (
                "sellos",
                "paginasOriginal",
                "palabrasOriginal",
                "minutosOriginal",
                "legibilidadOriginal",
                "legibilidad",
                "siglasSinDefinir",
                "remisiones",
                "medidoEl",
            )
        },
        "fondo": fondo,
        "graficos": redondear(graficos, DECIMALES),
    }
    destino = RAIZ / "apps/web/src/content/digestiones" / SLUG / "medicion.json"
    destino.write_text(json.dumps(medicion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log.info("medicion.json escrito: %s", destino.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
