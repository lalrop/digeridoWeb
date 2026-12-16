# Cómo agregar un artículo nuevo, del crudo al plato

Guía paso a paso, sin dar nada por sabido. Al final vas a tener un artículo
publicado en **https://digerido.cl**, con sus datos descargables en
**https://digerido.cl/datos/** (la Despensa).

Cada artículo toma **un** documento público y responde **una** pregunta, en seis
etapas de scroll: la pregunta, el crudo, picar, cocinar, emplatar y la etiqueta.
La forma de cada etapa ya está hecha; lo que escribes es el texto, la elección
de qué mostrar del original y los visuales de Cocinar.

---

## El camino completo, de un vistazo

```
pnpm nueva-digestion "Título del documento"   → MDX con las seis etapas + pipeline
        ↓
dejar el PDF en pipelines/<slug>/raw/          → just … registrar (da el sha256)
        ↓
leer el crudo; escribir pregunta y respuesta   (antes que cualquier otra cosa)
        ↓
elegir la página del crudo, los términos y los párrafos de Picar (frontmatter)
        ↓
just -f pipelines/<slug>/justfile todo         → 10 extraer · 20 validar · 30 publicar
        ↓
30_publicar.py escribe   apps/web/public/data/<slug>/crudo/p<N>.avif   (páginas)
                         apps/web/public/data/<slug>/*.csv|json        (datos)
                         apps/web/src/content/digestiones/<slug>/medicion.json
        ↓
escribir las etapas en index.mdx y los visuales de Cocinar
        ↓
verificar en local → estado: 'publicada' → push a main → CI despliega
```

---

## Paso 1 · Preparar el entorno (una sola vez)

### -1. El proyecto NO puede vivir en una carpeta sincronizada (Google Drive, OneDrive, Dropbox)

Esto no es una preferencia, es un bloqueo real: `apps/web` depende de
`packages/tokens` y `packages/kit` del mismo monorepo, y `pnpm` **siempre**
crea un symlink de directorio para esas dependencias internas al instalar —
no hay ninguna combinación de `node-linker`, `injectWorkspacePackages` ni
`dependenciesMeta.injected` que lo evite (se probaron las tres). Las unidades
virtuales de Google Drive (y similares) no soportan symlinks de directorio, y
`pnpm install` termina siempre con `EISDIR: illegal operation on a directory,
symlink`.

Cloná o movés el proyecto a una carpeta en un disco local de verdad, por
ejemplo `C:\Users\<vos>\Desarrollos\digerido`. El repo sigue viviendo en
GitHub igual — mover la carpeta local no pierde nada, solo deja de
sincronizarse con Drive.

### 0. Instalar `just`

Todos los comandos de esta guía usan **`just`**, el ejecutor de tareas del
proyecto (no es el `pnpm` de siempre — es un programa aparte, chiquito, que
lee los archivos `justfile`). Comprobá si ya lo tenés:

```bash
just --version
```

Si da "no se reconoce el término" o "command not found", instalalo:

- **Windows (PowerShell):** `winget install --id Casey.Just -e`
- **Mac:** `brew install just`
- **Linux:** `cargo install just`, o el paquete `just` de tu distro

**Importante:** después de instalarlo, **cerrá la terminal y abrí una
nueva** (o abrí una pestaña nueva). Windows no actualiza el `PATH` de una
ventana que ya estaba abierta antes de la instalación — si corrés `just` en
la misma ventana donde lo instalaste, va a seguir sin encontrarlo aunque la
instalación haya sido exitosa.

### 0.1. Windows además necesita `sh` y un Python de verdad en el PATH

`just` corre cada receta con un shell POSIX (`sh`), que no viene con Windows
pero sí con Git for Windows — solo que en una carpeta que la instalación no
agrega al `PATH` por defecto. Si `just instalar` falla con `program not
found: sh`, agregá `C:\Program Files\Git\bin` al PATH de tu usuario
(Configuración → Variables de entorno, o `[Environment]::SetEnvironmentVariable("PATH", "$env:PATH;C:\Program Files\Git\bin", "User")`
en PowerShell) y abrí una terminal nueva.

Por separado, comprobá que `python3 --version` devuelve una versión real y no
un mensaje sobre instalar desde la Microsoft Store — ese acceso directo
("alias de ejecución de aplicaciones") es un placeholder, no Python. Si te
pasa eso, instalá Python 3.11+ de verdad (`winget install Python.Python.3.13`
o desde python.org) y asegurate de que su carpeta quede **antes** que
`AppData\Local\Microsoft\WindowsApps` en el PATH — si no, el alias falso
sigue ganando aunque Python ya esté instalado.

### 1. Instalar las dependencias del proyecto

