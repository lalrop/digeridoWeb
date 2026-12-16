# digerido

Portal editorial que digiere documentos públicos ilegibles y los devuelve como
historias visuales navegables.

Chile publica una enorme cantidad de información pública que es técnicamente
accesible y prácticamente inutilizable: PDFs de 400 páginas, planillas sin
diccionario de variables, informes en jerga administrativa. El problema no es la
disponibilidad. Es la **digestibilidad**.

`digerido` no es un dashboard ni un repositorio de datos. Es una **publicación**,
y cada artículo sigue el formato **«Del crudo al plato»**: toma un documento
público y responde **una** pregunta, con la respuesta al final en una sola frase.

El recorrido tiene seis etapas de scroll, siempre las mismas:

1. **La pregunta**: el fondo es la página del original, borrosa, que se aclara.
2. **El crudo**: la página real con la jerga subrayada. Caen los sellos.
3. **Picar**: los párrafos que importan caen en una tabla de picar.
4. **Cocinar**: un panel pegado por idea, máximo seis, con analogías de cocina.
5. **Emplatar**: la respuesta y tu caso concreto.
6. **La etiqueta**: el original contra el plato, como una tabla nutricional,
   con el enlace al documento y los datos para descargar.

Los **sellos** son octógonos negros, como los de los envases, medidos por el
pipeline sobre el PDF: ALTO EN SIGLAS (10 o más sin definir), ALTO EN JERGA
(Fernández-Huerta corregido bajo 50), ALTO EN PÁGINAS (más de 45 minutos a 200
palabras por minuto) y ALTO EN REMISIONES (10 o más remisiones a otras normas).

**Estado:** primer artículo publicado, sobre el Informe de Percepciones de
Negocios de noviembre de 2026 del Banco Central.

---

## Arrancar

```bash
pnpm install
pnpm -F @digerido/tokens build   # genera dist/tokens.css desde los módulos TS
pnpm dev                         # http://localhost:4321
```

Para los pipelines de datos:

```bash
pip install -e '.[dev]'
pytest pipelines -q
```

`just` es opcional pero recomendado (`cargo install just` o el gestor de tu
sistema): los pipelines lo usan como corredor de tareas.

### Fuentes tipográficas

Las tres familias son autoalojadas y **no viajan en el repo** por licencia.
Antes de publicar hay que dejarlas en `apps/web/public/fuentes/`:

| Archivo | Familia | Para qué |
|---|---|---|
| `archivo-expanded-var.woff2` | Archivo Expanded (variable) | Titulares |
| `literata-var.woff2` | Literata (variable) | Cuerpo |
| `ibm-plex-mono-regular.woff2` | IBM Plex Mono | Cifras, ejes, folios |
| `ArchivoExpanded-Bold.ttf` | ídem, en TTF | Imágenes OG |
| `IBMPlexMono-Regular.ttf` | ídem, en TTF | Imágenes OG |

Los TTF son aparte porque Satori —que genera las imágenes OG— no lee WOFF2. Sin
ellos el build funciona igual, cayendo a una fuente del sistema, y avisa fuerte
en la consola.

---

## Estructura

```
apps/web/            Astro: contenido, layouts, páginas, estilos
packages/tokens/     Fuente única de color/tipo/espacio → CSS + TS
packages/kit/        Design system y primitivas de visualización
pipelines/           Python: descargar → extraer → limpiar → validar → publicar
scripts/             Scaffolding, presupuesto de rendimiento, revalidación
infra/nginx/         Configuración de producción
```

**La frontera que importa:** `pipelines/` y `apps/web/` se comunican **solo** por
archivos que escribe `30_publicar.py`, el único paso autorizado a escribir dentro
de `apps/web`:

- `public/data/<slug>/crudo/p<N>.avif`: las páginas del original que muestra el
  artículo, renderizadas en el pipeline. En el navegador no se carga ningún PDF.
- `public/data/<slug>/*.csv|json`: los datos, para descargar.
- `src/content/digestiones/<slug>/medicion.json`: sellos, páginas, cajas de los
  subrayados y series de los gráficos. Nadie lo edita a mano.

El frontmatter del MDX es lo que escribe una persona (la pregunta, la respuesta,
qué página y qué términos mostrar); el pipeline lo lee para saber qué buscar en
el PDF.

---

## Crear una digestión

