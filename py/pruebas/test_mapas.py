"""Pruebas de los mapas (`py/montaje/mapas.py`): dónde entra la cadena (`cruce`), el tiempo por mapa y el empuje.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import mapas as M  # noqa: E402

H, W, FPS = 120, 200, 30.0


def escena(k: int) -> np.ndarray:
    """Mitad oscura, mitad clara, una franja de color arriba, y un cuadrado que camina por lo oscuro."""
    img = np.full((H, W, 3), 40, np.uint8)
    img[:, W // 2:] = 210
    img[:20, : W // 2] = (160, 30, 30)
    x = 10 + k % 60
    img[70:95, x: x + 20] = 120
    return img


def correr(cadena, desde: int, hasta: int, de=escena) -> list[np.ndarray]:
    pasos, captura, semilla = A.preparar(cadena)
    ctx = A.Contexto(semilla, FPS, H, W)
    sale = []
    for k in range(desde, hasta):
        ctx.k, ctx.t = k, k / FPS
        sale.append(A.procesar_cuadro(de(k), pasos, captura, ctx))
    return sale


def cambio(donde: str, **p) -> np.ndarray:
    """Cuánto cambió cada punto cuando la cadena (todo blanco) entra sólo en una parte."""
    blanco = {"aparato": "oscilador", "cantidad": 0.5, "avance": 0.0, "fase": 0.0, "y": 0.0, "giro": 0.0, "mezcla": 1.0}
    cadena = [blanco, {"aparato": "pliegue", "dobleces": 0.0, "corrimiento": 0.5}, {"aparato": "cruce", "donde": donde, "suave": 0.1, **p}]
    return np.abs(correr(cadena, 0, 20)[-1].astype(float) - escena(19).astype(float)).max(axis=2)


@pytest.mark.parametrize("donde, entra, no_entra", [
    ("claro", (slice(40, 60), slice(150, 190)), (slice(40, 60), slice(10, 60))),
    ("oscuro", (slice(40, 60), slice(10, 60)), (slice(40, 60), slice(150, 190))),
    ("color", (slice(4, 14), slice(10, 70)), (slice(40, 60), slice(10, 190))),
    ("borde", (slice(40, 60), slice(98, 102)), (slice(40, 60), slice(150, 190))),
    ("movimiento", (slice(75, 90), slice(28, 50)), (slice(40, 60), slice(10, 190))),
])
def test_la_cadena_entra_solo_donde_dice_el_mapa(donde, entra, no_entra):
    d = cambio(donde, umbral=0.3 if donde != "movimiento" else 0.4)
    assert d[no_entra].max() <= 2, donde
    assert d[entra].max() > 20, donde
    otra = cambio(donde, umbral=0.3 if donde != "movimiento" else 0.4, al_reves=True)
    assert otra[no_entra].max() > 20, donde


def test_sin_donde_la_barra_es_la_de_siempre():
    cadena = [{"aparato": "tinte", "modo": "tintado", "tinta": "azul", "fuerza": 1.0}, {"aparato": "cruce", "cantidad": 0.5}]
    dicho = [{**cadena[0]}, {**cadena[1], "donde": "todo", "umbral": 0.9, "suave": 0.9}]
    assert np.array_equal(correr(cadena, 0, 1)[0], correr(dicho, 0, 1)[0])


def numerado(k: int) -> np.ndarray:
    """Un cuadro liso cuyo gris dice qué cuadro es."""
    return np.full((H, W, 3), 2 * k, np.uint8)


def test_cada_punto_muestra_su_instante():
    sale = correr([{"aparato": "tiempo", "mapa": "lado", "atras": 1.0}], 0, 61, numerado)[-1][H // 2, :, 0] / 2
    assert sale[0] == 60 and abs(sale[-1] - 30) <= 1                     # a la izquierda, ahora; a la derecha, hace un segundo
    assert np.all(np.diff(sale) <= 0) and len(set(sale)) == 31
    en_tres = correr([{"aparato": "tiempo", "mapa": "lado", "atras": 1.0, "escalones": 2}], 0, 61, numerado)[-1][H // 2, :, 0] / 2
    assert sorted(set(en_tres)) == [30, 45, 60]


def test_lo_claro_llega_tarde_y_lo_oscuro_no():
    def con_numero(k):   # la mitad clara y la oscura, cada una con un poco del número del cuadro
        img = np.full((H, W, 3), k // 2, np.uint8)
        img[:, W // 2:] = 200 + k // 2
        return img
    sale = correr([{"aparato": "tiempo", "mapa": "claro", "atras": 1.0, "suave": 0.0}], 0, 61, con_numero)[-1]
    assert sale[60, 10, 0] >= 28 and sale[60, W - 10, 0] <= 200 + 17


def test_antes_de_tener_pasado_no_inventa():
    assert np.array_equal(correr([{"aparato": "tiempo", "mapa": "lado", "atras": 2.0}], 0, 1)[0], escena(0))


@pytest.mark.parametrize("cadena", [
    [{"aparato": "tiempo", "mapa": "centro", "atras": 1.3, "clavijas": {"atras": {"rapido": 0.3}}}],
    [{"aparato": "colorizador"}, {"aparato": "cruce", "donde": "movimiento", "umbral": 0.3}],
    [{"aparato": "tiempo", "mapa": "claro", "atras": 0.4}, {"aparato": "tiempo", "mapa": "lado", "atras": 0.5}],
])
def test_los_pedazos_no_dejan_costura(cadena):
    pasos, _, _ = A.preparar(cadena)
    cal = A.calentar(pasos, FPS)
    assert 0 < cal <= A.CALENTAR_MAX
    assert np.array_equal(correr(cadena, 0, 140)[-1], correr(cadena, 139 - cal, 140)[-1])


def test_el_vidrio_repite_en_cada_canal_y_no_mueve_el_centro():
    ctx = A.Contexto(1, FPS, H, W)
    rampa = np.repeat(np.repeat(np.linspace(0, 1, W, dtype=np.float32)[None, :, None], H, axis=0), 3, axis=2)
    p = {**M.POR_DEFECTO["desplazar"], "cantidad": 6.0, "avance": 0.0, "fuerza": 0.6}
    d = M.desplazar(rampa, p, ctx)[H // 2, :, 0] - rampa[H // 2, :, 0]
    canal = W * H / W / 6      # cada canal mide un sexto del alto: 20 puntos
    centros = [int(canal * (n + 0.5)) for n in range(2, 8)]
    assert np.abs(d[centros]).max() < 0.06
    assert np.abs(d).max() > 0.1
    assert np.array_equal(M.desplazar(rampa, {**p, "fuerza": 0.0}, ctx), rampa)


@pytest.mark.parametrize("mapa", M.MAPAS_DE_EMPUJE)
def test_empujar_no_deja_negro_en_los_bordes(mapa):
    ctx = A.Contexto(1, FPS, H, W)
    gris = np.full((H, W, 3), 0.6, np.float32)
    x = M.desplazar(gris, {**M.POR_DEFECTO["desplazar"], "mapa": mapa, "fuerza": 1.0}, ctx)
    assert x.min() > 0.35 and x.max() <= 1 and x.dtype == np.float32
