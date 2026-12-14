"""Los osciladores: imagen que nace adentro, sin material, y las dos piezas que la trabajan (aparatos de imagen de la mesa).

Miguel, el 2026-12-14: «me gustaría seguir viendo cómo seguir desarrollando las capacidades sintetizador de vídeo». Son
K16, K24 y K26 de PROPUESTAS.md. En un sintetizador de video la imagen sale de ondas: un oscilador que da muchas vueltas
por línea dibuja barras paradas; uno que da muchas por cuadro, barras acostadas; mezclados, rejillas, círculos, moiré.

- **`oscilador`**: una onda dibujada en el cuadro (líneas, círculos, rombos, rayos o nubes). Lo que entra la puede
  **torcer** (`mueve`: donde la imagen es clara, la onda va adelantada) y se puede combinar con ella de varias maneras
  (`entra`). Por eso se encadena: un oscilador detrás de otro es «uno mueve al otro»; detrás de un video, el video
  tuerce las líneas.
  Lo que tuerce va antes sin su detalle fino (`suave`): manda por sus formas, no por su textura.
- **`pliegue`**: la curva de tonos doblada sobre sí misma: lo que pasa de blanco vuelve a bajar. Con pocos dobleces es un
  solarizado (el efecto Sabattier de los laboratorios); con muchos, curvas de nivel, como un mapa.
- **`contorno`**: el diferenciador del Image Processor de Sandin (1973): sólo lo que cambia de un punto al de al lado.

No traen color: se lo pone el `colorizador` que venga después, como en un estudio de video. Para las estelas,
`realimentacion`; para verlo en un televisor, `pantalla`.

`avance` es a cuántas vueltas por segundo camina la onda. No se conecta a una clavija (la imagen saltaría): para
empujarla con la canción está `fase`.
"""

from __future__ import annotations

import math

import numpy as np

from . import analogo as A

FORMAS = ("lineas", "circulos", "rombos", "rayos", "nubes")
ENTRA = ("sola", "suma", "producto", "diferencia", "corte", "llave")
LUMA = np.array([0.299, 0.587, 0.114], np.float32)

POR_DEFECTO = {
    "oscilador": {"forma": "lineas", "cantidad": 8.0, "giro": 0.0, "avance": 0.2, "fase": 0.0, "mueve": 0.0, "suave": 0.3, "x": 0.5, "y": 0.5,
                  "entra": "sola", "umbral": 0.5, "mezcla": 1.0},
    "pliegue": {"dobleces": 1.0, "corrimiento": 0.0, "por": "luz", "suave": 0.0, "mezcla": 1.0},
    "contorno": {"fuerza": 1.0, "grosor": 1.0, "fondo": 0.0, "mezcla": 1.0},
}
RANGOS = {
    "oscilador": {"forma": FORMAS, "cantidad": (0.5, 80), "giro": (-180, 180), "avance": (-3, 3), "fase": (-2, 2), "mueve": (-1, 1), "suave": (0, 1),
                  "x": (0, 1), "y": (0, 1), "entra": ENTRA, "umbral": (0, 1), "mezcla": (0, 1)},
    "pliegue": {"dobleces": (0, 12), "corrimiento": (0, 1), "por": ("luz", "canal"), "suave": (0, 1), "mezcla": (0, 1)},
    "contorno": {"fuerza": (0, 4), "grosor": (0.5, 6), "fondo": (0, 1), "mezcla": (0, 1)},
}
CONSEJO: dict[str, str] = {}


def errores(nombre: str, a: dict) -> list[str]:
    return []


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    return 0   # nada recuerda: todo sale del segundo y de lo que entra


def _luz(img: np.ndarray) -> np.ndarray:
    return img @ LUMA


def _suavizar(x: np.ndarray, suave: float) -> np.ndarray:
    """Sin el detalle fino: con `suave` 1 se va todo lo que mide menos de una décima del alto. Lo que mueve a una onda (o
    se dobla) manda por sus formas grandes; la textura, sola, la vuelve ruido."""
    from scipy import ndimage

    s = suave * x.shape[0] / 40
    if s < 0.4:
        return x
    # Tres cajas seguidas se parecen a una campana y tardan lo mismo con cualquier tamaño.
    n = max(1, int(round(s * 1.75))) | 1
    tam = (n, n) if x.ndim == 2 else (n, n, 1)
    for _ in range(3):
        x = ndimage.uniform_filter(x, tam, mode="nearest")
    return x


# ── El oscilador ───────────────────────────────────────────────────────────

_PLANOS: dict = {}


def _plano(h: int, w: int) -> tuple[np.ndarray, np.ndarray]:
    """Las coordenadas del cuadro: el alto mide 1 y el ancho, su proporción."""
    if (h, w) not in _PLANOS:
        _PLANOS.clear()
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        _PLANOS[h, w] = (xx + 0.5) / h, (yy + 0.5) / h
    return _PLANOS[h, w]