Guía completa paso a paso: **[`docs/AGREGAR-DIGESTIONES.md`](docs/AGREGAR-DIGESTIONES.md)**.

```bash
pnpm nueva-digestion "Informe de Percepciones de Negocios, febrero 2027"
```

Crea el MDX con las seis etapas, un visual de ejemplo, los cuatro pasos del
pipeline (registrar, extraer, validar, publicar), sus tests y un `CHECKLIST.md`.
Después:

```bash
# 1. deja el PDF en pipelines/<slug>/raw/ y registra su hash
just -f pipelines/<slug>/justfile registrar
# 2. escribe la pregunta y la respuesta ANTES que el artículo
# 3. elige la página del crudo, sus términos y los párrafos de Picar
just -f pipelines/<slug>/justfile todo
```

Si la respuesta no sale en una frase, todavía no hay artículo.

---

## Las reglas viven en el código

Un plan que solo existe en un documento se erosiona en la tercera digestión.
Estas reglas están puestas donde fallan solas:

| Regla | Dónde se impone |
|---|---|
| Sin `pregunta` ni `respuesta`, no hay artículo | Esquemas Zod en `apps/web/src/content.config.ts`: el build falla |
| La pregunta va entre ¿? y cabe en 90 caracteres; la respuesta es UNA frase | Mismo esquema |
| Entre 2 y 4 analogías; hasta 6 términos subrayados y 6 párrafos en Picar | Mismo esquema |
| Toda pieza publicada declara limitaciones | Mismo esquema, solo para `estado: publicada` |
| El artículo cita el PDF que se midió | `plato()` en `lib/digestiones.ts` compara el sha256 de `medicion.json` con el del frontmatter |
| El primer párrafo nombra el documento original, con nombre completo y sigla | `plato()` falla si `<Pregunta>` no contiene «`fuente.nombre` (`fuente.sigla`)» |
| Un subrayado cae sobre la palabra | `plato()` falla si un término no tiene caja en `medicion.json` |
| Los sellos se miden, no se eligen | `pipelines/_common/sellos.py`; la etiqueta mide el digerido con las mismas reglas |
| La paleta funciona bajo deuteranopía y protanopía | `packages/tokens/src/color.test.ts`, en CI |
| Los datos que no pasan las invariantes no se publican | `20_validar.py` y su test por artículo |
| El presupuesto de rendimiento se respeta | `pnpm presupuesto` falla el CI |
| Cuando una fuente cambia en origen, se sabe | Job semanal `revalidar-fuentes.yml` |

Lo que **no** se puede automatizar, y por eso está en el checklist de cada
pieza: la verificación de las cifras contra el documento original en una segunda
pasada, y la prueba en un teléfono real.

---

## Comandos

| Comando | Qué hace |
|---|---|
| `pnpm dev` | Servidor de desarrollo |
| `pnpm build` | Tokens + sitio estático en `apps/web/dist` |
| `pnpm test` | Tests de todos los paquetes |
| `pnpm typecheck` | TypeScript + `svelte-check` + `astro check` |
| `pnpm presupuesto` | Presupuesto de rendimiento sobre `dist/` |
| `DIGERIDO_EJEMPLOS=1 pnpm build` | Build que incluye los borradores, para previsualizarlos |
| `pnpm nueva-digestion "…"` | Andamiaje de una pieza nueva |
| `pnpm -F @digerido/tokens explorar` | Busca paletas categóricas CVD-seguras |
| `pytest pipelines -q` | Invariantes de los datos |
| `python3 scripts/revalidar_fuentes.py` | Compara hashes contra los registrados |

---

## Decisiones de arquitectura

**Astro + Svelte, no Next.js.** El sitio es 95 % estático con picos de
interactividad localizados. Pagar el runtime de React en todas las páginas para
hidratar tres gráficos es lo que hace que los sitios de data storytelling pesen
4 MB. Medido con el primer artículo: **9,5 KB de JS en total**, recorrido de
scroll incluido, contra un techo de 150 KB.

**D3 calcula, Svelte renderiza.** Se importan solo `d3-scale`, `d3-shape`,
`d3-array`, `d3-geo`. Nunca `d3` completo, nunca `.append()`. Svelte es dueño del
DOM; D3 aporta escalas, formas y geografías. Es lo que hace que los gráficos sean
animables, testeables y renderizables en el servidor.

