"""Los mapas: la imagen decide dónde, cuándo y hacia qué lado pasa algo (aparatos de imagen de la mesa).

Es K17 y K25 de PROPUESTAS.md, el tercer paso del sintetizador que pidió Miguel el 2026-12-14. Una clavija mueve una
perilla entera, igual en todo el cuadro. Un mapa es una imagen de grises que dice, punto por punto, cuánto: eso es lo
que separa a un sintetizador de un filtro.

Rehacer cada aparato para que cada perilla acepte un mapa sería rehacer la mesa. Aquí el mapa actúa al final, sobre lo
que sale de la cadena, y así sirve para todos los aparatos a la vez:

- **dónde**: la barra `cruce` (`consola.py`) toma un mapa con `donde`: lo que hizo la cadena entra sólo en lo claro, en
  lo oscuro, en lo que tiene color, en lo que se mueve o en los bordes de la imagen que entró.
- **cuándo**: `tiempo`. Cada punto muestra un instante distinto del video, según un mapa: lo claro llega tarde, o el
  centro va adelante y los bordes atrás. Es el barrido temporal de siempre, pero con cualquier forma.
- **hacia dónde**: `desplazar`. El mapa empuja los puntos: la luz de la propia imagen, unas nubes (el agua, el calor) o
  un vidrio acanalado, que es una fila de lentes.
"""

from __future__ import annotations

import math

import numpy as np

from . import analogo as A
from .osciladores import _nubes, _plano, _suavizar

LUMA = np.array([0.299, 0.587, 0.114], np.float32)
DONDE = ("todo", "claro", "oscuro", "color", "movimiento", "borde")
MAPAS_DE_TIEMPO = ("claro", "oscuro", "centro", "bordes", "arriba", "lado", "nubes")
MAPAS_DE_EMPUJE = ("luz", "nubes", "vidrio")
#: Cuántos cuadros atrás se mira para saber qué se mueve.
CUADROS_DE_MOVIMIENTO = 12

POR_DEFECTO = {
    "tiempo": {"mapa": "claro", "atras": 1.0, "escalones": 0, "suave": 0.3, "mezcla": 1.0},
    "desplazar": {"mapa": "vidrio", "fuerza": 0.4, "cantidad": 22.0, "giro": 0.0, "avance": 0.15, "fase": 0.0, "suave": 0.3},
}
RANGOS = {
    "tiempo": {"mapa": MAPAS_DE_TIEMPO, "atras": (0, 2), "escalones": (0, 30), "suave": (0, 1), "mezcla": (0, 1)},
    "desplazar": {"mapa": MAPAS_DE_EMPUJE, "fuerza": (-1, 1), "cantidad": (1, 80), "giro": (-180, 180), "avance": (-2, 2), "fase": (-2, 2),
                  "suave": (0, 1)},
}
CONSEJO = {"tiempo": "baja `atras` del tiempo"}


def errores(nombre: str, a: dict) -> list[str]:
    if nombre == "tiempo" and "escalones" in a and (isinstance(a["escalones"], bool) or not isinstance(a["escalones"], int)):
        return ["tiempo.escalones: un número entero (0: seguido)"]
    return []


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    n = 0
    for i, (nombre, p) in enumerate(pasos):
        if nombre == "tiempo" and (solo is None or i == solo):
            n = max(n, int(math.ceil(p["atras"] * fps)) + 1)
    return n


# ── Dónde: el mapa de la barra ─────────────────────────────────────────────

def _escalon(x: np.ndarray, umbral: float, ancho: float) -> np.ndarray:
    """0 abajo del umbral y 1 arriba, con una rampa de `ancho`."""
    u = np.clip((x - umbral) / max(ancho, 1e-3) + 0.5, 0, 1)
    return u * u * (3 - 2 * u)


