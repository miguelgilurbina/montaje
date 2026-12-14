"""Las pantallas: la imagen en otros soportes, la cámara de vigilancia, los tableros, el teletexto, la consola de bolsillo,
las letras y la vitrina de televisores (aparatos de imagen de la mesa analógica).

Miguel, el 2026-12-14: «sacar más filtros y formas de editar y modificar video». Era K2 en `PROPUESTAS.md`. La mesa ya
tenía el tubo (`pantalla`), el mosaico de la consola y las letras de 5 × 7 puntos del texto por radio. Aquí el soporte
es otro: cada uno tiene pocos puntos, pocos tonos y una manera propia de cambiar de uno a otro.

- `vigilancia`: una cámara o cuatro en cuadrícula, con el gran angular, pocas capturas por segundo (cada cámara a su
  turno, como las repartía el multiplexor), la hora, el nombre de cada una y, a ratos, la que se queda sin señal.
- `tablero`: tres mecanismos (`tecnica`). `bombillas`, que prenden rápido y se apagan despacio pasando del amarillo al
  rojo, con el marco que corre; `discos`, de dos caras, que se dan vuelta; `paletas`, que caen una tras otra hasta
  llegar a su color y sólo giran hacia adelante.
- `teletexto`: la página en bloques de 2 × 3 por letra y ocho colores, con un color y un fondo por cada lugar de letra.
- `cristal`: la consola de bolsillo: cuatro verdes, la trama ordenada y el cristal que tarda en cambiar.
- `letras`: la imagen escrita a máquina en cinta de dos colores, o un texto que se repite y se prende con la luz.
- `vitrina`: el muro de televisores de una tienda: la misma señal en tubos desparejos, cada uno con su color, su
  retraso y su barra que sube.

## Que no hierva

Una cuadrícula de pocos tonos hierve: el ruido de la imagen hace saltar cada celda de un tono al de al lado. Tres cosas
lo evitan, y las tres recuerdan un tiempo contado (así los pedazos en paralelo no dejan costura):

1. cada celda es el promedio de sus pixeles y de los últimos instantes (`_promedio`);
2. una celda sólo cambia si el tono nuevo le queda mejor por un margen (`_escalon`, `_elegir`);
3. ese margen depende de lo que la celda mostraba, o sea de todo lo anterior. Para que no haga falta el video entero,
   cada celda decide de cero una vez por `RELEVO` segundos, con el promedio del último medio relevo y cada una en su
   turno: nunca todas juntas.

Lo que es de norma va de memoria, sin abrir la fuente [sin verificar]: el teletexto de nivel 1 tiene 40 columnas por 25
filas, mosaicos de 2 × 3 y ocho colores (World System Teletext, ETSI EN 300 706); la consola de bolsillo de 1989 tenía
160 × 144 puntos y cuatro tonos. Lo demás (tiempos, tonos, medidas de cada mecanismo) también es [sin verificar]: puntos
de partida mirados en las hojas.
"""

from __future__ import annotations

import datetime as dt
import math
from collections import deque

import numpy as np

from . import analogo as A
from .aire import _LETRAS, _SIN_TILDE
from .pelicula import _ampliar, _resplandor
from .rutas import RAIZ

TECNICAS = ("bombillas", "discos", "paletas")
SOPORTES = ("maquina", "texto")
NOCHE = ("ninguna", "unas", "todas")

POR_DEFECTO = {
    "vigilancia": {"camaras": 4, "cuadros": 4, "angular": 0.35, "noche": "unas", "ruido": 0.5, "sin_senal": 1.5,
                   "fecha": "1998-08-14", "hora": "03:12:40", "nombres": ["ENTRADA", "PATIO", "COCINA", "CALLE"]},
    "tablero": {"tecnica": "bombillas", "filas": 45, "tintas": None, "cola": 0.16, "marco": True, "cuadros": 10, "trama": 0.7,
                "cada": 1.6, "velocidad": 14.0, "sonido": "ninguno"},
    "teletexto": {"pagina": 888, "titulo": "CURIANA", "fecha": "1998-08-14", "hora": "21:15:07", "cuadros": 6,
                  "pie": ["RADIO", "CINE", "CLIMA", "INDICE"]},
    "cristal": {"lineas": 144, "tintas": None, "trama": 0.8, "estela": 0.09, "sombra": 0.6},
    "letras": {"soporte": "maquina", "filas": 42, "cuadros": 8, "texto": "CURIANA RADIO 88.8 · ", "tintas": None, "roja": 0.6},
    "vitrina": {"filas": 3, "retraso": 0.35, "disparejo": 1.0, "banda": 0.5, "luz": 0.6},
}
RANGOS = {
    "vigilancia": {"camaras": (1, 4), "cuadros": (0, 30), "angular": (0, 1), "noche": NOCHE, "ruido": (0, 2),
                   "sin_senal": (0, 12)},
    "tablero": {"tecnica": TECNICAS, "filas": (12, 120), "cola": (0, 0.6), "cuadros": (4, 15), "trama": (0, 1), "cada": (0.8, 3.0),
                "velocidad": (6, 24), "sonido": ("ninguno", "mecanismo")},
    "teletexto": {"pagina": (100, 899), "cuadros": (1, 15)},
    "cristal": {"lineas": (72, 288), "trama": (0, 1), "estela": (0, 0.3), "sombra": (0, 1)},
    "letras": {"soporte": SOPORTES, "filas": (20, 90), "cuadros": (2, 15), "roja": (0, 1)},
    "vitrina": {"filas": (2, 5), "retraso": (0, 1), "disparejo": (0, 1.5), "banda": (0, 1), "luz": (0, 1)},
}
#: Lo que dice la tarjeta de cada uno en la consola (son varios en un módulo).
DESCRIPCION = {
    "vigilancia": "La cámara de vigilancia: una o cuatro, con gran angular, pocas capturas por segundo, la hora y el nombre.",
    "tablero": "El tablero de luces o de piezas: bombillas que tardan en apagarse, discos que se dan vuelta, paletas que caen.",
    "teletexto": "La página de teletexto: bloques de 2 × 3 en ocho colores, con su número de página y su hora.",
    "cristal": "La pantalla de una consola de bolsillo: cuatro verdes, la trama ordenada y el cristal líquido lento.",
    "letras": "La imagen en letras: escrita a máquina en cinta de dos colores, o un texto que se prende con la luz.",
    "vitrina": "El muro de televisores de una vitrina: la misma señal en tubos desparejos, cada uno con su color y su retraso.",
}

LUMA = np.array([0.299, 0.587, 0.114], np.float32)
#: Cada cuántos segundos una celda decide de cero (cada una en su turno: ver «Que no hierva»).
RELEVO = 1.0
#: En cuántos segundos se acomoda la exposición (el blanco y el negro del cuadro), y en cuántos se promedia una celda.
EXPOSICION, CELDA = 0.25, 0.05

# Las tintas, de la paleta de Curiana donde el soporte no pide otra cosa (`direccion/PALETA.md`).
PALETAS = ["#0f1621", "#26396a", "#8f3b26", "#2154c5", "#b64924", "#c36712", "#7e93aa", "#e6b43c", "#c7c91c", "#c6cfd9",
           "#f3ead4"]
DISCOS = ["#d8dc2a", "#15171b"]                                  # la cara fluorescente y la negra
VERDES = ["#b9c25a", "#83983f", "#48672f", "#1d3a24"]            # del claro (el fondo) al oscuro: propios
MAQUINA = ["#efe5cc", "#22232b", "#a93c22"]                      # el papel, la cinta negra y la roja
TEXTO = ["#07090d", "#e6b43c", "#f3ead4"]                        # el fondo, la letra a media luz y la letra encendida


def _rgb(hexa: str) -> np.ndarray:
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


# ── Lo que está mal y lo que recuerdan ─────────────────────────────────────

_TINTAS = {"tablero": None, "cristal": 4, "letras": 3}


def errores(nombre: str, a: dict) -> list[str]:
    mal = []
    p = {**POR_DEFECTO[nombre], **a}
    if nombre == "vigilancia":
        if p["camaras"] not in (1, 4):
            mal.append("vigilancia.camaras: 1 o 4")
        if not isinstance(p["nombres"], list) or len(p["nombres"]) < p["camaras"] or not all(isinstance(x, str) for x in p["nombres"]):
            mal.append("vigilancia.nombres: una lista de textos, uno por cámara")
    if nombre == "teletexto":
        if not isinstance(p["pie"], list) or len(p["pie"]) > 4 or not all(isinstance(x, str) for x in p["pie"]):
            mal.append("teletexto.pie: hasta cuatro palabras (la roja, la verde, la amarilla y la celeste)")
        if not isinstance(p["titulo"], str):
            mal.append("teletexto.titulo: un texto")
    if nombre in ("vigilancia", "teletexto"):
        try:
            _reloj(p, 0.0)
        except (ValueError, TypeError, AttributeError):
            mal.append(f"{nombre}: `fecha` como 1998-08-14 y `hora` como 21:15:07")
    if nombre == "letras" and (not isinstance(p["texto"], str) or not p["texto"].strip()):
        mal.append("letras.texto: un texto con alguna letra")
    if nombre == "tablero" and not isinstance(p["marco"], bool):
        mal.append("tablero.marco: true o false")
    if nombre == "tablero" and p["tecnica"] == "paletas" and all(isinstance(p[k], (int, float)) and p[k] > 0 for k in ("cada", "velocidad")):
        vuelta = ARRANQUE + (len(p["tintas"] or PALETAS) - 1) / p["velocidad"]
        if p["cada"] < vuelta:
            mal.append(f"tablero: las paletas necesitan {vuelta:.2f} s para dar la vuelta; sube `cada` o la `velocidad`")
    t = p.get("tintas")
    if nombre in _TINTAS and t is not None:
        n = _TINTAS[nombre] or {"discos": 2, "paletas": None, "bombillas": 2}.get(p["tecnica"])
        bien = isinstance(t, list) and all(isinstance(x, str) and len(x) == 7 and x[0] == "#" for x in t)
        if not bien or (n is not None and len(t) != n) or (n is None and not 3 <= len(t) <= 16):
            mal.append(f"{nombre}.tintas: {n if n else 'de 3 a 16'} colores #rrggbb, o nada")
    return mal


