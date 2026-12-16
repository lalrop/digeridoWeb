/**
 * Componentes del recorrido "del crudo al plato".
 *
 * Son componentes Astro: el MDX los usa como etiquetas y el texto va dentro.
 * Leen el artículo y su medición de `Astro.locals.plato`, que pone la página
 * de la digestión, así el MDX no repite datos en cada etiqueta.
 *
 * El movimiento lo maneja un solo script (`recorrido.ts`), sin islas: todo el
 * HTML sale en el build y se lee completo sin JavaScript.
 */
export { default as Pregunta } from './Pregunta.astro';
export { default as Crudo } from './Crudo.astro';
export { default as Picar } from './Picar.astro';
export { default as Cocinar } from './Cocinar.astro';
export { default as Paso } from './Paso.astro';
export { default as Analogia } from './Analogia.astro';
export { default as Emplatar } from './Emplatar.astro';
export { default as Pag } from './Pag.astro';