def mapa_de(donde: str, original: np.ndarray, umbral: float, suave: float, ctx) -> np.ndarray:
    """Dónde entra, de 0 a 1, mirando el cuadro como entró a la cadena. `suave` quita el detalle del mapa y ablanda su
    borde: sin eso, el grano de la imagen se vuelve un hervor de puntitos."""
    luz = original @ LUMA
    rampa = 0.08 + 0.5 * suave
    if donde in ("claro", "oscuro"):
        m = _escalon(_suavizar(luz, suave * 0.5), umbral, rampa)
        return m if donde == "claro" else 1 - m
    if donde == "color":
        color = original.max(axis=2) - original.min(axis=2)
        return _escalon(_suavizar(color, suave * 0.5), umbral * 0.6, rampa * 0.6)
    if donde == "borde":
        s = _suavizar(luz, 0.06)
        gy, gx = np.gradient(s)
        return _escalon(_suavizar(np.hypot(gx, gy) * luz.shape[0] / 12, 0.05 + suave * 0.5), umbral * 0.4, rampa * 0.4)
    # Lo que se mueve: cuánto cambió cada lugar en los últimos cuadros, con lo reciente pesando más. A un cuarto del
    # tamaño: el movimiento no tiene detalle, y así cuesta poco.
    h, w = luz.shape
    n = max(1, h // 180)
    chica = _suavizar(luz, 0.08)[: h // n * n, : w // n * n].reshape(h // n, n, w // n, n).mean(axis=(1, 3))
    clave = ("mapa-movimiento", ctx.paso)
    antes = ctx.estado.get(clave, [])
    if antes and antes[-1].shape != chica.shape:
        antes = []
    filas = [*antes, chica][-(CUADROS_DE_MOVIMIENTO + 1):]
    ctx.estado[clave] = filas
    cambio = np.zeros_like(chica)
    for k in range(1, len(filas)):   # cada cuadro contra el anterior, y lo viejo se apaga
        edad = len(filas) - 1 - k
        cambio = np.maximum(cambio, np.abs(filas[k] - filas[k - 1]) * (1 - edad / CUADROS_DE_MOVIMIENTO))
    m = _escalon(_suavizar(cambio, 0.15 + suave * 0.6), umbral * 0.12, 0.02 + 0.08 * suave)
    from scipy import ndimage

    return np.clip(ndimage.zoom(m, (h / m.shape[0], w / m.shape[1]), order=1), 0, 1).astype(np.float32)


# ── Cuándo: cada punto, su instante ────────────────────────────────────────

def tiempo(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    clave = ("tiempo", ctx.paso)
    ahora = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    guardados = ctx.estado.get(clave)
    tope = int(math.ceil(2 * ctx.fps)) + 1          # lo más que la perilla puede pedir
    if guardados is None or guardados["cuadros"].shape[1:] != ahora.shape:
        guardados = ctx.estado[clave] = {"cuadros": np.zeros((tope, *ahora.shape), np.uint8), "cuantos": 0}
    pila = guardados["cuadros"]
    n = guardados["cuantos"]
    pila[n % tope] = ahora
    guardados["cuantos"] = n + 1
    atras = min(p["atras"] * ctx.fps, n, tope - 1)
    if atras < 0.5:
        return img
    m = _mapa_de_tiempo(p, img, ctx)
    e = int(p["escalones"])
    if e:
        m = np.minimum(np.floor(m * (e + 1)), e) / e
    cual = (n - np.rint(m * atras).astype(int)) % tope
    yy, xx = np.ogrid[0:h, 0:w]
    sale = pila[cual, yy, xx].astype(np.float32) / 255
    q = p["mezcla"]
    return sale if q >= 1 else (img * (1 - q) + sale * q).astype(np.float32)


def _mapa_de_tiempo(p: dict, img: np.ndarray, ctx) -> np.ndarray:
    """Cuánto llega tarde cada punto, de 0 (ahora) a 1 (lo más viejo)."""
    h, w = img.shape[:2]
    mapa = p["mapa"]
    if mapa in ("claro", "oscuro"):
        luz = np.clip(_suavizar(img @ LUMA, p["suave"]) * 1.25, 0, 1)
        return luz if mapa == "claro" else 1 - luz
    xx, yy = _plano(h, w)
    asp = w / h
    if mapa in ("centro", "bordes"):      # el centro va adelante, o atrás
        r = np.clip(np.hypot(xx - asp / 2, yy - 0.5) / math.hypot(asp / 2, 0.5), 0, 1)
        return r if mapa == "centro" else 1 - r
    if mapa == "arriba":
        return yy
    if mapa == "lado":
        return xx / asp
    u = _nubes(xx, yy, 2.0, 0.15 * ctx.t, ctx.semilla * 100 + ctx.paso)
    return np.clip(0.5 + 0.5 * np.sin(2 * np.pi * u), 0, 1)


# ── Hacia dónde: lo que empuja ─────────────────────────────────────────────

def desplazar(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from scipy import ndimage

    f = p["fuerza"]
    if abs(f) < 1e-4:
        return img
    h, w = img.shape[:2]
    xx, yy = _plano(h, w)
    a = math.radians(p["giro"])
    c, s = math.cos(a), math.sin(a)
    camina = p["avance"] * ctx.t + p["fase"]
    if p["mapa"] == "vidrio":
        # Cada canal del vidrio es una lente: junta en su ancho más imagen de la que tiene detrás, y en la unión salta.
        u = (c * xx + s * yy) * p["cantidad"] + camina
        v = (u - np.floor(u)) * 2 - 1
        d = f * 2.2 / p["cantidad"] * v * np.abs(v) ** 0.5
        dx, dy = d * c, d * s
        brillo = 1 + 0.22 * abs(f) * (np.cos(np.pi * v) * 0.5 - v * 0.5)     # el filo que toma la luz
    elif p["mapa"] == "nubes":
        semilla = ctx.semilla * 100 + ctx.paso
        n = p["cantidad"] * 0.25
        dx = f * 0.09 * (_nubes(xx, yy, n, camina, semilla) - 1.1)
        dy = f * 0.09 * (_nubes(yy + 7.3, xx - 3.1, n, camina * 1.1, semilla + 1) - 1.1)
        brillo = None
    else:   # la propia luz: lo claro se corre hacia un lado
        luz = _suavizar(img @ LUMA, p["suave"])
        d = f * 0.35 * luz
        dx, dy = d * c, d * s
        brillo = None
    coords = np.array([(yy + dy) * h - 0.5, (xx + dx) * h - 0.5])
    sale = np.stack([ndimage.map_coordinates(img[..., k], coords, order=1, mode="mirror") for k in range(3)], axis=-1)
    if brillo is not None:
        sale = sale * brillo[..., None]
    return np.clip(sale, 0, 1).astype(np.float32)


APARATOS = {"tiempo": tiempo, "desplazar": desplazar}