**Un controlador de scroll, sin librería.** Las etapas son componentes Astro
(`apps/web/src/components/plato/`) y las mueve un solo script de unas 150
líneas (`recorrido.ts`): marca la etapa y el paso activos, escribe
`--progreso` y `--coccion` para que el CSS dibuje, y deja caer los sellos. Sin
movimiento (`prefers-reduced-motion`) no corre: las etapas quedan apiladas y
quietas, y los sellos aparecen tachados en la etiqueta.

**Los componentes leen el artículo del contexto.** La página pone el artículo y
su medición en `Astro.locals.plato`; `<Crudo>`, `<Picar>` o `<Analogia>` los
leen de ahí. El MDX no pasa datos a mano: escribe texto.

**CSS nativo con `@layer`, no Tailwind.** Un sitio editorial necesita un sistema
tipográfico sólido y control fino del grid, no utilidades. El orden de capas se
declara una vez (`tokens, base, layout, components, utilities`) y elimina las
guerras de especificidad sin un solo `!important`.

**La legibilidad se calcula dos veces, a propósito.** `legibilidad.py` mide el
documento original; `legibilidad.ts` mide el texto digerido en build. Es la única
duplicación deliberada del repo —el pipeline no puede importar TS, y el front no
puede leer un PDF— y los dos comparten los mismos casos de prueba como contrato.

**Fernández-Huerta, versión corregida:**
`L = 206,84 − 60 × (sílabas/palabra) − 1,02 × (palabras/frase)`. La versión
que más circula trae una errata (frases cada 100 palabras) que premia las frases
largas; hay un test que fija cuál de las dos se usa.

---

## Notas de implementación

Cosas que se descubrieron construyendo esto y conviene saber antes de tropezar:

- **Los snippets de Svelte no funcionan en MDX.** MDX es JSX. Por eso las etapas
  son componentes Astro con slots con nombre (`<Fragment slot="visual">`).
- **Un `<caption>` con `display: grid` deja de ser caption** y cae dentro de la
  tabla como una celda más.
- **`display` le gana al `[popover]` cerrado.** Los popovers de los sellos
  necesitan `:not(:popover-open) { display: none }`.
- **Satori no lee WOFF2** y no puede maquetar sin al menos un buffer de fuente.
- **Astro 7 usa el Content Layer API.** El plan describe `src/content/config.ts`
  con `type: 'content'`; eso se reemplazó por `src/content.config.ts` con un
  `loader: glob()`. Los esquemas son los mismos.
- **`sello` se oscureció** de `#8A9088` a `#676D65`. El valor del plan da 2,80:1
  sobre papel y su uso asignado es texto chico, que exige 4,5:1.
- **El violeta de marca no sirve como serie de gráfico:** colisiona con el azul
  bajo protanopía. Por eso las escalas de gráfico son un sistema aparte.
- **`astro build` fija `import.meta.env.PROD = true` siempre,** incluso con
  `--mode development`. Para decidir qué contenido entra al build hay que usar
  una variable propia: `DIGERIDO_EJEMPLOS` (ver `src/lib/entorno.ts`).
- **Excluir una página de `getStaticPaths` no la saca del bundle.** Mientras su
  entrada siga en la colección, Astro compila y emite el JS de sus islas. Las
  piezas de andamiaje se excluyen en el `loader`.

---

## Desplegar

Guía completa paso a paso en **[`infra/DESPLIEGUE.md`](infra/DESPLIEGUE.md)**.

```bash
# en el VPS, una sola vez
sudo ./infra/instalar-vps.sh digerido.cl deploy

# para diagnosticar cuando algo no funciona
sudo ./infra/verificar-vps.sh digerido.cl
```

El instalador detecta la versión de Nginx y los módulos disponibles antes de
escribir la configuración: tres directivas del vhost dependen de eso, y con la
variante equivocada Nginx no arranca.

**El despliegue automático se dispara con un push a `main`.** Si esa rama no
existe, el workflow nunca corre — es lo primero que hay que resolver en un
repositorio nuevo.

---

## Licencia

Texto y gráficos bajo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es).
Los datos procesados declaran su licencia caso a caso en `/datos/`. Los
documentos originales pertenecen a sus organismos emisores: se enlazan y se
citan con hash, no se rehospedan. Del original solo se muestran, como cita, las
páginas que usa cada artículo.
