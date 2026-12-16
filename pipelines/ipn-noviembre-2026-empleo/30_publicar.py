#!/usr/bin/env python3
"""Paso 30 — publicar.

Único paso que escribe dentro de apps/web:

* public/data/<slug>/crudo/p<N>.avif: las páginas que muestran La pregunta,
  El crudo y Picar, renderizadas desde el PDF (en el navegador no se carga PDF);
* public/data/<slug>/<grafico>.csv|json: los datos, para descargar;
* src/content/digestiones/<slug>/medicion.json: sellos, páginas, cajas y series.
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


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def main() -> int:
    fm = leer_frontmatter(SLUG)
    desfase = fm["fuente"]["desfasePaginas"]
    sellos, cajas, graficos = cargar("sellos.json"), cargar("cajas.json"), cargar("graficos.json")

    numeros = sorted({cajas["crudo"]["pagina"], *(p["pagina"] for p in cajas["picar"])})
    paginas = {}
    for n in numeros:
        archivo = f"{SLUG}/crudo/p{n}.avif"
        info = renderizar_pagina(PDF, n + desfase, DIR_DATOS / archivo)
        paginas[str(n)] = {"src": f"/data/{archivo}", "ancho": info["ancho"], "alto": info["alto"]}
        log.info("página %d → %s (%.0f KB)", n, archivo, info["bytes"] / 1024)

    for nombre, filas in graficos.items():
        publicar_csv(filas, f"{SLUG}/{nombre}.csv")
        publicar_json({"filas": filas}, f"{SLUG}/{nombre}.json")

    # El fondo de La pregunta: la página del crudo chica y ya desenfocada
    # (~1 KB, 0,03 bits por píxel). Bajo 0,05 Chrome no la toma como LCP; la nítida llega en
    # El crudo.
    n = cajas["crudo"]["pagina"]
    archivo = f"{SLUG}/crudo/p{n}-fondo.avif"
    info = renderizar_pagina(
        PDF, n + desfase, DIR_DATOS / archivo, ancho=500, calidad=25, desenfoque=5
    )
    fondo = {"src": f"/data/{archivo}", "ancho": info["ancho"], "alto": info["alto"]}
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
        "paginas": paginas,
        "fondo": fondo,
        "crudo": cajas["crudo"],
        "picar": cajas["picar"],
        "graficos": redondear(graficos),
    }
    destino = RAIZ / "apps/web/src/content/digestiones" / SLUG / "medicion.json"
    destino.write_text(json.dumps(medicion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log.info("medicion.json escrito: %s", destino.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
