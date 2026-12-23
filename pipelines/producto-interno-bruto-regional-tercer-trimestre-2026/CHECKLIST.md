# Checklist — Producto Interno Bruto Regional, tercer trimestre 2026

## Antes de escribir

- [ ] La pregunta es una sola, de una persona cualquiera, y cabe en 90 caracteres.
- [ ] La respuesta cabe en una frase sin siglas.

## El texto

- [ ] Cada sección abre con su respuesta parcial.
- [ ] Párrafos de máximo tres frases; frases de menos de 25 palabras.
- [ ] El primer párrafo nombra el documento: «Nombre completo (SIGLA)», igual
      que `fuente.nombre` y `fuente.sigla`.
- [ ] Cifras a escala humana. Cero siglas, salvo la del documento. Tuteo.
- [ ] Toda cifra dura lleva su página con `<Pag n={…} />`.
- [ ] Entre dos y cuatro analogías: literal primero, cocina chilena después, y
      dónde se rompen.
- [ ] Cocinar tiene seis pasos o menos.

## Antes de publicar

- [ ] `fuente.url` apunta al PDF, no a la portada del organismo.
- [ ] `just -f pipelines/producto-interno-bruto-regional-tercer-trimestre-2026/justfile todo` corre limpio.
- [ ] La etiqueta del final no muestra sellos en la columna Digerido.
- [ ] Con movimiento reducido, las etapas se leen apiladas y los sellos
      aparecen sobre la etiqueta, y tachados en su columna Original.
- [ ] En el celular, cada visual aparece entre los párrafos de su paso, el texto usa todo el ancho y no hay scroll hacia los lados.
- [ ] El tag del documento, bajo la pregunta, lleva a `/documentos/…/`. Si el PDF ya tiene otras digestiones, `fuente.titulo` es idéntico al de ellas.
- [ ] Hay al menos una limitación declarada.
