import type { Plato } from '../../lib/digestiones';

/** El artículo en curso. Falla fuerte si un componente se usa fuera de uno. */
export function platoDe(locals: App.Locals, componente: string): Plato {
  if (!locals.plato) {
    throw new Error(`<${componente}> solo funciona dentro de una digestión (falta Astro.locals.plato)`);
  }
  return locals.plato;
}
