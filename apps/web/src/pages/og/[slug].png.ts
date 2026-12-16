/**
 * Una imagen OG por artículo, generada en build.
 *
 * Reproduce la etiqueta del final: el crudo contra el plato. Es lo que se ve en
 * WhatsApp y X, y lo que hace la tarjeta reconocible sin leer el título.
 */
import type { APIRoute } from 'astro';

import { duracion, numero } from '@digerido/kit/utils';

import { digestionesConRuta, plato } from '../../lib/digestiones';
import { generarOG, type DatosOG } from '../../lib/og';

export async function getStaticPaths() {
  const digestiones = await digestionesConRuta();

  return Promise.all(
    digestiones.map(async (d) => {
      const { medicion: m, digerido } = await plato(d);
      const sellos = m.sellos.filter((s) => s.activo).length;

      const datos: DatosOG = {
        titulo: d.data.pregunta,
        hallazgo: d.data.respuesta,
        organismo: d.data.fuente.organismo,
        filas: [
          { etiqueta: 'Lectura', valor: duracion(m.minutosOriginal) },
          { etiqueta: 'Páginas', valor: numero(m.paginasOriginal) },
          { etiqueta: 'Siglas sin definir', valor: numero(m.siglasSinDefinir.length) },
          { etiqueta: 'Legibilidad', valor: `${m.legibilidadOriginal} / 100` },
          { etiqueta: 'Sellos', valor: numero(sellos) },
        ],
        filasDigerido: [
          { etiqueta: 'Lectura', valor: duracion(digerido.minutos) },
          { etiqueta: 'Pantallas', valor: numero(digerido.pantallas) },
          { etiqueta: 'Legibilidad', valor: `${digerido.legibilidad} / 100` },
        ],
        reduccion: Math.round((1 - digerido.minutos / m.minutosOriginal) * 100),
      };

      return { params: { slug: d.id }, props: { datos } };
    }),
  );
}

export const GET: APIRoute = async ({ props }) => {
  const png = await generarOG(props.datos as DatosOG);

  return new Response(png as unknown as BodyInit, {
    headers: {
      'Content-Type': 'image/png',
      // Generada en build y con nombre estable: la purga la hace el deploy.
      'Cache-Control': 'public, max-age=3600',
    },
  });
};
