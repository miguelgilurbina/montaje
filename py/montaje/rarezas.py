"""Más aparatos raros: la televisión de disco, la cámara de juguete de cassette, el haz que dibuja contornos y la piel que
crece (cuatro aparatos de imagen de la mesa).

Son K12, K14, K28 y K29 de PROPUESTAS.md. Miguel, el 2026-12-14: «sacar más filtros y formas de editar y modificar
video». No se parecen entre sí: cada uno es una manera distinta de que una imagen exista.

- **`nipkow`**: la televisión mecánica de fines de los años 20. Un disco con una espiral de agujeros gira delante de una
  lámpara de neón: cada agujero barre una línea, que es un arco, y la imagen sale angosta, alta y naranja. El que emite
  tiene otro disco igual; si el motor del que recibe no va a la misma velocidad, la imagen se pasea y se inclina. Aquí
  el disco se simula: la señal es una sola fila de líneas, y el que recibe la lee con su propia fase (`fase`, `pierde`).
  Con `zonas`, varios discos lado a lado, cada uno con su motor, para llenar una pantalla ancha.
- **`camarita`**: la cámara de juguete de 1987 que grababa video en un cassette de audio: blanco y negro, 120 × 90
  puntos, 15 cuadros por segundo, dentro de un marco negro grueso. El sensor arrastra lo claro, el contraste es duro y
  la cinta corre a varias veces su velocidad. `pilas` es cuánto se gastaron: con las pilas en las últimas se saltan
  cuadros, la imagen se comba y se apaga.
- **`vectores`**: la imagen dibujada por un haz que recorre sus contornos, como en una pantalla de vectores. Brilla más donde
  va lento (las esquinas), el fósforo se apaga de a poco y entre un trazo y otro se adivina el salto. Con `onda`, el
  audio del video corre por los trazos y los hace vibrar. Para que el recorrido no salte de un cuadro a otro, los
  contornos son los cruces por cero de una resta de desenfoques (se mueven de a poco, no aparecen de golpe), los flojos
  se apagan en vez de cortarse y el orden del recorrido depende sólo de dónde está cada trazo.
- **`reaccion`**: dos sustancias que se gastan y se esparcen a distinta velocidad hacen manchas, laberintos y ramas (el
  modelo de Gray y Scott; la idea de que así se pintan las pieles de los animales es de Turing, 1952). La luz del video
  decide qué sale en cada lugar: en lo claro, pintas; en el medio, laberinto; en lo oscuro, mancha entera. `modo`:
  `piel` (la imagen con la piel de un animal), `coral` (algo que crece sobre lo oscuro) o `mascara` (lo que hizo la
  cadena entra sólo en el dibujo).

La memoria de `reaccion` sería infinita, y el video se procesa en pedazos. Por eso crece en turnos de `ciclo` segundos.
En la piel hay siempre dos turnos a la vez, con la misma semilla: uno maduro, que se ve, y uno que crece debajo; como la
imagen les manda lo mismo, llegan a dibujos parecidos y el cambio no se nota. En el coral el turno se ve: brota, crece y
se retira.

Lo que es de memoria y no se pudo comprobar esta noche (sin red) va marcado [sin verificar]: las 30 líneas y las 12,5
vueltas por segundo del disco, los 120 × 90 puntos y los 15 cuadros de la cámara. Los niveles, mirados en las hojas.
"""

from __future__ import annotations

import math

import numpy as np

from . import analogo as A
from .pelicula import _ampliar, _resplandor, evento_con_id

LUMA = np.array([0.299, 0.587, 0.114], np.float32)
MODOS = ("piel", "coral", "mascara")
FOSFOROS = {"verde": (0.35, 1.0, 0.45), "azul": (0.42, 0.74, 1.0), "ambar": (1.0, 0.66, 0.2), "hueso": (0.95, 0.92, 0.83)}
TINTAS_HAZ = (*FOSFOROS, "imagen")

POR_DEFECTO = {
    "nipkow": {"zonas": 1, "lineas": 30, "x": 0.5, "curva": 1.0, "pierde": 0.3, "por_minuto": 5.0, "fase": 0.0, "contraste": 0.5,
               "brillo": 0.6, "ruido": 0.3, "sonido": "ninguno"},
    "camarita": {"cuadros": 15.0, "marco": 0.11, "arrastre": 0.5, "contraste": 0.5, "filo": 0.5, "cinta": 0.4, "pilas": 0.0,
                 "sonido": "ninguno"},
    "vectores": {"detalle": 0.5, "umbral": 0.35, "trazo": 1.0, "puntos": 0.6, "saltos": 0.25, "persistencia": 0.45, "onda": 0.0, "fondo": 0.0,
            "tinta": "verde"},
    "reaccion": {"modo": "piel", "ciclo": 6.0, "escala": 1.0, "rapidez": 1.0, "imagen": 0.7, "fuerza": 0.85, "relieve": 0.4, "tintas": None},
}
RANGOS = {
    "nipkow": {"zonas": (1, 6), "lineas": (12, 90), "x": (0, 1), "curva": (0, 3), "pierde": (0, 1), "por_minuto": (0, 20), "fase": (-2, 2),
               "contraste": (0, 1), "brillo": (0, 1), "ruido": (0, 1), "sonido": ("ninguno", "motor")},
    "camarita": {"cuadros": (5, 30), "marco": (0, 0.3), "arrastre": (0, 1), "contraste": (0, 1), "filo": (0, 1), "cinta": (0, 1),
                 "pilas": (0, 1), "sonido": ("ninguno", "motor")},
    "vectores": {"detalle": (0, 1), "umbral": (0, 1), "trazo": (0.3, 3), "puntos": (0, 2), "saltos": (0, 1), "persistencia": (0, 0.9),
            "onda": (0, 1), "fondo": (0, 1), "tinta": TINTAS_HAZ},
    "reaccion": {"modo": MODOS, "ciclo": (2, 7.5), "escala": (0.5, 3), "rapidez": (0.2, 2), "imagen": (0, 1), "fuerza": (0, 1),
                 "relieve": (0, 1)},
}
CONSEJO = {"reaccion": "baja el `ciclo` de la reacción", "camarita": "sube los `cuadros` de la camarita"}
DESCRIPCION = {
    "nipkow": "La televisión de disco de 1928: treinta líneas curvas, angosta y naranja, que se pasea cuando el motor pierde la velocidad.",
    "camarita": "La cámara de juguete que grababa video en un cassette de audio: gris, con pocos puntos, marco negro y arrastre.",
    "vectores": "La pantalla de vectores: un haz que recorre los contornos de la imagen y brilla donde va lento.",
    "reaccion": "La reacción y difusión: manchas, laberintos y corales que crecen desde la luz de la imagen.",
}


