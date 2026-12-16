export {
  formatoCLP, numero, porcentaje, delta, formatoFecha, formatoMesAno,
  fechaISO, duracion, tamano, hashCorto,
} from './formato.js';

export {
  legibilidad, fernandezHuerta, nivelDeLegibilidad, detectarSiglas, contarSilabas,
  palabras, frases, tiempoLectura, PALABRAS_POR_MINUTO,
  type Legibilidad, type Siglas,
} from './legibilidad.js';

export {
  escalaCategorica, escalaDestacado, escalaSecuencial, colorDivergente,
  colorSecuencial, necesitaFilete, grafico, MAX_CATEGORICA,
} from './escalas.js';

export { enVista, observarAncho } from './interaccion.js';
