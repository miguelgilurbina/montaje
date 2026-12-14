"""La avería: lo que pasa cuando se rompe el archivo, no la cinta (cinco aparatos de imagen de la mesa analógica).

Era G9 y K4 en PROPUESTAS.md («señal rota digital»). Lo que se rompe en el códec (los bloques viejos que se arrastran, los
paquetes perdidos, el datamosh) ya lo hace `compresion` en `digital.py`; aquí está lo demás: los pixeles ordenados, el
JPEG guardado encima de sí mismo, el original que se mueve sobre el vidrio del escáner, los bytes mal leídos y la
ventana que nadie borra. Como en la mesa, nada se pinta encima: se hace la operación equivocada de verdad.

| aparato | qué hace | perillas principales |
|---|---|---|
| `orden` | los pixeles de cada columna (o fila) ordenados por su luz, su tono o su saturación, sólo donde la imagen es clara, oscura o media. Cada pixel viaja de su lugar al que le toca: se ve caer el orden, no aparecer | `sentido`, `clave`, `zona`, `cuanto`, `tramo` |
| `regrabado` | la imagen se congela y se guarda en JPEG cientos de veces, una encima de otra, cada vez con la cuadrícula un poco corrida: el códec es el de verdad (el de Pillow), no una imitación | `veces`, `calidad`, `afilado`, `contador` |
| `escaner` | la luz baja por el vidrio mientras la mano mueve el original: cada fila queda como estaba la foto cuando pasó la luz. Se estira si la mano va con la luz, ondula si tiembla, y los colores se separan donde se movió | `arrastre`, `onda`, `giro`, `franja`, `luz` |
| `lectura` | el archivo crudo leído mal: con un ancho de fila que no es (la imagen se tumba y se busca), con la paleta de otra imagen, o con pedazos de la memoria repetidos | `error`, `fuerza`, `lineas` |
| `ventana` | el escritorio se cuelga y la ventana del video se arrastra (o rebota) dejando una copia en cada lugar por donde pasó | `movimiento`, `tamano`, `titulo` |

## El ritmo

Un archivo roto todo el tiempo cansa y se deja de ver. Cada aparato rompe en **momentos**: uno por cada `cada`
segundos, de `dura` segundos, en un lugar al azar (de la semilla) y siempre con un descanso antes del siguiente
(`momento`). Entre uno y otro la imagen pasa intacta, pixel por pixel. Con `cada: 0`, el `orden` y la `lectura` quedan
fijos todo el video; los otros tres necesitan un comienzo, así que no lo aceptan.

Dentro de un momento nada cambia de golpe más de tres veces por segundo: los saltos de la `lectura` duran lo que dura el
momento repartido, y nunca menos de 0,42 segundos.

Lo que se sabe del oficio está en `proyectos/47-senal-rota-digital/FICHA.md`; los números sin fuente son [sin
verificar]: puntos de partida mirados en las hojas.
"""

from __future__ import annotations

import io
import math
from collections import deque

import numpy as np

from . import analogo as A
from .pelicula import _desenfocar

SENTIDOS = ("abajo", "arriba", "derecha", "izquierda")
CLAVES = ("luz", "tono", "saturacion")
ZONAS = ("claros", "oscuros", "medios", "todo")
ERRORES = ("ancho", "paleta", "memoria")
MOVIMIENTOS = ("arrastre", "rebote")

POR_DEFECTO = {
    "orden": {"sentido": "abajo", "clave": "luz", "zona": "claros", "cuanto": 0.4, "tramo": 0.6, "memoria": 0.4,
              "cada": 5.0, "dura": 3.0},
    "regrabado": {"veces": 200, "calidad": 32, "afilado": 0.5, "alto": 432, "contador": "si", "cada": 6.0, "dura": 3.6},
    "escaner": {"arrastre": 0.85, "onda": 0.5, "giro": 0.4, "franja": 1.0, "luz": 0.8, "cada": 7.0, "dura": 4.0,
                "sonido": "ninguno"},
    "lectura": {"error": "ancho", "fuerza": 0.6, "lineas": 360, "cada": 4.5, "dura": 2.2},
    "ventana": {"movimiento": "arrastre", "tamano": 0.42, "titulo": "video.mov (no responde)", "cada": 6.0, "dura": 3.6,
                "sonido": "ninguno"},
}
RANGOS = {
    "orden": {"sentido": SENTIDOS, "clave": CLAVES, "zona": ZONAS, "cuanto": (0, 1), "tramo": (0.02, 1), "memoria": (0, 2),
              "cada": (0, 60), "dura": (0.5, 20)},
    "regrabado": {"veces": (1, 1000), "calidad": (2, 95), "afilado": (0, 1), "alto": (120, 1080), "contador": ("si", "no"),
                  "cada": (2, 60), "dura": (1, 9)},
    "escaner": {"arrastre": (0, 1), "onda": (0, 1), "giro": (0, 1), "franja": (0, 3), "luz": (0, 1), "cada": (2, 60),
                "dura": (1.5, 9), "sonido": ("ninguno", "motor")},
    "lectura": {"error": ERRORES, "fuerza": (0, 1), "lineas": (90, 1080), "cada": (0, 60), "dura": (0.5, 20)},
    "ventana": {"movimiento": MOVIMIENTOS, "tamano": (0.15, 0.8), "cada": (2, 60), "dura": (1, 9),
                "sonido": ("ninguno", "cuelgue")},
}
LUMA = np.array([0.299, 0.587, 0.114], np.float32)
#: Lo que se ve donde no hay foto sobre el vidrio: la tapa abierta, el cuarto oscuro.
VIDRIO = np.array([0.03, 0.035, 0.05], np.float32)
#: El descanso mínimo entre dos momentos, en segundos (si cabe en `cada`).
DESCANSO = 0.6
#: Lo menos que dura un salto de lectura: menos de tres cambios de cuadro entero por segundo.
SALTO_MIN = 0.42


