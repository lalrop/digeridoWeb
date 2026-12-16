/**
 * Índice de legibilidad Fernández-Huerta y detector de siglas.
 *
 * Alimenta la Etiqueta Nutricional (§5): la cifra "22 / 100" del documento
 * original y "68 / 100" del digerido salen de acá.
 *
 * Este módulo es el gemelo TS de `pipelines/_common/legibilidad.py`. El
 * pipeline calcula la legibilidad del documento ORIGINAL (que el front nunca
 * ve); esta versión calcula la del texto DIGERIDO en build, desde el MDX. Los
 * dos comparten los mismos casos de prueba para que no se separen — ver
 * `legibilidad.test.ts` y `tests/test_legibilidad.py`.
 */

const VOCALES = 'aeiouáéíóúüàèìòùâêîôûAEIOUÁÉÍÓÚÜ';
const FUERTES = 'aeoáéóAEO';
/** Vocal débil con tilde: rompe el diptongo (pa-ís, ba-úl). */
const DEBIL_TILDADA = 'íúÍÚ';

const esVocal = (c: string) => VOCALES.includes(c);
const esFuerte = (c: string) => FUERTES.includes(c);
const esDebilTildada = (c: string) => DEBIL_TILDADA.includes(c);

/**
 * Cuenta sílabas de una palabra española por núcleos vocálicos.
 *
 * El español es lo bastante regular para que esto funcione sin diccionario:
 *   · fuerte + fuerte      → hiato, 2 sílabas (a-é-re-o)
 *   · débil tildada + otra → hiato, 2 sílabas (pa-ís)
 *   · el resto de grupos   → diptongo o triptongo, 1 sílaba (cui-da-do)
 *
 * La 'u' muda de "que/qui/gue/gui" no cuenta como núcleo aparte.
 */
export function contarSilabas(palabra: string): number {
  const p = palabra.normalize('NFC').replace(/[^A-Za-zÀ-ÿ]/g, '');
  if (p.length === 0) return 0;

  // Neutraliza la u muda para que no abra un grupo vocálico falso.
  const limpia = p.replace(/([qQ])u([eéiíEÉIÍ])/g, '$1$2').replace(/([gG])u([eéiíEÉIÍ])/g, '$1$2');

  let silabas = 0;
  let i = 0;
  while (i < limpia.length) {
    if (!esVocal(limpia[i]!)) {
      i++;
      continue;
    }
    // Recorre el grupo vocálico completo y decide cuántos núcleos contiene.
    let nucleos = 1;
    let j = i;
    while (j + 1 < limpia.length && esVocal(limpia[j + 1]!)) {
      const a = limpia[j]!;
      const b = limpia[j + 1]!;
      const hiato = (esFuerte(a) && esFuerte(b)) || esDebilTildada(a) || esDebilTildada(b);
      if (hiato) nucleos++;
      j++;
    }
    silabas += nucleos;
    i = j + 1;
  }

  // Toda palabra con letras tiene al menos una sílaba ("y" aislada incluida).
  return Math.max(1, silabas);
}