def _nubes(x: np.ndarray, y: np.ndarray, cantidad: float, t: float, semilla: int) -> np.ndarray:
    """Manchas que cambian: tres capas de ruido suave, cada una de la mitad del tamaño y de la fuerza. Vueltas (0 a ~3)."""
    sale = np.zeros_like(x)
    for capa in range(3):
        f, fuerza = cantidad * 0.5 * 2 ** capa, 0.5 ** capa
        r = np.random.default_rng([semilla, A._num("nubes"), capa])
        angulos = r.uniform(0, 2 * np.pi, 5)
        for k, a in enumerate(angulos):   # ondas cruzadas en ángulos al azar, cada una torcida por la anterior
            fase = r.uniform(0, 2 * np.pi)
            u = math.cos(a) * x + math.sin(a) * y
            v = -math.sin(a) * x + math.cos(a) * y
            sale += fuerza / 5 * np.sin(2 * np.pi * (f * u + 0.4 * np.sin(2 * np.pi * 0.6 * f * v + fase) + t * (0.3 + 0.15 * k)) + fase)
    return (sale + 1.2) * 0.9


def vueltas(p: dict, h: int, w: int, t: float, semilla: int) -> np.ndarray:
    """Cuántas vueltas lleva la onda en cada punto, sin contar lo que la mueve."""
    xx, yy = _plano(h, w)
    asp = w / h
    x, y = xx - p["x"] * asp, yy - p["y"]
    camina = p["avance"] * t + p["fase"]
    if p["forma"] == "nubes":
        return _nubes(x, y, p["cantidad"], camina, semilla)
    a = math.radians(p["giro"])
    c, s = math.cos(a), math.sin(a)
    x, y = c * x + s * y, -s * x + c * y
    if p["forma"] == "lineas":
        u = y * p["cantidad"]
    elif p["forma"] == "circulos":
        u = np.hypot(x, y) * p["cantidad"]
    elif p["forma"] == "rombos":
        u = (np.abs(x) + np.abs(y)) * p["cantidad"]
    else:   # los rayos: vueltas enteras alrededor del centro, si no queda una costura
        u = np.arctan2(y, x) / (2 * np.pi) * max(1, round(p["cantidad"]))
    return u - camina


def oscilador(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    u = vueltas(p, h, w, ctx.t, ctx.semilla * 100 + ctx.paso)
    luz = None
    if p["mueve"] or p["entra"] in ("corte", "llave"):
        luz = _luz(img)
    if p["mueve"]:
        u = u + p["mueve"] * 4 * _suavizar(luz, p["suave"])
    onda = 0.5 + 0.5 * np.sin(2 * np.pi * u, dtype=np.float32)
    entra = p["entra"]
    if entra == "sola":
        sale = np.repeat(onda[..., None], 3, axis=2)
    elif entra == "suma":
        sale = 1 - (1 - img) * (1 - onda[..., None] * 0.8)
    elif entra == "producto":
        sale = img * onda[..., None]
    elif entra == "diferencia":
        sale = np.abs(img - onda[..., None])
    elif entra == "corte":   # el comparador: blanco donde la imagen le gana a la onda (una trama, si la onda es fina)
        sale = np.repeat(np.clip((luz - onda * 0.92 - 0.04) * 10 + 0.5, 0, 1)[..., None], 3, axis=2)
    else:   # la llave: la onda tapa lo que es más oscuro que el umbral
        k = np.clip((p["umbral"] - luz) * 12 + 0.5, 0, 1)[..., None]
        sale = img * (1 - k) + onda[..., None] * k
    m = p["mezcla"]
    return (sale if m >= 1 else img * (1 - m) + sale * m).astype(np.float32)


# ── El pliegue ─────────────────────────────────────────────────────────────

def plegar(v: np.ndarray, dobleces: float, corrimiento: float = 0.0) -> np.ndarray:
    """La curva doblada: con 0 sale igual; con 1 el blanco vuelve a negro; con 2, sube otra vez…"""
    u = (v * (1 + dobleces) + 2 * corrimiento) * 0.5
    return 1 - np.abs((u - np.floor(u)) * 2 - 1)


def pliegue(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    # Un punto menos que el blanco: con dobleces enteros, el 1 justo caería en el doblez siguiente.
    x = np.clip(_suavizar(img, p["suave"]), 0, 1) * 0.999
    if p["por"] == "canal":
        sale = plegar(x, p["dobleces"], p["corrimiento"])
    else:
        sale = np.repeat(plegar(_luz(x), p["dobleces"], p["corrimiento"])[..., None], 3, axis=2)
    m = p["mezcla"]
    return (sale if m >= 1 else img * (1 - m) + sale * m).astype(np.float32)


# ── El contorno ────────────────────────────────────────────────────────────

def contorno(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from scipy import ndimage

    s = p["grosor"] * img.shape[0] / 720
    x = np.stack([ndimage.gaussian_filter(img[..., c], s) for c in range(3)], axis=-1)
    gy, gx = np.gradient(x, axis=(0, 1))
    borde = np.sqrt((gx ** 2 + gy ** 2).max(axis=2)) * s * 7 * p["fuerza"]
    # Cada borde con el color de donde está, llevado a su más claro: el contorno de algo rojo es rojo.
    maximo = x.max(axis=2, keepdims=True)
    color = np.where(maximo > 0.02, x / np.maximum(maximo, 0.02), 1.0)
    sale = np.clip(borde, 0, 1)[..., None] * (0.45 + 0.55 * color) + p["fondo"] * img
    m = p["mezcla"]
    return np.clip(sale if m >= 1 else img * (1 - m) + sale * m, 0, 1).astype(np.float32)


APARATOS = {"oscilador": oscilador, "pliegue": pliegue, "contorno": contorno}
