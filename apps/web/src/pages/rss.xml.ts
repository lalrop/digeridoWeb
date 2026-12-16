/**
 * RSS (§8). Usa `digestionesPublicas`: solo publicadas, nunca borradores ni
 * piezas de andamiaje. El feed es lo que se distribuye, y una vez que sale no
 * se puede retirar de los lectores.
 */
import rss from '@astrojs/rss';
import type { APIRoute } from 'astro';

import { digestionesPublicas } from '../lib/digestiones';

export const GET: APIRoute = async (contexto) => {
  const digestiones = await digestionesPublicas();

  return rss({
    title: 'digerido',
    description:
      'Documentos públicos ilegibles, convertidos en historias visuales navegables.',
    site: contexto.site ?? 'https://digerido.cl',
    // Español de Chile: los lectores de feeds lo usan para hyphenation.
    customData: '<language>es-cl</language>',
    items: digestiones.map((d) => ({
      title: d.data.pregunta,
      link: `/digestiones/${d.id}/`,
      pubDate: d.data.fecha,
      // La respuesta va en la descripción: en un lector de feeds es lo único
      // que se ve, y una pregunta sin respuesta ahí sería anzuelo.
      description: d.data.respuesta,
      categories: d.data.temas,
      author: d.data.autores.join(', '),
    })),
  });
};
