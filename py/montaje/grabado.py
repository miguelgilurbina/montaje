"""El grabado: la imagen hecha de líneas y puntos sobre una plancha, al buril, a cuchillo, al ácido o a golpes (un
aparato de imagen de la mesa analógica).

Miguel, el 2026-12-14: «sacar más filtros y formas de editar y modificar video». Era K6 en PROPUESTAS.md, con su aviso:
el más difícil, que las líneas no tiemblen.

`grabado` (perilla `tecnica`):

- **cobre**: el buril. Líneas paralelas que se curvan con la forma y engordan con la sombra; una segunda talla las cruza
  en lo oscuro y una tercera en lo más oscuro; lo claro se deshace en trazos cortos. Con contorno, y con la huella de la
  plancha en el papel si hay `margen`.
- **madera**: la xilografía. Pocas líneas gruesas con las puntas en cuña, el negro en masa y la veta de la tabla en lo
  negro. Con una tercera tinta, dos planchas: la del tono, con las luces sacadas a cuchillo, y encima la negra.
- **acido**: el aguafuerte. Líneas sueltas de un mismo grueso (el ácido muerde parejo: lo oscuro son más líneas, no más
  gruesas) y manchas de aguatinta en pocos tonos, en grano.
- **picado**: la imagen hecha de puntos golpeados, más juntos donde hay que cubrir.

## Que las líneas no tiemblen

Una línea que sale de la orientación de cada cuadro tiembla: el ruido cambia la orientación y la línea entera se corre.
Aquí la línea nace al revés. Cada talla es una rejilla **fija** (una fase por pixel) y la imagen sólo la dobla: se busca
el corrimiento más suave que siga la forma, con un **ancla** que lo devuelve a la rejilla, así que un cambio en una
esquina no mueve las líneas de la otra. Lo demás (el grueso, dónde se corta un trazo, el lugar de cada punto, el grano)
también cuelga de lugares fijos. Encima van dos cosas:

- `memoria`: el tono sale también de los cuadros de antes, pero sólo donde la imagen no cambió (lo que se mueve no deja estela);
- `planchas` por segundo: cada plancha se graba una vez y se repite, como una animación impresa. Con 0, una por cuadro.

`tallar` hace de la plancha un momento: la imagen se graba sola (el contorno, la primera talla, la segunda) en esos
segundos, cada `cada`; con `sonido: buril`, se oye (`ruidos.py`).

`dibuja: luz` invierte el trabajo: la línea y el punto dibujan lo claro sobre un fondo oscuro (el esgrafiado, la piedra
picada). Las tintas son las de `direccion/PALETA.md`. Los ángulos, los gruesos y los tonos, [sin verificar]: puntos de
partida mirados en las hojas.
"""

from __future__ import annotations

import math
from collections import deque

import numpy as np

from . import analogo as A
from .imprenta import HUESO, _papel
from .pelicula import _ampliar, _desenfocar, _grano

TECNICAS = ("cobre", "madera", "acido", "picado")
GUIAS = ("forma", "borde", "recta")

POR_DEFECTO = {
    "grabado": {"tecnica": "cobre", "lineas": 120, "guia": "forma", "relieve": 1.0, "cruzado": 0.6, "contorno": 1.0,
                "angulo": -8.0, "dibuja": "sombra", "tono": 0.5, "tintas": None, "planchas": 8, "memoria": 0.25,
                "margen": 0.0, "papel": 0.6, "tallar": 0.0, "cada": 6.0, "sonido": "ninguno"},
}
RANGOS = {
    "grabado": {"tecnica": TECNICAS, "lineas": (20, 200), "guia": GUIAS, "relieve": (0, 2), "cruzado": (0, 1),
                "contorno": (0, 2), "angulo": (-90, 90), "dibuja": ("sombra", "luz"), "tono": (0, 1),
                "planchas": (0, 30), "memoria": (0, 1), "margen": (0, 0.15), "papel": (0, 1), "tallar": (0, 8),
                "cada": (1, 60), "sonido": ("ninguno", "buril")},
}

NOCHE = "#07090d"
LUMA = np.array([0.299, 0.587, 0.114], np.float32)
#: La grilla donde se calcula cómo se dobla la talla: uno de cada cuatro pixeles (el doblez no tiene detalle).
CHICA = 4


def _rgb(hexa: str) -> np.ndarray:
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def errores(nombre: str, a: dict) -> list[str]:
    mal = []
    t = a.get("tintas")
    if t is not None and (not isinstance(t, list) or len(t) not in (2, 3)
                          or not all(isinstance(h, str) and len(h) == 7 and h[0] == "#" for h in t)):
        mal.append("grabado.tintas: el papel y la tinta en #rrggbb, y si se quiere una tercera para la plancha del tono "
                   "(o nada: noche sobre hueso)")
    tallar, cada = a.get("tallar", 0), a.get("cada", POR_DEFECTO["grabado"]["cada"])
    if all(isinstance(x, (int, float)) for x in (tallar, cada)) and tallar > cada:
        mal.append("grabado.tallar: no puede durar más que `cada` (la plancha siguiente empezaría antes de terminar ésta)")
    return mal


CONSEJO = {"grabado": "baja la `memoria` o sube las `planchas` del grabado"}