def errores(nombre: str, a: dict) -> list[str]:
    mal = []
    p = {**POR_DEFECTO[nombre], **a}
    if all(isinstance(p[k], (int, float)) for k in ("cada", "dura")) and 0 < p["cada"] < p["dura"] + 0.5:
        mal.append(f"{nombre}: `cada` ({p['cada']}) tiene que pasar a `dura` ({p['dura']}) por medio segundo o más: "
                   "entre un momento y otro va un descanso")
    if nombre == "regrabado":
        for k in ("veces", "calidad", "alto"):
            if k in a and (isinstance(a[k], bool) or not isinstance(a[k], int)):
                mal.append(f"regrabado.{k}: un número entero")
    if nombre == "lectura" and "lineas" in a and (isinstance(a["lineas"], bool) or not isinstance(a["lineas"], int)):
        mal.append("lectura.lineas: un número entero")
    if nombre == "ventana" and "titulo" in a and not isinstance(a["titulo"], str):
        mal.append("ventana.titulo: un texto (puede ir vacío)")
    return mal


CONSEJO = {"orden": "baja la `memoria` del orden", "regrabado": "baja la `dura` del regrabado",
           "escaner": "baja la `dura` del escaner", "ventana": "baja la `dura` de la ventana"}


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    """El `orden` promedia la luz de los últimos cuadros para decidir dónde ordena; el regrabado, el escáner y la ventana
    se acuerdan de todo su momento, desde el primer cuadro. La lectura no recuerda nada."""
    n = 0
    for i, (nombre, p) in enumerate(pasos):
        if solo is not None and i != solo:
            continue
        if nombre == "orden":
            n = max(n, _cuadros_de_memoria(p, fps))
        elif nombre in ("regrabado", "escaner", "ventana"):
            n = max(n, int(math.ceil(p["dura"] * fps)) + 1)
    return n


# ── El ritmo: un momento, un descanso ──────────────────────────────────────

def momento(semilla: int, nombre: str, t: float, cada: float, dura: float) -> tuple[float, int, float] | None:
    """El momento que está pasando en el segundo `t`: (por dónde va de 0 a 1, cuál es, en qué segundo empezó), o None si
    toca descanso. Hay uno en cada ranura de `cada` segundos, en un lugar al azar, y siempre termina antes de que acabe
    su ranura y empieza cuando el descanso de la siguiente ya pasó: dos nunca se pegan."""
    n = math.floor(t / cada)
    inicio = inicio_de(semilla, nombre, n, cada, dura)
    if inicio <= t < inicio + dura:
        return (t - inicio) / dura, n + 1_000_000, inicio     # positivo: sirve de semilla
    return None


def inicio_de(semilla: int, nombre: str, n: int, cada: float, dura: float) -> float:
    """En qué segundo empieza el momento de la ranura `n`."""
    libre = cada - dura
    descanso = min(DESCANSO, libre)
    r = np.random.default_rng([semilla, A._num(nombre), n + 1_000_000])
    return n * cada + descanso + (libre - descanso) * float(r.random())


def momentos_en(semilla: int, nombre: str, desde: float, hasta: float, cada: float, dura: float) -> list[tuple[float, float]]:
    """Los momentos que tocan [desde, hasta): (inicio, fin). Con esto suenan donde se ven (`ruidos.py`)."""
    inicios = (inicio_de(semilla, nombre, n, cada, dura) for n in range(math.floor(desde / cada) - 1, math.floor(hasta / cada) + 1))
    return [(a, a + dura) for a in inicios if a < hasta and a + dura > desde]


