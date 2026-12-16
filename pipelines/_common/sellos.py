"""Sellos negros: qué tan pesado viene el documento.

Se calculan solos, en el pipeline, para que no dependan del criterio de quien
escribe (Guía del nuevo Digerido, "Sellos y etiqueta final"). Cada sello tiene
una medición, un umbral y la etapa del recorrido en que cae.

Los umbrales son la propuesta inicial de la guía, para calibrar con los primeros
documentos. Cambiarlos es una decisión editorial: se cambian acá y en ningún
otro lugar, y el front los lee desde ``medicion.json``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .legibilidad import detectar_siglas, legibilidad, palabras, tiempo_lectura

# ── Umbrales ────────────────────────────────────────────────────────────────
UMBRAL_SIGLAS = 10  # siglas distintas sin definir: 10 o más
UMBRAL_LEGIBILIDAD = 50  # Fernández-Huerta corregido: menos de 50
UMBRAL_MINUTOS = 45  # minutos de lectura del original: más de 45
UMBRAL_REMISIONES = 10  # referencias a otras normas: 10 o más

# Referencias a otras normas. No cuentan las remisiones internas ("ver gráfico
# 3", "Capítulo II"): esas no obligan al lector a abrir otro documento.
_REMISION = re.compile(
    # Ley con número: Ley N° 21.719, Ley 20.255.
    r"\bLey(?:es)?[ \t]+(?:N[°º.o][ \t]*)?\d[\d.]*"
    # Ley con nombre: Ley de Reconstrucción. Mayúscula obligatoria: la "ley del
    # mineral" de una minera no es una norma.
    r"|\bLey[ \t]+(?:de|del|sobre)[ \t]+[A-ZÁÉÍÓÚ]\w+"
    r"|\b(?i:art(?:[íi]culo|s?\.))[ \t]*\d+"  # artículo 4, art. 4
    r"|\b(?i:decreto(?:[ \t]+supremo|[ \t]+con[ \t]+fuerza[ \t]+de[ \t]+ley)?)[ \t]+N[°º.o]"
    r"|\bD\.?[ \t]?F\.?[ \t]?L\.?[ \t]+N?[°º]?[ \t]*\d"  # DFL N° 1
    r"|\bD\.[ \t]?S\.[ \t]+N?[°º]?[ \t]*\d"  # D.S. N° 4
)


def contar_remisiones(texto: str) -> list[str]:
    """Cada remisión a una norma externa, tal como aparece en el texto."""
    return [m.group(0) for m in _REMISION.finditer(texto)]


@dataclass(frozen=True)
class Sello:
    id: str
    texto: str
    valor: float
    umbral: float
    activo: bool
    cae_en: str
    detalle: str

    def como_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "texto": self.texto,
            "valor": self.valor,
            "umbral": self.umbral,
            "activo": self.activo,
            "caeEn": self.cae_en,
            "detalle": self.detalle,
        }


def medir_sellos(
    *, texto_completo: str, texto_cuerpo: str, texto_prosa: str | None = None
) -> dict[str, object]:
    """Mide los cuatro sellos.

    ``texto_completo``: todo el documento, para minutos y remisiones.
    ``texto_cuerpo``: solo la prosa del cuerpo, sin testimonios, títulos ni
    rótulos de gráficos, para la legibilidad. Medirla con los rótulos dentro
    sube el índice de forma artificial: "Niveles de venta" es una "frase" de
    tres palabras.
    ``texto_prosa``: todo lo que se lee como texto corrido (cuerpo, testimonios,
    notas), sin títulos en mayúsculas, para las siglas. Un título de gráfico
    partido en dos líneas ("A DOCE / MESES") deja palabras sueltas que parecen
    siglas. Si no se entrega, se usa el texto completo.
    """
    n_palabras = len(palabras(texto_completo))
    minutos = tiempo_lectura(n_palabras)
    leg = legibilidad(texto_cuerpo)
    siglas = detectar_siglas(texto_prosa if texto_prosa is not None else texto_completo)
    sin_definir = [s for s in siglas.encontradas if not s["definida"]]
    remisiones = contar_remisiones(texto_completo)

    sellos = [
        Sello(
            id="siglas",
            texto="ALTO EN SIGLAS",
            valor=siglas.sin_definir,
            umbral=UMBRAL_SIGLAS,
            activo=siglas.sin_definir >= UMBRAL_SIGLAS,
            cae_en="picar",
            detalle=f"{siglas.sin_definir} siglas sin definir",
        ),
        Sello(
            id="jerga",
            texto="ALTO EN JERGA",
            valor=leg.indice,
            umbral=UMBRAL_LEGIBILIDAD,
            activo=leg.indice < UMBRAL_LEGIBILIDAD,
            cae_en="cocinar",
            detalle=f"legibilidad {leg.indice} de 100",
        ),
        Sello(
            id="paginas",
            texto="ALTO EN PÁGINAS",
            valor=minutos,
            umbral=UMBRAL_MINUTOS,
            activo=minutos > UMBRAL_MINUTOS,
            cae_en="etiqueta",
            detalle=f"{minutos} minutos de lectura",
        ),
        Sello(
            id="remisiones",
            texto="ALTO EN REMISIONES",
            valor=len(remisiones),
            umbral=UMBRAL_REMISIONES,
            activo=len(remisiones) >= UMBRAL_REMISIONES,
            cae_en="cocinar",
            detalle=f"{len(remisiones)} remisiones a otras normas",
        ),
    ]

    return {
        "sellos": [s.como_dict() for s in sellos],
        "palabrasOriginal": n_palabras,
        "minutosOriginal": minutos,
        "legibilidadOriginal": leg.indice,
        "legibilidad": leg.como_dict(),
        "siglasSinDefinir": [
            {"sigla": s["sigla"], "veces": s["veces"]} for s in sin_definir
        ],
        "remisiones": remisiones,
    }