def _ventana(memoria: float, fps: float) -> int:
    """Cuántos cuadros mira la memoria (el de ahora incluido)."""
    return max(1, int(round(memoria * fps)))


def _planchas(por_segundo: float) -> float:
    """Las planchas por segundo: 0 es una por cuadro; entre 0 y 1 vale 1 (una plancha de más de un segundo ya no es
    video)."""
    return 0.0 if por_segundo <= 0 else max(1.0, float(por_segundo))


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    """La plancha que se ve pudo grabarse unos cuadros antes, y miró su memoria: el pedazo tiene que haber visto todo."""
    n = 0
    for i, (nombre, p) in enumerate(pasos):
        if nombre != "grabado" or (solo is not None and i != solo):
            continue
        # Las perillas que se mueven: vale lo más que llegan a pedir en algún punto.
        valores = {k: [p[k]] + [v for pista in p.get("_auto", []) if pista["perilla"] == k for _, v in pista["puntos"]]
                   for k in ("planchas", "memoria")}
        lentas = [_planchas(x) for x in valores["planchas"] if 0 < x < fps]
        n = max(n, (int(math.ceil(fps / min(lentas))) + 1 if lentas else 0) + _ventana(max(valores["memoria"]), fps) - 1)
    return n


# ── El tono: lo que la imagen tiene de claro y de oscuro, quieto donde la imagen está quieta ──────────────

_CACHE: dict = {}


def _guardar(clave, hacer):
    if clave not in _CACHE:
        if len(_CACHE) > 60:
            _CACHE.clear()
        _CACHE[clave] = hacer()
    return _CACHE[clave]


