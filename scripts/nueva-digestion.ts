/**
 * Andamio de un artículo nuevo, en el formato "del crudo al plato".
 *
 *     pnpm nueva-digestion "Informe de Percepciones de Negocios, febrero 2027"
 *
 * El argumento es el título del DOCUMENTO, no del artículo: el artículo se
 * titula con su pregunta, que se escribe después de leer el crudo.
 *
 * Crea:
 *   apps/web/src/content/digestiones/<slug>/   index.mdx con las seis etapas y
 *                                              un visual de ejemplo en visuales/
 *   pipelines/<slug>/                          registrar → extraer → validar →
 *                                              publicar, con su justfile y tests
 *
 * No crea la rama git: un script que cambia de rama sin avisar sorprende en el
 * peor momento. Imprime el comando al final.
 */
import { existsSync } from 'node:fs';
import { mkdir, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';

const RAIZ = resolve(import.meta.dirname, '..');

/** Título → slug: sin tildes, sin puntuación, palabras unidas por guión. */
function aSlug(titulo: string): string {
  return titulo
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

const titulo = process.argv.slice(2).join(' ').trim();

if (!titulo) {
  console.error(`
Uso: pnpm nueva-digestion "Título del documento original"

Crea:
  apps/web/src/content/digestiones/<slug>/   index.mdx y visuales/
  pipelines/<slug>/                          los cuatro pasos y su justfile
`);
  process.exit(1);
}

const slug = aSlug(titulo);
if (!slug) {
  console.error(`No pude derivar un slug de "${titulo}".`);
  process.exit(1);
}

const dirContenido = join(RAIZ, 'apps/web/src/content/digestiones', slug);
const dirPipeline = join(RAIZ, 'pipelines', slug);

for (const d of [dirContenido, dirPipeline]) {
  if (existsSync(d)) {
    console.error(`Ya existe ${d.replace(RAIZ + '/', '')}. Elige otro título o bórralo.`);
    process.exit(1);
  }
}

const hoy = new Date().toISOString().slice(0, 10);
const yaml = (s: string) => `'${s.replace(/'/g, "''")}'`;

// ─────────────────────────── contenido ───────────────────────────

const mdx = `---
# UNA pregunta, la que tendría una persona cualquiera. Entre signos ¿?, máximo
# 90 caracteres. Es el título del artículo.
pregunta: '¿TODO: la pregunta que responde este artículo?'
# La respuesta, en UNA frase y sin jerga. Va al final del recorrido (Emplatar),
# en el RSS y en la tarjeta para compartir. Sin ella no hay artículo.
respuesta: 'TODO: la respuesta, en una sola frase y sin siglas.'
fecha: ${hoy}
autores: ['digerido']
# TODO: presupuesto · economia · salud · educacion · medioambiente ·
# legislativo · compras-publicas · territorio
temas: ['economia']
fuente:
  titulo: ${yaml(titulo)}
  # TODO: el nombre completo del documento, sin fecha ni edición, y su sigla.
  # El primer párrafo bajo el título los nombra así: «Nombre (SIGLA)».
  nombre: 'TODO nombre del documento'
  sigla: 'TODO'
  organismo: 'TODO'
  # TODO: la URL DIRECTA del PDF: los enlaces (p. N) abren esa página.
  url: 'https://example.org/TODO.pdf'
  fechaPublicacion: ${hoy}
  fechaDescarga: ${hoy}
  # TODO: lo calcula 00_registrar.py; cópialo acá. Si no coincide, el
  # pipeline para.
  sha256: '${'0'.repeat(64)}'
  paginas: 1
  formato: 'pdf'
  # Página del PDF = página impresa + desfase (portadas sin numerar).
  desfasePaginas: 0
# Etapa 2 · El crudo: la página real, con hasta seis términos subrayados.
# Cada término se escribe EXACTO como aparece en el PDF: el pipeline busca su
# caja y el build falla si no la encuentra.
crudo:
  pagina: 1
  terminos:
    - 'TODO término tal cual'
# Etapa 3 · Picar: los párrafos que importan (máximo seis), por las primeras y
# las últimas palabras de cada uno, y los ingredientes que caen en la tabla.
picar:
  parrafos:
    - pagina: 1
      inicio: 'TODO primeras palabras'
      fin: 'TODO últimas palabras'
  ingredientes:
    - 'TODO'
# Entre dos y cuatro. Primero la explicación literal, después la cocina chilena,
# y siempre dónde se rompe la analogía.
analogias:
  - termino: 'TODO'
    explicacion: 'TODO: qué es, en literal.'
    cocina: 'TODO: es como…'
    seRompe: 'TODO: dónde deja de servir la comparación.'
  - termino: 'TODO'
    explicacion: 'TODO'
    cocina: 'TODO'
# Los publica 30_publicar.py en public/data/${slug}/.
datasets: []
destacada: false
# 'borrador' hasta revisar el checklist (pipelines/${slug}/CHECKLIST.md).
estado: 'borrador'
# Qué NO dice este artículo. Obligatorio para publicar.
limitaciones: []
correcciones: []
---

import { Analogia, Cocinar, Crudo, Emplatar, Pag, Paso, Picar, Pregunta } from '../../../components/plato';
import Ejemplo from './visuales/Ejemplo.astro';

{/*
  REGLAS (guía del nuevo Digerido). Borra este comentario cuando termines.

  - Primero el sentido, después la estructura. Cada sección abre con su
    respuesta parcial.
  - Una idea por párrafo: máximo tres frases, cada una de menos de 25 palabras.
  - El primer párrafo (<Pregunta>) nombra el documento con su nombre completo y
    su sigla, igual que fuente.nombre y fuente.sigla: «Nombre (SIGLA)». Si no,
    el build falla.
  - Cifras a escala humana. Sin siglas, salvo la del documento. Tuteo, español de Chile.
  - Toda cifra lleva su página: <Pag n={7} /> o <Pag n={[6, 7]} />.
  - Cocinar tiene máximo seis pasos.
  - La etiqueta (etapa 6) la pone el layout. No la escribas acá.
*/}

<Pregunta>
  En el TODO nombre del documento (TODO), TODO: la promesa. Quién publica el documento, cada cuánto y qué vas a sacar de él.
</Pregunta>

<Crudo>
  TODO: así llega el original. Cuántas páginas, cuánto toma leerlo y qué jerga usa.
</Crudo>

<Picar>
  <Paso>
    TODO: qué trozos del documento sirven para la pregunta.
  </Paso>
  <Paso>
    TODO: qué queda fuera, y con cuántos ingredientes te quedas.
  </Paso>
</Picar>

<Cocinar>
  <Paso titulo="TODO: la idea del paso" termino="TODO término">
    <Fragment slot="visual">
      <Ejemplo />
    </Fragment>

    TODO: la explicación, con su cifra y su página <Pag n={1} />.

    <Analogia indice={0} />
  </Paso>
</Cocinar>

<Emplatar>
  <Fragment slot="visual">
    <Ejemplo />
  </Fragment>

  TODO: qué significa para ti, con un caso concreto.
</Emplatar>
`;

const visual = `---
/**
 * Visual de ejemplo. Cada paso de Cocinar trae el suyo: un SVG simple, con los
 * datos de ../medicion.json (que escribe el pipeline), nunca cifras a mano.
 *
 * - En modo quieto (sin movimiento) se ve el estado final: usa
 *   var(--progreso, 1) para lo que avanza con el scroll.
 * - El estado activo se escribe con
 *   :global(.plato[data-modo='vivo'] .paso__visual:not(.activo)) .x { … }
 */
---

<svg viewBox="0 0 400 200" role="img" aria-label="TODO: lo que muestra, como frase">
  <rect x="20" y="40" width={360 * 0.6} height="40" fill="var(--viz-destacado)" class="barra" />
  <text x="20" y="120" class="rotulo">TODO</text>
</svg>

<style>
  svg {
    width: 100%;
    max-width: 36rem;
    height: auto;
  }

  .barra {
    transform-box: fill-box;
    transform-origin: left;
    scale: var(--progreso, 1) 1;
  }

  .rotulo {
    font-family: var(--fuente-utilidad);
    font-size: 16px;
  }
</style>
`;

// ─────────────────────────── pipeline ───────────────────────────

const config = `"""Rutas y constantes del pipeline de esta digestión."""

from pathlib import Path

AQUI = Path(__file__).resolve().parent
CRUDO = AQUI / "raw"
INTERMEDIO = AQUI / "interim"
# TODO: el nombre del PDF que dejas en raw/.
PDF = CRUDO / "documento.pdf"
SLUG = "${slug}"
`;

const paso00 = `#!/usr/bin/env python3
"""Paso 00 — registrar el PDF.

El PDF se deja a mano en raw/ (muchos organismos bloquean las descargas
automáticas). Este paso calcula su hash y lo compara con el del frontmatter: si
el organismo reemplaza el documento, el pipeline se detiene antes de medir un
documento distinto al citado.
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
        log.error("falta %s: déjalo en raw/", PDF)
        return 1

    sha = sha256_de(PDF)
    esperado = leer_frontmatter(SLUG)["fuente"]["sha256"]
    if sha != esperado:
        log.error("sha256 del PDF: %s; el frontmatter dice %s", sha, esperado)
        log.error("si es el documento correcto, copia el hash al frontmatter")
        return 1

    registro = {
        "ruta": PDF.name,
        "sha256": sha,
        "bytes": PDF.stat().st_size,
        "fechaRegistro": date.today().isoformat(),
    }
    (CRUDO / "registro.json").write_text(
        json.dumps(registro, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
    )
    log.info("PDF registrado, sha256 %s", sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
`;

const paso10 = `#!/usr/bin/env python3
"""Paso 10 — extraer.

Saca del PDF lo que el artículo necesita, sin corregir nada:

* las mediciones de los cuatro sellos (interim/sellos.json);
* las cajas de los términos de El crudo y los párrafos de Picar
  (interim/cajas.json);
* los datos de los gráficos (interim/graficos.json: nombre → filas).
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any

import pdfplumber

from pipelines._common.frontmatter import leer_frontmatter
from pipelines._common.log import log
from pipelines._common.pdf import caja_de_parrafo, cajas_de_frase, texto_completo, texto_filtrado
from pipelines._common.sellos import medir_sellos

from .config import INTERMEDIO, PDF, SLUG

# Páginas del PDF que son el documento (índice 0). Fuera portada e índice.
PRIMERA_PAGINA = 0


def es_cuerpo(c: dict[str, Any]) -> bool:
    """TODO: qué caracteres son prosa del cuerpo.

    La legibilidad se mide solo sobre el cuerpo: sin títulos, notas al pie ni
    rótulos de gráficos. Mira las fuentes con
    \`\`{(c["fontname"], round(c["size"], 1)) for c in pagina.chars}\`\` y filtra
    por nombre, tamaño o color.
    """
    return True


def cajas(pdf: pdfplumber.PDF, fm: dict[str, Any]) -> dict[str, Any]:
    desfase = fm["fuente"]["desfasePaginas"]
    crudo = fm["crudo"]
    p = pdf.pages[crudo["pagina"] + desfase - 1]
    terminos = [{"texto": t, "cajas": cajas_de_frase(p, t)} for t in crudo["terminos"]]
    parrafos = []
    for par in fm["picar"]["parrafos"]:
        pagina = pdf.pages[par["pagina"] + desfase - 1]
        caja = caja_de_parrafo(pagina, par["inicio"], par["fin"])
        parrafos.append({"pagina": par["pagina"], "caja": caja})
    return {"crudo": {"pagina": crudo["pagina"], "terminos": terminos}, "picar": parrafos}


def graficos(pdf: pdfplumber.PDF) -> dict[str, list[dict[str, Any]]]:
    """TODO: los datos de cada gráfico, mejor desde la planilla del organismo.

    Si no la hay, pdfplumber da los vectores (page.rects, page.curves,
    page.lines) con coordenadas exactas; los rótulos de los ejes dan la escala.
    """
    return {}


def main() -> int:
    INTERMEDIO.mkdir(parents=True, exist_ok=True)
    fm = leer_frontmatter(SLUG)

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
            "cajas.json": cajas(pdf, fm),
            "graficos.json": graficos(pdf),
        }

    for nombre, datos in salida.items():
        (INTERMEDIO / nombre).write_text(
            json.dumps(datos, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
        )
    for s in medicion["sellos"]:
        log.info("%-20s %-28s %s", s["texto"], s["detalle"], "APARECE" if s["activo"] else "no")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
`;

const paso20 = `#!/usr/bin/env python3
"""Paso 20 — validar.

Cruza lo extraído contra el documento: rangos, duplicados y al menos una cifra
que el texto del informe dice con todas sus letras. Si algo no cuadra, no se
publica.
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.log import log

from .config import INTERMEDIO


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def problemas() -> list[str]:
    p: list[str] = []
    cajas = cargar("cajas.json")
    todas = [c for t in cajas["crudo"]["terminos"] for c in t["cajas"]]
    todas += [par["caja"] for par in cajas["picar"]]
    for x, y, w, h in todas:
        if not (min(x, y) >= 0 and x + w <= 1 and y + h <= 1 and w > 0 and h > 0):
            p.append(f"caja fuera de la página: {[x, y, w, h]}")

    # TODO: invariantes de los gráficos (pipelines/_common/invariantes.py) y un
    # cruce con una cifra que el informe escribe en el texto.
    return p


def main() -> int:
    encontrados = problemas()
    for x in encontrados:
        log.error(x)
    if encontrados:
        return 1
    log.info("todo cuadra")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
`;

const paso30 = `#!/usr/bin/env python3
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
        **{k: sellos[k] for k in (
            "sellos", "paginasOriginal", "palabrasOriginal", "minutosOriginal",
            "legibilidadOriginal", "legibilidad", "siglasSinDefinir", "remisiones", "medidoEl",
        )},
        "paginas": paginas,
        "fondo": fondo,
        "crudo": cajas["crudo"],
        "picar": cajas["picar"],
        "graficos": redondear(graficos),
    }
    destino = RAIZ / "apps/web/src/content/digestiones" / SLUG / "medicion.json"
    destino.write_text(json.dumps(medicion, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    log.info("medicion.json escrito: %s", destino.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
`;

const tests = `"""Bloquean la publicación: los chequeos de 20_validar.py, en pytest.

Se saltan si el pipeline no corrió (interim/ no viaja en el repo).
"""

from __future__ import annotations

import importlib

import pytest

from pipelines._common.invariantes import reportar

config = importlib.import_module("pipelines.${slug}.config")
validar = importlib.import_module("pipelines.${slug}.20_validar")

pytestmark = pytest.mark.skipif(
    not (config.INTERMEDIO / "cajas.json").exists(),
    reason="corre 10_extraer.py primero (interim/ no está en el repo)",
)


def test_lo_extraido_cuadra() -> None:
    reportar(validar.problemas(), "${slug}")
`;

const justfile = `# Pipeline de la digestión \`${slug}\`.
#
# Correr desde la raíz:  just -f pipelines/${slug}/justfile todo

raiz := justfile_directory() / "../.."
py := "python3"
mod := "pipelines.${slug}"

default:
    @just --list --unsorted -f "{{ justfile() }}"

# Pipeline completo: registrar → extraer → validar → publicar.
todo: registrar extraer validar test publicar

# El PDF se deja a mano en raw/.
registrar:
    cd "{{ raiz }}" && {{ py }} -m {{ mod }}.00_registrar

extraer:
    cd "{{ raiz }}" && {{ py }} -m {{ mod }}.10_extraer

validar:
    cd "{{ raiz }}" && {{ py }} -m {{ mod }}.20_validar

publicar:
    cd "{{ raiz }}" && {{ py }} -m {{ mod }}.30_publicar

test:
    cd "{{ raiz }}" && {{ py }} -m pytest pipelines/${slug}/tests -q

# Cómo pedirle al agente redactor-digestion una propuesta de artículo.
redactar:
    @echo "En una sesión de Claude Code: «usa redactor-digestion para ${slug}»."
    @echo "Escribe pipelines/${slug}/PROPUESTA-ARTICULO.md; tú decides qué pasa al MDX."

# Borra intermedios, conserva el PDF.
limpiar-cache:
    rm -rf "{{ justfile_directory() }}/interim"
`;

const checklist = `# Checklist — ${titulo}

## Antes de escribir

- [ ] La pregunta es una sola, de una persona cualquiera, y cabe en 90 caracteres.
- [ ] La respuesta cabe en una frase sin siglas.

## El texto

- [ ] Cada sección abre con su respuesta parcial.
- [ ] Párrafos de máximo tres frases; frases de menos de 25 palabras.
- [ ] El primer párrafo nombra el documento: «Nombre completo (SIGLA)», igual
      que \`fuente.nombre\` y \`fuente.sigla\`.
- [ ] Cifras a escala humana. Cero siglas, salvo la del documento. Tuteo.
- [ ] Toda cifra dura lleva su página con \`<Pag n={…} />\`.
- [ ] Entre dos y cuatro analogías: literal primero, cocina chilena después, y
      dónde se rompen.
- [ ] Cocinar tiene seis pasos o menos.

## Antes de publicar

- [ ] \`fuente.url\` apunta al PDF, no a la portada del organismo.
- [ ] \`just -f pipelines/${slug}/justfile todo\` corre limpio.
- [ ] La etiqueta del final no muestra sellos en la columna Digerido.
- [ ] Con movimiento reducido, las etapas se leen apiladas y los sellos
      aparecen tachados en la etiqueta.
- [ ] En el celular, la escena ocupa el 55% superior y el texto pasa por debajo.
- [ ] Hay al menos una limitación declarada.
`;

// ─────────────────────────── escritura ───────────────────────────

await mkdir(join(dirContenido, 'visuales'), { recursive: true });
await mkdir(join(dirPipeline, 'tests'), { recursive: true });

const archivos: Array<[string, string]> = [
  [join(dirContenido, 'index.mdx'), mdx],
  [join(dirContenido, 'visuales', 'Ejemplo.astro'), visual],
  [join(dirPipeline, '__init__.py'), ''],
  [join(dirPipeline, 'config.py'), config],
  [join(dirPipeline, '00_registrar.py'), paso00],
  [join(dirPipeline, '10_extraer.py'), paso10],
  [join(dirPipeline, '20_validar.py'), paso20],
  [join(dirPipeline, '30_publicar.py'), paso30],
  [join(dirPipeline, 'tests', '__init__.py'), ''],
  [join(dirPipeline, 'tests', 'test_invariantes.py'), tests],
  [join(dirPipeline, 'justfile'), justfile],
  [join(dirPipeline, 'CHECKLIST.md'), checklist],
];

for (const [ruta, contenido] of archivos) {
  await writeFile(ruta, contenido, 'utf8');
}

console.log(`
Digestión "${titulo}" creada (estado: borrador).

  contenido   apps/web/src/content/digestiones/${slug}/
  pipeline    pipelines/${slug}/
  checklist   pipelines/${slug}/CHECKLIST.md

Siguiente:

  1. Deja el PDF en pipelines/${slug}/raw/ y pon su nombre en config.py.
  2. just -f pipelines/${slug}/justfile registrar
     (te da el sha256 para el frontmatter).
  3. Lee el crudo. Escribe la pregunta y la respuesta ANTES que el artículo.
  4. Elige la página de El crudo, sus términos y los párrafos de Picar.
  5. just -f pipelines/${slug}/justfile todo
     (escribe medicion.json: sellos, páginas y datos).
  6. Escribe las etapas en index.mdx.

Rama sugerida:

  git checkout -b digestion/${slug}
`);