def _hex(c: str) -> np.ndarray:
    return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def errores(nombre: str, a: dict) -> list[str]:
    mal = []
    for k in ("zonas", "lineas"):
        if nombre == "nipkow" and k in a and (isinstance(a[k], bool) or not isinstance(a[k], int)):
            mal.append(f"nipkow.{k}: un número entero")
    t = a.get("tintas")
    if nombre == "reaccion" and t is not None and (
            not isinstance(t, list) or len(t) != 3 or not all(isinstance(c, str) and len(c) == 7 and c[0] == "#" for c in t)):
        mal.append("reaccion.tintas: tres colores #rrggbb (en la piel: la sombra, la luz y la mancha; en el coral: lo hondo, el medio y "
                   "la punta), o nada")
    return mal


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    n = 0
    for i, (nombre, p) in enumerate(pasos):
        if solo is not None and i != solo:
            continue
        if nombre == "nipkow":          # lo que el disco tardó en dar la última vuelta
            n = max(n, _vuelta(fps) + 1)
        elif nombre == "camarita":      # las exposiciones que arrastra, y las que las pilas se saltaron
            n = max(n, int(math.ceil((EXPOSICIONES + 1) * (SALTOS if p["pilas"] else 1) * fps / min(p["cuadros"], fps))) + 2)
        elif nombre == "vectores":           # el fósforo, hasta que no se ve
            n = max(n, 3 + _fosforo_dura(p["persistencia"], fps))
        elif nombre == "reaccion":      # un turno entero
            n = max(n, int(math.ceil(p["ciclo"] * fps)) + 2)
    return n


# ── Piezas ─────────────────────────────────────────────────────────────────

def _caja(x: np.ndarray, h: int, w: int) -> np.ndarray:
    """Un plano de números más chico, cada punto con el promedio de lo que cubre."""
    from PIL import Image

    return np.asarray(Image.fromarray(np.ascontiguousarray(x, np.float32)).resize((w, h), Image.BOX), np.float32)


