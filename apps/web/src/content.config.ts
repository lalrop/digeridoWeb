/**
 * Esquemas de contenido: el formato "Del crudo al plato".
 *
 * El frontmatter es un contrato. Cada artículo sigue UNA pregunta de una
 * persona y termina respondiéndola en una frase: sin `pregunta` o sin
 * `respuesta`, el build falla (Guía del nuevo Digerido, "Notas técnicas").
 *
 * Lo que escribe una persona va en el frontmatter. Lo que se mide va en
 * `medicion.json`, que escribe el pipeline (paso 30) junto al MDX. Las dos
 * colecciones se cruzan en `src/lib/digestiones.ts`, y el build falla si falta
 * la medición o si un término del frontmatter no tiene su caja en la página.
 */
import { glob } from 'astro/loaders';
import { defineCollection, z } from 'astro:content';

import { incluirEjemplos } from './lib/entorno';
import { ETAPAS } from './lib/etapas';

/** Temas del portal. Cerrado a propósito: un tema nuevo es una decisión editorial. */
const TEMAS = [
  'presupuesto', 'economia', 'salud', 'educacion',
  'medioambiente', 'legislativo', 'compras-publicas', 'territorio',
] as const;


/**
 * El documento original.
 *
 * `sha256` es trazabilidad: un organismo puede reemplazar un PDF sin aviso, y el
 * pipeline se detiene si el archivo ya no es el citado.
 */
const fuente = z
  .object({
    titulo: z.string().min(1),
    /**
     * El nombre completo del documento, sin fecha ni edición, y su sigla. El
     * primer párrafo bajo el título los nombra así: «Nombre (SIGLA)». Es la
     * única sigla del artículo, y queda definida al usarla.
     */
    nombre: z.string().min(3),
    sigla: z
      .string()
      .regex(/^[A-ZÁÉÍÓÚÑ0-9-]{2,10}$/, 'la sigla va en mayúsculas, sin puntos ni espacios'),
    organismo: z.string().min(1),
    url: z.url(),
    fechaPublicacion: z.coerce.date(),
    fechaDescarga: z.coerce.date(),
    sha256: z
      .string()
      .regex(/^[a-f0-9]{64}$/, 'sha256 debe ser 64 caracteres hexadecimales en minúscula'),
    paginas: z.number().int().positive(),
    formato: z.enum(['pdf', 'xlsx', 'csv', 'api', 'html']),
    /**
     * Páginas del PDF antes de la p. 1 del informe impreso. El texto cita las
     * páginas del informe (las que ve el lector) y los enlaces suman esto.
     */
    desfasePaginas: z.number().int().nonnegative().default(0),
  })
  .superRefine((f, ctx) => {
    if (f.fechaDescarga < f.fechaPublicacion) {
      ctx.addIssue({
        code: 'custom',
        path: ['fechaDescarga'],
        message: 'fechaDescarga es anterior a fechaPublicacion: ¿fecha copiada del documento anterior?',
      });
    }
  });

const dataset = z.object({
  nombre: z.string().min(1),
  /** Ruta relativa dentro de public/data/. La produce el pipeline. */
  archivo: z.string().min(1),
  licencia: z.string().default('CC BY 4.0'),
  descripcion: z.string().optional(),
});

const analogia = z.object({
  termino: z.string().min(1),
  /** Primero la explicación literal, en una oración. La analogía nunca la reemplaza. */
  explicacion: z.string().min(1),
  /** Cocina chilena de todos los días: la feria, la once, el completo… */
  cocina: z.string().min(1),
  /** Si se rompe en un punto que importa, se dice en media oración. */
  seRompe: z.string().optional(),
});

/** Una oración: un solo punto final (o ninguno). */
const unaFrase = (texto: string) => (texto.match(/[.!?](\s|$)/g) ?? []).length <= 1;