```bash
cd "C:/Users/<vos>/Desarrollos/digerido"
just instalar
```

Esto corre `pnpm install` y `pip install -e '.[dev,pdf]'`. Para renderizar las
páginas del PDF también hace falta `pdftoppm` (paquete `poppler-utils` en
Linux, `brew install poppler` en Mac).

Comprobá que el pipeline corre:

```bash
just verificar
```

**Deberías ver** `todo en verde` al final. Si algo falla acá, arreglalo antes
de seguir — son los mismos checks que corre GitHub Actions.

---

## Paso 2 · Crear el andamiaje

```bash
pnpm nueva-digestion "Informe de Percepciones de Negocios, febrero 2027"
```

El argumento es el título del **documento**; el artículo se titula con su
pregunta, que escribes después. Crea:

```
apps/web/src/content/digestiones/<slug>/
  index.mdx               frontmatter + las seis etapas con TODOs
  visuales/Ejemplo.astro  un visual de muestra para Cocinar
pipelines/<slug>/
  config.py               ruta del PDF
  00_registrar.py         hash del PDF contra el frontmatter
  10_extraer.py           sellos, cajas de subrayado y datos de los gráficos
  20_validar.py           lo extraído contra el documento
  30_publicar.py          páginas en AVIF, datos y medicion.json
  tests/                  los chequeos de 20 en pytest
  justfile, CHECKLIST.md
```

El borrador no rompe el build de producción: las páginas de los borradores no
se construyen, aunque el esquema valida su frontmatter igual. En `pnpm dev` se ven todos, pero cada
uno necesita su `medicion.json`: hasta que corras el pipeline, su página da un
error que dice exactamente eso.

---

## Paso 3 · Registrar el PDF

Muchos organismos bloquean las descargas automáticas, así que el PDF se baja a
mano y se deja en `pipelines/<slug>/raw/` (carpeta ignorada por git). Pon su
nombre en `config.py` y corre:

```bash
just -f pipelines/<slug>/justfile registrar
```

La primera vez falla a propósito y te muestra el sha256. Cópialo a
`fuente.sha256` en el frontmatter, junto con la URL **directa** del PDF (no la
portada del sitio: los enlaces «(p. 7)» abren esa página del PDF) y el
`desfasePaginas` (página del PDF menos página impresa, por las portadas sin
número).

---

## Paso 4 · Pregunta y respuesta, antes que el artículo

Lee el documento y escribe en el frontmatter:

```yaml
pregunta: '¿Por qué todo sigue subiendo si las tiendas venden poco?'
respuesta: 'Porque a las empresas les suben el combustible y los sueldos y te cobran solo una parte: el resto se lo comen ellas, y no esperan que esto cambie pronto.'
```

- La pregunta es **una**, la que tendría una persona cualquiera, entre ¿? y en
  90 caracteres o menos. Es el título del artículo.
- La respuesta es **una frase**, sin siglas ni jerga. Va al final del
  recorrido, en el RSS y en la tarjeta para compartir.

El build falla sin las dos. Si la respuesta no sale en una frase, todavía no hay
artículo.

En `fuente` van también el nombre completo del documento, sin fecha ni
edición, y su sigla:

```yaml
fuente:
  titulo: 'Informe de Percepciones de Negocios, noviembre 2026'
  nombre: 'Informe de Percepciones de Negocios'
  sigla: 'IPN'
```

El primer párrafo bajo el título los usa (ver Paso 7).

---

## Paso 5 · Elegir qué mostrar del crudo

Tres bloques del frontmatter le dicen al pipeline qué buscar en el PDF:

```yaml
crudo:
  pagina: 7                 # página impresa, no del PDF
  terminos:                 # hasta seis, EXACTOS como en el PDF
    - 'absorción vía márgenes'
picar:
  parrafos:                 # hasta seis: primeras y últimas palabras
    - pagina: 6
      inicio: 'En la mayoría de las'
      fin: 'de los alimentos.'
  ingredientes:             # lo que cae en la tabla de picar (hasta ocho)
    - 'combustibles'
analogias:                  # entre dos y cuatro
  - termino: 'margen'
    explicacion: 'Lo que le queda a la empresa después de pagar lo que vende.'
    cocina: 'Es como lo que te sobra de la plata de la feria…'
    seRompe: 'Una empresa puede vivir un tiempo con margen negativo; tu bolsillo no.'
```

Las analogías van siempre en ese orden: primero lo literal, después la cocina
chilena de todos los días, y dónde deja de servir la comparación.

---

## Paso 6 · Correr el pipeline

```bash
just -f pipelines/<slug>/justfile todo
```

### 10 — extraer

Escribe en `interim/`:

