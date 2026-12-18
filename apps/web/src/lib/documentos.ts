/**
 * Documentos originales: las digestiones agrupadas por el PDF del que salen.
 *
 * Un mismo documento (mismo `fuente.sha256`) da para varias preguntas. Cada
 * digestión muestra un tag con el nombre del documento, y el tag lleva a
 * `/documentos/<slug>/`, donde están todas las digestiones de ese documento.
 *
 * El slug sale del título del documento (`fuente.titulo`), así la dirección se
 * lee: `/documentos/informe-de-percepciones-de-negocios-noviembre-2026/`.
 */
import type { Digestion } from './digestiones';

export interface Documento {
  slug: string;
  titulo: string;
  nombre: string;
  sigla: string;
  organismo: string;
  url: string;
  fechaPublicacion: Date;
  sha256: string;
  /** De la más reciente a la más antigua. */
  digestiones: Digestion[];
}

/** «Informe de Percepciones de Negocios, noviembre 2026» → «informe-de-percepciones-de-negocios-noviembre-2026». */
export function slugDeTitulo(titulo: string): string {
  return titulo
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

export function rutaDocumento(fuente: Digestion['data']['fuente']): string {
  return `/documentos/${slugDeTitulo(fuente.titulo)}/`;
}

/**
 * Agrupa por sha256. Falla el build si dos documentos distintos dan el mismo
 * slug, o si un mismo PDF aparece con dos títulos: el tag y su página deben
 * nombrar el documento siempre igual.
 */
export function documentos(digestiones: Digestion[]): Documento[] {
  const porSha = new Map<string, Documento>();
  for (const d of digestiones) {
    const f = d.data.fuente;
    const existente = porSha.get(f.sha256);
    if (existente) {
      if (existente.titulo !== f.titulo) {
        throw new Error(
          `El mismo documento (sha256 ${f.sha256.slice(0, 12)}…) tiene dos títulos: «${existente.titulo}» y «${f.titulo}» (${d.id}). Usa el mismo fuente.titulo en todas sus digestiones.`,
        );
      }
      existente.digestiones.push(d);
      continue;
    }
    porSha.set(f.sha256, {
      slug: slugDeTitulo(f.titulo),
      titulo: f.titulo,
      nombre: f.nombre,
      sigla: f.sigla,
      organismo: f.organismo,
      url: f.url,
      fechaPublicacion: f.fechaPublicacion,
      sha256: f.sha256,
      digestiones: [d],
    });
  }

  const lista = [...porSha.values()];
  const vistos = new Map<string, string>();
  for (const doc of lista) {
    const otro = vistos.get(doc.slug);
    if (otro !== undefined) {
      throw new Error(
        `Dos documentos distintos dan la misma dirección /documentos/${doc.slug}/: «${otro}» y «${doc.titulo}». Cambia fuente.titulo en uno de ellos.`,
      );
    }
    vistos.set(doc.slug, doc.titulo);
    doc.digestiones.sort((a, b) => b.data.fecha.valueOf() - a.data.fecha.valueOf());
  }

  return lista.sort((a, b) => b.fechaPublicacion.valueOf() - a.fechaPublicacion.valueOf());
}
