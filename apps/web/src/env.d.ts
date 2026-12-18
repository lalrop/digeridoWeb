/// <reference path="../.astro/types.d.ts" />

declare namespace App {
  interface Locals {
    /**
     * El artículo que se está renderizando, con su medición. Lo pone la página
     * de la digestión antes de renderizar el MDX, para que los componentes del
     * recorrido (`<Pregunta>`, `<Pag>`…) lean sus datos sin que el MDX los pase a
     * mano en cada etiqueta.
     */
    plato?: import('./lib/digestiones').Plato;
  }
}
