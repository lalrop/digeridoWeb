/**
 * Consultas de contenido, en un solo lugar.
 *
 * La regla de qué es público vive acá y solo acá: si cada página filtra por su
 * cuenta, tarde o temprano una olvida excluir un borrador y una pieza a medias
 * aparece en el RSS.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import { getCollection, getEntry, type CollectionEntry } from 'astro:content';

import { detectarSiglas, legibilidad, palabras, tiempoLectura } from '@digerido/kit/utils';

import { incluirEjemplos } from './entorno';
import { ETAPAS } from './etapas';

export type Digestion = CollectionEntry<'digestiones'>;
export type Medicion = CollectionEntry<'mediciones'>['data'];
export type { Etapa } from './etapas';

/** Publicadas: lo que se indexa, comparte y difunde (RSS, sitemap, portada). */
export async function digestionesPublicas(): Promise<Digestion[]> {
  const todas = await getCollection('digestiones', ({ data }) => data.estado === 'publicada');
  return todas.sort(porFecha);
}

/**
 * Todas las rutas a construir. En desarrollo (o con DIGERIDO_EJEMPLOS=1) entran
 * también los borradores, para previsualizarlos.
 */
export async function digestionesConRuta(): Promise<Digestion[]> {
  const todas = await getCollection('digestiones', ({ data }) =>
    incluirEjemplos ? true : data.estado !== 'borrador',
  );
  return todas.sort(porFecha);
}

function porFecha(a: Digestion, b: Digestion): number {
  return b.data.fecha.getTime() - a.data.fecha.getTime();
}

/** La destacada de la portada: la marcada, o la más reciente. */
export function destacada(digestiones: Digestion[]): Digestion | undefined {
  return digestiones.find((d) => d.data.destacada) ?? digestiones[0];
}

type Dataset = Digestion['data']['datasets'][number];

/**
 * Un dataset con su peso y sus filas, leídos del archivo publicado en build:
 * escritos a mano en el frontmatter, se desactualizan en la próxima corrida.
 */
export function medirDataset(ds: Dataset): Dataset & { bytes: number; filas: number | undefined } {
  // Astro construye desde la raíz de apps/web; import.meta.url no sirve acá
  // porque apunta al chunk empaquetado en dist/.
  const ruta = join(process.cwd(), 'public', 'data', ds.archivo.replace(/^\/+/, ''));
  const contenido = readFileSync(ruta);
  const filas = ds.archivo.endsWith('.csv')
    ? contenido.toString('utf8').trimEnd().split('\n').length - 1
    : undefined;
  return { ...ds, bytes: contenido.byteLength, filas };
}

/** Todos los datasets publicados, con la digestión que los originó (/datos/). */
export function despensa(digestiones: Digestion[]) {
  return digestiones.flatMap((d) =>
    d.data.datasets.map((ds) => ({
      ...medirDataset(ds),
      digestion: { id: d.id, titulo: d.data.pregunta },
      fecha: d.data.fecha,
      organismo: d.data.fuente.organismo,
    })),
  );
}

/**
 * El texto que lee la persona: el cuerpo del MDX sin imports, etiquetas ni
 * expresiones. Es lo que se mide para la columna "Digerido" de la etiqueta.
 */
export function prosaDigerida(cuerpo: string): string {
  return cuerpo
    .replace(/^import .*$/gm, '')
    .replace(/^export .*$/gm, '')
    .replace(/\{[^{}]*\}/g, '') // {expresiones}
    .replace(/<[^>]+>/g, '\n\n') // etiquetas: cada componente corta párrafo
    .replace(/[ \t]+/g, ' ')
    .trim();
}

export interface Plato {
  digestion: Digestion;
  medicion: Medicion;
  /** Lo que miden los mismos instrumentos sobre el texto digerido. */
  digerido: {
    palabras: number;
    minutos: number;
    legibilidad: number;
    siglasSinDefinir: number;
    pantallas: number;
  };
  /** URL de una página del informe impreso en el original. */
  urlPagina: (n: number) => string;
}

/**
 * Junta un artículo con su medición. Falla el build si falta la medición, si
 * el PDF medido no es el citado o si un término no tiene su caja: un subrayado
 * que no cae sobre la palabra es peor que ninguno.
 */
export async function plato(digestion: Digestion): Promise<Plato> {
  const entrada = await getEntry('mediciones', digestion.id);
  if (!entrada) {
    throw new Error(
      `${digestion.id}: falta medicion.json. Corre el pipeline: just -f pipelines/${digestion.id}/justfile todo`,
    );
  }
  const medicion = entrada.data;
  const d = digestion.data;

  if (medicion.sha256 !== d.fuente.sha256) {
    throw new Error(`${digestion.id}: medicion.json se midió sobre otro PDF (sha256 distinto)`);
  }
  for (const termino of d.crudo.terminos) {
    if (!medicion.crudo.terminos.some((t) => t.texto === termino)) {
      throw new Error(`${digestion.id}: «${termino}» no tiene caja en medicion.json; corre el pipeline`);
    }
  }
  if (medicion.picar.length !== d.picar.parrafos.length) {
    throw new Error(`${digestion.id}: los párrafos de Picar no coinciden con medicion.json`);
  }

  // El primer párrafo bajo el título nombra el documento que se digiere, con
  // su nombre completo y su sigla: «Informe de Percepciones de Negocios (IPN)».
  const apertura = /<Pregunta[^>]*>([\s\S]*?)<\/Pregunta>/.exec(digestion.body ?? '')?.[1] ?? '';
  const nombrado = `${d.fuente.nombre} (${d.fuente.sigla})`;
  if (!prosaDigerida(apertura).replace(/\s+/g, ' ').includes(nombrado)) {
    throw new Error(
      `${digestion.id}: el primer párrafo (<Pregunta>) debe nombrar el documento como «${nombrado}»`,
    );
  }

  const prosa = prosaDigerida(digestion.body ?? '');
  const n = palabras(prosa).length;
  const url = d.fuente.url;
  const ancla = url.includes('#') ? '&' : '#';

  return {
    digestion,
    medicion,
    digerido: {
      palabras: n,
      minutos: tiempoLectura(n),
      legibilidad: legibilidad(prosa).indice,
      siglasSinDefinir: detectarSiglas(prosa).sinDefinir,
      pantallas: ETAPAS.length,
    },
    urlPagina: (p) => `${url}${ancla}page=${p + d.fuente.desfasePaginas}`,
  };
}

/** Temas cubiertos, con cuántos artículos tiene cada uno (índice). */
export function temasConConteo(digestiones: Digestion[]) {
  const conteo = new Map<string, number>();
  for (const d of digestiones) for (const t of d.data.temas) conteo.set(t, (conteo.get(t) ?? 0) + 1);
  return [...conteo].map(([tema, total]) => ({ tema, total })).sort((a, b) => b.total - a.total);
}