CONSEJO = {"vigilancia": "sube los `cuadros` de la vigilancia", "tablero": "acorta `cada` en el tablero de paletas",
           "vitrina": "acorta el `retraso` de la vitrina"}


def _largo(segundos: float, fps: float) -> int:
    """Cuántos cuadros entran en el promedio de los últimos instantes (tres veces su tiempo: ahí queda el 5 %)."""
    return max(1, int(math.ceil(3 * segundos * fps)))


def _cuadros_de(segundos: float, fps: float) -> int:
    return int(math.ceil(segundos * fps))


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    """Lo que tiene que haber visto un pedazo: los promedios, y encima las decisiones (que salen de ellos)."""
    n = 0
    for i, (nombre, p) in enumerate(pasos):
        if solo is not None and i != solo:
            continue
        mide = _largo(EXPOSICION, fps)                       # el promedio más largo del que sale una decisión
        if nombre == "vigilancia" and 0 < p["cuadros"] < fps:
            n = max(n, _cuadros_de(1 / p["cuadros"], fps) + 2)
        elif nombre == "tablero" and p["tecnica"] == "bombillas":
            n = max(n, mide + _largo(max(p["cola"], SUBIDA), fps))
        elif nombre == "tablero" and p["tecnica"] == "discos":
            n = max(n, mide + _cuadros_de(1.5 * RELEVO + 3 / p["cuadros"], fps) + 1)
        elif nombre == "tablero":
            n = max(n, _cuadros_de(2 * p["cada"], fps) + 2)
        elif nombre in ("teletexto", "letras"):
            n = max(n, mide + _cuadros_de(1.5 * RELEVO + 3 / p["cuadros"], fps) + 1)
        elif nombre == "cristal":
            n = max(n, mide + _cuadros_de(1.5 * RELEVO, fps) + 2 + _largo(p["estela"], fps))
        elif nombre == "vitrina":
            n = max(n, _cuadros_de(p["retraso"], fps) + 1)
    return n


# ── Piezas ─────────────────────────────────────────────────────────────────

_CACHE: dict = {}


def _guardado(clave, hacer):
    """Lo que no cambia de un cuadro a otro (fondos, grillas, letras), hecho una vez por proceso."""
    if clave not in _CACHE:
        if len(_CACHE) > 60:
            _CACHE.clear()
        _CACHE[clave] = hacer()
    return _CACHE[clave]


def _azar(nombre: str, forma, semilla: int = 0) -> np.ndarray:
    """Un número fijo por celda, entre 0 y 1 (lo que distingue a una pieza de la de al lado)."""
    return _guardado(("azar", nombre, forma, semilla),
                     lambda: np.random.default_rng([semilla, A._num(nombre)]).random(forma, dtype=np.float32))