- **`sellos.json`**: las mediciones de los cuatro sellos (`pipelines/_common/sellos.py`).
  Para que la legibilidad mida solo la prosa, completa `es_cuerpo()`: qué
  caracteres son texto del cuerpo (por fuente, tamaño o color), sin títulos,
  notas al pie ni rótulos de gráficos.
- **`cajas.json`**: dónde está cada término y cada párrafo en la página, como
  fracciones del ancho y el alto. Si un término no aparece tal cual, el build
  falla: un subrayado que no cae sobre la palabra es peor que ninguno.
- **`graficos.json`**: nombre → filas. Mejor desde la planilla del organismo; si
  no la hay, pdfplumber da los vectores del PDF (`page.rects`, `page.curves`) y
  los rótulos de los ejes dan la escala.

| Sello | Aparece cuando | Cae en |
|---|---|---|
| ALTO EN SIGLAS | 10 o más siglas sin definir | Picar |
| ALTO EN JERGA | Fernández-Huerta corregido bajo 50 | Cocinar |
| ALTO EN PÁGINAS | más de 45 minutos a 200 palabras por minuto | La etiqueta |
| ALTO EN REMISIONES | 10 o más remisiones a otras normas | Cocinar |

### 20 — validar

Rangos, duplicados, cajas dentro de la página y **al menos una cifra que el
informe escribe en el texto**, cruzada con lo que se leyó del gráfico. Si algo
no cuadra, se detiene.

### 30 — publicar

Renderiza a AVIF las páginas que usa el artículo, publica los datos en
`public/data/<slug>/` y escribe `medicion.json` junto al MDX. Ese archivo no se
edita a mano: si el sha256 no coincide con el del frontmatter, el build falla.

---

## Paso 7 · Escribir el artículo

El cuerpo del MDX ya trae las etapas. Los componentes leen el frontmatter y la
medición solos; tú escribes el texto:

```mdx
<Pregunta>En el Informe de Percepciones de Negocios (IPN), la promesa: quién publica esto y qué vas a sacar.</Pregunta>

<Crudo>Así llega el original…</Crudo>

<Picar>
  <Paso>Qué trozos sirven.</Paso>
  <Paso>Qué queda fuera.</Paso>
</Picar>

<Cocinar>
  <Paso titulo="Lo que les sube a las empresas" termino="combustibles">
    <Fragment slot="visual"><Olla /></Fragment>

    El texto del paso, con su página <Pag n={6} />.

    <Analogia indice={0} />
  </Paso>
</Cocinar>

<Emplatar>
  <Fragment slot="visual"><Carros /></Fragment>
  Qué significa para ti.
</Emplatar>
```

La etiqueta (etapa 6) la pone el layout: así ningún artículo se publica sin su
antes y después, su fuente y sus datos.

**Reglas de texto:**

- **El primer párrafo nombra el documento original**, con su nombre completo y
  su sigla entre paréntesis, tal como están en `fuente.nombre` y
  `fuente.sigla`: «En el Informe de Percepciones de Negocios (IPN), el Banco
  Central…». Así el lector sabe desde la primera línea qué se está digiriendo.
  Si el `<Pregunta>` no contiene «Nombre (SIGLA)», el build falla.
- Cada sección abre con su respuesta parcial.
- Una idea por párrafo: máximo tres frases, cada una de menos de 25 palabras.
- Cifras a escala humana («7 de cada 10», no «71,8%» a secas).
- Sin siglas. La única excepción es la del documento, que queda definida en el
  primer párrafo. Tuteo, español de Chile.
- Toda cifra dura lleva su página: `<Pag n={7} />` o `<Pag n={[6, 7]} />`.
- Cocinar tiene **seis pasos o menos**.

**Visuales de Cocinar.** Cada paso trae uno en `visuales/`: un componente
Astro con SVG, que importa los datos de `../medicion.json`. Dos convenciones:

- Lo que avanza con el scroll usa `var(--progreso, 1)`. Sin movimiento, la
  variable no existe y se ve el estado final.
- El estado inactivo se escribe con
  `:global(.plato[data-modo='vivo'] .paso__visual:not(.activo)) .x { … }`.

La columna «Digerido» de la etiqueta se mide sobre tu texto con las mismas
reglas que el original. Si el artículo mereciera un sello, la etiqueta lo dice.

---

## Paso 8 · Verificar en local

```bash
pnpm dev                 # http://localhost:4321
just verificar           # lo mismo que corre CI
```

Revisa el recorrido en tres modos:

- **Escritorio:** la escena a la derecha, pegada; el texto pasa a la izquierda.
- **Celular:** la escena en el 55% superior; el texto pasa por debajo.
- **Movimiento reducido** (`prefers-reduced-motion`): las etapas quedan
  apiladas y quietas, y los sellos aparecen tachados en la etiqueta.

