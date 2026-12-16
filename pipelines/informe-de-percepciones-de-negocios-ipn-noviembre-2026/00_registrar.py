#!/usr/bin/env python3
"""Paso 00 — registrar el PDF.

bcentral.cl bloquea las descargas automáticas, así que el informe se baja a mano
y se deja en ``raw/IPN-noviembre-2026.pdf``. Este paso no descarga: calcula el
hash y lo compara con el del frontmatter. Si el Banco Central reemplaza el PDF,
el hash cambia y el pipeline se detiene antes de medir un documento distinto
al citado.
"""

from __future__ import annotations

import json
from datetime import date

from pipelines._common.descarga import sha256_de
from pipelines._common.frontmatter import leer_frontmatter
from pipelines._common.log import log

from .config import CRUDO, PDF, SLUG


def main() -> int:
    if not PDF.exists():
        log.error("falta %s: bájalo a mano desde bcentral.cl y déjalo ahí", PDF)
        return 1

    sha = sha256_de(PDF)
    esperado = leer_frontmatter(SLUG)["fuente"]["sha256"]
    if sha != esperado:
        log.error("el PDF no es el citado: sha256 %s, el frontmatter dice %s", sha, esperado)
        return 1

    registro = {
        "ruta": PDF.name,
        "sha256": sha,
        "bytes": PDF.stat().st_size,
        "fechaRegistro": date.today().isoformat(),
    }
    (CRUDO / "registro.json").write_text(
        json.dumps(registro, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    log.info("PDF registrado, sha256 %s", sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