def _suave(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def _semilla(ctx) -> int:
    return ctx.semilla * 100 + ctx.paso


# ── Piezas ─────────────────────────────────────────────────────────────────

def _redimensionar(img: np.ndarray, h: int, w: int, como: str = "suave") -> np.ndarray:
    """RGB 0–1 a otro tamaño: `suave` (promedia al achicar) o `pixeles` (cada pixel, un cuadrado)."""
    from PIL import Image

    if img.shape[:2] == (h, w):
        return img
    filtro = Image.NEAREST if como == "pixeles" else (Image.BOX if h < img.shape[0] else Image.BILINEAR)
    return np.asarray(Image.fromarray(A._ocho_bits(img)).resize((w, h), filtro), np.float32) / 255


# ── Los pixeles ordenados ──────────────────────────────────────────────────

def _cuadros_de_memoria(p: dict, fps: float) -> int:
    return int(round(p["memoria"] * fps))


def _clave(img: np.ndarray, clave: str) -> np.ndarray:
    """Por qué se ordena, entre 0 y 1."""
    if clave == "luz":
        return img @ LUMA
    mx, mn = img.max(-1), img.min(-1)
    d = mx - mn
    if clave == "saturacion":
        return d / (mx + 1e-4)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    dd = np.maximum(d, 1e-4)
    tono = np.where(mx == r, (g - b) / dd, np.where(mx == g, 2 + (b - r) / dd, 4 + (r - g) / dd)) / 6
    # El tono da la vuelta en el rojo: se corta en el magenta, que casi nunca está, y lo gris queda en un extremo.
    return np.where(d < 0.04, 0.0, (tono + 0.12) % 1.0)


def ordenar(img: np.ndarray, clave: np.ndarray, donde: np.ndarray, corte: np.ndarray, avance: np.ndarray) -> np.ndarray:
    """Las filas de `img` con sus tramos ordenados. Un tramo es lo seguido dentro de `donde`, partido además en `corte`.
    `avance` (uno por fila): 0 deja todo en su lugar, 1 lo deja ordenado; en medio, cada pixel va por el camino entre su
    lugar y el que le toca. En cualquier punto es una permutación: ningún pixel se pierde ni se repite."""
    h, w = clave.shape
    antes = np.zeros_like(donde)
    antes[:, 1:] = donde[:, :-1]
    # Lo que no se ordena es un tramo de un solo pixel: se queda donde está.
    tramo = np.cumsum(~donde | ~antes | corte, axis=1, dtype=np.int64)
    lugar = np.arange(w, dtype=np.int64)[None, :]
    llave = (tramo << 26) | (np.clip(clave * 8191, 0, 8191).astype(np.int64) << 13) | lugar
    llave.sort(axis=1)
    de_donde = llave & 8191                                   # de qué lugar viene el pixel que queda en cada lugar
    if np.all(avance >= 1):
        return np.take_along_axis(img, de_donde[..., None], axis=1)
    # El camino: en qué punto va cada pixel, entre su lugar y el suyo en el orden.
    destino = np.empty_like(de_donde)
    np.put_along_axis(destino, de_donde, np.broadcast_to(lugar, de_donde.shape), axis=1)
    va = lugar * 1024 + ((destino - lugar) * np.round(avance * 1024).astype(np.int64)[:, None])
    llave = (va << 13) | lugar
    llave.sort(axis=1)
    return np.take_along_axis(img, (llave & 8191)[..., None], axis=1)


def orden(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    """El aparato: los pixeles ordenados. Los tramos salen de la luz promediada de los últimos cuadros y de cortes fijos
    de la semilla: no bailan de un cuadro a otro."""
    h, w = img.shape[:2]
    chica = _redimensionar(img, max(2, round(h / 3)), max(2, round(w / 3))) @ LUMA
    cola = ctx.estado.setdefault(("orden", ctx.paso), deque(maxlen=_cuadros_de_memoria(p, ctx.fps) + 1))
    cola.append(chica)
    semilla = _semilla(ctx)
    ident = 0
    entra = 1.0
    if p["cada"]:
        m = momento(semilla, "orden", ctx.t, p["cada"], p["dura"])
        if m is None:
            return img
        u, ident, _ = m
        entra = min(1.0, u / 0.45, (1 - u) / 0.35)            # cae, se queda y vuelve a su lugar
    if entra <= 0 or p["cuanto"] <= 0:
        return img
    # Dónde se ordena: el percentil hace que entre siempre la misma parte del cuadro, sea de noche o de día.
    media = np.mean(np.stack(cola), axis=0)
    media = _desenfocar(media[..., None], max(1.0, h / 270))[..., 0]
    c = p["cuanto"]
    if p["zona"] == "todo":
        lejos = np.ones((h, w), np.float32)
    else:
        rango = np.argsort(np.argsort(media, axis=None, kind="stable"), kind="stable").reshape(media.shape) / (media.size - 1)
        d = {"claros": rango - (1 - c), "oscuros": c - rango, "medios": c / 2 - np.abs(rango - 0.5)}[p["zona"]]
        from PIL import Image

        lejos = np.asarray(Image.fromarray(d.astype(np.float32), mode="F").resize((w, h), Image.BILINEAR))
    a_lo_alto = p["sentido"] in ("abajo", "arriba")
    al_reves = p["sentido"] in ("arriba", "izquierda")
    x, lejos = (img.swapaxes(0, 1), lejos.T) if a_lo_alto else (img, lejos)
    if al_reves:
        x, lejos = x[:, ::-1], lejos[:, ::-1]
    n, largo = lejos.shape
    # Lo fijo de cada línea: cuánto se pasa del borde, dónde se corta y cuándo le toca caer.
    r = np.random.default_rng([semilla, A._num("orden-lineas"), ident])
    flecos = 0.05 * r.standard_normal(n).astype(np.float32)
    tramo = np.maximum(2, p["tramo"] * largo * r.uniform(0.35, 1.0, n)).astype(np.int64)
    fase = r.integers(0, 1 << 30, n)
    from scipy import ndimage

    grupo = ndimage.gaussian_filter1d(r.random(n), max(1.0, n / 90), mode="wrap") * 0.8 + 0.2 * r.random(n)
    espera = (np.argsort(np.argsort(grupo)) / max(1, n - 1)).astype(np.float32)
    avance = np.clip(entra * 1.9 - 0.9 * espera, 0, 1)
    avance = avance * avance * (3 - 2 * avance)
    lugares = np.arange(largo)[None, :]
    corte = (lugares + fase[:, None]) % tramo[:, None] == 0
    # La llave sale de la imagen un poco desenfocada: el ruido de cada cuadro no cambia a nadie de lugar.
    x, suave = np.ascontiguousarray(x), max(0.8, h / 500)
    if p["clave"] == "luz":
        llave = _desenfocar((x @ LUMA)[..., None], suave)[..., 0]
    else:
        llave = _clave(_desenfocar(x, suave), p["clave"])
    sale = ordenar(x, llave, lejos + flecos[:, None] > 0, corte, avance)
    if al_reves:
        sale = sale[:, ::-1]
    return np.ascontiguousarray(sale.swapaxes(0, 1) if a_lo_alto else sale)


# ── El JPEG guardado encima de sí mismo ────────────────────────────────────

_FUENTE = A.RAIZ / "fuentes" / "ibm-plex-mono" / "IBMPlexMono-Bold.ttf"
_CACHE: dict = {}


def _letra(alto: int):
    from PIL import ImageFont

    if ("letra", alto) not in _CACHE:
        _CACHE[("letra", alto)] = ImageFont.truetype(str(_FUENTE), alto)
    return _CACHE[("letra", alto)]


def guardar(img, calidad: int, dx: int, dy: int, afilado: float, radio: float):
    """Una vez más a JPEG y de vuelta (imágenes de Pillow): se afila apenas, como hace cada aplicación que la vuelve a
    publicar, y entra al códec con la cuadrícula de bloques corrida (dx, dy). La imagen no se mueve: se mueven los
    bloques. Sin ese corrimiento, guardar con la misma calidad se queda quieto a las pocas veces."""
    from PIL import Image, ImageFilter

    w, h = img.size
    if afilado:
        img = img.filter(ImageFilter.UnsharpMask(radius=radio, percent=int(round(100 * afilado)), threshold=0))
    hoja = Image.new("RGB", (w + 8, h + 8))
    for x, y in ((0, 0), (8, 0), (0, 8), (8, 8)):     # el borde que sobra se llena con la misma imagen
        hoja.paste(img, (x, y))
    hoja.paste(img, (dx, dy))
    memoria = io.BytesIO()
    hoja.save(memoria, "JPEG", quality=calidad, subsampling=2)
    memoria.seek(0)
    return Image.open(memoria).convert("RGB").crop((dx, dy, dx + w, dy + h))


def _rotulo(img: np.ndarray, texto: str) -> np.ndarray:
    """El nombre del archivo, abajo a la izquierda, en hueso sobre noche."""
    from PIL import Image, ImageDraw

    h = img.shape[0]
    alto = max(9, round(h * 0.032))
    margen = round(h * 0.045)
    letra = _letra(alto)
    u8 = Image.fromarray(A._ocho_bits(img))
    d = ImageDraw.Draw(u8)
    a, b, c, e = d.textbbox((margen, h - margen), texto, font=letra, anchor="ls")
    aire = round(alto * 0.45)
    d.rectangle((a - aire, b - aire, c + aire, e + aire), fill=(7, 9, 13))
    d.text((margen, h - margen), texto, font=letra, anchor="ls", fill=(243, 234, 212))
    return np.asarray(u8, np.float32) / 255


def regrabado(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    """El aparato: el cuadro en que empieza el momento se congela y se guarda `veces` veces, cada vez más seguido; al
    final vuelve el video como si nada."""
    from PIL import Image

    h, w = img.shape[:2]
    semilla = _semilla(ctx)
    m = momento(semilla, "regrabado", ctx.t, p["cada"], p["dura"])
    clave = ("regrabado", ctx.paso)
    if m is None:
        ctx.estado.pop(clave, None)
        return img
    u, ident, _ = m
    e = ctx.estado.get(clave)
    alto = min(h, int(p["alto"]))
    ancho = max(16, round(w * alto / h))
    if e is None or e["id"] != ident:
        chica = Image.fromarray(A._ocho_bits(img)).resize((ancho, alto), Image.BOX)
        grande = np.asarray(chica.resize((w, h), Image.BICUBIC), np.float32) / 255
        e = {"id": ident, "n": 0, "img": chica, "detalle": img - grande}
        ctx.estado[clave] = e
    # Las primeras se ven una por una; después ya no se pueden contar. El último quinto se queda en la última.
    toca = int(round(p["veces"] * min(1.0, u / 0.8) ** 1.7))
    while e["n"] < toca:
        e["n"] += 1
        dx, dy = np.random.default_rng([semilla, A._num("cuadricula"), ident, e["n"]]).integers(0, 8, 2)
        e["img"] = guardar(e["img"], int(p["calidad"]), int(dx), int(dy), 0.04 * p["afilado"], alto / 60)
    sale = np.asarray(e["img"].resize((w, h), Image.BICUBIC), np.float32) / 255
    # El detalle fino del cuadro grande se va con las primeras copias: el paso a la foto chica no se ve como un corte.
    queda = math.exp(-e["n"] / 5)
    if queda > 0.02:
        sale = np.clip(sale + e["detalle"] * queda, 0, 1)
    if p["contador"] == "si":
        sale = _rotulo(sale, f"foto ({e['n']}).jpg" if e["n"] else "foto.jpg")
    return sale


# ── El escáner ─────────────────────────────────────────────────────────────

#: Las partes de un momento del escáner: se apaga el cuarto, la luz baja, la copia se queda, la luz vuelve.
BAJA, QUEDA, VUELVE = 0.06, 0.76, 0.9


def _loma(s, centro: float, medio: float) -> np.ndarray:
    """Una loma suave alrededor de `centro` (0 fuera de `medio`)."""
    return np.cos(np.clip((np.asarray(s) - centro) / medio, -1, 1) * math.pi / 2) ** 2


def mano(semilla: int, ident: int, p: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Lo que hace la mano mientras baja la luz: para 400 alturas del vidrio (0 arriba, 1 abajo), cuánto se corrió la
    foto hacia abajo (en altos), hacia el lado (en altos) y cuánto giró (en radianes). Arriba empieza en su lugar."""
    r = np.random.default_rng([semilla, A._num("mano"), ident])
    s = np.linspace(-0.05, 1.05, 441)
    # Va con la luz (la foto se estira) una o dos veces, y después a contraluz (se aprieta) para volver a su lugar.
    c1, c2 = r.uniform(0.28, 0.42), r.uniform(0.62, 0.74)
    m1, m2 = r.uniform(0.13, 0.19), r.uniform(0.08, 0.13)
    con = 0.97 * p["arrastre"] * np.maximum(np.clip(1.6 * _loma(s, c1, m1 * 1.4), 0, 1), np.clip(1.6 * _loma(s, c2, m2 * 1.4), 0, 1))
    contra = -0.9 * p["arrastre"] * np.clip(1.5 * _loma(s, 0.5 * (c1 + c2), 0.09), 0, 1)
    baja = np.cumsum(con + contra) * (s[1] - s[0])
    entra = np.clip((s - 0.14) / 0.12, 0, 1)
    vaiven = np.sin(2 * math.pi * (r.uniform(2.2, 3.4) * s + r.random())) * _loma(s, r.uniform(0.45, 0.6), 0.5)
    tiembla = np.sin(2 * math.pi * (r.uniform(11, 15) * s + r.random())) * _loma(s, r.uniform(0.3, 0.8), 0.18)
    lado = p["onda"] * entra * (0.11 * vaiven + 0.02 * tiembla)
    gira = math.radians(9) * p["giro"] * entra * np.sin(2 * math.pi * (r.uniform(0.5, 0.9) * s + r.random()))
    return s, baja, lado, gira


def _filas_del_vidrio(antes: np.ndarray, img: np.ndarray, y0: int, y1: int, gesto, franja: float) -> np.ndarray:
    """Lo que copia la luz entre las filas y0 e y1: cada fila, la foto como estaba en ese instante. Los tres colores se
    leen en instantes apenas distintos: donde la foto se movía, se separan. `antes` es el cuadro anterior: la luz pasó por
    estas filas entre uno y otro, y mezclarlos según la fila quita el escalón que dejaría el cambio de cuadro."""
    h, w = img.shape[:2]
    mezcla = ((np.arange(y0, y1, dtype=np.float32) - y0 + 1) / (y1 - y0))[:, None]
    s, baja, lado, gira = gesto
    yy, xx = np.arange(y0, y1, dtype=np.float32)[:, None], np.arange(w, dtype=np.float32)[None, :]
    sale = np.empty((y1 - y0, w, 3), np.float32)
    for c in range(3):
        t = yy[:, 0] / h + (c - 1) * 0.007 * franja
        a = np.interp(t, s, gira)[:, None]
        ys = (yy - h / 2) * np.cos(a) - (xx - w / 2) * np.sin(a) + h / 2 - np.interp(t, s, baja)[:, None] * h
        xs = (yy - h / 2) * np.sin(a) + (xx - w / 2) * np.cos(a) + w / 2 - np.interp(t, s, lado)[:, None] * h
        dentro = (ys >= -0.5) & (ys <= h - 0.5) & (xs >= -0.5) & (xs <= w - 0.5)
        ys, xs = np.clip(ys, 0, h - 1.001), np.clip(xs, 0, w - 1.001)
        i, j = ys.astype(np.int32), xs.astype(np.int32)
        fy, fx = ys - i, xs - j

        def lee(canal):
            return ((canal[i, j] * (1 - fx) + canal[i, j + 1] * fx) * (1 - fy)
                    + (canal[i + 1, j] * (1 - fx) + canal[i + 1, j + 1] * fx) * fy)

        v = lee(antes[..., c]) * (1 - mezcla) + lee(img[..., c]) * mezcla
        sale[..., c] = np.where(dentro, v, VIDRIO[c])
    return sale


def fase_del_escaner(u: float) -> tuple[str, float]:
    """En qué parte del momento está: (parte, dónde va la luz de 0 arriba a 1 abajo)."""
    if u < BAJA:
        return "apaga", 0.0
    if u < QUEDA:
        return "baja", (u - BAJA) / (QUEDA - BAJA)
    if u < VUELVE:
        return "queda", 1.0
    return "vuelve", 1.0 - (u - VUELVE) / (1 - VUELVE)


def escaner(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    """El aparato: la luz baja y copia; arriba queda lo copiado, abajo sigue el video a oscuras. La copia se queda un
    instante y la luz, al volver, la borra."""
    h = img.shape[0]
    semilla = _semilla(ctx)
    m = momento(semilla, "escaner", ctx.t, p["cada"], p["dura"])
    clave = ("escaner", ctx.paso)
    if m is None:
        ctx.estado.pop(clave, None)
        return img
    u, ident, _ = m
    parte, luz = fase_del_escaner(u)
    e = ctx.estado.get(clave)
    if e is None or e["id"] != ident:
        e = {"id": ident, "hasta": 0, "copia": np.empty_like(img), "antes": img, "mano": mano(semilla, ident, p)}
        ctx.estado[clave] = e
    fila = int(round(luz * h))
    hasta = h if parte in ("queda", "vuelve") else fila
    if hasta > e["hasta"]:                                   # lo que la luz recorrió desde el cuadro anterior
        e["copia"][e["hasta"]:hasta] = _filas_del_vidrio(e["antes"], img, e["hasta"], hasta, e["mano"], p["franja"])
        e["hasta"] = hasta
    e["antes"] = img
    oscuro = 0.55 * p["luz"]
    if parte == "apaga":
        return img * (1 - oscuro * _suave(u / BAJA))
    sale = img * (1 - oscuro) if parte == "baja" else img.copy()
    sale[:fila] = e["copia"][:fila]
    if parte == "queda" or not p["luz"]:
        return sale
    # El tubo: una línea blanca y fría, y su resplandor sobre el vidrio.
    d = (np.arange(h, dtype=np.float32) - luz * h) / h
    brillo = 1.0 * np.exp(-(d / 0.006) ** 2) + 0.42 * np.exp(-np.abs(d) / 0.03) + 0.12 * np.exp(-np.abs(d) / 0.12)
    tubo = np.array([0.86, 0.97, 1.0], np.float32) * (p["luz"] * brillo)[:, None, None]
    return 1 - (1 - np.clip(sale, 0, 1)) * (1 - np.clip(tubo, 0, 1))


# ── El archivo mal leído ───────────────────────────────────────────────────

def saltos(p: dict) -> int:
    """En cuántos intentos se reparte un momento de lectura. Ninguno dura menos que `SALTO_MIN`; la memoria cambia tres
    veces como mucho, y cada paleta se queda lo bastante para mirarla."""
    tope, minimo = {"ancho": (6, SALTO_MIN), "memoria": (3, SALTO_MIN), "paleta": (4, 0.8)}[p["error"]]
    return int(np.clip(math.floor(p["dura"] / minimo + 1e-6), 1, tope)) if p["cada"] else 1


def con_otro_ancho(datos: np.ndarray, sobra: int, desde: int = 0) -> np.ndarray:
    """La misma tira de bytes (RGB, fila tras fila) leída con filas que tienen `sobra` bytes de más: cada fila empieza
    corrida respecto de la anterior y, si `sobra` no es múltiplo de tres, con los colores cambiados de lugar."""
    h, w = datos.shape[:2]
    tira = datos.reshape(-1)
    donde = desde + np.arange(h, dtype=np.int64)[:, None] * (3 * w + sobra) + np.arange(3 * w, dtype=np.int64)[None, :]
    return tira[donde % tira.size].reshape(h, w, 3)


def anchos(p: dict, semilla: int, ident: int) -> list[int]:
    """Los anchos que se prueban en un momento: cada vez más cerca, de un lado y del otro, hasta errar por un byte."""
    n = saltos(p)
    r = np.random.default_rng([semilla, A._num("anchos"), ident])
    grande = max(2.0, 130 * p["fuerza"])
    lista = [max(1, int(round(grande ** ((n - 1 - j) / max(1, n - 1)) * r.uniform(0.85, 1.15)))) for j in range(n)]
    lista[-1] = 1
    signo = 1 if r.random() < 0.5 else -1
    return [signo * (-1) ** j * v for j, v in enumerate(lista)]


#: Una trama ordenada de 4×4 (Bayer): reparte el redondeo de la paleta siempre igual, sin ruido que hierva.
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16 - 0.5
NIVELES = 5


def _paletas(semilla: int, ident: int, fuerza: float) -> np.ndarray:
    """Para cada color de la paleta propia (un cubo de NIVELES³, ordenado por luz como las guarda casi todo programa), el
    que hay en ese número en la paleta de otra imagen: de luz parecida y otro tono. Por eso la imagen se reconoce."""
    v = np.linspace(0, 1, NIVELES, dtype=np.float32)
    cubo = np.stack(np.meshgrid(v, v, v, indexing="ij"), -1).reshape(-1, 3)
    luz = cubo @ LUMA
    r = np.random.default_rng([semilla, A._num("paleta"), ident])
    # La otra imagen: los mismos colores con el tono girado, ordenados también por luz.
    ang = r.uniform(0.28, 0.72) * 2 * math.pi
    u = np.array([1, 1, 1], np.float32) / math.sqrt(3)
    k = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]], np.float32)
    giro = np.eye(3, dtype=np.float32) + math.sin(ang) * k + (1 - math.cos(ang)) * (k @ k)
    otra = np.clip((cubo - luz[:, None]) @ giro.T * (0.8 + 0.8 * fuerza) + luz[:, None], 0, 1)
    sale = np.empty_like(cubo)
    sale[np.argsort(luz, kind="stable")] = otra[np.argsort(otra @ LUMA, kind="stable")]
    return sale


def _con_otra_paleta(datos: np.ndarray, p: dict, semilla: int, ident: int) -> np.ndarray:
    h, w = datos.shape[:2]
    trama = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    nivel = np.clip(np.round(datos.astype(np.float32) / 255 * (NIVELES - 1) + 0.9 * trama), 0, NIVELES - 1).astype(np.int32)
    numero = (nivel[..., 0] * NIVELES + nivel[..., 1]) * NIVELES + nivel[..., 2]
    return (_paletas(semilla, ident, p["fuerza"])[numero] * 255 + 0.5).astype(np.uint8)


def _memoria_repetida(datos: np.ndarray, p: dict, semilla: int, ident: int, salto: int, n: int) -> np.ndarray:
    """Páginas de la memoria que se leen donde no van: una tira de la imagen que vuelve y vuelve hacia abajo, y otras
    sueltas que cayeron en otra dirección."""
    h, w = datos.shape[:2]
    fila = 3 * w
    tira = datos.reshape(-1)
    sale = tira.copy()
    r = np.random.default_rng([semilla, A._num("memoria"), ident, salto])
    crece = (0.45, 0.75, 1.0)[min(2, int(3 * salto / max(1, n)))] * p["fuerza"]
    for _ in range(1 + round(3 * crece)):                     # páginas sueltas
        largo = int(r.uniform(0.01, 0.06) * h) * fila + int(r.integers(0, fila))
        a, b = r.integers(0, tira.size - largo, 2)
        sale[a:a + largo] = tira[b:b + largo]
    # La página que se repite: de unas filas y un pedazo, así que cada vuelta cae corrida a un lado.
    pagina = int(r.uniform(0.03, 0.10) * h) * fila + int(r.integers(-fila // 6, fila // 6))
    desde = int(r.uniform(0.15, 0.5) * h) * fila
    vueltas = max(2, int(crece * 0.75 * tira.size / pagina))
    lleno = np.arange(min(vueltas * pagina, tira.size - desde), dtype=np.int64)
    sale[desde:desde + lleno.size] = tira[desde + lleno % pagina]
    return sale.reshape(h, w, 3)


def lectura(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    """El aparato: los bytes del cuadro, bien guardados y mal leídos."""
    h, w = img.shape[:2]
    semilla = _semilla(ctx)
    u, ident = 0.0, 0
    if p["cada"]:
        m = momento(semilla, "lectura", ctx.t, p["cada"], p["dura"])
        if m is None:
            return img
        u, ident, _ = m
    if not p["fuerza"]:
        return img
    alto = min(h, int(p["lineas"]))
    datos = A._ocho_bits(_redimensionar(img, alto, max(8, round(w * alto / h))))
    n = saltos(p)
    salto = min(n - 1, int(u * n))
    if p["error"] == "ancho":
        sale = con_otro_ancho(datos, anchos(p, semilla, ident)[salto])
    elif p["error"] == "paleta":
        sale = _con_otra_paleta(datos, p, semilla, 10 * ident + salto)
    else:
        sale = _memoria_repetida(datos, p, semilla, ident, salto, n)
    return _redimensionar(sale.astype(np.float32) / 255, h, w, "pixeles")


# ── La ventana que nadie borra ─────────────────────────────────────────────

#: Cuánto se queda quieta la última copia antes de que el escritorio se vuelva a dibujar (parte del momento).
COLGADO = 0.12
#: Cada cuánto camino queda una copia, en altos del cuadro.
RASTRO = 0.024
BARRA, BORDE, GRIS = (33, 84, 197), (243, 234, 212), (7, 9, 13)


def marco(img: np.ndarray, ancho: int, titulo: str) -> np.ndarray:
    """La ventana: el cuadro entero en chico, con su barra y su borde (RGB de 8 bits). Dibujada aquí: no es la de
    ningún sistema."""
    from PIL import Image, ImageDraw

    h, w = img.shape[:2]
    b = max(1, round(h / 360))
    barra = max(10, round(h * 0.045))
    dentro = Image.fromarray(A._ocho_bits(img)).resize((ancho, max(1, round(ancho * h / w))), Image.BOX)
    v = Image.new("RGB", (ancho + 4 * b, dentro.height + barra + 4 * b), BORDE)
    d = ImageDraw.Draw(v)
    d.rectangle((b, b, v.width - b - 1, v.height - b - 1), fill=GRIS)
    d.rectangle((2 * b, 2 * b, v.width - 2 * b - 1, barra + b - 1), fill=BARRA)
    lado = barra - 5 * b
    x, y = v.width - 4 * b - lado, 2 * b + (barra - b - lado) // 2
    d.rectangle((x, y, x + lado, y + lado), fill=BORDE)
    k = max(1, lado // 4)
    d.line((x + k, y + k, x + lado - k, y + lado - k), fill=GRIS, width=b)
    d.line((x + lado - k, y + k, x + k, y + lado - k), fill=GRIS, width=b)
    if titulo:
        letra = _letra(max(7, round(barra * 0.6)))
        libre = x - 6 * b
        texto = titulo
        while texto and d.textlength(texto, font=letra) > libre - 4 * b:
            texto = texto[:-1]
        d.text((5 * b, 2 * b + (barra - b) / 2), texto, font=letra, anchor="lm", fill=BORDE)
    v.paste(dentro, (2 * b, barra + 2 * b))
    return np.asarray(v)


def camino(semilla: int, ident: int, movimiento: str, dura: float, lado: tuple[float, float]) -> np.ndarray:
    """Por dónde pasa la ventana (la esquina, en altos del cuadro), en 60 lugares por segundo. `lado`: cuánto puede
    moverse a lo ancho y a lo alto sin salirse."""
    r = np.random.default_rng([semilla, A._num("camino"), ident])
    n = max(2, int(round(dura * 60)))
    lx, ly = lado
    if movimiento == "rebote":
        # Cae, rebota cada vez más bajo y se va de lado.
        izquierda = r.random() < 0.5
        x, y, vx, vy = 0.0, r.uniform(0.0, 0.15) * ly, lx / (0.92 * dura) * r.uniform(0.9, 1.0), r.uniform(-0.2, 0.1)
        g, lugares = 3.4, []
        for _ in range(n):
            lugares.append((lx - x if izquierda else x, y))
            vy += g / 60
            x, y = x + vx / 60, y + vy / 60
            if y > ly:
                y, vy = 2 * ly - y, -0.8 * vy
        return np.clip(np.array(lugares, np.float32), 0, [max(lx, 0), max(ly, 0)])
    # La mano: de un lugar a otro con arranque y freno, y una curva que no es una línea recta.
    paradas = max(3, int(round(dura / 0.75)) + 1)
    px = np.empty(paradas)
    px[0] = 0.5
    for j in range(1, paradas):                               # cada tirón cruza al otro lado
        px[j] = r.uniform(0.68, 1.0) if px[j - 1] < 0.5 or (j == 1 and r.random() < 0.5) else r.uniform(0.0, 0.32)
    py = np.concatenate([[0.5], (np.arange(1, paradas) + r.uniform(0, 1)) * 0.382 % 1.0])
    t = np.linspace(0, paradas - 1, n)
    j = np.minimum(t.astype(int), paradas - 2)
    f = t - j
    f = f * f * f * (f * (6 * f - 15) + 10)
    comba = 0.10 * np.sin(math.pi * f) * np.where(j % 2 == 0, 1, -1)
    x = px[j] + (px[j + 1] - px[j]) * f
    y = py[j] + (py[j + 1] - py[j]) * f + comba
    return np.stack([np.clip(x, 0, 1) * lx, np.clip(y, 0, 1) * ly], -1).astype(np.float32)


def ventana(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    """El aparato: el cuadro se cuelga y encima se arrastra una ventana con el video, que sí sigue. Como nadie vuelve a
    dibujar lo que tapó, cada lugar por donde pasó se queda con su copia, del instante en que pasó."""
    h, w = img.shape[:2]
    semilla = _semilla(ctx)
    m = momento(semilla, "ventana", ctx.t, p["cada"], p["dura"])
    clave = ("ventana", ctx.paso)
    if m is None:
        ctx.estado.pop(clave, None)
        return img
    u, ident, _ = m
    hoja = marco(img, max(16, round(w * p["tamano"])), p["titulo"])
    vh, vw = hoja.shape[:2]
    e = ctx.estado.get(clave)
    if e is None or e["id"] != ident:
        e = {"id": ident, "va": 0, "marca": None, "fondo": A._ocho_bits(img).copy(),
             "camino": camino(semilla, ident, p["movimiento"], p["dura"] * (1 - COLGADO), ((w - vw) / h, (h - vh) / h))}
        ctx.estado[clave] = e
    ruta = e["camino"]
    llega = min(len(ruta), int(u / (1 - COLGADO) * len(ruta)) + 1)
    for i in range(e["va"], llega):
        x, y = _esquina(ruta[i], h, w, vh, vw)
        # Una copia cada tanto camino, no cada tanto tiempo: donde la mano frena no se amontonan los bordes.
        if e["marca"] is None or math.hypot(x - e["marca"][0], y - e["marca"][1]) >= RASTRO * h:
            e["fondo"][y:y + vh, x:x + vw] = hoja
            e["marca"] = (x, y)
    e["va"] = llega
    sale = e["fondo"].copy()
    x, y = _esquina(ruta[llega - 1], h, w, vh, vw)            # y la ventana de verdad, donde va la mano
    sale[y:y + vh, x:x + vw] = hoja
    return sale.astype(np.float32) / 255


def _esquina(lugar: np.ndarray, h: int, w: int, vh: int, vw: int) -> tuple[int, int]:
    x, y = (int(round(float(v) * h)) for v in lugar)
    return min(max(x, 0), w - vw), min(max(y, 0), h - vh)


APARATOS = {"orden": orden, "regrabado": regrabado, "escaner": escaner, "lectura": lectura, "ventana": ventana}