def _escalon(x: np.ndarray, a: float, b: float) -> np.ndarray:
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def _pareja(luz: np.ndarray, medio: float = 0.46) -> np.ndarray:
    """La luz con su rango entero y el medio en su lugar, como la exposición automática: en una escena de noche, lo que hay
    en la penumbra (una cara) sube; en una de día, baja un poco."""
    muestra = luz[:: max(1, luz.shape[0] // 120), :: max(1, luz.shape[1] // 160)]
    a, b = (float(v) for v in np.percentile(muestra, (2, 98)))
    falta, centro = max(0.0, 0.15 - (b - a)), (a + b) / 2       # una imagen casi lisa se queda en su gris
    a, b = a - falta * centro, b + falta * (1 - centro)
    x = np.clip((luz - a) / (b - a), 0, 1)
    m = float(np.clip((np.median(muestra) - a) / (b - a), 0.03, 0.97))
    return (x ** float(np.clip(math.log(medio) / math.log(m), 0.42, 1.5))).astype(np.float32)


# ── La televisión de disco ─────────────────────────────────────────────────

#: Las vueltas por segundo del disco: una imagen por vuelta [sin verificar: la cifra de las 30 líneas de la BBC].
VUELTAS = 12.5
#: Alto contra ancho de lo que barre un disco de 30 líneas: 7 a 3 [sin verificar].
PROPORCION = 3 / 7
#: Las muestras de una línea, y la parte de abajo de cada una que va en negro (el sincronismo).
PUNTOS, SINCRONISMO = 160, 0.035
#: Lo que dura la imagen que se escapa (s).
ESCAPE = 3.2
_DISCOS: dict = {}


def _vuelta(fps: float) -> int:
    return int(math.ceil(fps / VUELTAS))


def _ventanas(h: int, w: int, zonas: int) -> tuple[float, float]:
    """El alto y el ancho de la ventana de cada disco: lo más grande que cabe."""
    alto = min(0.94 * h, 0.97 * w / zonas / PROPORCION)
    return alto, alto * PROPORCION


def _disco(h: int, w: int, zonas: int, lineas: int, curva: float, semilla: int) -> dict:
    """Lo que no cambia: de qué línea y qué altura de la línea es cada punto del cuadro, y cuánto deja pasar su agujero."""
    clave = (h, w, zonas, lineas, round(curva, 3), semilla)
    if clave in _DISCOS:
        return _DISCOS[clave]
    _DISCOS.clear()
    alto, ancho = _ventanas(h, w, zonas)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    y = yy + 0.5 - h / 2
    r = np.random.default_rng([semilla, A._num("agujeros")])
    # Entre un agujero y el siguiente hay una vuelta partida por las líneas: eso, medido en la ventana, es su alto. De ahí
    # sale cuánto se curva cada línea. Con `curva` el disco es más chico (o más grande) que el de verdad.
    radio = alto / (2 * math.pi / lineas) * (30 / lineas) if curva else 0.0
    radio = radio / curva if curva else 1e6
    trozos = []
    for z in range(zonas):
        x = xx + 0.5 - (w / 2 + (z - (zonas - 1) / 2) * ancho)
        lejos = np.hypot(x + radio, y)
        u = ((lejos - radio) / ancho + 0.5) * lineas
        v = np.arctan2(y, x + radio) * radio / alto + 0.5
        dentro = np.flatnonzero((u > -0.5) & (u < lineas + 0.5) & (v >= 0) & (v < 1))
        u, v = u.ravel()[dentro], v.ravel()[dentro]
        # Los agujeros no quedaron perfectos: unos un poco corridos (las líneas se pisan o dejan ver el negro entre dos),
        # otros un poco más grandes (más luz).
        centro = np.arange(lineas) + 0.5 + r.normal(0, 0.05, lineas)
        paso = 1 + r.normal(0, 0.06, lineas)
        bordes = np.clip(np.minimum(v, 1 - v) * alto / 1.5, 0, 1)
        for vecina in (-1, 0, 1):
            i = np.floor(u).astype(np.int32) + vecina
            vale = (i >= 0) & (i < lineas)
            i = np.clip(i, 0, lineas - 1)
            lo_que_pasa = np.clip((0.56 - np.abs(u - centro[i])) / 0.2, 0, 1) * vale * paso[i] * bordes
            hay = lo_que_pasa > 0
            j = v[hay] * PUNTOS - 0.5
            j0 = np.clip(np.floor(j).astype(np.int32), 0, PUNTOS - 2)
            trozos.append((dentro[hay], (z * lineas + i[hay]) * PUNTOS + j0, np.clip(j - j0, 0, 1).astype(np.float32),
                           lo_que_pasa[hay].astype(np.float32)))
    d = {"donde": np.concatenate([t[0] for t in trozos]), "de": np.concatenate([t[1] for t in trozos]),
         "entre": np.concatenate([t[2] for t in trozos]), "pasa": np.concatenate([t[3] for t in trozos])}
    # La chapa del disco alrededor de la ventana: gira, así que sus marcas se ven como aros finos.
    aros = r.random(4096).astype(np.float32)
    x = xx + 0.5 - (w / 2 - (zonas - 1) / 2 * ancho)
    lejos = np.hypot(x + radio, y) if curva else x + 1e4
    marca = np.interp((lejos / max(1.0, h / 360)) % 4095, np.arange(4096), aros).astype(np.float32)
    orilla = radio + ancho * (zonas - 0.5 + 0.16)
    d["chapa"] = ((0.35 + 0.65 * marca) * np.clip((orilla - lejos) / 2 + 0.5, 0, 1)).astype(np.float32)
    # Dónde mira cada punto de cada línea, en el cuadro que se transmite (medido desde el centro de las ventanas).
    angulo = ((np.arange(PUNTOS) + 0.5) / PUNTOS - 0.5) * alto / radio
    distancia = radio + ((np.arange(lineas) + 0.5) / lineas - 0.5) * ancho
    d["y"] = (distancia[:, None] * np.sin(angulo)[None, :]).astype(np.float32)
    d["x"] = (distancia[:, None] * np.cos(angulo)[None, :] - radio).astype(np.float32)
    _DISCOS[clave] = d
    return d


def escape(u: float, vueltas: int) -> float:
    """Cuánto se corrió la imagen (en altos de la ventana) en la parte `u` de un escape: se suelta, da `vueltas`, alguien
    frena el disco con el dedo y vuelve, con un vaivén al engancharse."""
    sube = float(_escalon(np.float32(u), 0.0, 0.5)) - float(_escalon(np.float32(u), 0.5, 0.86))
    cola = 0.05 * math.sin((u - 0.86) * 60) * math.exp(-(u - 0.86) * 30) if u > 0.86 else 0.0
    return vueltas * sube + cola


def fase_del_motor(t: np.ndarray, p: dict, semilla: int, zona: int) -> np.ndarray:
    """La fase del que recibe contra la del que emite en los segundos `t`, en altos de la ventana."""
    base = p["fase"]
    pierde = p["pierde"]
    sale = np.empty(len(t), np.float32)
    for n, s in enumerate(t):
        f = base
        if pierde:
            f += pierde * (0.10 * A.suave(semilla, f"motor{zona}", s, 0.22) + 0.015 * A.suave(semilla, f"correa{zona}", s, 2.3))
            ev = evento_con_id(semilla, f"escape{zona}", s, p["por_minuto"], ESCAPE)
            if ev is not None:
                r = np.random.default_rng([semilla, zona, ev[1]])
                f += escape(ev[0], int(r.integers(1, 4)) * (1 if r.random() < 0.5 else -1))
        sale[n] = f
    return sale


def _transmitir(img: np.ndarray, p: dict, d: dict, zonas: int, lineas: int, ctx) -> np.ndarray:
    """La señal de un cuadro: (zonas, líneas × puntos), de 0 a 1, como la daba la fotocelda y la dejaba pasar el canal."""
    from scipy import ndimage

    h, w = img.shape[:2]
    alto, ancho = _ventanas(h, w, zonas)
    n = max(1, int(ancho / lineas / 2.5))
    luz = img @ LUMA
    chica = _caja(luz, h // n, w // n) if n > 1 else luz
    chica = _pareja(chica)
    chica = chica + 0.6 * (chica - ndimage.gaussian_filter(chica, alto * 0.05 / n))  # la lámpara tiene poco rango: lo que importa es lo de cerca
    chica = ndimage.gaussian_filter(chica, 0.42 * ancho / lineas / n)                # el agujero mira un lugar, no un punto
    todo = ancho * zonas
    s = min(h / alto, w / todo)                          # la escena entera a lo alto, y lo que quepa a lo ancho
    centro = s * todo / 2 + p["x"] * (w - s * todo)
    sale = []
    for z in range(zonas):
        x = centro + (d["x"] + (z - (zonas - 1) / 2) * ancho) * s
        y = h / 2 + d["y"] * s
        sale.append(ndimage.map_coordinates(chica, [y / n - 0.5, x / n - 0.5], order=1, mode="nearest").ravel())
    x = np.stack(sale)
    # El canal no deja pasar lo que cambia muy despacio (lo claro y largo se gasta) ni lo muy rápido (lo que va con la línea
    # se ablanda y cae un poco más abajo).
    lento = ndimage.uniform_filter1d(x, int(PUNTOS * 2.5), axis=1, mode="wrap")
    x = x - 0.4 * (lento - lento.mean(axis=1, keepdims=True))
    x = ndimage.gaussian_filter1d(x, 1.3, axis=1, mode="wrap")
    x = 0.75 * x + 0.25 * np.roll(x, 2, axis=1)
    c = 2.6 + 4.4 * p["contraste"]
    x = 1 / (1 + np.exp(-(x - 0.45) * c))                # la lámpara se satura de a poco, no se corta
    tope = 1 / (1 + math.exp(-0.5 * c))
    x = (x - (1 - tope)) / (2 * tope - 1) * 0.94
    if p["ruido"]:
        x = x + ctx.rng("neon").standard_normal(x.shape).astype(np.float32) * 0.09 * p["ruido"]
    return np.clip(x, 0, 1).astype(np.float32)


def _neon(x: np.ndarray) -> np.ndarray:
    """La corriente de la lámpara → su color: casi apagada es roja oscura; encendida, naranja; a tope, casi salmón."""
    tramos = np.array([0.0, 0.2, 0.5, 0.8, 1.0], np.float32)
    colores = np.array([[0.035, 0.008, 0.006], [0.25, 0.045, 0.02], [0.72, 0.21, 0.05], [1.0, 0.46, 0.13], [1.0, 0.72, 0.42]], np.float32)
    tabla = np.stack([np.interp(np.linspace(0, 1, 1024), tramos, colores[:, k]) for k in range(3)], axis=1).astype(np.float32)
    return tabla[np.clip(x * 1023, 0, 1023).astype(np.int32)]


def nipkow(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    zonas, lineas = int(p["zonas"]), int(p["lineas"])
    semilla = ctx.semilla * 100 + ctx.paso
    d = _disco(h, w, zonas, lineas, p["curva"], semilla)
    clave = ("nipkow", ctx.paso)
    filas = [*ctx.estado.get(clave, []), _transmitir(img, p, d, zonas, lineas, ctx)][-(_vuelta(ctx.fps) + 1):]
    filas = [f for f in filas if f.shape == filas[-1].shape]
    ctx.estado[clave] = filas
    # Cuándo pasó por última vez cada agujero por la ventana: el cuadro entero se arma en una vuelta.
    hace = ((ctx.t * VUELTAS - np.arange(lineas) / lineas) % 1.0) / VUELTAS
    atras = np.minimum(np.rint(hace * ctx.fps).astype(int), len(filas) - 1)
    total = lineas * PUNTOS
    recibe = np.empty((zonas, lineas, PUNTOS), np.float32)
    j = np.arange(PUNTOS, dtype=np.float32)
    for z in range(zonas):
        fase = fase_del_motor(ctx.t - hace, p, semilla, z)
        # El que recibe lee la señal en su propia hora: una fase es leer más arriba o más abajo, y lo que se sale de una línea
        # sigue en la de al lado.
        lugar = ((np.arange(lineas) + fase)[:, None] * PUNTOS + j) % total
        a = lugar.astype(np.int32) % total
        f = lugar - np.floor(lugar)
        senal = np.stack(filas)[:, z]                    # (cuadros, total)
        cual = (len(filas) - 1 - atras)[:, None]
        v = senal[cual, a] * (1 - f) + senal[cual, (a + 1) % total] * f
        en_la_linea = (lugar % PUNTOS) / PUNTOS
        recibe[z] = v * np.clip((1 - SINCRONISMO - en_la_linea) * 60 + 0.5, 0, 1)
    # Filmada, la imagen nunca está pareja: una franja más clara cruza de línea en línea. Despacio y poca, para no parpadear.
    franja = 1 + 0.13 * np.cos(2 * np.pi * (np.arange(lineas) / lineas - 0.31 * ctx.t))
    corriente = (recibe * franja[None, :, None]).reshape(-1)
    luz = np.bincount(d["donde"], (corriente[d["de"]] * (1 - d["entre"]) + corriente[d["de"] + 1] * d["entre"]) * d["pasa"], h * w)
    cubre = np.bincount(d["donde"], d["pasa"], h * w)
    luz = luz.reshape(h, w).astype(np.float32)
    sale = _neon(luz * (0.72 + 0.4 * p["brillo"])) * np.clip(cubre, 0, 1).reshape(h, w, 1).astype(np.float32)
    derrame = np.clip(_resplandor(luz, h * 0.16) * 1.6, 0, 1) * p["brillo"]
    cerca = np.clip(_resplandor(luz, h * 0.012), 0, 1) * p["brillo"]
    sale = sale + (derrame * (0.05 + 0.55 * d["chapa"]))[..., None] * np.array([1.0, 0.36, 0.12], np.float32)
    sale = sale + (cerca * 0.16)[..., None] * np.array([1.0, 0.4, 0.14], np.float32)
    return np.clip(sale, 0, 1).astype(np.float32)


# ── La cámara de juguete de cassette ───────────────────────────────────────

FILAS, COLUMNAS = 90, 120          # [sin verificar]
#: Cuántas exposiciones recuerda el sensor, y cada cuántas hay una que no se salta aunque no queden pilas.
EXPOSICIONES, SALTOS = 6, 3


def exposicion(t: float, cuadros: float) -> int:
    """Qué exposición es la del segundo t."""
    return int(math.floor(t * cuadros + 1e-6))


def _escala(n: int, alto: int, dureza: float) -> np.ndarray:
    """La matriz que lleva `n` puntos a `alto` pixeles: cada punto se adivina (con `dureza` 1 se pasa de uno a otro en línea
    recta; más, los puntos quedan más cuadrados)."""
    lugar = (np.arange(alto) + 0.5) * n / alto - 0.5
    a = np.floor(lugar)
    f = np.clip((lugar - a - 0.5) * dureza + 0.5, 0, 1)
    m = np.zeros((alto, n), np.float32)
    fila = np.arange(alto)
    np.add.at(m, (fila, np.clip(a, 0, n - 1).astype(int)), 1 - f)
    np.add.at(m, (fila, np.clip(a + 1, 0, n - 1).astype(int)), f)
    return m


def _tomar(img: np.ndarray, p: dict) -> np.ndarray:
    """Una exposición: el centro a 4:3, en gris, en los pocos puntos del sensor."""
    from scipy import ndimage

    h, w = img.shape[:2]
    cw = min(w, int(round(h * 4 / 3)))
    ch = min(h, int(round(w * 3 / 4)))
    luz = img[(h - ch) // 2:(h + ch) // 2, (w - cw) // 2:(w + cw) // 2] @ LUMA
    x = _pareja(_caja(luz, FILAS, COLUMNAS), 0.44)
    if p["filo"]:   # el realce de bordes, sobre todo de lado: el halo que hace ver dibujado todo
        x = x + p["filo"] * (1.3 * (x - ndimage.gaussian_filter1d(x, 1.4, axis=1)) + 0.5 * (x - ndimage.gaussian_filter1d(x, 1.2, axis=0)))
    c = 1.0 + 3.4 * p["contraste"]
    return (1 / (1 + np.exp(-(x - 0.45) * (3.2 + c * 1.6)))).astype(np.float32)


def _se_salta(semilla: int, n: int, pilas: float) -> bool:
    return pilas > 0 and n % SALTOS != 0 and np.random.default_rng([semilla, A._num("pilas"), n + 1_000_000]).random() < 0.85 * pilas


def camarita(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    semilla = ctx.semilla * 100 + ctx.paso
    cuadros = min(p["cuadros"], ctx.fps)
    pilas = p["pilas"]
    n = exposicion(ctx.t, cuadros)
    clave = ("camarita", ctx.paso)
    est = ctx.estado.setdefault(clave, {"ultima": None, "pila": []})
    if est["ultima"] != n or not est["pila"]:
        primera = not est["pila"]
        est["ultima"] = n
        if primera or not _se_salta(semilla, n, pilas):
            est["pila"] = [*est["pila"], (n, _tomar(img, p))][-(EXPOSICIONES + 1):]
            est["vista"] = None
    if est.get("vista") is None:
        est["vista"] = _revelar(est["pila"], p, semilla)
    x = est["vista"]
    # La cinta de audio: cada línea llega un poco antes o un poco después, y con las pilas bajas la imagen se comba.
    rng = np.random.default_rng([semilla, A._num("cinta-chica"), n])
    fila = np.arange(FILAS, dtype=np.float32)
    corre = p["cinta"] * (0.9 * np.sin(2 * np.pi * (fila / 37 + 0.8 * ctx.t)) * A.suave(semilla, "carrete", ctx.t, 0.7)
                          + 0.28 * rng.standard_normal(FILAS))
    if pilas:
        falla = float(_escalon(np.float32(pilas), 0.15, 1.0))
        corre = corre + falla * (9 * np.sin(2 * np.pi * (fila / 75 + 0.16 * ctx.t)) * (0.7 + 0.5 * A.suave(semilla, "flojo", ctx.t, 0.3))
                                 + 22 * np.exp(-fila / 14) * (0.7 + 0.4 * A.suave(semilla, "punta", ctx.t, 0.5)))
    columna = np.arange(COLUMNAS, dtype=np.float32)
    ruido = rng.standard_normal((FILAS, COLUMNAS)).astype(np.float32)
    ruido = (ruido + np.roll(ruido, 1, 1) + np.roll(ruido, 2, 1)) / 1.73      # la cinta ensucia a lo largo de la línea
    sucio = p["cinta"] * (0.035 + 0.05 * pilas)
    x = np.stack([np.interp(columna - corre[y], columna, x[y]) for y in range(FILAS)]) + ruido * sucio * (1.2 - 0.6 * x)
    for y in np.flatnonzero(rng.random(FILAS) < p["cinta"] * (0.012 + 0.05 * pilas)):    # donde la cinta no tiene óxido
        a = int(rng.integers(0, COLUMNAS - 8))
        x[y, a:a + int(rng.integers(5, 40))] = rng.choice([0.04, 0.95], p=[0.35, 0.65])
    if pilas:   # se va la luz: menos rango, más gris, y al final nada
        apaga = float(_escalon(np.float32(pilas), 0.35, 1.0))
        x = x * (1 - 0.62 * apaga) + 0.06 * apaga
        x = x * float(1 - _escalon(np.float32(pilas), 0.95, 1.0))
    x = np.clip(x, 0, 1).astype(np.float32)
    # La imagen, chica y al medio: el marco negro.
    alto = max(FILAS, int(round(min(h * (1 - 2 * p["marco"]), w * (1 - p["marco"]) * 0.75))))
    ancho = int(round(alto * 4 / 3))
    llenar = p["marco"] <= 0.001
    if llenar:
        ancho = w
        alto = h
    my, mx = _matrices(alto, ancho)
    if llenar and w / h > 4 / 3:      # sin marco, la imagen llena el cuadro y se pierde un poco arriba y abajo
        sobra = (1 - (4 / 3) / (w / h)) / 2
        my = _escala(FILAS, int(round(h / (1 - 2 * sobra))), 2.6)
        y0 = (my.shape[0] - h) // 2
        my = my[y0:y0 + h]
    grande = my @ x @ mx.T
    lineas = 1 - 0.10 * (np.cos(2 * np.pi * np.arange(alto) * FILAS / alto) * 0.5 + 0.5) if alto > FILAS * 3 else np.ones(alto)
    grande = grande * lineas[:, None].astype(np.float32)
    sale = np.zeros((h, w), np.float32)
    y0, x0 = (h - alto) // 2, (w - ancho) // 2
    sale[y0:y0 + alto, x0:x0 + ancho] = grande[:h, :w]
    return np.clip(sale[..., None] * np.array([0.95, 0.985, 1.0], np.float32), 0, 1).astype(np.float32)


_MATRICES: dict = {}


def _matrices(alto: int, ancho: int) -> tuple[np.ndarray, np.ndarray]:
    if (alto, ancho) not in _MATRICES:
        _MATRICES.clear()
        _MATRICES[alto, ancho] = (_escala(FILAS, alto, 2.6), _escala(COLUMNAS, ancho, 1.7))
    return _MATRICES[alto, ancho]


def _revelar(pila: list[tuple[int, np.ndarray]], p: dict, semilla: int) -> np.ndarray:
    """Lo que el sensor entrega: la última exposición con lo que quedó de las anteriores. Lo claro se queda más."""
    ahora = pila[-1][1]
    if not p["arrastre"] or len(pila) < 2:
        return ahora
    a = 0.35 + 0.6 * p["arrastre"]
    suma, pesos, cola = ahora.copy(), 1.0, np.zeros_like(ahora)
    for edad, (_, x) in enumerate(reversed(pila[:-1]), start=1):
        peso = a ** edad * (1 - edad / (EXPOSICIONES + 1))      # llega a cero antes de olvidarse: nada se corta de golpe
        suma += peso * x
        pesos += peso
        cola = np.maximum(cola, x * peso)
    mezcla = 0.75 * p["arrastre"]
    return np.maximum(ahora * (1 - mezcla) + suma / pesos * mezcla, cola * (0.4 + 0.6 * p["arrastre"])).astype(np.float32)


# ── El haz ─────────────────────────────────────────────────────────────────

#: El alto al que se buscan los contornos (la pantalla de vectores no tiene líneas, pero la imagen sí).
ALTO_CONTORNO = 270


def _apaga(persistencia: float, fps: float) -> float:
    """Cuánto queda del trazo de un cuadro al siguiente (la perilla está dicha a 24 cuadros por segundo)."""
    return persistencia ** (24.0 / fps) if persistencia > 0 else 0.0


def _fosforo_dura(persistencia: float, fps: float) -> int:
    d = _apaga(persistencia, fps)
    return int(math.ceil(math.log(0.0004) / math.log(d))) if d > 0 else 0


def _curva_de_hilbert(x: np.ndarray, y: np.ndarray, orden: int = 6) -> np.ndarray:
    """El lugar de cada punto (0 a 1) en una curva que pasa por todo el cuadro sin saltar: lo que está cerca queda cerca."""
    n = 1 << orden
    xi = np.clip((x * n).astype(np.int64), 0, n - 1)
    yi = np.clip((y * n).astype(np.int64), 0, n - 1)
    d = np.zeros_like(xi)
    s = n // 2
    while s:
        rx = (xi & s) > 0
        ry = (yi & s) > 0
        d += s * s * ((3 * rx) ^ ry)
        gira = ~ry
        refleja = gira & rx
        xi = np.where(refleja, n - 1 - xi, xi)
        yi = np.where(refleja, n - 1 - yi, yi)
        xi, yi = np.where(gira, yi, xi), np.where(gira, xi, yi)
        s //= 2
    return d


def recorrido(img: np.ndarray, p: dict, ctx) -> dict | None:
    """El camino del haz en este cuadro, en pixeles de la salida: `xy` (n, 2), `luz` (n, cuánto brilla cada punto), `cual` (n, de qué
    trazo es) y `codo` (n, cuánto dobla ahí)."""
    import contourpy
    from scipy import ndimage

    h, w = img.shape[:2]
    gh = min(ALTO_CONTORNO, h)
    gw = max(8, int(round(gh * w / h)))
    chica = _pareja(_caja(img @ LUMA, gh, gw), 0.5)
    clave = ("vectores-luz", ctx.paso)
    filas = [*ctx.estado.get(clave, []), chica][-3:]
    filas = [f for f in filas if f.shape == chica.shape]
    ctx.estado[clave] = filas
    pesos = np.array([0.2, 0.3, 0.5], np.float32)[-len(filas):]
    chica = sum(f * q for f, q in zip(filas, pesos / pesos.sum()))
    # En logaritmo: un borde en la penumbra vale lo mismo que uno a pleno sol.
    x = np.log(chica + 0.09)
    s = (1.1 + 3.4 * (1 - p["detalle"]) ** 1.5) * gh / 270
    a = ndimage.gaussian_filter(x, s, mode="nearest")
    b = ndimage.gaussian_filter(x, s * 1.6, mode="nearest")
    gy, gx = np.gradient(a)
    pendiente = np.hypot(gx, gy) * s
    gen = contourpy.contour_generator(z=a - b, line_type=contourpy.LineType.ChunkCombinedOffset)
    puntos, cortes = gen.lines(0.0)
    if not puntos or puntos[0] is None:
        return None
    xy, cortes = puntos[0], cortes[0].astype(np.int64)
    largo = np.diff(cortes)
    cual = np.repeat(np.arange(len(largo)), largo)
    # Qué es un borde depende de la escena: contra los más marcados de ésta, para que una imagen blanda también se dibuje.
    vara = float(np.clip(np.percentile(pendiente[::3, ::3], 92), 0.05, 0.30))
    umbral = vara * (0.18 + 1.0 * p["umbral"])
    luz = _escalon(ndimage.map_coordinates(pendiente, [xy[:, 1], xy[:, 0]], order=1, mode="nearest"), umbral * 0.7, umbral * 1.7)
    # Un trazo corto es ruido: cuanto más largo lo que brilla, más entra. Se apaga de a poco, no se corta.
    pasos = np.hypot(*np.diff(xy, axis=0, append=xy[-1:]).T)
    pasos[cortes[1:] - 1] = 0
    brilla = np.bincount(cual, luz * pasos, len(largo)) / gh
    luz = luz * _escalon(brilla, 0.03, 0.14)[cual]
    vivos = np.flatnonzero(np.bincount(cual, luz, len(largo)) > 0.05)
    if not len(vivos):
        return None
    # El orden: por dónde está el medio de cada trazo. Si aparece uno nuevo, sólo cambian los saltos de sus vecinos.
    cx = np.bincount(cual, xy[:, 0], len(largo))[vivos] / largo[vivos] / gw
    cy = np.bincount(cual, xy[:, 1], len(largo))[vivos] / largo[vivos] / gh
    vivos = vivos[np.argsort(_curva_de_hilbert(cx, cy), kind="stable")]
    nuevo = np.repeat(np.arange(len(vivos)), largo[vivos])
    indice = np.concatenate([np.arange(cortes[v], cortes[v + 1]) for v in vivos])
    xy, luz = xy[indice], luz[indice]
    # Cuánto dobla: el ángulo entre el que viene y el que sigue, tres puntos a cada lado.
    m = 3
    codo = np.zeros(len(xy), np.float32)
    if len(xy) > 2 * m:
        v1, v2 = xy[m:-m] - xy[:-2 * m], xy[2 * m:] - xy[m:-m]
        mismo = nuevo[:-2 * m] == nuevo[2 * m:]
        cruz = v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0]
        codo[m:-m] = np.abs(np.arctan2(cruz, (v1 * v2).sum(1))) * mismo
    escala = np.array([w / gw, h / gh])
    return {"xy": (xy + 0.5) * escala, "luz": luz.astype(np.float32), "cual": nuevo, "codo": codo}


def _pintar(xy: np.ndarray, peso: np.ndarray, h: int, w: int) -> np.ndarray:
    """Puntos con fracción de pixel sobre un plano: cada uno se reparte entre sus cuatro vecinos."""
    x, y = xy[:, 0] - 0.5, xy[:, 1] - 0.5
    dentro = (x >= 0) & (x < w - 1) & (y >= 0) & (y < h - 1)
    x, y, peso = x[dentro], y[dentro], peso[dentro]
    xi, yi = x.astype(np.int64), y.astype(np.int64)
    fx, fy = x - xi, y - yi
    i = yi * w + xi
    sale = np.zeros(h * w)
    for di, q in ((0, (1 - fx) * (1 - fy)), (1, fx * (1 - fy)), (w, (1 - fx) * fy), (w + 1, fx * fy)):
        sale += np.bincount(i + di, q * peso, h * w)
    return sale.reshape(h, w).astype(np.float32)


def _relleno(xy: np.ndarray, luz: np.ndarray, cual: np.ndarray, paso: float):
    """El trazo seguido: puntos intermedios cada `paso` pixeles, con su luz y el largo que cubre cada uno."""
    d = np.diff(xy, axis=0)
    mismo = cual[1:] == cual[:-1]
    largo = np.hypot(d[:, 0], d[:, 1]) * mismo
    n = np.where(largo > 0, np.ceil(largo / paso), 0).astype(np.int64)
    k = np.repeat(np.arange(len(n)), n)
    f = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + 0.5) / n[k]
    return xy[k] + d[k] * f[:, None], luz[k] * (1 - f) + luz[k + 1] * f, k, f, largo[k] / n[k], d[k] / np.maximum(largo[k], 1e-6)[:, None]


def _vibrar(xy: np.ndarray, k: np.ndarray, cada: np.ndarray, normal: np.ndarray, cual: np.ndarray, luz: np.ndarray, p: dict, ctx) -> np.ndarray:
    """El audio de este instante corriendo por cada trazo: se aparta de su lugar lo que dice la onda."""
    from . import radio

    audio = radio._audio(getattr(ctx, "entrada", None))
    if audio is None or audio[0] is None:
        return xy
    x, pico = audio
    h = ctx.alto
    # Cada trazo lleva la misma onda desde su principio: un largo del alto del cuadro son 30 milésimas de segundo.
    avance = np.cumsum(cada)
    _, primero = np.unique(cual[k], return_index=True)
    s = avance - np.repeat(avance[primero], np.diff(np.append(primero, len(k))))
    fin = int(ctx.t * radio.SR)
    i = np.clip(fin - 1440 + (s / h * 0.03 * radio.SR).astype(np.int64) % 1440, 0, len(x) - 1)
    a = max(0, fin - 1500)
    tramo = x[a:max(a + 1, min(len(x), fin + 60))].mean(axis=1) / pico
    tramo = np.convolve(tramo, np.hanning(27) / np.hanning(27).sum(), mode="same")     # sin lo más agudo: sería pelusa
    onda = tramo[np.clip(i - a, 0, len(tramo) - 1)]
    return xy + normal[:, ::-1] * np.array([-1, 1]) * (onda * luz * p["onda"] * 0.045 * h)[:, None]


def vectores(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from scipy import ndimage

    h, w = img.shape[:2]
    e = h / 720
    camino = recorrido(img, p, ctx)
    canales = 3 if p["tinta"] == "imagen" else 1
    trazo = np.zeros((h, w, canales), np.float32)
    if camino is not None:
        xy, luz, cual, codo = camino["xy"], camino["luz"], camino["cual"], camino["codo"]
        fino, brillo, k, f, cada, tangente = _relleno(xy, luz, cual, 0.8 * e)
        if p["onda"]:
            fino = _vibrar(fino, k, cada, tangente, cual, brillo, p, ctx)
        # El haz tiene un cuadro para dibujarlo todo: con mucho que recorrer va más rápido y alumbra menos. Y en los codos
        # frena: ahí deja más luz.
        total = float((brillo * cada).sum()) / h
        apuro = float(np.clip((14 / max(total, 1.0)) ** 0.35, 0.6, 1.5))
        frena = 1 + 1.6 * p["puntos"] * _escalon(codo, 0.5, 1.6)
        peso = brillo * cada / e * (frena[k] * (1 - f) + frena[k + 1] * f) * apuro
        # El punto que queda donde más dobla.
        alto_ = np.zeros(len(codo), bool)
        alto_[1:-1] = (codo[1:-1] >= codo[:-2]) & (codo[1:-1] > codo[2:]) & (codo[1:-1] > 0.9)
        nudos = np.flatnonzero(alto_)
        punto = _escalon(codo[nudos], 0.9, 1.8) * luz[nudos] * p["puntos"]
        if canales == 3:
            color = _color_vivo(img)
            def tenir(q, donde):
                yi = np.clip(donde[:, 1] * color.shape[0] / h, 0, color.shape[0] - 1).astype(int)
                xi = np.clip(donde[:, 0] * color.shape[1] / w, 0, color.shape[1] - 1).astype(int)
                return q[:, None] * color[yi, xi]
            pesos, puntos = tenir(peso, fino), tenir(punto, xy[nudos])
        else:
            pesos, puntos = peso[:, None], punto[:, None]
        s = 0.75 * e * p["trazo"]
        for c in range(canales):
            linea = ndimage.gaussian_filter(_pintar(fino, pesos[:, c], h, w), max(0.55, s), truncate=3)
            gotas = ndimage.gaussian_filter(_pintar(xy[nudos], puntos[:, c], h, w), max(0.7, 2.1 * s), truncate=3)
            trazo[..., c] = linea * 1.5 + gotas * (70 * e * e * max(0.6, p["trazo"]) ** 2)
        if p["saltos"]:     # entre un trazo y el siguiente el haz va apagado y rapidísimo, pero algo se ve
            fin_ = np.flatnonzero(np.diff(cual))
            if len(fin_):
                a, b = xy[fin_], xy[fin_ + 1]
                n = np.ceil(np.hypot(*(b - a).T) / (1.2 * e)).astype(np.int64) + 1
                j = np.repeat(np.arange(len(n)), n)
                u = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + 0.5) / n[j]
                salto = _pintar(a[j] + (b - a)[j] * u[:, None], np.full(len(j), 0.085 * p["saltos"]), h, w)
                trazo += ndimage.gaussian_filter(salto, max(0.5, 0.7 * e), truncate=3)[..., None]
    clave = ("vectores", ctx.paso)
    antes = ctx.estado.get(clave)
    if antes is not None and antes.shape == trazo.shape and p["persistencia"]:
        d = _apaga(p["persistencia"], ctx.fps)
        trazo = np.maximum(trazo, antes * d)
    ctx.estado[clave] = trazo
    halo = np.stack([_resplandor(np.minimum(trazo[..., c], 2.5), 9 * e) for c in range(canales)], axis=-1)
    luz_ = np.maximum(trazo, 0) + 0.55 * np.maximum(halo, 0)
    color = np.ones(3, np.float32) if canales == 3 else np.array(FOSFOROS[p["tinta"]], np.float32)
    sale = 1 - np.exp(-luz_ * color * 1.35)
    quema = 1 - np.exp(-np.clip(luz_.max(axis=2, keepdims=True) - 1.1, 0, None) * 0.8)     # donde más pega, el fósforo se ve blanco
    sale = sale + (1 - sale) * quema * 0.75
    if p["fondo"]:
        sale = 1 - (1 - sale) * (1 - np.clip(img, 0, 1) * 0.6 * p["fondo"])
    vidrio = np.array([0.018, 0.024, 0.026], np.float32)
    return np.clip(vidrio + (1 - vidrio) * sale, 0, 1).astype(np.float32)


def _color_vivo(img: np.ndarray) -> np.ndarray:
    """El color de cada lugar, llevado a su más claro y un poco más vivo: lo que el haz de colores toma de la imagen."""
    from scipy import ndimage

    n = max(1, img.shape[0] // 90)
    h, w = img.shape[0] // n, img.shape[1] // n
    x = img[:h * n, :w * n].reshape(h, n, w, n, 3).mean(axis=(1, 3))
    x = ndimage.gaussian_filter(x, (1.2, 1.2, 0))
    maximo = x.max(axis=2, keepdims=True)
    x = x / np.maximum(maximo, 0.03)
    return np.clip(1 - (1 - x) * 1.9, 0.08, 1).astype(np.float32)


# ── La reacción y la difusión ──────────────────────────────────────────────

#: El alto de la grilla donde crece el dibujo con `escala` 1 (una raya mide unas doce celdas) y cuántos pasos da por segundo.
CELDAS, PASOS_POR_SEGUNDO = 360, 300
#: Cuánto se repone la primera sustancia y cuánto se gasta la segunda (f y k de Gray y Scott), medidos en un mapa de los dos: con
#: este f, de lo primero a lo último de k se pasa de mancha entera a agujeros, laberinto, pintas y nada.
REPONE = {"piel": 0.045, "coral": 0.037, "mascara": 0.045}
GASTA = {"piel": (0.0583, 0.0668), "coral": (0.0599, 0.0740), "mascara": (0.0583, 0.0680)}


class _Caldo:
    """Las dos sustancias de un turno. Un borde de una celda alrededor, que repite la de al lado: nada entra ni sale."""

    def __init__(self, v: np.ndarray):
        h, w = v.shape
        self.u = np.empty((h + 2, w + 2), np.float32)
        self.v = np.empty((h + 2, w + 2), np.float32)
        self.u[1:-1, 1:-1] = 1 - 2 * v
        self.v[1:-1, 1:-1] = v
        self.lados = np.empty((h + 2, w), np.float32)
        self.a, self.b, self.c = (np.empty((h, w), np.float32) for _ in range(3))

    def _vecinos(self, x: np.ndarray) -> np.ndarray:
        """El promedio de los ocho vecinos (los de las esquinas pesan un cuarto de los otros)."""
        x[0], x[-1] = x[1], x[-2]
        x[:, 0], x[:, -1] = x[:, 1], x[:, -2]
        np.add(x[:, :-2], x[:, 2:], out=self.lados)
        np.add(self.lados[:-2], self.lados[2:], out=self.a)
        np.multiply(self.a, 0.05, out=self.a)
        np.add(x[:-2, 1:-1], x[2:, 1:-1], out=self.b)
        np.add(self.b, self.lados[1:-1], out=self.b)
        np.multiply(self.b, 0.2, out=self.b)
        np.add(self.a, self.b, out=self.a)
        return self.a

    def andar(self, pasos: int, repone: float, gasta: np.ndarray) -> None:
        u, v, se_va = self.u[1:-1, 1:-1], self.v[1:-1, 1:-1], gasta + repone
        for _ in range(pasos):
            np.multiply(v, v, out=self.c)
            np.multiply(self.c, u, out=self.c)           # lo que reacciona: u · v²
            vecinos = self._vecinos(self.u)
            np.multiply(u, repone, out=self.b)
            np.subtract(vecinos, self.c, out=u)
            np.subtract(u, self.b, out=u)
            np.add(u, repone, out=u)
            vecinos = self._vecinos(self.v)              # la segunda se esparce a la mitad de la velocidad
            np.multiply(vecinos, 0.5, out=self.a)
            np.multiply(v, se_va, out=self.b)
            np.multiply(v, 0.5, out=v)
            np.add(v, self.a, out=v)
            np.add(v, self.c, out=v)
            np.subtract(v, self.b, out=v)


def turnos(t: float, ciclo: float, modo: str) -> list[tuple[int, float, float]]:
    """Los turnos que crecen en el segundo t: (número, segundo en que brotó, cuánto se ve)."""
    if modo == "coral":
        n = math.floor(t / ciclo + 1e-9)
        return [(n, n * ciclo, 1.0)]
    medio = ciclo / 2
    n = math.floor(t / medio + 1e-9)
    entra = float(_escalon(np.float32((t - n * medio) / medio), 0.55, 1.0))
    return [(n - 1, (n - 1) * medio, 1 - entra), (n, n * medio, entra)]


def _pasos_hasta(t: float, rapidez: float) -> int:
    return int(math.floor(t * PASOS_POR_SEGUNDO * rapidez + 1e-6))


def _semillas(luz: np.ndarray, modo: str, semilla: int) -> np.ndarray:
    """Dónde brota: manchas al azar (siempre las mismas), más donde es más oscuro."""
    from scipy import ndimage

    r = np.random.default_rng([semilla, A._num("brotes")])
    x = ndimage.gaussian_filter(r.random(luz.shape).astype(np.float32), 2.2)
    x = (x - x.mean()) / x.std()
    if modo == "coral":   # pocos, y sólo en lo más oscuro: lo demás lo tiene que alcanzar creciendo
        hondo = np.percentile(luz, 38)
        return np.where((x > 2.0) & (luz <= max(hondo, 0.12)), 0.3, 0).astype(np.float32)
    return np.where(x > luz * 2.2 - 0.8, 0.3, 0).astype(np.float32)


def dibujo(img: np.ndarray, p: dict, ctx) -> tuple[np.ndarray, np.ndarray]:
    """La segunda sustancia en la grilla (cuánta hay en cada lugar) y la luz pareja del cuadro, al tamaño de la imagen."""
    from scipy import ndimage

    h, w = img.shape[:2]
    modo = p["modo"]
    gh = int(np.clip(round(CELDAS / p["escala"]), 48, 720))
    gw = max(16, int(round(gh * w / h)))
    pareja = _pareja(img @ LUMA)
    luz = ndimage.gaussian_filter(_caja(pareja, gh, gw), 1.4)
    manda = p["imagen"]
    gasta0, gasta1 = GASTA[modo]
    if modo == "coral":     # crece en lo oscuro y en lo claro se muere
        gasta = gasta0 + (gasta1 - gasta0) * _escalon(luz, 0.75 - 0.55 * manda, 1.15 - 0.55 * manda)
    else:
        gasta = gasta0 + (gasta1 - gasta0) * (luz * manda + 0.5 * (1 - manda))
    gasta = gasta.astype(np.float32)
    semilla = ctx.semilla * 100 + ctx.paso
    clave = ("reaccion", ctx.paso)
    antes = ctx.estado.get(clave, {})
    ahora = {}
    suma = None
    ritmo = p["rapidez"]
    nuevos = _pasos_hasta(ctx.t, ritmo) - _pasos_hasta(ctx.t - 1 / ctx.fps, ritmo)
    for n, desde, se_ve in turnos(ctx.t, p["ciclo"], modo):
        caldo = antes.get(n)
        if caldo is None or caldo.a.shape != (gh, gw):
            caldo = _Caldo(_semillas(luz, modo, semilla))
            # Si el video empieza con el turno ya crecido, se lo hace crecer sobre este mismo cuadro.
            pasos = _pasos_hasta(max(0.0, ctx.t - desde), ritmo)
        else:
            pasos = nuevos
        caldo.andar(pasos, REPONE[modo], gasta)
        ahora[n] = caldo
        if se_ve > 0:
            v = caldo.v[1:-1, 1:-1]
            suma = v * se_ve if suma is None else suma + v * se_ve
    ctx.estado[clave] = ahora
    return suma, pareja


def _alumbrar(v: np.ndarray, alto: float, e: float) -> np.ndarray:
    """La luz de arriba a la izquierda sobre el dibujo tomado como un relieve: 0,5 en lo plano."""
    from scipy import ndimage

    gy, gx = np.gradient(ndimage.gaussian_filter(v, 1.1 * e))
    a = alto * e
    return ((a * gx * 0.55 + a * gy * 0.6 + 0.5) / np.sqrt(1 + (a * gx) ** 2 + (a * gy) ** 2)).astype(np.float32)


def reaccion(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    modo = p["modo"]
    e = h / 720
    chico, luz = dibujo(img, p, ctx)
    v = _ampliar(chico, h, w)
    fuerza = p["fuerza"]
    if modo == "coral":
        # Al final del turno se retira: el corte sube y las ramas adelgazan hasta irse.
        _, desde, _ = turnos(ctx.t, p["ciclo"], modo)[0]
        u = (ctx.t - desde) / p["ciclo"]
        corte = 0.10 + 0.40 * float(_escalon(np.float32(u), 0.84, 1.0)) ** 2
        cubre = np.clip((v - corte) / 0.06, 0, 1) * fuerza
        hondo, medio, punta = (_hex(c) for c in (p["tintas"] or ["#6d1f1a", "#b64924", "#f3ead4"]))
        q = np.clip((v - corte) / 0.26, 0, 1)[..., None]
        color = np.where(q < 0.5, hondo + (medio - hondo) * q * 2, medio + (punta - medio) * (q * 2 - 1))
        if p["relieve"]:
            color = color * (1 + p["relieve"] * 2.2 * (_alumbrar(v, 17, e) - 0.5))[..., None]
        corre = int(round(7 * e))
        sombra = _resplandor(cubre, 5 * e)
        sombra = np.pad(sombra, ((corre, 0), (corre, 0)), mode="edge")[:h, :w]
        c = cubre[..., None]
        return np.clip(img * (1 - 0.6 * np.clip(sombra, 0, 1)[..., None]) * (1 - c) + color * c, 0, 1).astype(np.float32)
    # En lo claro el corte sube: las pintas quedan más chicas en el acto, sin esperar a que el dibujo se acomode.
    # Y donde la imagen tiene un rasgo (un ojo, una boca, la forma de una cara), la raya adelgaza y se aclara: el dibujo llena
    # lo liso y le deja el lugar a lo que hay que ver. Contra la luz de alrededor: en la penumbra un rasgo chico cuenta igual.
    cerca, lejos = _resplandor(luz, 8 * e), _resplandor(luz, 26 * e)
    rasgo = _resplandor(np.abs(luz - cerca) + 0.7 * np.abs(cerca - lejos), 12 * e) / (0.25 + 0.75 * np.clip(lejos, 0, 1))
    rasgo = _escalon(rasgo, 0.05, 0.24) * p["imagen"]
    corte = 0.12 + 0.10 * luz * p["imagen"] + 0.11 * rasgo
    mancha = np.clip((v - corte) / 0.05 + 0.5, 0, 1) * (1 - 0.5 * rasgo)
    if modo == "mascara":
        original = ctx.original if ctx.original is not None else img
        if original.shape != img.shape:
            original = A._encajar(original, h, w, ctx.encuadre)
        c = (mancha * fuerza)[..., None]
        return (original * (1 - c) + img * c).astype(np.float32)
    c = (mancha * fuerza)[..., None]
    if p["tintas"]:
        sombra, claro, tinta = (_hex(x) for x in p["tintas"])
        q = luz[..., None]
        q = np.clip(q + 0.9 * (q - _resplandor(luz, 14 * e)[..., None]), 0, 1)      # más relieve de cerca: la mancha se lleva la mitad
        piel = (sombra + (claro - sombra) * q) * (0.22 + 0.78 * q)
        tinta = tinta * (0.55 + 1.5 * q)
    else:                                    # la propia imagen, con la penumbra un poco más arriba
        sube = np.clip((luz + 0.03) / (img @ LUMA + 0.03), 0.8, 2.2)[..., None]
        piel = np.clip(img * sube, 0, 1)
        tinta = piel * 0.14
    if p["relieve"]:
        piel = piel * (1 + p["relieve"] * 1.1 * (_alumbrar(v, 9, e) - 0.5))[..., None]
    return np.clip(piel * (1 - c) + tinta * c, 0, 1).astype(np.float32)


APARATOS = {"nipkow": nipkow, "camarita": camarita, "vectores": vectores, "reaccion": reaccion}