def _reducir(x: np.ndarray, f: int = CHICA) -> np.ndarray:
    h, w = x.shape
    h2, w2 = max(2, h // f), max(2, w // f)
    if h < h2 * f or w < w2 * f:
        return x[:h2, :w2]
    return x[:h2 * f, :w2 * f].reshape(h2, f, w2, f).mean(axis=(1, 3))


def _recordar(lum: np.ndarray, n: int, e: dict, k: int) -> list[np.ndarray]:
    """Los últimos `n` cuadros (el de ahora al final), sin lo que haya antes de un corte. Deja en `e["exposicion"]` el
    negro y el blanco de esa ventana, para que la plancha entera no respire."""
    if e.get("k") != k - 1:          # el primero, o un salto: lo que había no es de este video
        e["luces"], e["medidas"] = deque(), deque()
    e["k"] = k
    chica = _reducir(lum)
    a, b = np.percentile(chica, (2, 98))
    e["luces"].append(lum)
    e["medidas"].append((float(a), float(b), chica))
    while len(e["luces"]) > n:
        e["luces"].popleft()
        e["medidas"].popleft()
    # El corte se busca entre los cuadros de la ventana: no depende de lo que hubo antes de ella.
    luces, medidas = list(e["luces"]), list(e["medidas"])
    for i in range(len(medidas) - 1, 0, -1):
        if float(np.abs(medidas[i][2] - medidas[i - 1][2]).mean()) > 0.14:
            luces, medidas = luces[i:], medidas[i:]
            break
    e["exposicion"] = (float(np.mean([m[0] for m in medidas])), float(np.mean([m[1] for m in medidas])))
    return luces


def _promediar(luces: list[np.ndarray]) -> np.ndarray:
    """El tono de ahora, promediado con los anteriores sólo donde se parecen (un filtro bilateral en el tiempo): el
    grano del video se apaga y lo que se mueve no deja estela."""
    lum = luces[-1]
    if len(luces) == 1:
        return lum
    suma, pesos = lum.copy(), np.ones_like(lum)
    for otra in luces[:-1]:
        d = otra - lum
        d *= 1 / 0.07
        d *= d
        d *= d
        peso = 1 / (1 + d)                             # cerca de uno si se parecen, casi nada si no
        suma += peso * otra
        pesos += peso
    return suma / pesos


def _tono(t: np.ndarray, p: dict, exposicion: tuple[float, float]) -> np.ndarray:
    """El tono que se va a grabar (0 negro, 1 papel): estirado entre lo más oscuro y lo más claro, con el medio en su
    lugar (el grabador abre las sombras: una noche entera de negro no se puede grabar) y el detalle subido."""
    h = t.shape[0]
    a, b = exposicion
    t = np.clip((t - a) / max(b - a, 0.08), 0, 1)
    medio = float(np.clip(t[::4, ::4].mean(), 0.02, 0.98))
    quiere = 0.38 + 0.36 * p["tono"]
    t = t ** float(np.clip(math.log(quiere) / math.log(medio), 0.42, 1.6))
    # El detalle en dos tamaños: el de la forma (un brazo contra el fondo) y el del rasgo (los ojos, la boca).
    c = _reducir(t)
    forma = t - _ampliar(_desenfocar(c, h / 14 / CHICA), *t.shape)
    rasgo = t - _ampliar(_desenfocar(c, h / 48 / CHICA), *t.shape)
    return np.clip(t + 0.5 * forma + 1.6 * rasgo, 0, 1).astype(np.float32)


# ── La talla: una rejilla fija que la imagen dobla ────────────────────────────────────────────────────────

def _anclado(mx: np.ndarray, my: np.ndarray, radio: float) -> np.ndarray:
    """El corrimiento `u` más suave cuyo gradiente se parece a (mx, my) y que no se va lejos de cero: lo que pasa más
    allá de `radio` pixeles casi no lo mueve. Es una ecuación de Poisson con ancla, resuelta de una vez con cosenos."""
    from scipy.fft import dctn, idctn

    h, w = mx.shape
    div = np.zeros((h, w), np.float32)
    fx, fy = 0.5 * (mx[:, 1:] + mx[:, :-1]), 0.5 * (my[1:] + my[:-1])
    div[:, :-1] += fx
    div[:, 1:] -= fx
    div[:-1] += fy
    div[1:] -= fy
    q = _guardar(("cosenos", h, w), lambda: ((2 * np.cos(np.pi * np.arange(w) / w) - 2)[None, :]
                                             + (2 * np.cos(np.pi * np.arange(h) / h) - 2)[:, None]).astype(np.float32))
    return idctn(dctn(div, norm="ortho") / (q - np.float32(1 / radio**2)), norm="ortho").astype(np.float32)


def _doblez(tono: np.ndarray, p: dict, paso: float, angulo: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cuántas líneas se corre la rejilla en cada pixel, y cuánto cambia ese corrimiento por pixel (dx, dy).

    - `forma`: el tono desenfocado hace de relieve, y la línea sube por lo claro como por un bulto.
    - `borde`: la línea se acuesta a lo largo de los bordes de la imagen (el tensor de estructura).
    - `recta`: la rejilla sin doblar."""
    h, w = tono.shape
    if p["guia"] == "recta" or p["relieve"] <= 0:
        cero = np.zeros((1, 1), np.float32)
        return cero, cero, cero
    c = _reducir(tono)
    hc = c.shape[0]
    paso_c = paso / CHICA
    if p["guia"] == "forma":
        gy, gx = np.gradient(_desenfocar(c, max(1.0, hc / 34)))
        fuerza = 0.1 * hc / paso_c * p["relieve"]
        mx, my = gx * fuerza, gy * fuerza
        m = np.hypot(mx, my) + 1e-9
        tope = 0.75 / paso_c                             # más de eso, las líneas se amontonan o se dan vuelta
        s = tope * np.tanh(m / tope) / m
        mx, my = mx * s, my * s
    else:
        n0 = (-math.sin(math.radians(angulo)), math.cos(math.radians(angulo)))
        gy, gx = np.gradient(_desenfocar(c, max(0.8, hc / 135)))
        s2 = max(1.0, hc / 34)
        xx, xy, yy = _desenfocar(gx * gx, s2), _desenfocar(gx * gy, s2), _desenfocar(gy * gy, s2)
        dif = np.sqrt((xx - yy) ** 2 + 4 * xy * xy)
        creer = dif / (xx + yy + 2.5e-5) * min(p["relieve"], 1.0)   # cuánto se le cree: nada donde no hay borde
        th = 0.5 * np.arctan2(2 * xy, xx - yy)
        nx, ny = np.cos(th), np.sin(th)
        pr = nx * n0[0] + ny * n0[1]                     # la normal del borde, del lado de la normal de la rejilla
        g = np.sign(pr) * np.minimum(1.0, 2.2 * np.abs(pr))
        mx, my = creer * (nx * g - n0[0]) / paso_c, creer * (ny * g - n0[1]) / paso_c
    u = _anclado(mx, my, hc / 3)
    dy, dx = np.gradient(u)
    return _ampliar(u, h, w), _ampliar(dx / CHICA, h, w), _ampliar(dy / CHICA, h, w)


def _doblador(tono: np.ndarray, p: dict, paso: float):
    """El doblez para las tallas de una misma plancha. El de la forma no depende del ángulo: se calcula una vez y cada
    talla lo toma a su paso."""
    if p["guia"] == "borde":
        return lambda angulo, suyo: _doblez(tono, p, suyo, angulo)
    uno = _doblez(tono, p, paso, 0.0)
    return lambda angulo, suyo: uno if suyo == paso else tuple(x * np.float32(paso / suyo) for x in uno)


def _rejilla(h: int, w: int, paso: float, angulo: float, mano: float, semilla: int) -> dict:
    """Una talla sin imagen: la fase de cada pixel (cuántas líneas hay hasta ahí, con el pulso de la mano, que no
    cambia), la coordenada a lo largo de la línea y un azar por línea."""
    def hacer():
        a = math.radians(angulo)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r = np.random.default_rng([semilla, A._num("mano"), int(round(angulo * 10)) + 10000])
        fase = (-xx * math.sin(a) + yy * math.cos(a)) / paso
        fase += mano * (0.16 * _grano(r, h, w, 9 * paso) + 0.04 * _grano(r, h, w, 2.5 * paso))
        largo = (xx * math.cos(a) + yy * math.sin(a)) / paso
        return {"fase": fase.astype(np.float32), "largo": largo, "nx": -math.sin(a) / paso, "ny": math.cos(a) / paso,
                "azar": r.random(4096).astype(np.float32)}
    return _guardar(("rejilla", h, w, round(paso, 4), round(angulo, 3), mano, semilla), hacer)


def _talla(cubre: np.ndarray, r: dict, doblez, paso: float, trazo: float, cuna: float = 0.0, minimo: float = 1.0,
           avance: float | None = None, grueso: float | None = None) -> np.ndarray:
    """Las líneas de una talla: cuánta tinta hay en cada pixel. La línea ocupa `cubre` de su paso; más fina que `minimo`
    pixeles no se graba: se corta en trazos de unos `trazo` pasos de largo, que se van espaciando. `cuna`: los trazos
    entran y salen en punta. `grueso`: todas las líneas del mismo ancho (fracción del paso) y sólo se cortan (el ácido).
    `avance` (0 a 1): cuánto lleva grabado el buril."""
    u, dx, dy = doblez
    fase = r["fase"] + u
    linea = np.floor(fase)
    dist = np.abs(fase - linea - 0.5)                    # lejos del centro de la línea, en pasos
    densidad = np.maximum(np.hypot(r["nx"] + dx, r["ny"] + dy), 0.3 / paso)   # líneas por pixel: el borde dura un pixel
    azar = r["azar"][linea.astype(np.int32) & 4095]
    va = r["largo"] / trazo + azar * 7
    diente = 1 - np.abs(2 * (va - np.floor(va)) - 1)     # 0 en las puntas del trazo, 1 en el medio
    if grueso is None:
        fino = minimo * densidad
        corte = np.clip((cubre / fino - (1 - diente)) * 2.5, 0, 1)
        ancho = np.where(cubre < fino, fino * corte, cubre)
        if cuna:
            ancho = ancho + cuna * (diente - 0.5) * 4 * ancho * (1 - np.minimum(ancho, 1))
    else:
        ancho = grueso * np.clip((cubre / grueso - (1 - diente)) * 3, 0, 1)
    if avance is not None:
        # Línea por línea, de arriba abajo con un poco de desorden, y cada una de una punta a la otra.
        h, w = fase.shape
        orden = (0.7 * (linea / (h / paso) * 0.8 + 0.2 * azar)
                 + 0.3 * np.linspace(0, 1, w, dtype=np.float32)[None, :])
        ancho = ancho * np.clip((avance * 1.12 - orden) * 25, 0, 1)
    return np.where(ancho <= 0.002, 0, np.clip((ancho / 2 - dist) / densidad + 0.5, 0, 1)).astype(np.float32)


def _repartir(t: np.ndarray, cruzado: float) -> list[np.ndarray]:
    """Cuánto pone cada talla para que, cruzadas, cubran `t`: hasta `desde` trabaja una sola; después la segunda, y en lo
    más oscuro la tercera. Donde dos líneas se cruzan la tinta no suma, así que se reparte lo que falta de papel."""
    if cruzado <= 0:
        return [t]
    desde = 0.62 - 0.34 * cruzado
    uno = np.where(t < desde, t, desde + (t - desde) * 0.45)
    falta = np.clip(1 - (1 - t) / np.maximum(1 - uno, 1e-3), 0, 1)
    dos = np.where(falta < 0.42, falta, 0.42 + (falta - 0.42) * 0.4)
    tres = np.clip(1 - (1 - falta) / np.maximum(1 - dos, 1e-3), 0, 1)
    return [uno, dos, tres]


def _contorno(tono: np.ndarray, h: int, grueso: float = 1.0) -> np.ndarray:
    """El borde dibujado: negativo del lado oscuro de un borde, positivo del claro (una diferencia de desenfoques)."""
    s = max(0.7, h / 620) * grueso
    return _desenfocar(tono, s) - _desenfocar(tono, 2.2 * s)


# ── Las técnicas: cuánta tinta queda en cada pixel ────────────────────────────────────────────────────────

def _avances(q: float | None, n: int) -> list[float | None]:
    """En qué va cada parte del trabajo cuando la plancha va en `q`: una empieza antes de que termine la anterior."""
    if q is None or q >= 1:
        return [None] * n
    largo = 1.0 / (1 + 0.62 * (n - 1))
    return [float(np.clip((q - 0.62 * largo * i) / largo, 0, 1)) for i in range(n)]


def _barrido(h: int, w: int, avance: float | None, semilla: int, modo: str = "partes") -> np.ndarray | float:
    """Lo que ya se dibujó de una parte que no va por líneas. `partes`: el contorno, de a pedazos, como quien va de una
    figura a otra; `rodillo`: una plancha de tono, que se imprime de arriba abajo con el borde disparejo."""
    if avance is None:
        return 1.0

    def hacer():
        r = np.random.default_rng([semilla, A._num("barrido")])
        if modo == "rodillo":
            return (np.linspace(0, 1, h, dtype=np.float32)[:, None] * 0.96
                    + 0.012 * _grano(r, h, w, h / 60) + 0.012 * _grano(r, h, w, h / 9))
        return np.clip(0.5 + 0.17 * _grano(r, h, w, h / 6) + 0.02 * _grano(r, h, w, h / 50), 0, 1)
    return np.clip((avance * 1.1 - _guardar(("barrido", modo, h, w, semilla), hacer)) * 45, 0, 1)


def _cobre(tono: np.ndarray, p: dict, semilla: int, q: float | None) -> np.ndarray:
    h, w = tono.shape
    paso = h / p["lineas"]
    t = 0.94 * np.clip((0.95 - tono) / 0.95, 0, 1) ** 1.15
    partes = _repartir(t, p["cruzado"])
    av = _avances(q, 1 + len(partes))
    papel = np.ones_like(tono)
    doblez = _doblador(tono, p, paso)
    for i, (parte, giro) in enumerate(zip(partes, (0.0, 52.0, -47.0))):
        if av[i + 1] == 0:
            continue
        ang = p["angulo"] + giro
        r = _rejilla(h, w, paso, ang, 1.0, semilla)
        papel *= 1 - _talla(parte, r, doblez(ang, paso), paso, 6.0, 0.12, max(0.8, h / 760), av[i + 1])
    borde = np.clip((-_contorno(tono, h) * p["contorno"] - 0.018) * 20, 0, 1) * _barrido(h, w, av[0], semilla)
    return 1 - papel * (1 - borde)


def _veta(h: int, w: int, semilla: int) -> np.ndarray:
    """La veta de la tabla: anillos muy estirados a lo largo, con algún nudo, y poros cortos (0 a 1, alto en el surco)."""
    def hacer():
        r = np.random.default_rng([semilla, A._num("veta")])
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / h
        y = yy + 0.05 * np.sin(2 * np.pi * (xx * 0.35 + r.random())) + 0.016 * np.sin(2 * np.pi * (xx * 0.9 + r.random()))
        for _ in range(3):                                # los nudos: la veta los rodea
            cx, cy, s = r.uniform(0, w / h), r.uniform(0.1, 0.9), r.uniform(0.04, 0.08)
            y = y + (yy - cy) * 1.3 * np.exp(-(((xx - cx) / (2.6 * s)) ** 2 + ((yy - cy) / s) ** 2))
        fino = _ampliar(r.standard_normal((h, max(2, w // 60))).astype(np.float32), h, w)
        anillo = 0.5 + 0.5 * np.sin(2 * np.pi * (y * 26 + 0.25 * np.sin(2 * np.pi * y * 5)))
        return np.clip(0.62 * anillo**3 + 0.20 * fino, 0, 1).astype(np.float32)
    return _guardar(("veta", h, w, semilla), hacer)


def _madera(tono: np.ndarray, p: dict, semilla: int, q: float | None) -> tuple[np.ndarray, np.ndarray | None]:
    """La plancha negra y, si hay una tercera tinta, la del tono."""
    h, w = tono.shape
    paso = h / p["lineas"]
    simple = _desenfocar(tono, h / 260)                   # el cuchillo no sigue el detalle fino
    oscuro = 1 - simple
    dos = p["tintas"] is not None and len(p["tintas"]) == 3
    # Tres zonas con poco paso entre ellas: papel limpio, líneas en cuña y negro en masa.
    a, b = (0.50, 0.86) if dos else (0.24, 0.74)
    x = np.clip((oscuro - a) / (b - a), 0, 1)
    cubre = np.where(oscuro < a, 0, 0.16 + 0.80 * x**1.1)
    cubre = np.where(oscuro > b, 1.3, cubre).astype(np.float32)
    av = _avances(q, 3)
    r = _rejilla(h, w, paso, p["angulo"], 1.6, semilla)
    doblez = _doblez(simple, p, paso, p["angulo"])
    tinta = _talla(cubre, r, doblez, paso, 5.0, 0.55, max(1.2, h / 420), av[1])
    c = _contorno(simple, h, 1.7) * p["contorno"]
    tinta = np.maximum(tinta, np.clip((-c - 0.030) * 22, 0, 1) * _barrido(h, w, av[0], semilla))
    tinta = tinta * (1 - np.clip((c - 0.045) * 20, 0, 1))  # y la luz que separa una masa de otra, sacada con la gubia
    tinta = tinta * (1 - np.clip((_veta(h, w, semilla) - 0.60) * 3.2, 0, 0.9) * np.clip((oscuro - 0.35) * 3, 0, 1))
    if not dos:
        return tinta, None
    luz = np.clip((simple - 0.60) / 0.30, 0, 1)            # en la plancha del tono se sacan sólo las luces
    r2 = _rejilla(h, w, paso * 0.9, p["angulo"] + 12, 1.6, semilla + 1)
    sacado = _talla(np.where(luz > 0.97, 1.3, 0.95 * luz).astype(np.float32), r2, doblez, paso * 0.9, 4.0, 0.55, max(1.2, h / 420))
    tonal = (1 - sacado) * (1 - 0.5 * np.clip((_veta(h, w, semilla + 1) - 0.45) * 2, 0, 1))
    return tinta, tonal * _barrido(h, w, av[2], semilla + 1, "rodillo")


def _acido(tono: np.ndarray, p: dict, semilla: int, q: float | None) -> np.ndarray:
    h, w = tono.shape
    paso = h / p["lineas"] * 1.15
    oscuro = 1 - tono
    av = _avances(q, 5)
    papel = np.ones_like(tono)
    doblez = _doblador(tono, p, paso)
    grueso = max(0.9, h / 560) / paso                     # el ácido muerde parejo: una sola línea
    for i, (giro, desde) in enumerate(((0, 0.08), (20, 0.48), (-38, 0.62), (74, 0.76))):
        if av[i + 1] == 0 or (i and p["cruzado"] <= 0):
            continue
        ang = p["angulo"] + giro
        suyo = paso * (1 + 0.13 * i)
        r = _rejilla(h, w, suyo, ang, 3.2, semilla)
        cubre = np.clip((oscuro - desde - 0.12 * (i > 0) * (0.6 - p["cruzado"])) / 0.3, 0, 1) * grueso * 1.15
        papel *= 1 - _talla(cubre, r, doblez(ang, suyo), suyo, 8.0, avance=av[i + 1], grueso=grueso)
    # La aguatinta: pocos tonos planos (los baños de ácido), cada uno un grano de resina que deja puntitos de papel.
    suave = _desenfocar(oscuro, h / 130)
    banos = sum(np.clip((suave - u) * 22, 0, 1) * k for u, k in ((0.30, 0.20), (0.50, 0.24), (0.72, 0.28)))
    mancha = (np.clip((banos - _resina(h, w, semilla)) * 5 + 0.5, 0, 1) * np.clip(banos * 8, 0, 1)
              * _barrido(h, w, av[4], semilla, "rodillo"))
    borde = np.clip((-_contorno(tono, h) * p["contorno"] - 0.018) * 18, 0, 1) * _barrido(h, w, av[0], semilla)
    return 1 - papel * (1 - 0.82 * mancha) * (1 - borde)


def _resina(h: int, w: int, semilla: int) -> np.ndarray:
    """El grano de la aguatinta: un umbral fijo entre 0 y 1, parejo, con grumos de unos dos pixeles."""
    def hacer():
        from scipy.special import ndtr

        r = np.random.default_rng([semilla, A._num("resina")])
        s = max(0.75, h / 700)
        n = _desenfocar(r.standard_normal((h, w), dtype=np.float32), s)
        n = n - _desenfocar(n, 2.4 * s)                    # sin manchas grandes: sólo el tamaño del grano
        return ndtr(n / (n.std() + 1e-6)).astype(np.float32)
    return _guardar(("resina", h, w, semilla), hacer)


# ── El picado: puntos en lugares fijos ────────────────────────────────────────────────────────────────────

PUNTOS = 3000          # los golpes de un azulejo; se repite sin costura


def _lugares(semilla: int) -> tuple[np.ndarray, np.ndarray]:
    """Los golpes de un azulejo de lado 1: dónde cae cada uno (parejos, sin hacer filas) y su turno (de 0 a 1). Con los
    primeros golpes el azulejo ya queda repartido, y cada uno cae en el hueco más grande que haya: así un tono son puntos
    sueltos bien espaciados y no grumos (el orden sale al revés: se quita cada vez el punto más apretado)."""
    from scipy.spatial import cKDTree

    r = np.random.default_rng([semilla, A._num("golpes")])
    n, s = PUNTOS, 1 / math.sqrt(PUNTOS)
    x = r.random((n, 2))
    for _ in range(60):                                    # se empujan hasta acomodarse, sin dejar claros
        d, i = cKDTree(x, boxsize=1.0).query(x, k=13)
        v = x[:, None] - x[i[:, 1:]]
        v -= np.round(v)
        f = np.clip(1.6 * s - d[:, 1:], 0, None) ** 2 / (s * d[:, 1:] + 1e-12)
        x = (x + 0.25 * (v * f[..., None]).sum(1)) % 1.0
    vivos = np.ones(n, bool)
    turno = np.zeros(n, np.float32)
    quedan, faltan, energia, ancho = n, 0, None, 0.0
    while quedan:
        if faltan == 0:                                    # con menos puntos, el hueco que importa es más grande
            ancho = 0.9 / quedan
            energia = np.full(n, -np.inf)
            vis = np.flatnonzero(vivos)
            for trozo in np.array_split(vis, max(1, len(vis) // 500)):
                v = x[trozo][:, None] - x[vis][None]
                v -= np.round(v)
                energia[trozo] = np.exp(-(v**2).sum(-1) / ancho).sum(1)
            faltan = max(1, quedan // 3)
        j = int(np.argmax(energia))
        quedan -= 1
        turno[j] = (quedan + 0.5) / n
        vivos[j] = False
        v = x - x[j]
        v -= np.round(v)
        energia -= np.exp(-(v**2).sum(-1) / ancho)
        energia[j] = -np.inf
        faltan -= 1
    return x.astype(np.float32), turno


def _golpes(h: int, w: int, paso: float, semilla: int) -> dict:
    """Para cada pixel, su golpe más cercano: a qué distancia (en pasos), qué turno tiene y dónde está su centro."""
    def hacer():
        from scipy.spatial import cKDTree

        x, turno = _guardar(("lugares", semilla), lambda: _lugares(semilla))
        lado = max(8, int(round(paso * math.sqrt(PUNTOS))))
        yy, xx = np.mgrid[0:lado, 0:lado]
        d, i = cKDTree(x, boxsize=1.0).query(np.stack([(yy.ravel() + 0.5) / lado, (xx.ravel() + 0.5) / lado], 1) % 1.0)
        r = np.random.default_rng([semilla, A._num("cincel")])
        d = d.reshape(lado, lado) * lado / paso
        d = d * (1 + 0.16 * _grano(r, lado, lado, max(1.3, paso * 0.45)))         # el golpe no es un círculo
        i = i.reshape(lado, lado)
        tam = (0.85 + 0.3 * r.random(PUNTOS)).astype(np.float32)
        veces = (h // lado + 1, w // lado + 1)
        dy, dx = x[i, 0] * lado - (yy + 0.5), x[i, 1] * lado - (xx + 0.5)
        dy, dx = dy - np.round(dy / lado) * lado, dx - np.round(dx / lado) * lado
        ty, tx = np.mgrid[0:h, 0:w]
        return {"d": np.tile(d, veces)[:h, :w].astype(np.float32), "turno": np.tile(turno[i], veces)[:h, :w],
                "tam": np.tile(tam[i], veces)[:h, :w],
                "cy": np.clip(ty + np.tile(dy, veces)[:h, :w], 0, h - 1).astype(np.int32),
                "cx": np.clip(tx + np.tile(dx, veces)[:h, :w], 0, w - 1).astype(np.int32)}
    return _guardar(("golpes", h, w, round(paso, 4), semilla), hacer)


def _puntos(cantidad: np.ndarray, g: dict, paso: float) -> np.ndarray:
    """Los golpes dados con `cantidad` (0 a 1, en el centro de cada golpe): cuántos, y de qué tamaño. Un punto no
    aparece de golpe: crece desde nada, y por eso el ruido no lo prende y lo apaga."""
    radio = (0.30 + 0.62 * cantidad**3) * g["tam"] * np.sqrt(np.clip((cantidad * 1.1 - g["turno"]) * 9, 0, 1))
    return np.where(radio <= 0.01, 0, np.clip((radio - g["d"]) * paso + 0.5, 0, 1)).astype(np.float32)


def _escala_de_puntos(g: dict, paso: float, semilla: int) -> tuple[np.ndarray, np.ndarray]:
    """Cuánto cubre de verdad cada `cantidad`, medido sobre un tono parejo: sirve para pedir el tono y no la cantidad."""
    def hacer():
        muestra = {k: v[:400, :400] for k, v in g.items()}
        x = np.linspace(0, 1, 21, dtype=np.float32)
        cubre = [float(_puntos(np.full_like(muestra["d"], v), muestra, paso).mean()) for v in x]
        return np.maximum.accumulate(cubre) + np.arange(21) * 1e-6, x
    return _guardar(("escala", g["d"].shape, round(paso, 4), semilla), hacer)


def _picado(tono: np.ndarray, p: dict, semilla: int, q: float | None) -> np.ndarray:
    h, w = tono.shape
    paso = h / p["lineas"]
    c = _contorno(tono, h, 1.5) * p["contorno"]           # el contorno se pica más apretado
    t = np.clip(0.94 * np.clip((0.96 - tono) / 0.96, 0, 1) ** 1.25 + np.clip(-c * 5, 0, 0.5), 0, 0.96)
    g = _golpes(h, w, paso, semilla)
    cubre, cantidad = _escala_de_puntos(g, paso, semilla)
    x = np.interp(t, cubre, cantidad).astype(np.float32)[g["cy"], g["cx"]]
    if q is not None and q < 1:
        x = x * _barrido(h, w, q, semilla)[g["cy"], g["cx"]]
    return _puntos(x, g, paso)


# ── La estampa: la tinta en el papel ──────────────────────────────────────────────────────────────────────

def _estampar(tinta: np.ndarray, tonal: np.ndarray | None, p: dict, semilla: int) -> np.ndarray:
    h, w = tinta.shape
    colores = [_rgb(x) for x in (p["tintas"] or [HUESO, NOCHE])]
    if p["dibuja"] == "luz":                               # el fondo es la plancha oscura o la piedra, no un papel
        piedra = (p["papel"] * _piedra(h, w, semilla))[..., None]
        fondo = np.clip(colores[0] * (1 + piedra) + 0.012 * piedra, 0, 1)
    else:
        fondo = _guardar(("hoja", h, w, tuple(colores[0]), p["papel"]), lambda: _papel(colores[0], h, w, p["papel"]))
    if tonal is not None:
        corrida = np.roll(tonal, (max(1, round(h / 360)), -max(1, round(h / 300))), (0, 1))   # no calzan del todo
        fondo = fondo * (1 - corrida[..., None]) + colores[2] * corrida[..., None]
    pareja = _guardar(("pareja", h, w, semilla), lambda: 1 + 0.012 * _grano(
        np.random.default_rng([semilla, A._num("pareja")]), h, w, h / 45))
    carga = np.clip(tinta * 0.98 * np.minimum(pareja, 1.02), 0, 1)[..., None]
    sale = fondo * (1 - carga) + colores[1] * carga
    if p["dibuja"] == "luz" and p["tecnica"] == "picado":  # el golpe hunde la piedra: sombra de un lado del hueco
        hueco = tinta - np.roll(tinta, (1, 1), (0, 1))
        sale = sale * (1 - 0.45 * np.clip(hueco, 0, 1))[..., None]
    return sale


def _piedra(h: int, w: int, semilla: int) -> np.ndarray:
    def hacer():
        r = np.random.default_rng([semilla, A._num("piedra")])
        return (0.10 * _grano(r, h, w, h / 5) + 0.07 * _grano(r, h, w, h / 24)
                + 0.07 * _grano(r, h, w, max(1.3, h / 300))).astype(np.float32)
    return _guardar(("piedra", h, w, semilla), hacer)


def _velo(h: int, w: int, semilla: int) -> np.ndarray:
    """La tinta que queda en el cobre después de limpiarlo con la mano: un velo con las pasadas, más cargado en el borde."""
    def hacer():
        r = np.random.default_rng([semilla, A._num("velo")])
        pasadas = _ampliar(r.standard_normal((max(2, h // 12), 5)).astype(np.float32), h, w)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        borde = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / h
        return (0.030 + 0.012 * pasadas / (np.abs(pasadas).max() + 1e-6) + 0.05 * np.exp(-borde / 0.03)).astype(np.float32)
    return _guardar(("velo", h, w, semilla), hacer)


def _en_el_papel(estampa: np.ndarray, p: dict, h: int, w: int, semilla: int) -> np.ndarray:
    """La estampa en su hoja: el margen limpio y la huella que deja la plancha de metal al pasar por el tórculo."""
    ih, iw = estampa.shape[:2]
    y, x = (h - ih) // 2, (w - iw) // 2
    hoja = _papel(_rgb((p["tintas"] or [HUESO])[0]), h, w, p["papel"]).copy()
    hoja[y:y + ih, x:x + iw] = estampa
    if p["tecnica"] in ("cobre", "acido"):
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        borde = max(2.0, h / 110)                          # la plancha es un poco más grande que el dibujo
        fuera = np.maximum(np.maximum(y - borde - yy, yy - (y + ih - 1 + borde)),
                           np.maximum(x - borde - xx, xx - (x + iw - 1 + borde)))
        g = max(1.0, h / 360)
        lado = np.where(yy * iw + xx * ih < h * iw / 2 + w * ih / 2, 1.0, -1.0)
        hoja *= (1 - 0.13 * lado * np.exp(-((fuera / g) ** 2)) + 0.05 * lado * np.exp(-(((fuera - 2 * g) / g) ** 2)))[..., None]
        dentro = (fuera < 0) & ~((yy >= y) & (yy < y + ih) & (xx >= x) & (xx < x + iw))
        hoja[dentro] *= 0.955
    return hoja


def avance(t: float, p: dict) -> float | None:
    """Cuánto lleva grabada la plancha en el segundo `t` (0 a 1), o None si ya está entera. Cada `cada` segundos empieza
    una nueva, desde el papel limpio."""
    if p["tallar"] <= 0:
        return None
    q = (t % p["cada"]) / p["tallar"]
    return q if q < 1 else None


def grabado(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    """El aparato: la imagen (RGB 0–1) grabada y estampada."""
    from PIL import Image

    h, w = img.shape[:2]
    e = ctx.estado.setdefault(("grabado", ctx.paso), {})
    semilla = ctx.semilla * 100 + ctx.paso
    por_segundo = _planchas(p["planchas"])
    n = int(math.floor(ctx.t * por_segundo + 1e-6)) if por_segundo else ctx.k
    ih, iw = h, w
    if p["margen"]:
        m = int(round(p["margen"] * h))
        ih, iw = h - 2 * m, w - 2 * m
        img = np.asarray(Image.fromarray(A._ocho_bits(img)).resize((iw, ih), Image.BICUBIC), np.float32) / 255
    seguido = e.get("k") == ctx.k - 1
    luces = _recordar(_desenfocar(img @ LUMA, max(0.5, ih / 900)), _ventana(p["memoria"], ctx.fps), e, ctx.k)
    if seguido and por_segundo and e.get("plancha") == n:
        return e["estampa"].copy()                         # la plancha se repite; la memoria sigue andando
    tono = _tono(_promediar(luces), p, e["exposicion"])
    if p["dibuja"] == "luz":
        tono = 1 - tono
    q = avance(ctx.t, p)
    tonal = None
    if p["tecnica"] == "cobre":
        tinta = _cobre(tono, p, semilla, q)
    elif p["tecnica"] == "madera":
        tinta, tonal = _madera(tono, p, semilla, q)
    elif p["tecnica"] == "acido":
        tinta = _acido(tono, p, semilla, q)
    else:
        tinta = _picado(tono, p, semilla, q)
    sale = _estampar(tinta, tonal, p, semilla)
    if p["tecnica"] in ("cobre", "acido") and p["dibuja"] == "sombra":
        v = _velo(ih, iw, semilla)[..., None]
        sale = sale * (1 - v) + _rgb((p["tintas"] or [HUESO, NOCHE])[1]) * v
    if p["margen"]:
        sale = _en_el_papel(sale, p, h, w, semilla)
    sale = np.clip(sale, 0, 1).astype(np.float32)
    e["plancha"], e["estampa"] = n, sale
    return sale.copy()


APARATOS = {"grabado": grabado}