Y lo que ninguna prueba reemplaza, en el `CHECKLIST.md` del pipeline: las cifras
verificadas contra el original por una segunda persona, y una prueba en un
teléfono real.

---

## Paso 9 · Marcar como publicado

```yaml
estado: 'publicada'
```

El esquema exige además al menos una entrada en `limitaciones`. Los
`datasets:` que declares aparecen en la Despensa (`/datos/`), con sus filas y su
peso leídos del archivo publicado.

---

## Paso 10 · Publicar

```bash
git add apps/web/src/content/digestiones/<slug> \
        apps/web/public/data/<slug> \
        pipelines/<slug>
git commit -m "feat(digestion): <slug>"
git push -u origin digestion/<slug>
```

Abrí un PR a `main` (o pusheá directo a `main` si trabajás solo — el mismo
flujo que ya usamos para el deploy). El workflow `verificar y desplegar`
corre automáticamente:

```
✓ tests de pipeline   (pytest sobre pipelines/, incluida tu carpeta nueva)
✓ build y presupuesto (typecheck, tests de JS, build, presupuesto de rendimiento)
✓ lighthouse          (LCP, CLS, accesibilidad, sobre tu pieza si es la destacada)
✓ desplegar al VPS    (rsync + symlink atómico, ~3 minutos desde el push a main)
```

Si algún paso falla, el sitio en vivo **no se toca** — queda la versión
anterior intacta hasta que se corrija y se vuelva a pushear.

---

## Paso 11 · Confirmar en producción

```bash
curl -s https://digerido.cl/datos/ | grep -o '<h2>Datasets</h2>'
```

O simplemente abrí **https://digerido.cl/datos/** y buscá el nombre que le
pusiste en `datasets[].nombre`. También podés correr el diagnóstico general
del servidor si algo se ve raro:

```bash
ssh root@<IP> "cd /opt/digerido && sudo ./infra/verificar-vps.sh digerido.cl"
```

---

## Si el organismo reemplaza el documento después

El job semanal `revalidar-fuentes.yml` baja cada `fuente.url`, compara el hash
con `fuente.sha256` y abre un *issue* si cambió. No se corrige en silencio: se
agrega una entrada a `correcciones:` con fecha y descripción.

Una `fuente.url` que apunta a la portada del sitio y no a un PDF se salta con un
aviso: es la señal de que falta la URL directa.

```bash
python3 scripts/revalidar_fuentes.py
```

---

## Errores comunes

| Lo que ves | Qué pasa | Cómo se arregla |
|---|---|---|
| «falta medicion.json» | El pipeline no corrió para ese artículo | `just -f pipelines/<slug>/justfile todo` |
| «medicion.json se midió sobre otro PDF» | El sha256 del frontmatter no es el del PDF medido | Vuelve a registrar y a correr el pipeline |
| ««término» no tiene caja en medicion.json» | El término no aparece tal cual en la página | Cópialo exacto del PDF (mayúsculas, tildes, guiones) y corre el pipeline |
| «los párrafos de Picar no coinciden» | Cambiaste `picar.parrafos` después de correr el pipeline | Vuelve a correrlo |
| «el primer párrafo (<Pregunta>) debe nombrar el documento como «…»» | El `<Pregunta>` no dice el nombre completo y la sigla tal como están en el frontmatter | Escribe «Nombre (SIGLA)» exacto, igual que `fuente.nombre` y `fuente.sigla` |
| La pregunta no pasa el esquema | Falta ¿?, o pasa de 90 caracteres | Acórtala: es el título |
| La respuesta no pasa el esquema | Tiene más de una frase | Una sola oración, sin punto seguido |
| Sale ALTO EN JERGA en la columna Digerido | Tu texto mide bajo 50 | Frases más cortas, palabras más simples |
| `pytest pipelines` falla | Lo extraído no cuadra con el documento | Revisa la extracción antes de forzar el dato |

---

## Referencia rápida de comandos

| Comando | Qué hace |
|---|---|
| `pnpm nueva-digestion "Título"` | Crea el andamiaje completo |
| `just -f pipelines/<slug>/justfile todo` | Corre el pipeline de punta a punta |
| `just -f pipelines/<slug>/justfile registrar` | Calcula el hash del PDF y lo compara |
| `just -f pipelines/<slug>/justfile test` | Solo los chequeos de ese artículo |
| `just -f pipelines/<slug>/justfile redactar` | Cómo pedirle una propuesta al agente `redactor-digestion` |
| `pnpm dev` | Previsualiza todo, incluidos borradores |
| `just verificar` | Lo mismo que corre CI, local |
| `python3 scripts/revalidar_fuentes.py` | Vuelve a chequear el hash de todas las fuentes |