class Rejilla:
    """Celdas de pixeles enteros (si no, unas salen más anchas que otras y la trama late), centradas en el cuadro."""

    def __init__(self, h: int, w: int, ch: int, cw: int, filas: int | None = None, columnas: int | None = None):
        self.h, self.w, self.ch, self.cw = h, w, max(1, ch), max(1, cw)
        self.nf = min(max(1, h // self.ch), filas or h)                # `filas` y `columnas`: a lo más tantas
        self.nc = min(max(1, w // self.cw), columnas or w)
        self.y0, self.x0 = (h - self.nf * self.ch) // 2, (w - self.nc * self.cw) // 2

    @property
    def clave(self):
        return (self.h, self.w, self.ch, self.cw)

    def promedios(self, img: np.ndarray, sf: int = 1, sc: int = 1) -> np.ndarray:
        """El promedio de cada celda, o de cada una de sus `sf` × `sc` partes: (nf·sf, nc·sc[, 3])."""
        ph, pw = self.ch // sf, self.cw // sc
        nf, nc = self.nf * sf, self.nc * sc
        if ph * sf == self.ch and pw * sc == self.cw:
            x = img[self.y0:self.y0 + nf * ph, self.x0:self.x0 + nc * pw]
            return x.reshape(nf, ph, nc, pw, *x.shape[2:]).mean(axis=(1, 3), dtype=np.float32)
        # La celda no se parte en pixeles enteros: se promedia con la suma acumulada, donde caiga cada parte.
        x = img[self.y0:self.y0 + self.nf * self.ch, self.x0:self.x0 + self.nc * self.cw].astype(np.float64)
        f = np.round(np.linspace(0, self.nf * self.ch, nf + 1)).astype(int)
        c = np.round(np.linspace(0, self.nc * self.cw, nc + 1)).astype(int)
        s = np.add.reduceat(np.add.reduceat(x, f[:-1], axis=0), c[:-1], axis=1)
        area = np.diff(f)[:, None] * np.diff(c)[None, :]
        return (s / (area[..., None] if x.ndim == 3 else area)).astype(np.float32)

    def extender(self, celdas: np.ndarray) -> np.ndarray:
        """Cada celda en todos sus pixeles (sin los márgenes)."""
        return np.repeat(np.repeat(celdas, self.ch, axis=0), self.cw, axis=1)

    def repetir(self, celda: np.ndarray) -> np.ndarray:
        """El dibujo de una celda (ch × cw) en todas (sin los márgenes)."""
        return np.tile(celda, (self.nf, self.nc) + (1,) * (celda.ndim - 2))

    def enmarcar(self, dentro: np.ndarray, fondo) -> np.ndarray:
        """Lo de adentro en su lugar del cuadro, con el margen del color del fondo."""
        sale = np.empty((self.h, self.w, 3), np.float32)
        sale[:] = fondo
        sale[self.y0:self.y0 + self.nf * self.ch, self.x0:self.x0 + self.nc * self.cw] = dentro
        return sale

    def coordenadas(self) -> tuple[np.ndarray, np.ndarray]:
        """Dónde cae cada pixel dentro de su celda, en fracciones de celda desde el centro (−0,5 a 0,5)."""
        v = (np.arange(self.ch, dtype=np.float32) + 0.5) / self.ch - 0.5
        u = (np.arange(self.cw, dtype=np.float32) + 0.5) / self.cw - 0.5
        return np.repeat(v[:, None], self.cw, 1), np.repeat(u[None, :], self.ch, 0)


def _cuadradas(h: int, w: int, filas: int) -> Rejilla:
    lado = max(2, int(round(min(h, w * 1.15) / filas)))
    return Rejilla(h, w, lado, lado)


def _suave2(x: np.ndarray, sigma: float) -> np.ndarray:
    from scipy import ndimage

    return ndimage.gaussian_filter(x, (sigma, sigma, 0) if x.ndim == 3 else sigma, mode="nearest", truncate=2.5)


def _promedio(ctx, nombre: str, x: np.ndarray, segundos: float) -> np.ndarray:
    """El promedio de los últimos instantes, con más peso en el de ahora. Es una ventana de largo fijo y no un filtro
    que se arrastra: así un pedazo que empieza por la mitad da exactamente lo mismo."""
    n = _largo(segundos, ctx.fps)
    clave = ("pantallas", nombre, ctx.paso)
    cola = ctx.estado.get(clave)
    if cola is None or cola.maxlen != n or cola[0].shape != x.shape:
        cola = ctx.estado[clave] = deque(maxlen=n)
    cola.appendleft(np.array(x, np.float32))
    if len(cola) == 1:
        return cola[0].copy()
    pesos = np.exp(-np.arange(len(cola)) / (segundos * ctx.fps)).astype(np.float32)
    return np.tensordot(pesos / pesos.sum(), np.stack(cola), axes=1).astype(np.float32)


def _turnos(forma, cada: int) -> np.ndarray:
    """En qué turno decide de cero cada celda: repartidas al azar, para que nunca cambien todas juntas."""
    return _guardado(("turnos", forma, cada), lambda: np.random.default_rng(46).integers(0, cada, forma))


def _larga(ctx, nombre: str, x: np.ndarray, cada: int) -> np.ndarray:
    """El promedio parejo de los últimos turnos (medio relevo): lo que mira una celda cuando decide de cero."""
    n = _ventana(cada)
    clave = ("pantallas-larga", nombre, ctx.paso)
    cola = ctx.estado.get(clave)
    if cola is None or cola.maxlen != n or cola[0].shape != x.shape:
        cola = ctx.estado[clave] = deque(maxlen=n)
    cola.appendleft(x)
    return np.mean(np.stack(cola), axis=0, dtype=np.float32)


def _ventana(cada: int) -> int:
    return max(1, cada // 2)


def _escalon(ctx, nombre: str, v: np.ndarray, maximo: int, margen: float, turno: int, cada: int) -> np.ndarray:
    """`v` (en escalones, 0 a `maximo`) redondeado, sin saltar por ruido: se queda en el de antes mientras no se aleje
    medio escalón más el `margen`."""
    larga = _larga(ctx, nombre, v, cada)
    clave = ("pantallas", nombre, ctx.paso)
    antes = ctx.estado.get(clave)
    quieta = np.where(np.abs(v - larga) < margen + 0.15, larga, v)      # si la celda se está moviendo, vale lo de ahora
    ahora = np.clip(np.floor(quieta + 0.5), 0, maximo).astype(np.int8)
    if antes is not None and antes.shape == ahora.shape:
        releva = (turno + _turnos(v.shape, cada)) % cada == 0
        suelta = np.clip(np.floor(v + 0.5), 0, maximo).astype(np.int8)
        ahora = np.where(releva, ahora, np.where(np.abs(v - antes) < 0.5 + margen, antes, suelta))
    ctx.estado[clave] = ahora
    return ahora


def _elegir(ctx, nombre: str, error: np.ndarray, margen: float, turno: int, cada: int) -> np.ndarray:
    """La opción de menor `error` (último eje) en cada celda, sin saltar por ruido: la de antes se queda si la nueva no
    le gana por el `margen`."""
    larga = _larga(ctx, nombre, error, cada)
    mejor = error.argmin(axis=-1)

    def cuanto(e, cual):
        return np.take_along_axis(e, cual[..., None], axis=-1)[..., 0]

    clave = ("pantallas", nombre, ctx.paso)
    antes = ctx.estado.get(clave)
    de_larga = larga.argmin(axis=-1)
    de_cero = np.where(cuanto(error, de_larga) - cuanto(error, mejor) <= margen, de_larga, mejor)
    if antes is None or antes.shape != mejor.shape:
        ahora = de_cero
    else:
        releva = (turno + _turnos(mejor.shape, cada)) % cada == 0
        queda = cuanto(error, antes) - cuanto(error, mejor) <= margen
        ahora = np.where(releva, de_cero, np.where(queda, antes, mejor))
    ctx.estado[clave] = ahora
    return ahora


def _exponer(ctx, nombre: str | None, lum: np.ndarray, medio: float = 0.40, detalle: float = 0.6, cuanto: float = 0.85) -> np.ndarray:
    """La luz repartida en lo que el soporte puede mostrar: estirada entre lo más oscuro y lo más claro del cuadro, con
    el promedio cerca de `medio` y lo que se separa de su alrededor realzado (`detalle`): una cara en la sombra se tiene
    que leer en sesenta filas. El blanco, el negro y el medio se acomodan en un cuarto de segundo; `cuanto` es la parte
    corregida (lo demás, la luz como vino: lo oscuro sigue siendo oscuro). Sin `nombre` no promedia: una captura suelta."""
    a, b = np.percentile(lum, (2, 98))
    centro = np.clip((lum - a) / max(b - a, 0.08), 0, 1).mean()
    if nombre:
        a, b, centro = _promedio(ctx, nombre, np.array([a, b, centro], np.float32), EXPOSICION)
    e = np.clip((lum - a) / max(b - a, 0.08), 0, 1)
    e = e ** float(np.clip(math.log(medio) / math.log(np.clip(centro, 0.02, 0.95)), 0.5, 1.4))
    if detalle:
        e = 0.9 * e + detalle * (e - _suave2(e, max(1.0, min(e.shape) / 12)))     # con aire arriba, para el detalle de lo claro
    return np.clip(cuanto * e + (1 - cuanto) * lum, 0, 1).astype(np.float32)


def _bayer(nf: int, nc: int, orden: int = 4) -> np.ndarray:
    """La trama ordenada (la matriz de Bayer), centrada en cero: entre −0,5 y 0,5."""
    def hacer():
        m = np.array([[0.0]])
        while len(m) < orden:
            m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
        m = (m + 0.5) / m.size - 0.5
        return np.tile(m, (nf // orden + 1, nc // orden + 1))[:nf, :nc].astype(np.float32)

    return _guardado(("bayer", nf, nc, orden), hacer)


def _reloj(p: dict, t: float) -> dt.datetime:
    a, m, d = (int(x) for x in p["fecha"].split("-"))
    h, mi, s = (int(x) for x in p["hora"].split(":"))
    return dt.datetime(a, m, d, h, mi, s) + dt.timedelta(seconds=math.floor(t + 1e-6))


def _puntos_de(texto: str) -> np.ndarray:
    """Un texto en las letras de 5 × 7 puntos de la mesa (`aire.py`), con un punto entre letras: 7 × n."""
    filas = [np.array([[c == "#" for c in f] + [False] for f in _LETRAS.get(ch, _LETRAS["?"])], bool)
             for ch in texto.upper().translate(_SIN_TILDE)]
    return np.concatenate(filas, axis=1) if filas else np.zeros((7, 1), bool)


# ── La cámara de vigilancia ────────────────────────────────────────────────

#: El alto de la imagen grabada (las cuatro juntas): cada cámara de la cuadrícula queda en 240 líneas.
ALTO_GRABADO = 480
#: Adónde mira cada cámara: el centro y el alto de su encuadre, en partes del cuadro que entra.
MIRADAS = [(0.5, 0.5, 1.0), (0.34, 0.42, 0.66), (0.68, 0.56, 0.62), (0.5, 0.30, 0.48)]
DURA_CORTE = 1.6


def _mirada(h: int, w: int, hs: int, ws: int, mirada, angular: float) -> tuple[np.ndarray, np.ndarray]:
    """De dónde sale cada pixel de una cámara (índices en la imagen de hs × ws) y cuánta luz le llega a la esquina."""
    def hacer():
        cx, cy, s = mirada
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        x, y = ((xx + 0.5) / w * 2 - 1), ((yy + 0.5) / h * 2 - 1)
        aspecto = w / h
        r2 = (x * x * aspecto**2 + y * y) / (aspecto**2 + 1)           # 1 en la esquina
        f = (1 + 1.6 * angular * r2) / (1 + 1.6 * angular * 0.6)       # el barril: las esquinas miran más allá del lente
        cx_, cy_ = np.clip(cx, s / 2, 1 - s / 2), np.clip(cy, s / 2, 1 - s / 2)
        sx, sy = cx_ + x * f * s / 2, cy_ + y * f * s / 2
        idx = np.clip((sy * hs).astype(np.int32), 0, hs - 1) * ws + np.clip((sx * ws).astype(np.int32), 0, ws - 1)
        fuera = np.maximum(np.abs(sx - cx_) - s / 2, np.abs(sy - cy_) - s / 2) * h / s        # en pixeles
        tapa = np.clip(1 - fuera / 2, 0, 1)                            # donde el lente no llega, negro
        return (idx, (tapa * (1 - (0.15 + 0.5 * angular) * r2**1.5)).astype(np.float32),
                (tapa * (0.45 + 0.85 * np.exp(-r2 / 0.28))).astype(np.float32))

    return _guardado(("mirada", h, w, hs, ws, mirada, round(angular, 3)), hacer)


def _escribir(img: np.ndarray, texto: str, y: int, x: int, escala: int = 2) -> None:
    """Letras de puntos con su borde negro, como las del generador de caracteres de la grabadora."""
    from scipy import ndimage

    a = np.pad(np.repeat(np.repeat(_puntos_de(texto), escala, 0), escala, 1), escala)
    borde = ndimage.maximum_filter(a, size=2 * escala - 1)
    y0, x0 = max(0, y), max(0, x)
    trozo = img[y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
    a, borde = a[:trozo.shape[0], :trozo.shape[1]], borde[:trozo.shape[0], :trozo.shape[1]]
    trozo[borde] = 0.04
    trozo[a] = 0.93


def _una_camara(img: np.ndarray, n: int, h: int, w: int, p: dict, semilla: int, turno: int, t: float) -> np.ndarray:
    """Lo que captura la cámara `n` en su turno: su encuadre, su color o su infrarrojo, su ruido y su letrero."""
    nombre = p["nombres"][n]
    r = np.random.default_rng([semilla, A._num("vigilancia"), n, turno])
    if A.evento(semilla, f"sin-senal-{n}", t, p["sin_senal"], DURA_CORTE) is not None:
        sale = np.empty((h, w, 3), np.float32)
        sale[:] = (0.05, 0.07, 0.32)                                   # el azul del grabador cuando no le llega nada
        _escribir(sale, "SIN SEÑAL", h // 2 - 9, (w - 9 * 12) // 2)
        _escribir(sale, f"{n + 1} {nombre}", 8, 10)
        return sale
    idx, luz, foco = _mirada(h, w, img.shape[0], img.shape[1], MIRADAS[n], p["angular"])
    sale = img.reshape(-1, 3)[idx]
    de_noche = p["noche"] == "todas" or (p["noche"] == "unas" and n in (1, 3))
    lum = sale @ LUMA
    ganancia = float(np.clip(0.42 / max(float(lum.mean()), 0.02), 0.9, 2.6))      # la ganancia automática, que levanta la noche
    if de_noche:   # el infrarrojo: blanco y negro, con la mancha de los LED en el centro
        sale = np.repeat((lum * ganancia * foco)[..., None], 3, 2) * np.array([0.93, 1.0, 0.95], np.float32)
    else:          # de día: poco color, y el blanco que se corre un poco en cada cámara
        tono = 1 + 0.10 * (np.random.default_rng([semilla, A._num("balance"), n]).random(3) - 0.5)
        sale = (lum[..., None] + 0.55 * (sale - lum[..., None])) * (ganancia * luz[..., None] * tono.astype(np.float32))
    if p["ruido"]:
        sale = sale + (0.02 + 0.022 * ganancia) * p["ruido"] * r.standard_normal((h, w), dtype=np.float32)[..., None]
    sale = np.clip(1.06 * sale / (1 + 0.12 * sale), 0.03, 1).astype(np.float32)
    _escribir(sale, f"{n + 1} {nombre}", 8, 10)
    return sale


def vigilancia(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    alto, ancho = img.shape[:2]
    H = min(ALTO_GRABADO, alto) // 2 * 2
    W = int(round(H * ancho / alto / 2)) * 2
    cuantas = int(p["camaras"])
    semilla = ctx.semilla * 100 + ctx.paso
    ritmo = p["cuadros"] or ctx.fps
    clave = ("vigilancia", ctx.paso)
    guardado = ctx.estado.get(clave)
    if guardado is None or guardado["img"].shape != (H, W, 3):
        guardado = ctx.estado[clave] = {"img": np.zeros((H, W, 3), np.float32), "turnos": [None] * 4, "segundo": None}
    chica = None
    h, w = (H, W) if cuantas == 1 else (H // 2 - 1, W // 2 - 1)
    for n in range(cuantas):
        turno = math.floor(ctx.t * ritmo + n / cuantas + 1e-6)         # el multiplexor: una cámara a la vez
        if turno == guardado["turnos"][n]:
            continue
        if chica is None:
            from PIL import Image

            chica = np.asarray(Image.fromarray(A._ocho_bits(img)).resize((W, H), Image.BILINEAR), np.float32) / 255
        guardado["turnos"][n] = turno
        y, x = (0, 0) if cuantas == 1 else (n // 2 * (H // 2 + 1), n % 2 * (W // 2 + 1))
        guardado["img"][y:y + h, x:x + w] = _una_camara(chica, n, h, w, p, semilla, turno, turno / ritmo)
    if chica is not None:
        # La hora la escribe la grabadora, abajo y sobre todas: cambia con la captura.
        reloj = _reloj(p, ctx.t)
        sale = guardado["img"].copy()
        if cuantas == 4:
            sale[H // 2 - 1:H // 2 + 1] = 0.02
            sale[:, W // 2 - 1:W // 2 + 1] = 0.02
        texto = f"{reloj:%d-%m-%Y %H:%M:%S}"
        _escribir(sale, texto, H - 26, W // 2 - len(texto) * 6)
        from PIL import Image

        guardado["sale"] = np.asarray(Image.fromarray(A._ocho_bits(sale)).resize((ancho, alto), Image.BILINEAR), np.float32) / 255
    return guardado["sale"].copy()


# ── El tablero: bombillas ──────────────────────────────────────────────────

#: Lo que tarda en prender el filamento, en segundos (en apagarse, `cola`).
SUBIDA = 0.03


def _bombillas(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    rej = _cuadradas(h, w, p["filas"])
    pedido = _exponer(ctx, "exposicion", rej.promedios(img @ LUMA), 0.42, 0.8) ** 1.5
    if p["marco"]:
        pedido = _marco(pedido, ctx.t)
    # El filamento se calienta rápido y se enfría despacio: de los dos promedios, el que esté más alto.
    b = np.maximum(_promedio(ctx, "sube", pedido, SUBIDA), _promedio(ctx, "baja", pedido, p["cola"]) if p["cola"] else 0)
    azar = _azar("bombilla", b.shape, ctx.semilla)
    b = b * (0.82 + 0.25 * azar) * (azar > 0.006)                      # ninguna es igual, y alguna está fundida
    fria, caliente = (_rgb(x) for x in (p["tintas"] or ["#ff3a08", "#ffd07a"]))
    tibieza = np.clip(b, 0, 1)[..., None] ** 1.1
    color = fria * (1 - tibieza) + caliente * tibieza

    def perfil():
        v, u = rej.coordenadas()
        r = np.hypot(v, u)
        vidrio = np.clip((0.37 - r) * rej.ch + 0.5, 0, 1)
        brillo = np.exp(-((v + 0.13) ** 2 + (u + 0.13) ** 2) / 0.006)  # el reflejo en el vidrio apagado
        return vidrio[..., None], np.exp(-((r / 0.17) ** 2))[..., None], np.exp(-((r / 0.52) ** 2))[..., None], brillo[..., None]

    vidrio, filamento, halo, brillo = (rej.repetir(x) for x in _guardado(("bombilla", rej.ch), perfil))
    bb, cc = rej.extender(b)[..., None], rej.extender(color)
    luz = (cc * bb).astype(np.float32)
    apagada = np.array([0.105, 0.088, 0.075], np.float32) * vidrio + 0.10 * brillo
    sale = np.array([0.035, 0.030, 0.034], np.float32) + apagada * (1 - bb)
    sale = sale + luz * (0.78 * vidrio + 0.30 * halo) + filamento * bb * 0.55
    sale = rej.enmarcar(sale, (0.035, 0.030, 0.034))
    # La luz que se derrama sobre el tablero y en el aire.
    derrame = np.stack([_ampliar(x, h, w) for x in np.moveaxis(_suave2((color * b[..., None]).astype(np.float32), 1.6), -1, 0)], -1)
    return np.clip(sale + 0.16 * derrame, 0, 1).astype(np.float32)


def _marco(b: np.ndarray, t: float) -> np.ndarray:
    """El marco de la marquesina: dos vueltas de bombillas donde una de cada tres se apaga y el hueco corre."""
    nf, nc = b.shape

    def lugares():
        f, c = np.mgrid[0:nf, 0:nc]
        anillo = np.minimum(np.minimum(f, nf - 1 - f), np.minimum(c, nc - 1 - c))
        # El lugar a lo largo de la vuelta: arriba, derecha, abajo, izquierda.
        arriba, derecha = f <= np.minimum(c, nc - 1 - c), (nc - 1 - c) < np.minimum(f, nf - 1 - f)
        abajo = (nf - 1 - f) <= np.minimum(c, nc - 1 - c)
        lugar = np.where(arriba, c, np.where(derecha, nc + f, np.where(abajo, 2 * nc + nf - c, 2 * nc + 2 * nf - f)))
        return anillo, lugar

    anillo, lugar = _guardado(("marco", nf, nc), lugares)
    fase = ((lugar + 0.5) / 3 - 1.6 * t) % 1.0                                 # cada bombilla se apaga 1,6 veces por segundo
    corre = np.where(fase < 1 / 3, 0.03, 0.85).astype(np.float32)
    return np.where(anillo == 0, corre, np.where(anillo == 1, 0.0, b)).astype(np.float32)


# ── El tablero: discos ─────────────────────────────────────────────────────

#: Lo que tarda un disco en darse vuelta, y lo que tarda la orden en recorrer el tablero, en partes de un turno.
GIRO, RECORRE = 0.62, 0.38


def _turno_discos(ctx, celdas: np.ndarray, p: dict) -> dict:
    """Qué cara muestra cada disco: antes de este turno y ahora (0, la negra; 1, la de color)."""
    lum = _promedio(ctx, "discos-lum", _exponer(ctx, "exposicion", celdas, 0.36, 1.0), CELDA)
    turno = math.floor(ctx.t * p["cuadros"] + 1e-6)
    clave = ("discos-turno", ctx.paso)
    e = ctx.estado.get(clave)
    if e is None or e["ahora"].shape != lum.shape or e["turno"] != turno:
        cada = max(1, int(round(RELEVO * p["cuadros"])))
        v = lum + p["trama"] * _bayer(*lum.shape)                # la trama: medios tonos con sólo dos caras
        ahora = _escalon(ctx, "discos", v, 1, 0.07, turno, cada)
        antes = e["ahora"] if e is not None and e["ahora"].shape == ahora.shape else ahora
        e = ctx.estado[clave] = {"turno": turno, "antes": antes, "ahora": ahora}
    return e


def _salidas(forma, semilla: int) -> np.ndarray:
    """En qué parte del turno empieza a girar cada disco."""
    return RECORRE * (0.92 * ((np.arange(forma[1]) % 28) / 28)[None, :] + 0.08 * _azar("disco", forma, semilla))


def _discos(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    rej = _cuadradas(h, w, p["filas"])
    e = _turno_discos(ctx, rej.promedios(img @ LUMA), p)
    # La orden recorre el tablero por columnas, en grupos de 28 (los paneles); cada disco tarda en girar.
    u = ctx.t * p["cuadros"] + 1e-6 - e["turno"]
    avance = np.clip((u - _salidas((rej.nf, rej.nc), ctx.semilla)) / GIRO, 0, 1)
    giro = np.where(e["antes"] == e["ahora"], 1.0, avance)
    cos = np.cos(np.pi * giro)                                         # 1: la cara de antes; −1: la de ahora
    cara = np.where(cos >= 0, e["antes"], e["ahora"])
    claro, oscuro = (_rgb(x) for x in (p["tintas"] or DISCOS))

    def dibujo():
        v, x = rej.coordenadas()
        return (x + v) / math.sqrt(2), (x - v) / math.sqrt(2)          # el eje va en diagonal

    a, b = (rej.repetir(x) for x in _guardado(("disco", rej.ch), dibujo))
    ancho = np.maximum(np.abs(cos), 0.08).astype(np.float32)
    r = np.hypot(a / rej.extender(ancho), b)
    cubre = np.clip((0.46 - r) * rej.ch * rej.extender(ancho) + 0.5, 0, 1)
    muesca = np.clip((0.11 - np.maximum(np.abs(a), np.abs(b - 0.47))) * rej.ch + 0.5, 0, 1)   # donde el tope frena el disco
    cubre = cubre * (1 - muesca)
    tinta = np.where((cara == 1)[..., None], claro, oscuro)
    # De canto, el disco agarra menos luz; ninguno quedó pintado igual.
    luz = (0.55 + 0.45 * np.abs(cos)) * (0.94 + 0.10 * _azar("pintura", cara.shape, ctx.semilla))
    tinta = rej.extender((tinta * luz[..., None]).astype(np.float32))
    plano = 1 + 0.10 * (a * 0.5 + b * 0.5)[..., None] * 2              # la luz viene de arriba a la izquierda
    fondo = np.array([0.040, 0.042, 0.048], np.float32)
    dentro = fondo * (1 - cubre[..., None]) + tinta * plano * cubre[..., None]
    return np.clip(rej.enmarcar(dentro, fondo), 0, 1).astype(np.float32)


# ── El tablero: paletas ────────────────────────────────────────────────────

#: Cuánto puede tardar en arrancar una paleta después de la orden, en segundos.
ARRANQUE = 0.34


def _rejilla_paletas(h: int, w: int, filas: int) -> Rejilla:
    ch = max(6, int(round(min(h, w * 1.15) / filas / 2)) * 2)           # par: la bisagra va en el medio
    return Rejilla(h, w, ch, max(4, int(round(ch * 0.72))))


def _colores_paletas(p: dict) -> np.ndarray:
    """Las paletas en el orden del tambor: de la más oscura a la más clara."""
    c = np.stack([_rgb(x) for x in (p["tintas"] or PALETAS)])
    return c[np.argsort(c @ LUMA, kind="stable")]


def _turno_paletas(ctx, celdas: np.ndarray, p: dict) -> dict:
    """La paleta que muestra cada módulo: la de antes de este turno y la de ahora."""
    turno = math.floor(ctx.t / p["cada"] + 1e-6)
    clave = ("paletas-turno", ctx.paso)
    e = ctx.estado.get(clave)
    if e is None or e["ahora"].shape != celdas.shape[:2] or e["turno"] != turno:
        colores = _colores_paletas(p)
        lum = celdas @ LUMA
        nueva = _exponer(ctx, None, lum, 0.42, 0.7)
        croma = (celdas - lum[..., None]) * 1.8
        c_lum = colores @ LUMA
        error = (2.2 * (nueva[..., None] - (c_lum - c_lum.min()) / np.ptp(c_lum)) ** 2
                 + ((croma[..., None, :] - (colores - c_lum[:, None])) ** 2).sum(-1))
        ahora = error.argmin(-1)
        antes = e["ahora"] if e is not None and e["ahora"].shape == ahora.shape else ahora
        e = ctx.estado[clave] = {"turno": turno, "antes": antes, "ahora": ahora}
    return e


def _arranques(forma, semilla: int) -> np.ndarray:
    """Cuándo arranca cada módulo después de la orden: la orden baja por filas y cada motor tiene su demora."""
    filas = np.arange(forma[0], dtype=np.float32)[:, None] / max(1, forma[0] - 1)
    return ARRANQUE * (0.55 * filas + 0.45 * _azar("motor", forma, semilla))


def _paletas(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    rej = _rejilla_paletas(h, w, p["filas"])
    e = _turno_paletas(ctx, rej.promedios(img), p)
    colores = _colores_paletas(p)
    n = len(colores)
    faltan = (e["ahora"] - e["antes"]) % n                             # el tambor sólo gira hacia adelante
    s = np.clip((ctx.t - e["turno"] * p["cada"] - _arranques(faltan.shape, ctx.semilla)) * p["velocidad"], 0, faltan)
    entera = np.floor(s).astype(np.int64)
    f = (s - entera).astype(np.float32)
    viejo = colores[(e["antes"] + entera) % n]
    nuevo = colores[(e["antes"] + entera + 1) % n]
    luz = (0.93 + 0.12 * _azar("paleta", faltan.shape, ctx.semilla))[..., None]
    viejo, nuevo = rej.extender((viejo * luz).astype(np.float32)), rej.extender((nuevo * luz).astype(np.float32))

    def dibujo():
        v, u = rej.coordenadas()
        px = 1.0 / rej.ch
        hueco = (np.abs(u) > 0.5 - max(0.06, 0.6 / rej.cw)) | (np.abs(v) > 0.5 - max(0.035, 0.6 / rej.ch))
        hueco |= (np.abs(v) < 0.09) & (np.abs(u) > 0.5 - max(0.15, 1.2 / rej.cw))      # las muescas del eje
        bisagra = np.abs(v) < max(0.5 * px, 0.016)
        sombra = np.where(v < 0, 1.0 + 0.10 * v, 0.90 + 0.14 * v)       # la de abajo, bajo el borde de la de arriba
        return v.astype(np.float32), hueco, bisagra, sombra.astype(np.float32)

    v, hueco, bisagra, sombra = (rej.repetir(x) for x in _guardado(("paleta", rej.ch, rej.cw), dibujo))
    ff = rej.extender(f)
    alto = 0.5 * np.abs(np.cos(np.pi * ff))                            # lo que se ve de la que cae, en partes de celda
    arriba = v < 0
    cae = np.where(arriba, (ff < 0.5) & (v > -alto), (ff >= 0.5) & (v < alto))
    # Arriba, detrás de la que cae, ya está la nueva; abajo sigue la vieja hasta que la nueva la tapa.
    de_nuevo = np.where(arriba, ~cae & (ff > 0), cae)
    color = np.where(de_nuevo[..., None], nuevo, viejo)
    tono = sombra * np.where(cae & (ff > 0), 0.55 + 0.9 * alto, 1.0)
    tono = np.where(bisagra, tono * 0.35, tono)
    caja = np.array([0.030, 0.032, 0.038], np.float32)
    dentro = np.where(hueco[..., None], caja, color * tono[..., None])
    return np.clip(rej.enmarcar(dentro, caja), 0, 1).astype(np.float32)


def tablero(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    return {"bombillas": _bombillas, "discos": _discos, "paletas": _paletas}[p["tecnica"]](img, p, ctx)


# ── El tablero: lo que suena ───────────────────────────────────────────────

#: Cuánto suenan los golpes contra la canción, en dB, cuando caen mil quinientos por segundo.
NIVEL_GOLPES = {"discos": -19, "paletas": -15}


def golpes_del_tablero(p: dict, semilla: int, t0: float, dura: float) -> np.ndarray:
    """Los segundos en que pega cada pieza: el mismo tablero de la imagen, movido con la entrada en chico (`_entrada`).
    Un disco suena al llegar a su cara; una paleta, al caer."""
    from pathlib import Path

    fps = float(p["_fps"])
    entrada = Path(p["_entrada"])
    info = A._sonda(entrada)
    info["fps"] = info["fps_r"]
    h, w = info["alto"], info["ancho"]
    discos = p["tecnica"] == "discos"
    rej = _cuadradas(h, w, p["filas"]) if discos else _rejilla_paletas(h, w, p["filas"])
    ctx = A.Contexto(semilla, fps, h, w)
    ctx.paso = p.get("_paso", 0)
    k0, n = int(round(t0 * fps)), int(math.ceil(dura * fps))
    salidas = _salidas((rej.nf, rej.nc), semilla) if discos else _arranques((rej.nf, rej.nc), semilla)
    colores = len(_colores_paletas(p)) if not discos else 2
    golpes, turno = [], None
    for k, cuadro in enumerate(A._leer(entrada, info, k0, n, rej.nf, rej.nc), k0):
        ctx.k, ctx.t = k, k / fps
        celdas = cuadro.astype(np.float32) / 255
        e = _turno_discos(ctx, celdas @ LUMA, p) if discos else _turno_paletas(ctx, celdas, p)
        if e["turno"] == turno:
            continue
        turno = e["turno"]
        if discos:
            golpes.append((turno + salidas + GIRO)[e["antes"] != e["ahora"]] / p["cuadros"])
        else:
            faltan = (e["ahora"] - e["antes"]) % colores
            golpes += [(turno * p["cada"] + salidas + j / p["velocidad"])[faltan >= j] for j in range(1, colores)]
    t = np.concatenate(golpes) if golpes else np.zeros(0)
    return np.sort(t[(t >= t0) & (t < t0 + dura)])


def sonido(nombre: str, x: np.ndarray, p: dict, semilla: int, t0: float, sr: int, indice: int) -> np.ndarray:
    """El repiqueteo del tablero, encima de la canción: un golpe seco por cada pieza que se mueve en la imagen."""
    if nombre != "tablero" or p.get("sonido", "ninguno") == "ninguno" or p["tecnica"] == "bombillas" or not len(x):
        return x
    from scipy.signal import fftconvolve

    from .ruidos import _db, _Mezcla, golpecito

    m = _Mezcla(x, t0, sr)
    golpes = golpes_del_tablero(p, semilla, t0, len(x) / sr)
    if not len(golpes):
        return x
    rng = np.random.default_rng([semilla, A._num("tablero-sonido"), indice])
    cuales = rng.integers(0, 6, len(golpes))                           # seis golpes distintos: ninguna pieza suena igual
    fuerza = rng.uniform(0.5, 1.5, len(golpes))
    encima = np.zeros(m.n)
    for c in range(6):
        if p["tecnica"] == "discos":
            golpe = golpecito(sr, rng, (2200 + 250 * c, 8000), 0.0016)
        else:
            golpe = golpecito(sr, rng, (700 + 120 * c, 4800), 0.0045, cuerpo=0.25)
        golpe = golpe * _db(NIVEL_GOLPES[p["tecnica"]]) / math.sqrt(1500 * float(np.sum(golpe**2)) / sr)
        tren = np.zeros(m.n)
        mios = cuales == c
        np.add.at(tren, np.clip(((golpes[mios] - t0) * sr).astype(np.int64), 0, m.n - 1), fuerza[mios])
        encima += fftconvolve(tren, golpe)[:m.n]
    tope = _db(-7)                                                     # y si se mueve todo a la vez, que no tape la canción
    m.encima += np.tanh(encima / tope) * tope
    return m.salida()


# ── El teletexto ───────────────────────────────────────────────────────────

#: Los ocho colores: cada canal prendido o apagado. El orden es el de la norma (negro, rojo, verde, amarillo, azul…).
OCHO = np.array([[i & 1, i >> 1 & 1, i >> 2 & 1] for i in range(8)], np.float32)
NEGRO, ROJO, VERDE, AMARILLO, AZUL, MAGENTA, CELESTE, BLANCO = range(8)
PARES = [(a, b) for a in range(8) for b in range(a + 1, 8)]
DIAS = ["LUN", "MAR", "MIE", "JUE", "VIE", "SAB", "DOM"]


def _rejilla_teletexto(h: int, w: int) -> Rejilla:
    """25 filas, y las columnas que den con la letra de la norma (40 en 4:3); en vertical, 40 columnas y más filas."""
    por_alto, por_ancho = h / 25 / 1.2, w / 40                         # el ancho de la letra según quién manda
    cw = min(por_alto, por_ancho) + 1e-6
    return Rejilla(h, w, max(3, int(cw * 1.2 / 3) * 3), max(2, int(cw / 2) * 2),
                   filas=25 if por_alto <= por_ancho + 1e-6 else None, columnas=40 if por_ancho <= por_alto + 1e-6 else None)


def _renglon(celdas: np.ndarray, tinta: np.ndarray, fondo: np.ndarray, fila: int, col: int, texto: str, color: int) -> None:
    for i, ch in enumerate(texto.upper().translate(_SIN_TILDE)):
        if 0 <= col + i < celdas.shape[1]:
            celdas[fila, col + i], tinta[fila, col + i], fondo[fila, col + i] = _letra_teletexto(ch), color, NEGRO


def _letra_teletexto(ch: str) -> np.ndarray:
    """Una letra de 5 × 7 puntos en el lugar de 6 × 10 de la norma."""
    def hacer():
        a = np.zeros((10, 6), bool)
        a[1:8, 0:5] = np.array([[c == "#" for c in f] for f in _LETRAS.get(ch, _LETRAS["?"])], bool)
        return a

    return _guardado(("letra", ch), hacer)


def teletexto(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    rej = _rejilla_teletexto(h, w)
    nf, nc = rej.nf, rej.nc
    bloques = rej.promedios(img, 3, 2)                                  # (nf·3, nc·2, 3)
    lum = bloques @ LUMA
    nueva = _exponer(ctx, "exposicion", lum, 0.35, 0.9)
    # Ocho colores puros: la luz estirada y el color exagerado, o todo cae en negro y blanco.
    croma = (bloques - lum[..., None]) * np.clip(nueva / (lum + 0.04), 0.5, 3.0)[..., None]
    x = _promedio(ctx, "bloques", np.clip(nueva[..., None] + 2.4 * croma, 0, 1), CELDA)
    turno = math.floor(ctx.t * p["cuadros"] + 1e-6)
    clave = ("teletexto", ctx.paso)
    e = ctx.estado.get(clave)
    if e is None or e[1].shape != (nf, nc, 6) or e[0] != turno:
        cada = max(1, int(round(RELEVO * p["cuadros"])))
        error = ((x[..., None, :] - OCHO) ** 2 @ np.array([0.9, 1.5, 0.6], np.float32)).astype(np.float32)
        error = error.reshape(nf, 3, nc, 2, 8).transpose(0, 2, 1, 3, 4).reshape(nf, nc, 6, 8)
        de_a_dos = np.stack([np.minimum(error[..., a], error[..., b]).sum(-1) for a, b in PARES], -1)
        par = np.array(PARES)[_elegir(ctx, "pares", de_a_dos, 0.30, turno, cada)]          # (nf, nc, 2)
        # Y en cada bloque, uno de esos dos: los otros seis no se pueden elegir.
        fuera = np.ones((nf, nc, 8), np.float32)
        np.put_along_axis(fuera, par, 0, axis=-1)
        e = ctx.estado[clave] = (turno, _elegir(ctx, "bloque", error + 99 * fuera[:, :, None], 0.12, turno, cada))
    color = e[1].reshape(nf, nc, 3, 2).transpose(0, 2, 1, 3).reshape(nf * 3, nc * 2)
    pagina = np.repeat(np.repeat(color, rej.ch // 3, 0), rej.cw // 2, 1)
    _letreros_teletexto(pagina, rej, p, ctx.t)
    dentro = (OCHO * 0.93 + 0.012)[pagina]
    return rej.enmarcar(dentro, (0.012, 0.012, 0.012))


def _letreros_teletexto(pagina: np.ndarray, rej: Rejilla, p: dict, t: float) -> None:
    """La primera fila (el número de la página, el título, la fecha y la hora) y la última (las cuatro teclas)."""
    reloj = _reloj(p, t)
    celdas = np.zeros((2, rej.nc, 10, 6), bool)
    tinta, fondo = np.zeros((2, rej.nc), int), np.zeros((2, rej.nc), int)
    _renglon(celdas, tinta, fondo, 0, 1, f"P{int(p['pagina'])}", BLANCO)
    hora = f"{reloj:%H:%M:%S}"
    fecha = f"{DIAS[reloj.weekday()]} {reloj.day:02d} {A._MESES[reloj.month - 1]}"
    _renglon(celdas, tinta, fondo, 0, rej.nc - 1 - len(hora), hora, AMARILLO)
    _renglon(celdas, tinta, fondo, 0, rej.nc - 2 - len(hora) - len(fecha), fecha, BLANCO)
    _renglon(celdas, tinta, fondo, 0, 6, p["titulo"][:max(0, rej.nc - 10 - len(hora) - len(fecha))], VERDE)
    for i, (palabra, c) in enumerate(zip(p["pie"], (ROJO, VERDE, AMARILLO, CELESTE))):
        _renglon(celdas, tinta, fondo, 1, 1 + i * (rej.nc - 2) // max(1, len(p["pie"])), palabra, c)
    f = (np.arange(rej.ch) * 10 // rej.ch)
    c = (np.arange(rej.cw) * 6 // rej.cw)
    for n, fila in ((0, 0), (1, rej.nf - 1)):
        if n == 1 and not p["pie"]:
            continue
        letras = celdas[n][:, f][:, :, c]                                # (nc, ch, cw)
        renglon = np.where(letras, tinta[n][:, None, None], fondo[n][:, None, None])
        pagina[fila * rej.ch:(fila + 1) * rej.ch] = renglon.transpose(1, 0, 2).reshape(rej.ch, rej.nc * rej.cw)


# ── El cristal ─────────────────────────────────────────────────────────────

def cristal(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    lado = max(2, int(round(min(h, w * 0.9) / p["lineas"])))
    rej = Rejilla(h, w, lado, lado)
    oscuro = 1 - _exponer(ctx, "exposicion", rej.promedios(img @ LUMA), 0.45)
    oscuro = _promedio(ctx, "puntos", oscuro, CELDA)
    v = 3 * (1.06 * oscuro - 0.03) + p["trama"] * _bayer(rej.nf, rej.nc)
    tono = _escalon(ctx, "tono", v, 3, 0.20, ctx.k, max(1, int(round(RELEVO * ctx.fps))))
    # El cristal tarda: lo que se mueve deja la sombra de donde estaba.
    tono = _promedio(ctx, "cristal", tono.astype(np.float32), p["estela"])
    tono = tono + 0.10 * (tono.mean(axis=0, keepdims=True) - 1.2)       # una columna oscura ensucia la columna entera
    tintas = np.stack([_rgb(x) for x in (p["tintas"] or VERDES)])
    t = np.clip(tono, 0, 3)
    i = np.minimum(t.astype(np.int32), 2)
    color = tintas[i] + (tintas[i + 1] - tintas[i]) * (t - i)[..., None]
    dentro = rej.extender(color.astype(np.float32))
    fondo = tintas[0] * 1.04

    def punto():
        u, v_ = rej.coordenadas()
        return ((u > -0.5 + 1 / lado) & (v_ > -0.5 + 1 / lado)).astype(np.float32)

    # Entre punto y punto se ve el fondo; y cada punto deja su sombra en el reflector, corrida abajo a la derecha.
    lleno = rej.repetir(_guardado(("punto", lado), punto))[..., None]
    if lado < 4:
        lleno = np.ones_like(lleno)
    else:
        lleno = 0.72 + 0.28 * lleno
    dentro = dentro * lleno + fondo * (1 - lleno)
    if p["sombra"]:
        d = max(1, lado // 2)
        negro = np.zeros(dentro.shape[:2], np.float32)
        negro[d:, d:] = rej.extender((t / 3).astype(np.float32))[:-d, :-d]
        dentro = dentro * (1 - 0.16 * p["sombra"] * negro * (1 - rej.extender((t / 3).astype(np.float32))))[..., None]
    # La pantalla llega hasta el borde del cuadro: lo que no completa un punto repite el último.
    sale = np.pad(dentro, ((rej.y0, h - rej.y0 - dentro.shape[0]), (rej.x0, w - rej.x0 - dentro.shape[1]), (0, 0)), mode="edge")

    def reflejo():   # el reflector no devuelve la luz pareja
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        return (1.03 - 0.10 * (xx / w * 0.4 + yy / h * 0.6))[..., None]

    return np.clip(sale * _guardado(("reflejo", h, w), reflejo), 0, 1).astype(np.float32)


# ── Las letras ─────────────────────────────────────────────────────────────

FUENTE_MAQUINA = RAIZ / "fuentes" / "special-elite" / "SpecialElite-Regular.ttf"
FUENTE_TEXTO = RAIZ / "fuentes" / "ibm-plex-mono" / "IBMPlexMono-Bold.ttf"
#: Lo que se puede teclear, y lo que se teclea dos veces en el mismo lugar para llegar al negro (así se hacía).
TECLAS = list(" .,:;-'/()!?=+*%&$@#ivxcotlrsnzaemwAVXHKMNWOIT1780") + ["_"]
DOBLES = ["HI", "MW", "XO", "#O", "&%", "NZ", "@M", "HX", "WM#", "@X%"]


def _atlas(fuente, teclas: tuple, ch: int, cw: int) -> np.ndarray:
    """Cuánta tinta deja cada tecla en su celda: (teclas, ch, cw), dibujada a cuatro veces y bajada."""
    def hacer():
        from PIL import Image, ImageDraw, ImageFont

        k = 4
        letra = ImageFont.truetype(str(fuente), int(round(ch * k * 1.12)))
        base = int(ch * k * 0.76)
        sale = []
        for tecla in teclas:
            tinta = np.zeros((ch, cw), np.float32)
            for c in tecla:
                img = Image.new("L", (cw * k, ch * k), 0)
                ImageDraw.Draw(img).text(((cw * k - letra.getlength(c)) / 2, base), c, font=letra, fill=255, anchor="ls")
                tinta = 1 - (1 - tinta) * (1 - np.asarray(img.resize((cw, ch), Image.BOX), np.float32) / 255)
            sale.append(tinta)
        return np.stack(sale)

    return _guardado(("atlas", str(fuente), teclas, ch, cw), hacer)


def _partes(atlas: np.ndarray, sf: int = 3, sc: int = 2) -> np.ndarray:
    """Cuánta tinta cae en cada una de las sf × sc partes de la celda: la forma de cada tecla."""
    g, ch, cw = atlas.shape
    f = np.round(np.linspace(0, ch, sf + 1)).astype(int)
    c = np.round(np.linspace(0, cw, sc + 1)).astype(int)
    return np.stack([atlas[:, f[i]:f[i + 1], c[j]:c[j + 1]].mean((1, 2)) for i in range(sf) for j in range(sc)], -1)


def _rejilla_letras(h: int, w: int, filas: int) -> Rejilla:
    ch = max(8, int(round(min(h, w * 1.2) / filas)))
    return Rejilla(h, w, ch, max(5, int(round(ch * 0.58))))


def letras(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    rej = _rejilla_letras(h, w, p["filas"])
    return (_a_maquina if p["soporte"] == "maquina" else _con_texto)(img, p, ctx, rej)


def _poner_letras(rej: Rejilla, atlas: np.ndarray, cual: np.ndarray) -> np.ndarray:
    return atlas[cual].transpose(0, 2, 1, 3).reshape(rej.nf * rej.ch, rej.nc * rej.cw)


def _a_maquina(img: np.ndarray, p: dict, ctx, rej: Rejilla) -> np.ndarray:
    nf, nc = rej.nf, rej.nc
    papel, negra, roja = (_rgb(x) for x in (p["tintas"] or MAQUINA))
    teclas = tuple(TECLAS + DOBLES)
    atlas = _atlas(FUENTE_MAQUINA, teclas, rej.ch, rej.cw)
    forma = _partes(atlas)
    tope = float(np.percentile(forma.mean(-1), 97))
    partes = rej.promedios(img @ LUMA, 3, 2)
    oscuro = 1 - _exponer(ctx, "exposicion", partes, 0.5, 0.9)
    oscuro = _promedio(ctx, "partes", oscuro, 2 * CELDA).reshape(nf, 3, nc, 2).transpose(0, 2, 1, 3).reshape(nf, nc, 6)
    color = _promedio(ctx, "calido", rej.promedios(img), CELDA)
    turno = math.floor(ctx.t * p["cuadros"] + 1e-6)
    clave = ("letras", ctx.paso)
    e = ctx.estado.get(clave)
    if e is None or e[1].shape != (nf, nc) or e[0] != turno:
        cada = max(1, int(round(RELEVO * p["cuadros"])))
        pide = tope * np.clip(1.08 * oscuro - 0.05, 0, 1) ** 1.25
        medio = pide.mean(-1, keepdims=True)
        # La tecla que mejor cubre: pesa primero cuánta tinta hay en la celda y después en qué parte cae.
        error = (6 * 1.6 * (medio - forma.mean(-1)) ** 2
                 + (((pide - medio)[..., None, :] - (forma - forma.mean(-1, keepdims=True))) ** 2).sum(-1) * 0.55)
        cual = _elegir(ctx, "tecla", error.astype(np.float32), 0.016, turno, cada)
        calido = (color[..., 0] - 0.55 * color[..., 1] - 0.45 * color[..., 2]) / (color.max(-1) + 0.16)
        es_roja = _escalon(ctx, "cinta", 0.5 + (calido - 0.50 + 0.45 * p["roja"]) * 3.0, 1, 0.12, turno, cada) if p["roja"] else np.zeros_like(cual)
        e = ctx.estado[clave] = (turno, cual, es_roja)
    _, cual, es_roja = e

    def golpe():   # cada tecla pega con su fuerza y su pequeño corrimiento: siempre los mismos en el mismo lugar
        r = np.random.default_rng([ctx.semilla, A._num("golpe")])
        fuerza = 0.80 + 0.25 * r.random((nf, nc))
        cinta = 1 + 0.10 * _ampliar(r.standard_normal((nf // 3 + 2, nc // 6 + 2)).astype(np.float32), rej.nf * rej.ch, rej.nc * rej.cw)
        return (rej.extender(fuerza.astype(np.float32)) * cinta).astype(np.float32), r.integers(-1, 2, (2, nc))

    fuerza, corre = _guardado(("golpe", rej.clave, ctx.semilla), golpe)
    tinta = _poner_letras(rej, atlas, cual)
    if rej.ch >= 12:   # el renglón no quedó derecho: unas columnas del tipo suben o bajan un pixel
        c = np.repeat(corre[0], rej.cw)
        filas = np.clip(np.arange(tinta.shape[0])[:, None] + c[None, :], 0, tinta.shape[0] - 1)
        tinta = np.take_along_axis(tinta, filas, 0)
    tinta = np.clip(tinta * fuerza * 1.12, 0, 1)
    dentro = rej.extender(es_roja.astype(np.float32))[..., None]
    dentro = negra * (1 - dentro) + roja * dentro
    hoja = _hoja(rej, papel)
    y, x = slice(rej.y0, rej.y0 + tinta.shape[0]), slice(rej.x0, rej.x0 + tinta.shape[1])
    sale = hoja.copy()
    sale[y, x] = sale[y, x] * (1 - tinta[..., None]) + dentro * tinta[..., None]
    return np.clip(sale, 0, 1).astype(np.float32)


def _hoja(rej: Rejilla, papel: np.ndarray) -> np.ndarray:
    def hacer():
        r = np.random.default_rng(46)
        n = _ampliar(r.standard_normal((rej.h // 3 + 2, rej.w // 5 + 2)).astype(np.float32), rej.h, rej.w)
        return papel * (1 + 0.016 * n)[..., None]

    return _guardado(("hoja", rej.clave, papel.tobytes()), hacer)


def _con_texto(img: np.ndarray, p: dict, ctx, rej: Rejilla) -> np.ndarray:
    """El texto no cambia nunca: una letra fija en cada lugar, que se prende con la luz que le toca."""
    nf, nc = rej.nf, rej.nc
    fondo, media, plena = (_rgb(x) for x in (p["tintas"] or TEXTO))
    usadas = tuple(sorted(set(p["texto"])))
    atlas = _atlas(FUENTE_TEXTO, usadas, rej.ch, rej.cw)

    def lugares():   # renglón tras renglón, cada uno corrido, para que las palabras no hagan columnas
        n = len(p["texto"])
        paso = max(1, int(n * 0.38))
        return np.array([[usadas.index(p["texto"][(c + f * paso) % n]) for c in range(nc)] for f in range(nf)])

    tinta = _guardado(("texto", rej.clave, p["texto"]), lambda: _poner_letras(rej, atlas, lugares()))
    luz = _promedio(ctx, "luz", _exponer(ctx, "exposicion", rej.promedios(img @ LUMA), 0.4, 0.8), CELDA) ** 1.35
    luz = (0.06 + 0.94 * luz).astype(np.float32)
    suave = rej.extender(luz)
    a = np.clip(suave * 1.6, 0, 1)[..., None]
    b = np.clip(suave * 2.0 - 1.0, 0, 1)[..., None]
    color = media * (1 - b) + plena * b
    halo = np.clip(_ampliar(_suave2(luz, 1.2), *suave.shape), 0, 1)[..., None] ** 2
    dentro = fondo + (color - fondo) * (tinta[..., None] * a) + 0.10 * media * halo
    return np.clip(rej.enmarcar(dentro, fondo), 0, 1).astype(np.float32)


# ── La vitrina ─────────────────────────────────────────────────────────────

#: Los gabinetes: el color, y si llevan los mandos al costado (los viejos) o abajo.
GABINETES = [("#4b2f1d", True), ("#1b1c1f", False), ("#8a8880", False), ("#5f3a22", True), ("#2a2b30", False), ("#b9ad92", True),
             ("#7a2a1c", False), ("#3a3c42", False)]


def _televisores(h: int, w: int, filas: int, semilla: int) -> list[dict]:
    """Dónde va cada televisor: estantes de distinto alto, y en cada uno los que quepan, apoyados y desparejos."""
    r = np.random.default_rng([semilla, A._num("vitrina")])
    if h > w:
        filas = int(round(filas * h / w))
    altos = r.uniform(0.75, 1.25, filas)
    altos = altos / altos.sum() * h
    sale, y = [], 0.0
    for f in range(filas):
        alto = altos[f]
        cuantos = max(1, int(round(w / (alto * 1.32))))
        anchos = r.uniform(0.75, 1.3, cuantos)
        anchos = anchos / anchos.sum() * w
        x = 0.0
        for a in anchos:
            # El gabinete llena su hueco a lo ancho; si sobra alto, queda aire arriba (o se corta la proporción).
            hg = min(alto * r.uniform(0.88, 0.98), a / 1.12)
            margen = 0.012 * min(h, w)
            sale.append({"x": x + margen / 2, "y": y + alto - hg, "w": a - margen, "h": hg, "estante": y + alto})
            x += a
        y += alto
    for n, tv in enumerate(sale):
        tv["gabinete"] = GABINETES[(n * 3 + int(r.integers(0, 2))) % len(GABINETES)]
        tv["demora"] = float(r.random())
        tv["azar"] = r.random(8)
    return sale


def _matriz_de_color(tv: dict, disparejo: float) -> np.ndarray:
    """El color de cada televisor: su blanco, su saturación, su tono corrido y su contraste. Uno de cada siete, en blanco
    y negro."""
    z = tv["azar"]
    sat = 0.0 if z[0] < 0.15 else 1 + disparejo * (0.9 * z[1] - 0.45)
    giro = 0.0 if z[0] < 0.15 else disparejo * 0.9 * (z[2] - 0.5)
    c, s = math.cos(giro), math.sin(giro)
    yiq = np.array([[1, 0, 0], [0, sat * c, -sat * s], [0, sat * s, sat * c]], np.float32)
    m = A.A_RGB @ yiq @ A.A_YIQ
    blanco = np.array([1 + 0.34 * disparejo * (z[3] - 0.55), 1 + 0.10 * disparejo * (z[4] - 0.5), 1 - 0.34 * disparejo * (z[3] - 0.60)])
    return (m * blanco[:, None] * (1.16 + 0.30 * disparejo * (z[5] - 0.5))).astype(np.float32)


def _armar_vitrina(h: int, w: int, p: dict, semilla: int) -> tuple[np.ndarray, list[dict]]:
    """Lo que no cambia: los gabinetes en sus estantes (sin luz) y, por televisor, de dónde sale cada pixel del vidrio."""
    tvs = _televisores(h, w, int(p["filas"]), semilla)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fondo = np.empty((h, w, 3), np.float32)
    fondo[:] = (0.05, 0.045, 0.05)

    def caja(x, y, an, al, radio):
        """Cuánto cubre un rectángulo de esquinas redondas en cada pixel (en su recorte, con los bordes suaves)."""
        a, b, c, d = max(0, int(y) - 2), min(h, int(y + al) + 3), max(0, int(x) - 2), min(w, int(x + an) + 3)
        vv, uu = yy[a:b, c:d] + 0.5, xx[a:b, c:d] + 0.5
        dx = np.abs(uu - x - an / 2) - an / 2 + radio
        dy = np.abs(vv - y - al / 2) - al / 2 + radio
        dist = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - radio
        return (slice(a, b), slice(c, d)), np.clip(0.5 - dist, 0, 1)

    def pintar(lugar, cubre, color):
        fondo[lugar] = fondo[lugar] * (1 - cubre[..., None]) + np.asarray(color, np.float32) * cubre[..., None]

    grueso = max(2.0, 0.012 * h)
    for y in sorted({tv["estante"] for tv in tvs}):
        fondo[int(y - 0.3 * grueso):int(y + 0.7 * grueso)] = (0.17, 0.12, 0.085)      # el estante
    for tv in tvs:
        x, y, an, al = tv["x"], tv["y"], tv["w"], tv["h"]
        color, costado = _rgb(tv["gabinete"][0]), tv["gabinete"][1]
        s = min(an, al)
        lugar, cubre = caja(x, y, an, al, 0.05 * s)
        luz = 1.12 - 0.35 * (yy[lugar] - y) / al
        pintar(lugar, cubre, color * luz[..., None])
        mando = 0.20 * an if costado else 0.0
        bx, by, bb = 0.055 * s, 0.06 * s, (0.07 if costado else 0.13) * s
        px, py, pw, ph = x + bx, y + by, an - 2 * bx - mando, al - by - bb
        lugar, cubre = caja(px - 0.02 * s, py - 0.02 * s, pw + 0.04 * s, ph + 0.04 * s, 0.10 * s)
        pintar(lugar, cubre, color * 0.28)                                             # el marco hundido del vidrio
        if costado:     # dos perillas y la rejilla del parlante
            cx = x + an - 0.5 * mando - 0.35 * bx
            for cy in (0.2, 0.42):
                lugar, cubre = caja(cx - 0.055 * s, y + cy * al - 0.055 * s, 0.11 * s, 0.11 * s, 0.055 * s)
                pintar(lugar, cubre, (0.62, 0.60, 0.55))
            for cy in np.linspace(0.62, 0.86, 5):
                lugar, cubre = caja(cx - 0.07 * s, y + cy * al, 0.14 * s, 0.016 * s, 0.007 * s)
                pintar(lugar, cubre, color * 0.35)
        else:           # los botones y la luz de encendido
            for k in range(4):
                lugar, cubre = caja(x + an - (0.10 + 0.055 * k) * an, y + al - 0.075 * s, 0.032 * an, 0.028 * s, 0.01 * s)
                pintar(lugar, cubre, color * 0.45)
            lugar, cubre = caja(x + 0.08 * an, y + al - 0.072 * s, 0.022 * s, 0.022 * s, 0.011 * s)
            pintar(lugar, cubre, (0.95, 0.18, 0.10))
        lugar, cubre = caja(px, py, pw, ph, 0.085 * s)
        vv, uu = yy[lugar] + 0.5, xx[lugar] + 0.5
        u, v = (uu - px) / pw * 2 - 1, (vv - py) / ph * 2 - 1
        r2 = u * u + v * v
        curva = 0.05 + 0.05 * tv["azar"][6]
        # El vidrio curvo, la trama de líneas y el reflejo de la calle arriba a la izquierda.
        paso = max(3, int(round(h / 270)))
        tv.update(lugar=lugar, cubre=cubre.astype(np.float32)[..., None], u=(u * (1 + curva * r2)).astype(np.float32),
                  v=(v * (1 + curva * r2)).astype(np.float32),
                  luz=((1 - 0.26 * r2) * (1 - 0.14 * ((yy[lugar].astype(int) % paso) == 0))).astype(np.float32),
                  brillo=(0.05 * np.exp(-((u + 0.5) ** 2 / 0.10 + (v + 0.62) ** 2 / 0.05))).astype(np.float32)[..., None],
                  alto=max(8, int(round(ph * 1.04))), aspecto=pw / ph, color=_matriz_de_color(tv, p["disparejo"]))
    # El que perdió la vertical: uno solo, el de número más chico en la última columna del azar.
    for n, tv in enumerate(tvs):
        tv["rueda"] = n == int(np.argmin([t["azar"][7] for t in tvs]))
    return fondo, tvs


def vitrina(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from PIL import Image

    h, w = img.shape[:2]
    semilla = ctx.semilla * 100 + ctx.paso
    fondo, tvs = _guardado(("vitrina", h, w, int(p["filas"]), round(p["disparejo"], 3), semilla),
                           lambda: _armar_vitrina(h, w, p, semilla))
    # La señal les llega a todos, pero no todos la muestran a la vez: los últimos cuadros, en chico.
    n = _cuadros_de(p["retraso"], ctx.fps) + 1
    hc = min(h, max(120, int(max(tv["alto"] for tv in tvs))))
    chica = Image.fromarray(A._ocho_bits(img)).resize((max(2, int(round(hc * w / h))), hc), Image.BILINEAR)
    clave = ("vitrina", ctx.paso)
    cola = ctx.estado.get(clave)
    if cola is None or cola.maxlen != n or cola[0].size != chica.size:
        cola = ctx.estado[clave] = deque(maxlen=n)
    cola.appendleft(chica)
    emite = np.zeros((h, w, 3), np.float32)
    tapa = np.zeros((h, w, 1), np.float32)
    for i, tv in enumerate(tvs):
        demora = min(len(cola) - 1, int(round(tv["demora"] * p["retraso"] * ctx.fps)))
        origen = cola[demora]
        # Cada tubo recorta el centro a su proporción y pierde un poco del borde.
        ah, aw = tv["alto"], max(8, int(round(tv["alto"] * origen.width / origen.height)))
        a = np.asarray(origen if origen.height == ah else origen.resize((aw, ah), Image.BILINEAR), np.float32) / 255
        ah, aw = a.shape[:2]
        f = tv["aspecto"] * ah / aw                                    # más de 1: el tubo es más ancho que la imagen
        ancho, alto = 0.95 * min(1.0, f), 0.95 * min(1.0, 1 / f)
        v = tv["v"]
        if tv["rueda"]:   # la vertical suelta: la imagen sube despacio y cada tanto engancha
            corre = (ctx.t * 0.11 + 0.10 * A.suave(semilla, "rueda", ctx.t, 0.2)) % 1.0
            v = ((v / 2 + 0.5 + corre) % 1.08) * 2 - 1
        borra = np.abs(v) > 1.04
        fy = ((v * alto / 2 + 0.5) * ah).astype(np.int32)
        fx = ((tv["u"] * ancho / 2 + 0.5) * aw).astype(np.int32)
        sale = a[np.clip(fy, 0, ah - 1), np.clip(fx, 0, aw - 1)] @ tv["color"].T
        sale[borra] = 0.02
        # La barra que sube: cada televisor refresca a su ritmo, y la cámara que mira la vitrina lo nota.
        ritmo = 0.18 + 0.22 * tv["azar"][6]
        fase = (tv["v"] / 2 + ctx.t * ritmo + tv["demora"]) % 1.0
        barra = 1 - 0.42 * p["banda"] * np.exp(-((fase - 0.5) / 0.13) ** 2)
        sale = np.clip(sale, 0, 1.15) * (tv["luz"] * barra)[..., None] + 0.028 + tv["brillo"]
        emite[tv["lugar"]] += sale * tv["cubre"]
        tapa[tv["lugar"]] += tv["cubre"]
    # La luz de las pantallas sobre los gabinetes: de noche, la vitrina se alumbra sola.
    halo = np.stack([_resplandor(emite[..., c], max(4.0, 0.035 * h)) for c in range(3)], -1)
    alumbra = 0.16 + 0.55 * p["luz"] + 1.5 * halo
    sale = fondo * alumbra * (1 - tapa) + emite + 0.10 * halo
    return np.clip(sale, 0, 1).astype(np.float32)


APARATOS = {"vigilancia": vigilancia, "tablero": tablero, "teletexto": teletexto, "cristal": cristal, "letras": letras,
            "vitrina": vitrina}