/** Palabras: secuencias con al menos una letra. Descarta cifras sueltas. */
export function palabras(texto: string): string[] {
  return (texto.match(/[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ'’-]*/g) ?? []).filter((w) => w.length > 0);
}

/**
 * Frases. Corta en . ! ? ; y saltos de párrafo, pero no en las abreviaturas y
 * cifras que abundan en un documento oficial: "Art. 4°", "MM$ 1.234,5",
 * "D.F.L. N° 1". Sin esta protección, un texto lleno de siglas y montos se
 * mide como si tuviera frases de tres palabras y sale artificialmente legible.
 */
export function frases(texto: string): string[] {
  const protegido = texto
    // Puntos internos de cifras: 1.234.567
    .replace(/(\d)\.(\d)/g, '$1 $2')
    // Abreviaturas frecuentes en normativa chilena.
    .replace(
      /\b(Art|arts|N|Nº|No|inc|lit|letra|Sr|Sra|Ud|Uds|etc|pág|págs|cap|tít|párr|D\.F\.L|D\.S|D\.L|Ley N)\./gi,
      '$1 ',
    )
    // Iniciales y siglas con punto: U.S.A., D.F.L.
    .replace(/\b([A-ZÁÉÍÓÚ])\./g, '$1 ');

  return protegido
    // El signo corta solo si le sigue un blanco, un cierre o el final:
    // "coleccion.bcentral.cl" u "Oct.26" no son tres frases.
    .split(/[.!?;]+(?:[\s"'»)\]]+|$)|\n{2,}/)
    // Los fragmentos solo se usan para CONTAR frases; no hace falta deshacer
    // las protecciones de arriba.
    .map((f) => f.trim())
    .filter((f) => palabras(f).length > 0);
}

export interface Legibilidad {
  /** Índice Fernández-Huerta, 0–100 (recortado). Más alto = más fácil. */
  indice: number;
  /** Etiqueta cualitativa en español. */
  nivel: string;
  palabras: number;
  frases: number;
  silabas: number;
  silabasPorPalabra: number;
  palabrasPorFrase: number;
}

/**
 * Índice Fernández-Huerta en su versión CORREGIDA, sin recortar:
 *
 *   L = 206,84 − 60 · (sílabas/palabra) − 1,02 · (palabras/frase)
 *
 * La versión que más circula resta 1,02 por cada FRASE CADA 100 PALABRAS. Es
 * una errata conocida (el signo queda al revés): con ella, acortar oraciones
 * baja el índice y un informe del Banco Central sale "bastante fácil" (70,5 en
 * el IPN de noviembre 2026), así que ALTO EN JERGA no aparecería casi nunca.
 * Gemelo exacto de `fernandez_huerta` en `pipelines/_common/legibilidad.py`.
 */
export function fernandezHuerta(silabasPorPalabra: number, palabrasPorFrase: number): number {
  return 206.84 - 60 * silabasPorPalabra - 1.02 * palabrasPorFrase;
}

/** Fernández-Huerta corregido, recortado a 0–100: "−12 / 100" no comunica nada. */
export function legibilidad(texto: string): Legibilidad {
  const ws = palabras(texto);
  const fs = frases(texto);

  if (ws.length === 0 || fs.length === 0) {
    return {
      indice: 0, nivel: 'sin texto', palabras: 0, frases: 0,
      silabas: 0, silabasPorPalabra: 0, palabrasPorFrase: 0,
    };
  }

  const silabas = ws.reduce((acc, w) => acc + contarSilabas(w), 0);
  const silabasPorPalabra = silabas / ws.length;
  const palabrasPorFrase = ws.length / fs.length;
  const crudo = fernandezHuerta(silabasPorPalabra, palabrasPorFrase);
  const indice = Math.round(Math.min(100, Math.max(0, crudo)));

  return {
    indice,
    nivel: nivelDeLegibilidad(indice),
    palabras: ws.length,
    frases: fs.length,
    silabas,
    silabasPorPalabra: Number(silabasPorPalabra.toFixed(3)),
    palabrasPorFrase: Number(palabrasPorFrase.toFixed(2)),
  };
}

/** Escala de Fernández-Huerta, con los nombres que usa la bibliografía. */
export function nivelDeLegibilidad(indice: number): string {
  if (indice >= 90) return 'muy fácil';
  if (indice >= 80) return 'fácil';
  if (indice >= 70) return 'bastante fácil';
  if (indice >= 60) return 'normal';
  if (indice >= 50) return 'bastante difícil';
  if (indice >= 30) return 'difícil';
  return 'muy difícil';
}

export interface Siglas {
  /** Toda sigla detectada, con su frecuencia. */
  encontradas: Array<{ sigla: string; veces: number; definida: boolean }>;
  /** Cuántas aparecen sin definición en el texto. Va a la etiqueta. */
  sinDefinir: number;
  total: number;
}

/**
 * Palabras de función que en un título en mayúsculas se ven como siglas de dos
 * o tres letras. "INFORME DE EJECUCIÓN" no aporta tres siglas sin definir.
 */
const NO_SIGLAS = new Set([
  'DE', 'DEL', 'LA', 'EL', 'LOS', 'LAS', 'UN', 'UNA', 'UNOS', 'UNAS',
  'EN', 'POR', 'PARA', 'CON', 'SIN', 'SOBRE', 'ENTRE', 'DESDE', 'HASTA',
  'AL', 'SE', 'SU', 'SUS', 'ES', 'SON', 'NO', 'NI', 'QUE', 'ANEXO', 'TOTAL',
]);

/** Mínimo de palabras en mayúscula seguidas para considerarlo un título. */
const LARGO_TITULO = 3;

/**
 * Rangos del texto ocupados por títulos en mayúsculas.
 *
 * Un PDF oficial está lleno de encabezados como "INFORME DE EJECUCIÓN
 * PRESUPUESTARIA": sin esto, cada palabra del título cuenta como una sigla sin
 * definir e infla la cifra que se muestra en la Etiqueta Nutricional.
 *
 * Se exige que sean varias palabras seguidas para no descartar una sigla
 * legítima suelta en medio de una frase ("La SUBDERE informó").
 */
function rangosDeTitulo(texto: string): Array<[number, number]> {
  const rangos: Array<[number, number]> = [];
  // Palabras en mayúscula separadas por espacios, comas, guiones o NÚMEROS: un
  // encabezado real es "CAPÍTULO 1 - ANTECEDENTES GENERALES", y si el dígito
  // cortara la secuencia quedarían dos palabras sueltas contadas como siglas.
  // Si aparece una minúscula o un punto, el título terminó.
  const patron = /\b[A-ZÁÉÍÓÚÑ]{2,}[0-9]*\b(?:[ \t,\-–0-9]+\b[A-ZÁÉÍÓÚÑ]{2,}[0-9]*\b)+/g;
  for (const m of texto.matchAll(patron)) {
    const palabrasDelTitulo = m[0].split(/[ \t,\-–0-9]+/).filter(Boolean);
    if (palabrasDelTitulo.length >= LARGO_TITULO) {
      rangos.push([m.index, m.index + m[0].length]);
    }
  }
  return rangos;
}

/**
 * Detecta siglas y decide si el texto las define.
 *
 * Se considera definida si aparece junto a su expansión en cualquiera de las
 * dos convenciones editoriales: "Dirección de Presupuestos (DIPRES)" o
 * "DIPRES (Dirección de Presupuestos)".
 *
 * Una sigla conocida (IPC, PIB, IVA) también cuenta si el documento no la
 * define: la guía mide lo que el documento explica, no lo que el lector
 * probablemente sabe.
 *
 * Es una heurística, y lo dice: sirve para poner un número comparable en la
 * etiqueta, no para auditar el glosario de un documento.
 */
export function detectarSiglas(texto: string): Siglas {
  const titulos = rangosDeTitulo(texto);
  const enTitulo = (i: number) => titulos.some(([a, b]) => i >= a && i < b);

  const conteo = new Map<string, number>();
  // 2 a 6 mayúsculas seguidas (la regla de la guía), con dígitos opcionales:
  // "NOVIEMBRE" suelto en un encabezado es una palabra, no una sigla.
  // Las cifras pegadas no son parte de la sigla: "UF6.000" es la UF.
  for (const m of texto.matchAll(/\b([A-ZÁÉÍÓÚÑ]{2,6})(?![A-Za-zÁÉÍÓÚÑáéíóúñ])/g)) {
    const s = m[1]!;
    if (/^[IVXLCDM]+$/.test(s)) continue; // III, XIV: numeración, no sigla
    if (NO_SIGLAS.has(s)) continue; // DE, LA, POR… en un título
    // Una sigla no lleva tilde: "EJECUCIÓN" es una palabra en versalita.
    if (/[ÁÉÍÓÚ]/.test(s)) continue;
    if (enTitulo(m.index)) continue; // palabra de un encabezado en mayúsculas
    conteo.set(s, (conteo.get(s) ?? 0) + 1);
  }

  const encontradas = [...conteo.entries()].map(([sigla, veces]) => {
    const esc = sigla.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const definida =
      // "… palabras (SIGLA)"
      new RegExp(`\\p{L}[\\p{L}\\s,'’-]{3,}\\(\\s*${esc}\\s*\\)`, 'u').test(texto) ||
      // "SIGLA (palabras)"
      new RegExp(`\\b${esc}\\s*\\(\\s*\\p{Lu}?[\\p{L}\\s,'’-]{3,}\\)`, 'u').test(texto);
    return { sigla, veces, definida };
  });

  encontradas.sort((a, b) => b.veces - a.veces || a.sigla.localeCompare(b.sigla));

  return {
    encontradas,
    sinDefinir: encontradas.filter((s) => !s.definida).length,
    total: encontradas.length,
  };
}

/**
 * Minutos de lectura. 200 palabras/minuto es el promedio para prosa en
 * español; un documento oficial se lee más lento, pero la etiqueta compara
 * original contra digerido, así que la constante debe ser LA MISMA en los dos
 * lados o la comparación no significa nada.
 */
export const PALABRAS_POR_MINUTO = 200;

export function tiempoLectura(texto: string | number): number {
  const n = typeof texto === 'number' ? texto : palabras(texto).length;
  return Math.max(1, Math.round(n / PALABRAS_POR_MINUTO));
}
