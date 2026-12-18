/**
 * El movimiento del recorrido "del crudo al plato", en un solo script.
 *
 * Sin este script, o con `prefers-reduced-motion`, el artículo se lee entero:
 * cada etapa es un bloque quieto, los visuales van sobre su texto y los sellos
 * quedan tachados en la etiqueta. Con él (`data-modo="vivo"`):
 *
 * - En escritorio, cada etapa pega su escena (sticky) y el texto pasa al lado;
 *   los visuales de cada `<Paso>` se mudan al panel pegado de su etapa y se
 *   muestran de a uno.
 * - En celular no se pega nada: cada visual se queda dentro de su paso, entre
 *   los párrafos, y se activa al llegar a él (y sigue activo después). Si la
 *   pantalla cambia de ancho, los visuales se mudan de vuelta.
 * - `.plato[data-etapa]` dice la etapa actual; el termómetro y los sellos la
 *   leen desde CSS.
 * - Cada sello cae cuando termina la etapa que lo resuelve, y vuelve a su
 *   lugar si el lector sube.
 * - Los números de la etiqueta cuentan hacia arriba la primera vez.
 *
 * No usa scrollama ni un motor de animación: un solo `scroll` con
 * `requestAnimationFrame` y transiciones CSS.
 */
import { ETAPAS } from '../../lib/etapas';

/** Línea de disparo: una etapa o paso se activa cuando su borde superior la cruza. */
const DISPARO = 0.55;

/** Bajo este ancho no hay panel pegado (el mismo corte que recorrido.css). */
const ANGOSTA = '(max-width: 59.99rem)';

const limitar = (v: number) => Math.min(1, Math.max(0, v));

export function iniciarRecorrido(elemento: HTMLElement | null): void {
  if (!elemento) return;
  const raiz: HTMLElement = elemento;
  const reducido = matchMedia('(prefers-reduced-motion: reduce)');
  if (reducido.matches) return;

  const etapas = [...raiz.querySelectorAll<HTMLElement>('[data-etapa-id]')];
  const sellos = [...raiz.querySelectorAll<HTMLElement>('.sello')];
  const angosta = matchMedia(ANGOSTA);

  // Cada visual, con su paso y el panel pegado de su etapa.
  const visuales: Array<{ visual: HTMLElement; paso: HTMLElement; panel: HTMLElement }> = [];
  for (const etapa of etapas) {
    // El panel puede ser la escena misma o un contenedor marcado dentro de ella.
    const marco = etapa.querySelector<HTMLElement>(':scope > .etapa__escena');
    const panel = marco?.querySelector<HTMLElement>('[data-panel]') ?? marco;
    const pasos = [...etapa.querySelectorAll<HTMLElement>(':scope > .etapa__texto > .paso')];
    if (import.meta.env.DEV && pasos.length > 6) {
      console.warn(`[recorrido] ${etapa.dataset.etapaId}: ${pasos.length} pasos; la guía fija 6.`);
    }
    pasos.forEach((paso, i) => {
      const visual = paso.querySelector<HTMLElement>(':scope > .paso__visual');
      if (visual && panel) {
        visual.dataset.paso = String(i);
        visuales.push({ visual, paso, panel });
      }
    });
  }

  // En escritorio, al panel pegado; en celular, dentro de su paso.
  function colocar() {
    for (const { visual, paso, panel } of visuales) {
      if (angosta.matches) {
        if (visual.parentElement !== paso) paso.prepend(visual);
      } else if (visual.parentElement !== panel) {
        panel.append(visual);
      }
    }
  }
  colocar();

  raiz.dataset.modo = 'vivo';

  let etapaActual = -1;
  let contado = false;
  let pendiente = false;

  function actualizar() {
    pendiente = false;
    const alto = innerHeight;
    const linea = alto * DISPARO;

    // Etapa activa: la última cuyo borde superior ya cruzó la línea.
    let indice = 0;
    etapas.forEach((e, i) => {
      if (e.getBoundingClientRect().top <= linea) indice = i;
    });
    const etapa = etapas[indice];
    if (!etapa) return;
    const caja = etapa.getBoundingClientRect();
    const progresoEtapa = limitar((linea - caja.top) / Math.max(caja.height, 1));

    // Paso activo dentro de la etapa, y su progreso 0–1 (para dibujar líneas
    // al ritmo del scroll).
    const pasos = [...etapa.querySelectorAll<HTMLElement>(':scope > .etapa__texto > .paso')];
    let paso = 0;
    let progresoPaso = 0;
    pasos.forEach((p, i) => {
      const r = p.getBoundingClientRect();
      if (r.top <= linea) {
        paso = i;
        progresoPaso = limitar((linea - r.top) / Math.max(r.height, 1));
      }
    });

    for (const e of etapas) e.classList.toggle('activa', e === etapa);
    // Entre los párrafos, los visuales de las etapas ya pasadas quedan
    // completos aunque el lector haya saltado (con el termómetro, por ejemplo).
    if (angosta.matches) {
      etapas.slice(0, indice).forEach((e) => {
        for (const v of e.querySelectorAll<HTMLElement>('.paso__visual')) v.classList.add('activo');
      });
    }
    etapa.dataset.paso = String(paso);
    etapa.style.setProperty('--progreso', progresoPaso.toFixed(3));
    // En el panel se ve solo el del paso actual; entre los párrafos, cada uno
    // se activa al llegar a él y sigue activo.
    for (const v of etapa.querySelectorAll<HTMLElement>('.paso__visual')) {
      const n = Number(v.dataset.paso);
      v.classList.toggle('activo', angosta.matches ? n <= paso : n === paso);
    }

    const id = ETAPAS[indice] ?? 'pregunta';
    if (indice !== etapaActual) {
      etapaActual = indice;
      raiz.dataset.etapa = id;
    }
    raiz.style.setProperty(
      '--coccion',
      ((indice + progresoEtapa) / ETAPAS.length).toFixed(3),
    );

    // Un sello cae cuando termina su etapa; el de la etiqueta, al llegar a ella.
    for (const s of sellos) {
      const cae = ETAPAS.indexOf(s.dataset.caeEn as (typeof ETAPAS)[number]);
      const ultima = cae === ETAPAS.length - 1;
      s.classList.toggle('caido', ultima ? indice >= cae : indice > cae);
    }

    if (id === 'etiqueta' && !contado) {
      contado = true;
      contar(raiz);
    }
  }

  const programar = () => {
    if (!pendiente) {
      pendiente = true;
      requestAnimationFrame(actualizar);
    }
  };
  addEventListener('scroll', programar, { passive: true });
  addEventListener('resize', programar);
  angosta.addEventListener('change', () => {
    colocar();
    programar();
  });
  actualizar();

  // Si el lector activa movimiento reducido con la página abierta, todo vuelve
  // a quedar quieto.
  reducido.addEventListener('change', () => {
    if (reducido.matches) location.reload();
  });
}

/** Los números de la etiqueta cuentan desde 0 hasta su valor. */
function contar(raiz: HTMLElement) {
  const cuentas = [...raiz.querySelectorAll<HTMLElement>('.cuenta[data-hasta]')];
  const inicio = performance.now();
  const duracion = 1100;
  const formato = new Intl.NumberFormat('es-CL');
  function cuadro(ahora: number) {
    const t = limitar((ahora - inicio) / duracion);
    const suave = 1 - (1 - t) ** 3;
    for (const c of cuentas) {
      c.textContent = formato.format(Math.round(Number(c.dataset.hasta) * suave));
    }
    if (t < 1) requestAnimationFrame(cuadro);
  }
  requestAnimationFrame(cuadro);
}