const digestiones = defineCollection({
  loader: glob({
    base: './src/content/digestiones',
    // Las carpetas `ejemplo-*` son andamiaje: fuera del loader, no solo de las
    // rutas, para que sus islas no terminen en el bundle.
    pattern: incluirEjemplos ? '**/index.{md,mdx}' : ['**/index.{md,mdx}', '!ejemplo-*/**'],
    generateId: ({ entry }) => entry.replace(/\/index\.mdx?$/, ''),
  }),

  schema: z.object({
    /** La pregunta de una persona, en palabras de la calle. Es el título. */
    pregunta: z
      .string()
      .min(10)
      .max(90)
      .refine((p) => /^¿.+\?$/.test(p), 'la pregunta va entre ¿ y ?'),

    /** El plato servido: la respuesta en UNA frase. */
    respuesta: z
      .string()
      .min(20)
      .max(220)
      .refine(unaFrase, 'la respuesta es UNA frase: encontré más de un punto final'),

    fecha: z.coerce.date(),
    actualizado: z.coerce.date().optional(),
    autores: z.array(z.string()).default(['digerido']),
    temas: z.array(z.enum(TEMAS)).min(1),

    fuente,

    /** La página que se muestra en El crudo y los términos que se subrayan. */
    crudo: z.object({
      pagina: z.number().int().positive(),
      terminos: z.array(z.string().min(2)).min(1).max(6),
    }),

    /** Los trozos que sirven para la pregunta y los ingredientes que se pican. */
    picar: z.object({
      parrafos: z
        .array(
          z.object({
            pagina: z.number().int().positive(),
            /** Primeras palabras del párrafo, tal cual en el PDF. */
            inicio: z.string().min(5),
            /** Últimas palabras del párrafo, tal cual en el PDF. */
            fin: z.string().min(5),
          }),
        )
        .min(1)
        .max(6),
      ingredientes: z.array(z.string().min(2)).min(1).max(8),
    }),

    /** Entre dos y cuatro por artículo (Guía, "Analogías de cocina"). */
    analogias: z.array(analogia).min(2).max(4),

    datasets: z.array(dataset).default([]),

    destacada: z.boolean().default(false),
    estado: z.enum(['borrador', 'publicada', 'archivada']).default('borrador'),

    /** Qué NO dice este artículo. Obligatorio antes de publicar. */
    limitaciones: z.array(z.string()).default([]),

    /** Log público de correcciones, con fecha. */
    correcciones: z
      .array(z.object({ fecha: z.coerce.date(), descripcion: z.string().min(1) }))
      .default([]),
  }).superRefine((d, ctx) => {
    if (d.actualizado && d.actualizado < d.fecha) {
      ctx.addIssue({ code: 'custom', path: ['actualizado'], message: 'actualizado es anterior a fecha' });
    }
    if (d.estado === 'publicada' && d.limitaciones.length === 0) {
      ctx.addIssue({
        code: 'custom',
        path: ['limitaciones'],
        message: 'una pieza publicada declara sus limitaciones; si no hay, dilo en una entrada',
      });
    }
  }),
});

/** Una caja en fracciones de la página: [x, y, ancho, alto], de 0 a 1. */
const caja = z.tuple([z.number(), z.number(), z.number(), z.number()]);

/**
 * Lo que midió el pipeline. Lo escribe `30_publicar.py`; nadie lo edita a mano.
 */
const imagen = z.object({ src: z.string(), ancho: z.number(), alto: z.number() });

const mediciones = defineCollection({
  loader: glob({
    base: './src/content/digestiones',
    pattern: '**/medicion.json',
    generateId: ({ entry }) => entry.replace(/\/medicion\.json$/, ''),
  }),
  schema: z.object({
    sha256: z.string().regex(/^[a-f0-9]{64}$/),
    sellos: z
      .array(
        z.object({
          id: z.enum(['siglas', 'jerga', 'paginas', 'remisiones']),
          texto: z.string(),
          valor: z.number(),
          umbral: z.number(),
          activo: z.boolean(),
          caeEn: z.enum(ETAPAS),
          detalle: z.string(),
        }),
      )
      .length(4),
    paginasOriginal: z.number().int().positive(),
    palabrasOriginal: z.number().int().positive(),
    minutosOriginal: z.number().int().positive(),
    legibilidadOriginal: z.number().min(0).max(100),
    /** El detalle de la legibilidad del original: lo que se midió, para auditarlo. */
    legibilidad: z.object({
      indice: z.number(),
      nivel: z.string(),
      palabras: z.number().int(),
      frases: z.number().int(),
      silabas: z.number().int(),
      silabasPorPalabra: z.number(),
      palabrasPorFrase: z.number(),
    }),
    siglasSinDefinir: z.array(z.object({ sigla: z.string(), veces: z.number() })),
    remisiones: z.array(z.string()),
    paginas: z.record(z.string(), imagen),
    /** La página del crudo chica y desenfocada, para el fondo de La pregunta. */
    fondo: imagen,
    crudo: z.object({
      pagina: z.number(),
      terminos: z.array(z.object({ texto: z.string(), cajas: z.array(caja).min(1) })),
    }),
    picar: z.array(z.object({ pagina: z.number(), caja })),
    /** Series de los gráficos, por nombre. Cada artículo decide cuáles usa. */
    graficos: z.record(
      z.string(),
      z.array(z.record(z.string(), z.union([z.string(), z.number()]))),
    ),
  }),
});

export const collections = { digestiones, mediciones };
export { TEMAS };
