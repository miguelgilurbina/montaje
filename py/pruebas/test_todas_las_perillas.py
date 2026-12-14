"""Todas las perillas de todos los aparatos, conectadas: ninguna tumba al motor ni deja costura.

Cada aparato nuevo entra solo en esta prueba. Si una de sus perillas no puede moverse sola (con ella cuenta el tiempo, o
arma algo que tiene que durar), va en `clavijas.DE_RITMO`.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import clavijas as C  # noqa: E402

A._imagen()
H, W, FPS = 108, 160, 24.0
MUSICA = {"beats": [0.5 * k for k in range(40)], "primeros_tiempos": [2.0 * k for k in range(10)], "energia": [0.5] * 40, "bpm": 120.0}
CONECTABLES = {n: [k for k, v in A.POR_DEFECTO[n].items() if (r := A.RANGOS.get(n, {}).get(k)) and not isinstance(r[0], str) and k not in C.DE_RITMO]
               for n in A.APARATOS}


def cuadro(k: int) -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W]
    img = np.stack([60 + 120 * np.exp(-((xx - 40 - 2 * (k % 40)) ** 2 + (yy - 50) ** 2) / 500), 40 + 100 * yy / H, 160 - 100 * xx / W], axis=-1)
    return np.clip(img, 0, 255).astype(np.uint8)


def correr(pasos, captura, semilla, desde: int, hasta: int) -> np.ndarray:
    ctx = A.Contexto(semilla, FPS, H, W)
    ctx.musica, ctx.fin = MUSICA, 20.0
    ctx.sonido = {"paso": 0.01, **{b: 0.5 + 0.5 * np.sin(np.arange(2000) / (20 + 7 * n)) for n, b in enumerate(C.BANDAS)}}
    for k in range(desde, hasta):
        ctx.k, ctx.t = k, k / FPS
        sale = A.procesar_cuadro(cuadro(k), pasos, captura, ctx)
    return sale.astype(int)


@pytest.mark.parametrize("nombre", [n for n in A.APARATOS if CONECTABLES[n]])
def test_se_puede_conectar_cada_perilla(nombre):
    aparato = {"aparato": nombre, "clavijas": {k: {"azar(0.4)": 0.9, "bajo": 0.4} for k in CONECTABLES[nombre]}}
    if nombre == "realimentacion":     # mezcla × contraste tiene su propio tope
        aparato.update(mezcla=0.3, contraste=1.0)
        aparato["clavijas"] |= {"mezcla": {"azar(0.4)": 0.6}, "contraste": {"azar(0.4)": 0.4}}
    assert A.errores([aparato]) == [], nombre
    pasos, captura, semilla = A.preparar([aparato])
    cal = A.calentar(pasos, FPS)
    hasta = 70 + cal
    entero, pedazo = correr(pasos, captura, semilla, 0, hasta), correr(pasos, captura, semilla, hasta - 1 - cal, hasta)
    d = np.abs(entero - pedazo)
    assert d.mean() < 1.0, f"{nombre}: con las perillas moviéndose, un pedazo no empalma ({d.mean():.2f})"
