#!/usr/bin/env python3
"""Paso 20 — validar.

Cruza lo extraído contra el texto del boletín. Si algo no cuadra, no se publica:

* las tablas de trimestres móviles (pp. 1 y 3) dicen lo mismo que el texto;
* ocupados más desocupados es la fuerza de trabajo (p. 1);
* las variaciones en porcentaje calzan con los niveles, y de ahí salen las
  cifras redondas del artículo: unos 176 mil más en la fuerza de trabajo y más
  de 143 mil desocupados más que hace un año.
"""

from __future__ import annotations

import json
from typing import Any

from pipelines._common.log import log

from .config import INTERMEDIO

# Lo que el boletín escribe con todas sus letras (pp. 1 a 3).
DESEMPLEO = {"total": 9.7, "mujeres": 10.2, "hombres": 9.2}
ALZA_12M = 1.3
INFORMAL = {"total": (22.6, 0.4), "mujeres": (24.4, 1.0), "hombres": (21.2, -0.2)}


def cargar(nombre: str) -> Any:
    return json.loads((INTERMEDIO / nombre).read_text(encoding="utf-8"))


def aumento(total: float, variacion: float) -> tuple[float, float]:
    """El aumento en personas que cabe en una variación redondeada a 0,1%."""
    lo, hi = (total - total / (1 + (variacion + d) / 100) for d in (-0.05, 0.05))
    return lo, hi


def aumentos(fila: dict[str, dict[str, Any]]) -> dict[str, tuple[float, float]]:
    ft, oc, de = fila["fuerzaDeTrabajo"], fila["ocupados"], fila["desocupados"]
    d_de = aumento(de["total"], de["variacion12m"])
    return {
        "desocupados": d_de,
        "fuerzaDeTrabajo": (oc["personas12m"] + d_de[0], oc["personas12m"] + d_de[1]),
        "fuerzaDeTrabajoSegunTasa": aumento(ft["total"], ft["variacion12m"]),
    }


def problemas() -> list[str]:
    p: list[str] = []
    sellos = cargar("sellos.json")
    if not any(s["activo"] for s in sellos["sellos"]):
        log.warning("ningún sello aparece: el documento no sería «difícil» según la guía")

    g = cargar("graficos.json")
    des, inf = g["desempleo-trimestres-moviles"], g["informalidad-trimestres-moviles"]
    for k, v in DESEMPLEO.items():
        if des[-1][k] != v:
            p.append(f"desempleo {k}: tabla {des[-1][k]}, texto {v}")
    if round(des[-1]["total"] - des[0]["total"], 1) != ALZA_12M:
        p.append("el alza en doce meses no es la del texto")
    if (des[-2]["total"], des[0]["total"]) != (10.0, 8.4):
        p.append("ago–oct debía ser 10,0 y sep–nov 2025, 8,4")
    for k, (nivel, cambio) in INFORMAL.items():
        if (inf[-1][k], round(inf[-1][k] - inf[0][k], 1)) != (nivel, cambio):
            p.append(f"informalidad {k}: la tabla no da {nivel} ni {cambio}")

    fila = {f["grupo"]: f for f in g["fila"]}
    ft, oc, de = fila["fuerzaDeTrabajo"], fila["ocupados"], fila["desocupados"]
    if oc["total"] + de["total"] != ft["total"]:
        p.append("ocupados más desocupados no da la fuerza de trabajo")
    base = oc["total"] - oc["personas12m"]
    if round(oc["personas12m"] / base * 100, 1) != oc["variacion12m"]:
        p.append("los 32.472 ocupados más no calzan con el 0,3%")

    a = aumentos(fila)
    lo, hi = a["fuerzaDeTrabajo"]
    lo2, hi2 = a["fuerzaDeTrabajoSegunTasa"]
    if max(lo, lo2) > min(hi, hi2):
        p.append("el aumento de la fuerza de trabajo no calza con el 1,7%")
    if not (lo >= 175_500 and hi < 176_500):
        p.append(f"el artículo dice «unos 176 mil» y da entre {lo:.0f} y {hi:.0f}")
    if a["desocupados"][0] < 143_000:
        p.append(f"el artículo dice «más de 143 mil» y da desde {a['desocupados'][0]:.0f}")

    sectores = {s["sector"]: s["variacion12m"] for s in g["sectores"]}
    if sum(v > 0 for v in sectores.values()) != 4 or min(sectores.values()) != -11.7:
        p.append("el texto nombra cuatro sectores que suben y otras actividades como la mayor baja")
    return p


def main() -> int:
    encontrados = problemas()
    for x in encontrados:
        log.error(x)
    if encontrados:
        return 1
    a = aumentos({f["grupo"]: f for f in cargar("graficos.json")["fila"]})
    for k, (lo, hi) in a.items():
        log.info("%-26s entre %.0f y %.0f personas", k, lo, hi)
    log.info("todo cuadra con el texto del boletín")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
