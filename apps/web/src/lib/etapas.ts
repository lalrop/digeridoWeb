/** Las seis etapas del recorrido "del crudo al plato", siempre en este orden. */
export const ETAPAS = ['pregunta', 'crudo', 'picar', 'cocinar', 'emplatar', 'etiqueta'] as const;

export type Etapa = (typeof ETAPAS)[number];

/** Rótulos del termómetro de cocción. */
export const NOMBRE_ETAPA: Record<Etapa, string> = {
  pregunta: 'La pregunta',
  crudo: 'El crudo',
  picar: 'Picar',
  cocinar: 'Cocinar',
  emplatar: 'Emplatar',
  etiqueta: 'La etiqueta',
};
