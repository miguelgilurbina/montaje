"""La intemperie: lo que hay entre la cámara y la escena, y la luz que le cae encima (seis aparatos de imagen de la mesa).

Miguel, el 2026-12-14: «sacar más filtros y formas de editar y modificar video». Es K5 de PROPUESTAS.md. Los demás
aparatos cambian con qué se filmó; éstos cambian **dónde y cuándo** pasa lo que se ve: llueve, es la hora de la siesta,
pasa un carro por la calle, alguien lleva la cámara en la mano.

- **`lluvia`**: un vidrio mojado delante de la cámara. Cada gota es una lente: adentro se ve la escena entera, chica y
  dada vuelta. Las que pesan corren a tirones, se tragan a las que encuentran y dejan un camino limpio en el vaho.
- **`sombra`**: la luz que pasa por algo antes de llegar: las `hojas` de un árbol (los redondeles son la imagen del sol,
  que se cuela por huecos chicos), la `palma`, la `persiana`, la `ventana`. Con `faros`, la luz es de un carro que pasa
  y la sombra barre la escena.
- **`buceo`**: la escena en el fondo del mar. El agua se come el rojo primero, la superficie que se mueve junta la luz en
  redes que bailan, y bajan los rayos.
- **`haz`**: la luz que entra por un lado y se ve en el aire porque hay polvo; el polvo sólo brilla adentro del haz.
- **`maqueta`**: el foco de una lente cerca de algo chico: una franja nítida y lo demás borroso, los colores de juguete y
  el movimiento a saltitos. Lo grande parece una maqueta.
- **`mano`**: la cámara llevada por una persona: el pulso, el paso, y el barrido que deja el movimiento en cada cuadro. Le
  da vida a una foto fija.

Todo trabaja en luz lineal. Nada recuerda el cuadro anterior, salvo los saltitos de la maqueta (`cuadros`): las gotas,
las hojas y el agua salen de la semilla y del segundo, así que un video se puede cortar en pedazos sin costura. La gota
que corre no se simula paso a paso: su camino entero se escribe de una vez y cada cuadro lee en qué punto va.

`velocidad` es a cuántas veces lo normal anda el tiempo de cada uno; no se conecta a una clavija (la imagen saltaría).
Lo que sí da gusto conectar: `lluvia.cantidad` y `lluvia.foco`, `sombra.viento` y `sombra.fase`, `buceo.redes`,
`haz.fuerza`, `maqueta.franja` y `mano.sacudida` (con el golpe).

Los números del agua y de las gotas son de partida, mirados en las hojas [sin verificar].
"""

from __future__ import annotations

import math

import numpy as np

from . import analogo as A

SOMBRAS = ("hojas", "palma", "persiana", "ventana")
LUCES = ("sol", "tarde", "luna", "faro")

POR_DEFECTO = {
    "lluvia": {"cantidad": 0.6, "gota": 1.3, "foco": 0.4, "vaho": 0.35, "viento": 0.0, "brillo": 0.6, "velocidad": 1.0,
               "sonido": "ninguno"},
}
RANGOS = {
    "lluvia": {"cantidad": (0, 1), "gota": (0.4, 3), "foco": (0, 1), "vaho": (0, 1), "viento": (-1, 1), "brillo": (0, 2),
               "velocidad": (0, 3), "sonido": ("ninguno", "lluvia")},
}
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def errores(nombre: str, a: dict) -> list[str]:
    return []


CONSEJO = {"maqueta": "sube los `cuadros` de la maqueta"}


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    """Sólo la maqueta recuerda: cada saltito dura varios cuadros y sale del primero."""
    n = 0
    for i, (nombre, p) in enumerate(pasos):
        if nombre == "maqueta" and (solo is None or i == solo) and 0 < p["cuadros"] < fps:
            n = max(n, int(math.ceil(fps / p["cuadros"])) + 1)
    return n


# ── Piezas ─────────────────────────────────────────────────────────────────

_IDA = (np.arange(65536) / 65535).astype(np.float32) ** np.float32(2.2)
_VUELTA = (np.arange(65536) / 65535).astype(np.float32) ** np.float32(1 / 2.2)


def _lineal(img: np.ndarray) -> np.ndarray:
    """A luz lineal, con tabla (elevar cada punto a una potencia tarda más que todo lo demás)."""
    return _IDA[(np.clip(img, 0, 1) * 65535 + 0.5).astype(np.uint16)]


def _gama(lin: np.ndarray) -> np.ndarray:
    return _VUELTA[(np.clip(lin, 0, 1) * 65535 + 0.5).astype(np.uint16)]


def _hombro(lin: np.ndarray, desde: float = 0.7) -> np.ndarray:
    """Lo que pasa de blanco se dobla en vez de cortarse: un sol sobre una pared clara conserva su color."""
    resto = 1 - desde
    pasan = lin > desde
    if pasan.any():
        lin = lin.copy()
        lin[pasan] = desde + resto * (1 - np.exp(-(lin[pasan] - desde) / resto))
    return lin


def _azar(semilla: int, nombre: str, *claves) -> np.ndarray:
    """Un número entre 0 y 1 por cada juego de claves enteras (splitmix64): el mismo siempre, sin pasar por los demás."""
    x = np.array([(semilla * 1_000_003 + A._num(nombre)) & 0xFFFFFFFFFFFFFFFF], np.uint64)
    for c in claves:
        x = (x ^ np.asarray(c).astype(np.int64).astype(np.uint64)) + np.uint64(0x9E3779B97F4A7C15)
        x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        x = x ^ (x >> np.uint64(31))
    return ((x >> np.uint64(11)).astype(np.float64) / 2 ** 53).astype(np.float32)


_CACHE: dict = {}


def _guardado(clave, hacer):
    """Lo que no cambia de un cuadro a otro se hace una vez (unas pocas cosas: lo viejo se suelta)."""
    if clave not in _CACHE:
        if len(_CACHE) > 24:
            _CACHE.clear()
        _CACHE[clave] = hacer()
    return _CACHE[clave]


def _reducir(x: np.ndarray, f: int) -> np.ndarray:
    h, w = x.shape[0] // f, x.shape[1] // f
    return x[:h * f, :w * f].reshape(h, f, w, f, *x.shape[2:]).mean(axis=(1, 3), dtype=np.float32)


def _ampliar(x: np.ndarray, alto: int, ancho: int) -> np.ndarray:
    from PIL import Image

    if x.ndim == 2:
        return np.asarray(Image.fromarray(np.ascontiguousarray(x)).resize((ancho, alto), Image.BILINEAR))
    return np.stack([_ampliar(x[..., c], alto, ancho) for c in range(x.shape[2])], axis=-1)


def _nucleo(radio_y: float, radio_x: float | None = None, giro: float = 0.0) -> np.ndarray:
    """Un disco (o una elipse girada), con el borde de un pixel suave: lo que una luz chica fuera de foco deja en la imagen."""
    radio_x = radio_y if radio_x is None else radio_x
    n = int(math.ceil(max(radio_x, radio_y))) + 1
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1].astype(np.float32)
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    u, v = (c * xx + s * yy) / max(radio_x, 0.5), (-s * xx + c * yy) / max(radio_y, 0.5)
    k = np.clip((1 - np.hypot(u, v)) * min(radio_x, radio_y) + 0.5, 0, 1)
    return (k / max(float(k.sum()), 1e-6)).astype(np.float32)


def _convolver(x: np.ndarray, k: np.ndarray) -> np.ndarray:
    """`x` con el núcleo `k`, por Fourier y con el borde reflejado (tarda lo mismo con un disco chico que con uno grande)."""
    from scipy import fft

    n = k.shape[0] // 2
    m = min(n, min(x.shape[:2]) - 1)
    relleno = ((m, m), (m, m)) + ((0, 0),) * (x.ndim - 2)
    g = np.pad(x, relleno, mode="reflect")
    th, tw = fft.next_fast_len(g.shape[0] + 2 * n, real=True), fft.next_fast_len(g.shape[1] + 2 * n, real=True)
    K = fft.rfft2(k, (th, tw))
    K = K if x.ndim == 2 else K[..., None]
    y = fft.irfft2(fft.rfft2(g, (th, tw), axes=(0, 1)) * K, (th, tw), axes=(0, 1))
    return y[m + n:m + n + x.shape[0], m + n:m + n + x.shape[1]].astype(np.float32)


def _desenfoque_de_lente(lin: np.ndarray, radio: float) -> np.ndarray:
    """El fuera de foco de una lente: cada punto se abre en un disco, y lo claro deja redondeles (una campana los borraría)."""
    if radio < 0.6:
        return lin
    f = 1 if radio < 3 else 2 if radio < 12 else 4
    chico = _reducir(lin, f) if f > 1 else lin
    sale = _convolver(chico, _nucleo(radio / f))
    return np.clip(sale, 0, None) if f == 1 else np.clip(_ampliar(sale, *lin.shape[:2]), 0, None)


def _tomar(x: np.ndarray, sy: np.ndarray, sx: np.ndarray) -> np.ndarray:
    """`x` leída en (sy, sx), en pixeles de `x`, entre vecinos y con el borde reflejado."""
    h, w = x.shape[:2]
    sy = (h - 1) - np.abs((h - 1) - np.mod(sy, 2 * (h - 1)))
    sx = (w - 1) - np.abs((w - 1) - np.mod(sx, 2 * (w - 1)))
    y0, x0 = np.minimum(sy.astype(np.int32), h - 2), np.minimum(sx.astype(np.int32), w - 2)
    fy, fx = sy - y0, sx - x0
    if x.ndim == 3:
        fy, fx = fy[..., None], fx[..., None]
    a = x[y0, x0] * (1 - fx) + x[y0, x0 + 1] * fx
    b = x[y0 + 1, x0] * (1 - fx) + x[y0 + 1, x0 + 1] * fx
    return (a * (1 - fy) + b * fy).astype(np.float32)


def _ruido_suave(semilla: int, nombre: str, h: int, w: int, tam: float) -> np.ndarray:
    """Manchas fijas de unos `tam` pixeles (media 0, desvío 1)."""
    from scipy import ndimage

    def hacer():
        n = np.random.default_rng([semilla, A._num(nombre)]).standard_normal((h, w)).astype(np.float32)
        n = ndimage.gaussian_filter(n, tam / 2, mode="reflect")
        return n / (n.std() + 1e-9)
    return _guardado((nombre, semilla, h, w, round(tam, 2)), hacer)


# ── La lluvia en el vidrio ─────────────────────────────────────────────────

#: Cuántas gotas quietas y cuántas que corren caben en un cuadro tan ancho como alto, con `cantidad` 1.
QUIETAS, CORREN = 1150, 15
PUNTOS = 72   # en cuántos puntos se escribe el camino de la que corre
NUDOS = np.linspace(-0.2, 1.3, 90)   # dónde cambia el ancho de lo que deja limpio


def _camino(semilla: int, i: int, c: int) -> dict:
    """La vuelta `c` de la gota `i` que corre, entera: dónde crece, cuándo se suelta, por dónde baja y a qué ritmo.
    El alto del cuadro mide 1; los tiempos, en segundos desde que empieza la vuelta."""
    def hacer():
        r = np.random.default_rng([semilla, A._num("gota-que-corre"), i, c + 1_000_000])
        y0 = float(r.uniform(-0.12, 0.55))
        # Baja a tirones: se frena donde el vidrio la sostiene y se suelta cuando junta agua.
        paso = np.repeat(r.random(12) ** 2.6 + 0.02, 6)
        paso = np.convolve(np.pad(paso, 3, mode="edge"), np.ones(7) / 7, mode="valid")[:PUNTOS]
        s = np.concatenate([[0.0], np.cumsum(paso)[:-1]])
        y = y0 + (1.22 - y0) * s / s[-1]
        fases, amplitudes = r.uniform(0, 2 * np.pi, 3), r.uniform(0.3, 1.0, 3)
        ondea = sum(a * np.sin(2 * np.pi * f * y + q) for a, f, q in zip(amplitudes, (1.3, 2.9, 6.1), fases)) * 0.0075
        espera, dura = float(r.uniform(1.0, 3.0)), float(r.uniform(2.2, 5.5))
        return {"x0": float(r.random()), "y0": y0, "radio": float(0.0135 + 0.0125 * r.random() ** 1.6), "espera": espera,
                "t": espera + np.linspace(0, dura, PUNTOS), "y": y.astype(np.float32), "ondea": (ondea - ondea[0]).astype(np.float32),
                "dura": dura, "anchos": np.convolve(r.uniform(0.3, 1.1, 92), [0.25, 0.5, 0.25], mode="valid")}
    return _guardado_muchos(("camino", semilla, i, c), hacer)


_CAMINOS: dict = {}


def _guardado_muchos(clave, hacer):
    if clave not in _CAMINOS:
        if len(_CAMINOS) > 4000:
            _CAMINOS.clear()
        _CAMINOS[clave] = hacer()
    return _CAMINOS[clave]


def _corredoras(p: dict, semilla: int, t: float, asp: float) -> list[dict]:
    """Las gotas que corren, con sus últimas vueltas (el camino de la anterior todavía no se secó)."""
    n = int(round(CORREN * asp))
    periodos = 7.5 + 7.5 * _azar(semilla, "vuelta", np.arange(n))
    desfases = _azar(semilla, "desfase", np.arange(n)) * periodos
    sale = []
    for i in range(n):
        activa = float(np.clip((p["cantidad"] * n - i) / 1.5, 0, 1))   # al subir `cantidad` crecen, no aparecen de golpe
        if activa <= 0:
            continue
        vuelta = math.floor((t + desfases[i]) / periodos[i])
        for c in range(vuelta - 3, vuelta + 1):
            edad = t + desfases[i] - c * periodos[i]
            k = _camino(semilla, i, c)
            if edad > k["t"][-1] + 12:
                continue
            x = k["x0"] * asp + k["ondea"] + p["viento"] * 0.55 * (k["y"] - k["y0"])
            ya = float(np.interp(edad, k["t"], k["y"]))
            sale.append({**k, "x": x.astype(np.float32), "edad": edad, "nace": t - edad, "ahora": ya, "xa": float(np.interp(ya, k["y"], x)),
                         "r": k["radio"] * p["gota"] * math.sqrt(activa), "i": i, "c": c,
                         "anda": float(np.interp(min(edad + 0.08, k["t"][-1]), k["t"], k["y"]) - ya) / 0.08})
    return sale


def _quietas(p: dict, semilla: int, t: float, asp: float, corren: list[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Las gotas que cayeron y se quedaron (x, y, radio), sin las que se tragó una que pasó."""
    n = int(round(QUIETAS * asp))
    j = np.arange(n)
    j = j[j < p["cantidad"] * n]
    periodo = 9 + 14 * _azar(semilla, "q-vuelta", j)
    u = t + _azar(semilla, "q-desfase", j) * periodo
    c = np.floor(u / periodo).astype(np.int64)
    edad = u - c * periodo
    x, y = _azar(semilla, "q-x", j, c) * asp, _azar(semilla, "q-y", j, c)
    r = np.minimum(0.0019 * np.maximum(_azar(semilla, "q-r", j, c), 1e-3) ** -0.62, 0.0155) * p["gota"]
    nace = t - edad
    viva = np.ones(len(j), bool)
    for k in corren:
        cerca = np.abs(y - k["y0"]) ** 2 + np.abs(x - k["x0"] * asp) ** 2 < (0.8 * k["r"]) ** 2
        viva &= ~(cerca & (k["nace"] > nace) & (k["edad"] > 0))
        paso = np.interp(y, k["y"], k["t"]) + k["nace"]
        barrida = (y > k["y0"]) & (y < k["ahora"]) & (np.abs(x - np.interp(y, k["y"], k["x"])) < 0.85 * k["r"] + 0.6 * r)
        viva &= ~(barrida & (paso > nace) & (paso <= t))
    crece = np.clip(edad / 0.07, 0, 1) * (0.62 + 0.38 * (1 - np.exp(-edad / 4)))
    r = r * crece * np.clip((periodo - edad) / 1.2, 0, 1) ** 0.5
    ok = viva & (r > 0.0009)
    return x[ok], y[ok], r[ok]


def _sellar(F: np.ndarray, G: np.ndarray, x: np.ndarray, y: np.ndarray, r: np.ndarray) -> None:
    """Suma cada gota (en pixeles) al campo: donde dos se tocan el campo se junta, y quedan unidas por un cuello."""
    h, w = F.shape
    for cx, cy, q in zip(x.tolist(), y.tolist(), r.tolist()):
        b = 1.4142 * q
        x0, x1, y0, y1 = max(0, int(cx - b)), min(w, int(cx + b) + 2), max(0, int(cy - b)), min(h, int(cy + b) + 2)
        if b < 0.4 or x1 <= x0 or y1 <= y0:
            continue
        dx = (np.arange(x0, x1, dtype=np.float32) - cx) / b
        dy = (np.arange(y0, y1, dtype=np.float32) - cy) / b
        f = np.clip(1 - dx[None, :] ** 2 - dy[:, None] ** 2, 0, None)
        f *= f
        F[y0:y1, x0:x1] += f
        G[y0:y1, x0:x1] += f * q


def _caminos_limpios(p: dict, corren: list[dict], h: int, w: int) -> np.ndarray:
    """Dónde pasó una gota: ahí el vidrio quedó limpio, y se vuelve a empañar en unos segundos."""
    limpio = np.zeros((h, w), np.float32)
    filas = (np.arange(h, dtype=np.float32) + 0.5) / h
    for k in corren:
        a, b = max(0, int(k["y0"] * h)), min(h, int(k["ahora"] * h) + 1)
        if b <= a or k["edad"] < k["espera"]:
            continue
        y = filas[a:b]
        hace = k["edad"] - np.interp(y, k["y"], k["t"])
        fuerza = np.exp(-np.clip(hace, 0, None) / 4.5).astype(np.float32)
        x = np.interp(y, k["y"], k["x"]) * h
        ancho = k["r"] * h * np.interp(y, NUDOS, k["anchos"]) * (0.55 + 0.45 * fuerza) * np.clip((y - k["y0"]) / (3 * k["r"]) + 0.15, 0, 1)
        x0, x1 = max(0, int(x.min() - ancho.max()) - 2), min(w, int(x.max() + ancho.max()) + 3)
        if x1 <= x0:
            continue
        d = np.abs(np.arange(x0, x1, dtype=np.float32)[None, :] - x[:, None].astype(np.float32))
        tapa = np.clip((ancho[:, None] - d) / 1.5 + 0.5, 0, 1) * fuerza[:, None]
        limpio[a:b, x0:x1] = np.maximum(limpio[a:b, x0:x1], tapa)
    return limpio


def _regadas(corren: list[dict], semilla: int, h: int) -> tuple[list, list, list]:
    """Las gotitas que la que corre va dejando atrás."""
    xs, ys, rs = [], [], []
    for k in corren:
        if k["edad"] < k["espera"]:
            continue
        paso = 1.5 * k["r"]
        n = np.arange(max(0, int((min(k["ahora"], 1.1) - k["y0"]) / paso)))
        if not len(n):
            continue
        a, b, q = (_azar(semilla, nombre, n, k["i"], k["c"]) for nombre in ("r-y", "r-x", "r-r"))
        y = k["y0"] + (n + a) * paso
        hace = k["edad"] - np.interp(y, k["y"], k["t"])
        r = k["r"] * (0.10 + 0.34 * q ** 2.2) * np.clip(1 - hace / 11, 0, 1) ** 0.5 * np.clip(hace / 0.1, 0, 1)
        ok = (y < k["ahora"] - 1.3 * k["r"]) & (r * h > 0.6)
        xs.append((np.interp(y, k["y"], k["x"]) + (b - 0.5) * 0.9 * k["r"])[ok]), ys.append(y[ok]), rs.append(r[ok])
    return xs, ys, rs


def lluvia(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from scipy import ndimage

    h, w = img.shape[:2]
    asp, semilla, t = w / h, ctx.semilla * 100 + ctx.paso, ctx.t * p["velocidad"] + 40.0
    lin = _lineal(img)
    corren = _corredoras(p, semilla, t, asp)
    qx, qy, qr = _quietas(p, semilla, t, asp, corren)
    xs, ys, rs = _regadas(corren, semilla, h)
    for k in corren:   # la que corre: una cabeza y, mientras baja, la cola que se afina
        if k["ahora"] > 1.1:
            continue
        crece = 0.35 + 0.65 * min(1.0, max(0.0, k["edad"]) / k["espera"])
        largo = min(1.0, k["anda"] * 3)
        for atras, tam in ((0.0, 1.0), (0.75 + 0.35 * largo, 0.72), (1.4 + 1.1 * largo, 0.46 * largo), (2.0 + 1.9 * largo, 0.3 * largo)):
            y = k["ahora"] - atras * k["r"] * crece
            xs.append([float(np.interp(y, k["y"], k["x"]))]), ys.append([y]), rs.append([k["r"] * crece * tam])
    xs, ys, rs = (np.concatenate([np.asarray(q, np.float32) for q in lista] + [z]) for lista, z in ((xs, qx), (ys, qy), (rs, qr)))
    F, G = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    _sellar(F, G, xs * h, ys * h, rs * h)
    # El vidrio sucio sostiene el agua de manera despareja: el borde de una gota no es un círculo.
    campo = F * (1 + 0.22 * np.tanh(0.8 * _ruido_suave(semilla, "vidrio", h, w, max(4.0, 0.022 * h * p["gota"]))))
    lleno = np.clip(2 * np.sqrt(np.clip(campo, 0, None)) - 1, 0, 1.4)
    radio = G / np.maximum(F, 1e-4)
    alto = lleno * radio
    gota = np.clip(alto * 1.6, 0, 1)
    gy, gx = np.gradient(ndimage.gaussian_filter(alto, 0.6))

    # El fondo: la escena fuera de foco detrás del vidrio, el vaho, y los caminos donde el vidrio quedó limpio. Se hace a
    # la mitad, que ahí no hay detalle; lo que se ve nítido (`claro`) se toma de la escena entera.
    fuera = p["foco"] * 0.026 * h
    ah, aw = h // 2, w // 2
    chico = _reducir(lin, 4)
    borrosa = _desenfoque_de_lente(_reducir(lin, 2), fuera / 2)
    limpio = _caminos_limpios(p, corren, ah, aw)
    claro = np.maximum(0.8 * limpio * min(1.0, 0.35 + p["vaho"]), np.float32(np.clip(1.5 - fuera / 2, 0, 1)))
    pasa = 1 - 0.3 * ndimage.uniform_filter(np.roll(gota[:ah * 2:2, :aw * 2:2], max(1, h // 700), axis=0), max(3, h // 400))   # la sombra de la gota
    velo = 0.0
    if p["vaho"]:
        e = p["vaho"] * 0.8 * (1 - 0.92 * limpio)
        velo = _ampliar(ndimage.gaussian_filter(_reducir(chico, 4), (h / 90, h / 90, 0), mode="nearest"), ah, aw)
        velo = (0.55 * velo + 0.45 * (velo @ LUMA)[..., None] + 0.012) * (pasa * e * (1.25 + 0.06 * _ruido_suave(semilla, "vaho", ah, aw, 1.2)))[..., None]
        pasa = pasa * (1 - 0.9 * e)
    sale = _ampliar((borrosa * (pasa * (1 - claro))[..., None] + velo).astype(np.float32), h, w)
    claro = _ampliar((claro * pasa).astype(np.float32), h, w)
    cual = np.flatnonzero(claro.ravel() > 0.004)
    plano = sale.reshape(-1, 3)
    plano[cual] += lin.reshape(-1, 3)[cual] * claro.ravel()[cual][:, None]

    # La gota: una lente. Cada punto mira hacia donde lo dobla su pendiente: la escena entera, dada vuelta.
    dentro = np.flatnonzero(gota.ravel() > 0.01)
    if len(dentro):
        py, px = np.divmod(dentro, w)
        dx, dy = gx.ravel()[dentro], gy.ravel()[dentro]
        pendiente = np.hypot(dx, dy) / 2
        abre = 0.17 * h / np.maximum(1.0, pendiente)
        dentro_de = _tomar(ndimage.gaussian_filter(chico, (0.7, 0.7, 0)), (py + dy * abre) / 4 - 0.4, (px + dx * abre) / 4 - 0.4)
        canto = np.clip((pendiente - 0.5) / 0.5, 0, 1) ** 2
        dentro_de = dentro_de * (1.25 - 0.95 * canto)[:, None]
        # La luz que rebota: un punto arriba a la izquierda y un borde claro abajo. Con el color de lo más claro de la escena.
        lum = chico @ LUMA
        fuerte = chico[lum >= np.percentile(lum, 97)].mean(axis=0)
        luz = fuerte * 0.75 + 0.25 * max(0.25, float(fuerte.max()))
        punto = np.exp(-((dx - 0.95) ** 2 + (dy - 1.05) ** 2) / 0.17)
        abajo = np.clip(-dy / 2 - 0.35, 0, 1) * np.clip(1.25 - pendiente, 0, 1)
        dentro_de += (p["brillo"] * (1.5 * punto + 0.6 * abajo + 0.05))[:, None] * luz
        a = gota.ravel()[dentro][:, None]
        plano[dentro] = plano[dentro] * (1 - a) + dentro_de * a
    return _gama(_hombro(sale, 0.8))


# ── La sombra ──────────────────────────────────────────────────────────────

#: El color de cada luz y el de la sombra que deja (la sombra de afuera la ilumina el cielo: es más azul).
COLORES_LUZ = {
    "sol": ((1.00, 0.90, 0.70), (0.80, 0.95, 1.10)),
    "tarde": ((1.00, 0.70, 0.36), (0.86, 0.86, 1.10)),
    "luna": ((0.62, 0.78, 1.00), (0.70, 0.85, 1.20)),
    "faro": ((1.00, 0.90, 0.66), (0.58, 0.82, 1.32)),
}


def _rafaga(semilla: int, t: float) -> float:
    """Cuánto sopla (0 a 1): calma casi siempre, y cada tanto una ráfaga."""
    return float(np.clip(0.42 + 0.75 * A.suave(semilla, "rafaga", t, 0.09, 2), 0.08, 1.0))


def _suelta(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _hojas(p: dict, semilla: int, t: float, h: int, w: int) -> np.ndarray:
    """La luz bajo un árbol. Cada hueco de la copa deja en el piso la imagen del sol: un redondel, por chico o torcido que
    sea el hueco. Se siembran los huecos (muchos donde la copa es rala, sueltos donde es tupida), se mecen y se abren y
    cierran; después, cada uno es un disco. Encima, la sombra de las ramas bajas, que sí tiene forma de hojas."""
    asp, tam = w / h, p["tamano"]
    sopla = p["viento"] * _rafaga(semilla, t)
    g = 3   # a un tercio: un redondel de sol no tiene borde fino
    ah, aw = h // g + 1, w // g + 1
    paso = 0.034 * tam
    nx, ny = int((asp + 0.4) / paso) + 1, int(1.4 / paso) + 1
    n = np.arange(nx * ny)
    x = (n % nx + _azar(semilla, "hueco-x", n) * 1.3) * paso - 0.2
    y = (n // nx + _azar(semilla, "hueco-y", n) * 1.3) * paso - 0.2
    ralo = np.zeros(len(n), np.float32)   # dónde la copa deja pasar más: manchas grandes y otras chicas
    for k in range(9):
        a, f, q = _azar(semilla, "copa", k, np.arange(3)).tolist()
        f = (1.1 + 0.35 * k) / tam
        ralo += np.sin(2 * np.pi * (f * (math.cos(6.28 * a) * x + math.sin(6.28 * a) * y) + q)) / (1 + 0.12 * k)
    azar = _azar(semilla, "hueco-r", n)
    hoja = np.sin(2 * np.pi * (0.5 + 0.9 * _azar(semilla, "hueco-f", n)) * t + 6.28 * _azar(semilla, "hueco-q", n))
    sueltos = 0.9 * (_azar(semilla, "hueco-suelto", n) < 0.11)
    abre = np.clip(0.42 * ralo + 0.9 * azar - 0.68 + sueltos + 0.55 * sopla * hoja, 0, 1)
    # La copa se mece entera y cada parte con su demora: lo de al lado va casi junto.
    f = 0.27
    mece = np.sin(2 * np.pi * f * t + 1.9 * x + 1.1 * y) + 0.45 * np.sin(2 * np.pi * 2.3 * f * t + 4.1 * x - 3.0 * y)
    x = x + 0.060 * tam * sopla * mece + 0.008 * tam * sopla * hoja + p["fase"] * 0.35
    y = y + 0.024 * tam * sopla * mece * np.cos(3 * x)
    suma = np.zeros((ah, aw), np.float32)
    alta = _azar(semilla, "hueco-alto", n) < 0.45   # los huecos de más arriba dejan redondeles más grandes y más flojos
    for cuales, radio, peso in ((alta, 0.040, 0.62), (~alta, 0.026, 1.0)):
        r = radio * tam * h / g
        disco = _nucleo(r, r * 1.3, 90 - p["giro"])
        disco = _convolver(np.pad(disco, 2), _nucleo(max(0.6, 0.22 * r)))
        borde = disco.shape[0] // 2 + 2
        px, py = x[cuales] * h / g + borde, y[cuales] * h / g + borde
        ok = (px > 0) & (px < aw + 2 * borde - 2) & (py > 0) & (py < ah + 2 * borde - 2) & (abre[cuales] > 0.01)
        px, py, q = px[ok], py[ok], abre[cuales][ok] * peso
        x0, y0 = px.astype(np.int64), py.astype(np.int64)
        fx, fy = px - x0, py - y0
        lado = aw + 2 * borde
        puntos = np.zeros((ah + 2 * borde) * lado)
        for dy, dx, e in ((0, 0, (1 - fy) * (1 - fx)), (0, 1, (1 - fy) * fx), (1, 0, fy * (1 - fx)), (1, 1, fy * fx)):
            puntos += np.bincount((y0 + dy) * lado + x0 + dx, q * e, minlength=len(puntos))
        suma += _convolver(puntos.reshape(ah + 2 * borde, lado).astype(np.float32), disco / disco.max())[borde:borde + ah, borde:borde + aw]
    luz = _ampliar((1 - np.exp(-1.5 * np.clip(suma, 0, None))).astype(np.float32), ah * g, aw * g)[:h, :w]
    return luz * _colgadas(RAMAS, _rama, 0.9, p, semilla, t, h, w)


def _poligono(dib, x: float, y: float, hacia: float, largo: float, ancho: float, cae: float = 0.0, medio: float = 0.5) -> None:
    """Una hoja: sale de (x, y) hacia `hacia` (radianes), más ancha en `medio`, y la punta cae."""
    c, s = math.cos(hacia), math.sin(hacia)
    ida, vuelta = [], []
    for u in (0.0, 0.18, 0.36, medio, 0.68, 0.85, 1.0):
        a = ancho * (math.sin(math.pi * min(1.0, u / (2 * medio))) if u <= medio else math.cos(math.pi / 2 * (u - medio) / (1 - medio)))
        qx, qy = x + c * largo * u, y + s * largo * u + cae * u * u
        ida.append((qx - s * a, qy + c * a)), vuelta.append((qx + s * a, qy - c * a))
    dib.polygon(ida + vuelta[::-1], fill=255)


def _rama(semilla: int, cual: int, lado: int) -> np.ndarray:
    """La sombra de una rama baja, en un cuadrado: nace en el centro y va a la derecha, con hojas largas (de mango)."""
    from PIL import Image, ImageDraw

    r = np.random.default_rng([semilla, A._num("rama"), cual])
    L = lado * 2
    im = Image.new("L", (L, L), 0)
    dib = ImageDraw.Draw(im)
    for k in range(4):
        desde, ang = r.uniform(0.0, 0.2) * L * (k > 0), (k - 1.5) * 0.36 + r.normal(0, 0.1)
        largo, dobla = L * r.uniform(0.34, 0.46), r.normal(0, 0.5)
        u = np.linspace(0, 1, 24)
        a = ang + dobla * u
        x, y = L / 2 + desde + np.cumsum(np.cos(a)) * largo / 24, L / 2 + np.cumsum(np.sin(a)) * largo / 24
        dib.line(list(zip(x.tolist(), y.tolist())), fill=255, width=max(2, int(0.006 * L)), joint="curve")
        for j in range(3, 24):
            for l_ in (-1, 1):
                if r.random() < 0.3:
                    continue
                _poligono(dib, x[j], y[j], a[j] + l_ * r.uniform(0.35, 1.2), L * r.uniform(0.06, 0.11), L * r.uniform(0.010, 0.016), L * 0.01)
    return np.asarray(im.resize((lado, lado), Image.BOX), np.float32) / 255


def _fronda(semilla: int, cual: int, lado: int) -> np.ndarray:
    """La sombra de una hoja de palma, en un cuadrado: nace en el centro, el nervio en arco y las hojuelas a los dos lados."""
    from PIL import Image, ImageDraw

    r = np.random.default_rng([semilla, A._num("fronda"), cual])
    L = lado * 2
    im = Image.new("L", (L, L), 0)
    dib = ImageDraw.Draw(im)
    u = np.linspace(0, 1, 44)
    ang = r.uniform(0.35, 0.7) * (1 if r.random() < 0.5 else -1) * (u - 0.25) * 1.6
    x, y = L / 2 + np.cumsum(np.cos(ang)) * 0.47 * L / 44, L / 2 + np.cumsum(np.sin(ang)) * 0.47 * L / 44
    dib.line(list(zip(x.tolist(), y.tolist())), fill=255, width=max(2, int(0.008 * L)), joint="curve")
    for k in range(6, 44):
        largo = L * 0.19 * math.sin(math.pi * min(1.0, 0.16 + 0.84 * u[k])) ** 0.75 * r.uniform(0.88, 1.08) + 0.02 * L
        for l_ in (-1, 1):
            if r.random() < 0.05:
                continue   # le faltan algunas
            _poligono(dib, x[k], y[k], ang[k] + l_ * (1.0 - 0.6 * u[k]) + r.normal(0, 0.05), largo, 0.0042 * L, r.uniform(0, 0.03) * L, 0.3)
    return np.asarray(im.resize((lado, lado), Image.BOX), np.float32) / 255


#: De dónde cuelga cada una (fracción del ancho y del alto), hacia dónde va (grados), su tamaño y su penumbra (del alto).
FRONDAS = ((-0.06, 0.10, 12, 1.25, 0.0035), (0.36, -0.22, 62, 1.15, 0.006), (1.08, -0.04, 152, 1.35, 0.004), (0.80, 1.15, -115, 1.1, 0.008))
RAMAS = ((-0.05, -0.02, 30, 0.95, 0.004), (1.04, 0.12, 165, 0.85, 0.005), (0.45, -0.18, 80, 0.7, 0.008))


def _colgadas(lista, dibuja, tapan: float, p: dict, semilla: int, t: float, h: int, w: int) -> np.ndarray:
    """La luz que dejan pasar unas hojas: cada una gira sobre donde nace, con su demora, y cabecea más con la ráfaga."""
    from PIL import Image
    from scipy import ndimage

    g = 2
    ah, aw = h // g, w // g
    sopla = p["viento"] * _rafaga(semilla, t)
    luz = np.ones((ah, aw), np.float32)
    for n, (fx, fy, hacia, tam, suave) in enumerate(lista):
        lado = int(1.9 * ah * tam * p["tamano"])
        s = max(0.6, suave * h / g)
        hoja = _guardado((dibuja.__name__, semilla, n, lado, round(s, 2)), lambda: ndimage.gaussian_filter(dibuja(semilla, n, lado), s))
        q = _azar(semilla, "cuelga", np.array([n, n + 50]))
        giro = hacia + p["giro"] * 0.3 + 10 * sopla * math.sin(2 * math.pi * (0.20 + 0.09 * q[0]) * t + 6.28 * q[1]) \
            + 3.0 * sopla * math.sin(2 * math.pi * (0.71 + 0.3 * q[1]) * t + 6.28 * q[0]) + 4 * sopla
        c, si = math.cos(math.radians(giro)), math.sin(math.radians(giro))
        ox, oy = (fx + 0.3 * p["fase"]) * aw, fy * ah
        # PIL pide, para cada punto de la salida, dónde leer: se gira alrededor de donde nace (el centro del cuadrado).
        m = (c, si, lado / 2 - c * ox - si * oy, -si, c, lado / 2 + si * ox - c * oy)
        tapa = np.asarray(Image.fromarray(hoja).transform((aw, ah), Image.AFFINE, m, Image.BILINEAR))
        luz *= 1 - tapan * np.clip(tapa, 0, 1)
    return _ampliar(luz, h, w)


def _coordenadas(h: int, w: int, giro: float, inclina: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """El cuadro visto desde la ventana: girado, con el centro en 0 y el alto midiendo 1; `inclina` lo tuerce como una luz
    que pega de costado."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x, y = (xx - w / 2) / h, (yy - h / 2) / h
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    return c * x + s * y, -s * x + c * y + inclina * x


def _ventana(p: dict, semilla: int, t: float, h: int, w: int, corre: float, inclina: float, ancho: float) -> np.ndarray:
    """La luz que deja pasar una persiana (tablillas) o una ventana (cuatro vidrios altos), con su penumbra."""
    g = 2
    ah, aw = h // g, w // g
    u, v = _coordenadas(ah, aw, p["giro"], inclina)
    u = (u - corre) / ancho
    tam = p["tamano"]
    pen = 0.012 * max(0.5, tam)                           # la penumbra: el sol no es un punto
    aire = 0.004 * p["viento"] * A.suave(semilla, "persiana", t, 0.5)
    medio = 0.62 * tam
    marco = _suelta((medio - np.abs(u)) / pen * 0.5 + 0.5)
    if p["de"] == "persiana":
        paso = 0.082 * tam
        # Unas tablillas quedaron un poco más abiertas que otras, y tiemblan con el aire.
        k = np.floor(v / paso)
        abre = 0.56 + 0.10 * (_azar(semilla, "tablilla", k.ravel().astype(np.int64)).reshape(k.shape) - 0.5) + 6 * aire
        d = np.abs(v / paso - k - 0.5)
        luz = _suelta((abre / 2 - d) * paso / pen + 0.5)
        for c in (-0.36, 0.36):                            # los cordones que sostienen las tablillas
            luz *= 1 - 0.75 * _suelta((0.006 * tam - np.abs(u - c * tam)) / pen + 0.5)
        return _ampliar((luz * marco).astype(np.float32), h, w)
    alto = 0.46 * tam
    luz = marco * _suelta((alto - np.abs(v + aire)) / pen * 0.5 + 0.5)
    for c in (-0.31, 0.0, 0.31):
        luz *= 1 - _suelta((0.016 * tam - np.abs(u - c * tam)) / pen * 0.6 + 0.5)
    for c in (-0.155, 0.155):
        luz *= 1 - _suelta((0.016 * tam - np.abs(v + aire - c * tam)) / pen * 0.6 + 0.5)
    return _ampliar(luz.astype(np.float32), h, w)


def _faro(p: dict, t: float) -> tuple[float, float, float, float]:
    """El carro que pasa: cada `faros` segundos la luz entra por un lado, cruza y se va. Corrimiento, inclinación, cuánto se
    abre la sombra y cuánta luz."""
    n = math.floor(t / p["faros"])
    u = (t / p["faros"] - n) * p["faros"] / min(p["faros"] * 0.8, 3.6)
    if u >= 1:
        return 0.0, 0.0, 1.0, 0.0
    lado = 1 if n % 2 == 0 else -1
    x = math.tan((u - 0.5) * 2.3) / math.tan(1.15)          # el ángulo crece parejo: la sombra acelera hacia los bordes
    return lado * 1.15 * x, -lado * 0.42 * x, 1 + 0.5 * abs(x), math.sin(math.pi * u) ** 0.8


def _cielo(lin: np.ndarray, h: int, w: int) -> np.ndarray:
    """Dónde hay cielo (0 a 1), a ojo: lo liso que baja sin cortarse desde el borde de arriba y es azul, o muy claro y sin
    color. Una pared azul y lisa que llega hasta arriba lo engaña."""
    from scipy import ndimage

    x = _gama(_reducir(lin, 8))
    lum = x @ LUMA
    lisa = np.clip(1.6 - ndimage.gaussian_gradient_magnitude(lum, 1.2) / 0.022, 0, 1)
    azul = np.clip((x[..., 2] - x[..., 0] - 0.05) / 0.08, 0, 1) * np.clip((x[..., 2] - x[..., 1] + 0.035) / 0.04, 0, 1)
    blanca = np.clip((lum - 0.55) / 0.15, 0, 1) * np.clip((0.22 - np.ptp(x, axis=2)) / 0.08, 0, 1)
    es = ndimage.uniform_filter(np.maximum(azul, blanca) * lisa, 5, mode="nearest")
    baja = np.minimum.accumulate(np.clip(es * 1.9 - 0.35, 0, 1), axis=0)
    baja = ndimage.grey_closing(baja, (1, 2 * (baja.shape[1] // 12) + 1), mode="nearest")   # lo que tapan la luna o un poste
    return _ampliar(ndimage.gaussian_filter(baja, 1.5).astype(np.float32), h, w)


def sombra(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    semilla, t = ctx.semilla * 100 + ctx.paso, ctx.t * p["velocidad"] + 20.0
    lin = _lineal(img)
    corre, inclina, ancho, prende = p["fase"] * 0.8, 0.0, 1.0, 1.0
    if p["faros"]:
        dx, inclina, ancho, prende = _faro(p, ctx.t * p["velocidad"])
        corre += dx
    if p["de"] == "hojas":
        luz = _hojas(p, semilla, t, h, w)
    elif p["de"] == "palma":
        luz = _colgadas(FRONDAS, _fronda, 0.97, p, semilla, t, h, w)
    else:
        luz = _ventana(p, semilla, t, h, w, corre, inclina, ancho)
    claro, oscuro = (np.array(c, np.float32) for c in COLORES_LUZ[p["luz"]])
    tinte = min(1.0, p["fuerza"] + p["sol"])
    claro, oscuro = (1 + (c / (c @ LUMA) - 1) * tinte for c in (claro, oscuro))
    # En la sombra baja la luz, pero lo que ya estaba oscuro (una cara en penumbra) baja menos: no se pierde.
    lum = _ampliar(_reducir(lin, 8) @ LUMA, h, w)
    queda = 1 - p["fuerza"] * (0.80 - 0.50 * np.exp(-lum / 0.045))
    luz = luz * prende
    sale = lin * (queda * (1 - luz))[..., None] * oscuro + lin * (luz * (1 + p["sol"] * (1.1 + 1.6 * np.exp(-lum / 0.05))))[..., None] * claro
    if p["cielo"]:
        sale += (lin - sale) * (p["cielo"] * _cielo(lin, h, w))[..., None]
    return _gama(_hombro(sale, 0.6))


POR_DEFECTO["sombra"] = {"de": "hojas", "luz": "sol", "fuerza": 0.7, "sol": 0.6, "tamano": 1.0, "giro": 20.0, "viento": 0.7, "fase": 0.0,
                         "faros": 0.0, "cielo": 0.0, "velocidad": 1.0, "sonido": "ninguno"}
RANGOS["sombra"] = {"de": SOMBRAS, "luz": LUCES, "fuerza": (0, 1), "sol": (0, 2), "tamano": (0.4, 3), "giro": (-60, 60), "viento": (0, 2),
                    "fase": (-1, 1), "faros": (0, 30), "cielo": (0, 1), "velocidad": (0, 3), "sonido": ("ninguno", "ambiente")}


# ── El fondo del mar ───────────────────────────────────────────────────────

#: Cuánto se come el agua de cada color por metro (rojo, verde, azul): el rojo, casi todo en los primeros metros.
#: De memoria, del orden de lo publicado para el agua de mar limpia de costa [sin verificar].
COME = np.array([0.30, 0.055, 0.035], np.float32)
AGUA = ((0.008, 0.210, 0.330), (0.002, 0.045, 0.140))   # el color del agua, cerca de la superficie y lejos de ella
LADO = 384                                              # la superficie que junta la luz, en un cuadrado que se repite


def _redes(semilla: int, t: float) -> np.ndarray:
    """La red de luz en el fondo, en un cuadrado que se repite: se sueltan rayos parejos por la superficie, cada uno se
    dobla según la pendiente de la ola donde cae, y se cuenta cuántos llegan a cada lugar (media 1)."""
    from scipy import fft, ndimage

    def olas():
        r = np.random.default_rng([semilla, A._num("olas")])
        lista = []
        while len(lista) < 34:
            kx, ky = int(r.integers(-9, 10)), int(r.integers(0, 10))
            k = math.hypot(kx, ky)
            if 1.9 <= k <= 9.5 and (ky > 0 or kx > 0):
                lista.append((kx, ky, k, r.uniform(0.5, 1.0) * k ** -1.75, r.uniform(0, 2 * np.pi)))
        return lista
    H = np.zeros((LADO, LADO // 2 + 1), np.complex64), np.zeros((LADO, LADO // 2 + 1), np.complex64)
    for kx, ky, k, alto, q in _guardado(("olas", semilla), olas):
        if kx < 0 or (kx == 0 and ky < 0):
            kx, ky = -kx, -ky
        f = alto * np.exp(1j * (q - 1.1 * math.sqrt(k) * t))   # las olas cortas andan más despacio que las largas
        H[0][ky % LADO, kx] += 1j * kx * f
        H[1][ky % LADO, kx] += 1j * ky * f
    dx, dy = (fft.irfft2(x, (LADO, LADO)) * LADO * LADO * 0.5 for x in H)
    yy, xx = np.mgrid[0:LADO, 0:LADO].astype(np.float32)
    dobla = 7.5
    x, y = (xx + dobla * dx) % LADO, (yy + dobla * dy) % LADO
    x0, y0 = np.minimum(x.astype(np.int64), LADO - 1), np.minimum(y.astype(np.int64), LADO - 1)
    fx, fy = (x - x0).ravel(), (y - y0).ravel()
    x1, y1 = (x0 + 1) % LADO, (y0 + 1) % LADO
    cuenta = np.zeros(LADO * LADO)
    for a, b, peso in ((y0, x0, (1 - fy) * (1 - fx)), (y0, x1, (1 - fy) * fx), (y1, x0, fy * (1 - fx)), (y1, x1, fy * fx)):
        cuenta += np.bincount((a * LADO + b).ravel(), peso, minlength=len(cuenta))
    return ndimage.gaussian_filter(cuenta.reshape(LADO, LADO).astype(np.float32), 0.9, mode="wrap")


def _motas(semilla: int, nombre: str, n: int, t: float, asp: float, deriva: tuple[float, float], flota: float) -> tuple:
    """Lo que flota: (x, y, lejanía 0 a 1, cuánto brilla). Cada mota da vueltas en su rincón y deriva con las demás."""
    j = np.arange(n)
    a = [_azar(semilla, nombre, j, np.full(n, k)) for k in range(7)]
    vel = 0.5 + a[2]
    x = a[0] * (asp + 0.2) + deriva[0] * t * vel + flota * np.sin(2 * np.pi * (0.05 + 0.10 * a[3]) * t + 6.28 * a[4])
    y = a[1] * 1.2 + deriva[1] * t * vel + flota * np.sin(2 * np.pi * (0.04 + 0.12 * a[4]) * t + 6.28 * a[3])
    brilla = 0.35 + 0.65 * np.clip(0.5 + 0.8 * np.sin(2 * np.pi * (0.15 + 0.5 * a[5]) * t + 6.28 * a[6]), 0, 1)
    return np.mod(x, asp + 0.2) - 0.1, np.mod(y, 1.2) - 0.1, a[2], brilla * (0.4 + 0.6 * a[6])


def _pintar_motas(h: int, w: int, x, y, radio, fuerza) -> np.ndarray:
    """Cada mota, un redondel de luz con su desenfoque (a la mitad; `radio` en pixeles de la salida)."""
    g = 2
    capa = np.zeros((h // g, w // g), np.float32)
    ah, aw = capa.shape
    for cx, cy, q, f in zip((x * h / g).tolist(), (y * h / g).tolist(), (radio / g).tolist(), fuerza.tolist()):
        if f < 0.004:
            continue
        q = max(q, 0.6)
        x0, x1, y0, y1 = max(0, int(cx - q - 1)), min(aw, int(cx + q) + 3), max(0, int(cy - q - 1)), min(ah, int(cy + q) + 3)
        if x1 <= x0 or y1 <= y0:
            continue
        d = np.hypot(np.arange(x0, x1, dtype=np.float32)[None, :] - cx, np.arange(y0, y1, dtype=np.float32)[:, None] - cy)
        capa[y0:y1, x0:x1] += f * np.clip((q - d) / max(1.0, 0.35 * q) + 0.5, 0, 1)
    return _ampliar(capa, h, w)


def buceo(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    asp, semilla, t = w / h, ctx.semilla * 100 + ctx.paso, ctx.t * p["velocidad"] + 30.0
    lin = _lineal(img)
    g = 2
    ah, aw = h // g, w // g
    yy, xx = np.mgrid[0:ah, 0:aw].astype(np.float32)
    v, u = (yy + 0.5) / ah, (xx + 0.5) / ah - asp / 2
    lejos = (1 - v) ** 1.5                                    # arriba del cuadro suele estar lo que está lejos
    # La cámara abre para lo que hay: lo que el agua se come en todos los colores se repone; lo que se come del rojo, no.
    d = p["hondura"] * (0.55 + 0.9 * lejos)
    pasa = np.exp(-COME * d[..., None])
    expone = np.exp(COME[1] * p["hondura"] * 0.9) * float(np.clip((0.16 / (lin[::8, ::8].mean() + 0.02)) ** 0.4, 1.0, 1.9))
    chico = _reducir(lin, 4) @ LUMA
    piel = 0.5 * min(1.0, p["hondura"] / 5)                    # sin rojo, lo que era cálido se ve por su luz y no por su color
    luces = (0.4 * (lin @ LUMA) + 0.6 * lin.max(axis=2))[..., None]
    escena = lin * (1 - piel) + luces * piel
    # La red de luz, acostada en el piso: más chica y más floja a lo lejos.
    luz = np.ones((ah, aw), np.float32)
    if p["redes"]:
        z = 1 / (0.55 + 0.75 * v)
        escala = LADO * 0.58 / p["tamano"]
        red = np.pad(_redes(semilla, t), ((0, 1), (0, 1)), mode="wrap")
        sy, sx = np.mod(z * 1.5 * escala, LADO), np.mod(u * z * escala, LADO)
        y0, x0 = np.minimum(sy.astype(np.int32), LADO - 1), np.minimum(sx.astype(np.int32), LADO - 1)
        fy, fx = sy - y0, sx - x0
        luz = (red[y0, x0] * (1 - fx) + red[y0, x0 + 1] * fx) * (1 - fy) + (red[y0 + 1, x0] * (1 - fx) + red[y0 + 1, x0 + 1] * fx) * fy
        luz = 0.36 + 0.64 * np.minimum(luz, 5.0) ** 1.15         # lo que no junta la ola queda en penumbra; el hilo, quemado
        luz = 1 + p["redes"] * (1.0 - 0.6 * lejos) * (luz - 1.0)
    luz = np.clip(luz, 0.15, None) * (1 + 1.5 * piel * np.exp(-_ampliar(chico, ah, aw) / 0.05))   # y una cara oscura no se apaga
    # El agua misma: lo lejano se pierde en su color, claro arriba y hondo abajo.
    cerca, hondo = (np.array(c, np.float32) for c in AGUA)
    baja = min(1.0, p["hondura"] / 25)
    agua = cerca * (1 - v)[..., None] ** 0.8 * (1 - 0.6 * baja) + hondo * (0.5 + v)[..., None]
    tapa = 1 - np.exp(-p["turbia"] * (0.15 + 1.9 * lejos))
    velo = agua * (tapa * (1 + 0.8 * _ampliar(chico, ah, aw)))[..., None]
    if p["rayos"]:
        # Los rayos bajan desde un punto arriba, fuera del cuadro, y titilan con las olas.
        ang = (u + 0.25 * asp) / (v + 0.55)
        r = np.zeros_like(u)
        for k in range(12):
            a, b, c = _azar(semilla, "rayos", k, np.arange(3)).tolist()
            r += np.sin(2 * np.pi * ((0.9 + 0.8 * k ** 1.35) * ang + (0.06 + 0.16 * a) * t * (1 if b > 0.5 else -1) + c)) / (1 + 0.22 * k)
        r = (0.16 + np.clip(0.20 * r + 0.10, 0, None)) * np.exp(-2.1 * v) * (1 + 0.5 * np.sin(0.7 * t + 2.2 * ang))
        velo = velo + (p["rayos"] * 0.36 * r)[..., None] * np.array([0.35, 0.95, 1.0], np.float32) * (1 - 0.5 * baja)
    # Todo lo de arriba se hizo a la mitad: cuánto multiplica a la escena y cuánto se le suma.
    sale = escena * _ampliar((pasa * (luz * (1 - tapa) * expone)[..., None]).astype(np.float32), h, w) + _ampliar(velo.astype(np.float32), h, w)
    n = int(90 * asp * min(1.0, 0.25 + p["turbia"]))
    x, y, lejania, brilla = _motas(semilla, "mar", n, t, asp, (0.006, 0.010), 0.02)
    cae = (np.arange(n) % 9) == 0                                 # unas pocas cerca de la lente, grandes y borrosas
    radio = np.where(cae, 0.007 + 0.008 * lejania, 0.0012 + 0.0016 * lejania) * h
    motas = _pintar_motas(h, w, x, y, radio, brilla * np.where(cae, 0.05, 0.22))
    return _gama(_hombro(sale + motas[..., None] * np.array([0.55, 0.95, 1.0], np.float32), 0.7))


POR_DEFECTO["buceo"] = {"hondura": 5.0, "redes": 1.0, "tamano": 1.0, "rayos": 0.6, "turbia": 0.22, "velocidad": 1.0, "sonido": "ninguno"}
RANGOS["buceo"] = {"hondura": (0, 30), "redes": (0, 2), "tamano": (0.3, 3), "rayos": (0, 2), "turbia": (0, 2), "velocidad": (0, 3),
                   "sonido": ("ninguno", "sumergido")}


# ── El haz ─────────────────────────────────────────────────────────────────

def haz(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    asp, semilla, t = w / h, ctx.semilla * 100 + ctx.paso, ctx.t * p["velocidad"] + 25.0
    lin = _lineal(img)
    g = 2
    ah, aw = h // g, w // g
    yy, xx = np.mgrid[0:ah, 0:aw].astype(np.float32)
    x, y = (xx + 0.5) / ah, (yy + 0.5) / ah
    # La ventana está afuera, arriba: `desde` −1 a la izquierda, 1 a la derecha. La luz baja hacia el otro lado.
    ox, oy = asp / 2 + p["desde"] * (asp / 2 + 0.28), -0.22
    hacia = math.radians(90 + p["desde"] * 42 + p["giro"])
    dx, dy = math.cos(hacia), math.sin(hacia)
    largo = (x - ox) * dx + (y - oy) * dy
    s = ((x - ox) * -dy + (y - oy) * dx + p["fase"] * 0.4) / (0.30 * p["ancho"] * (1 + 0.28 * np.clip(largo, 0, None)))
    pen = 0.06 + 0.16 * np.clip(largo, 0, None)               # cuanto más lejos de la ventana, más blando el borde
    luz = _suelta((1 - np.abs(s)) / pen * 0.5 + 0.5) * (1.1 - 0.35 * np.minimum(np.abs(s), 1.2))
    if p["rendijas"] >= 2:
        k = (s + 1) / 2 * p["rendijas"]
        cual = np.floor(k)
        d = np.abs(k - cual - 0.5 - 0.16 * (_azar(semilla, "rendija", cual.ravel().astype(np.int64)).reshape(k.shape) - 0.5))
        luz = luz * (0.45 + 0.55 * _azar(semilla, "rendija-luz", cual.ravel().astype(np.int64)).reshape(k.shape))
        luz = luz * np.clip(1.25 - 1.5 * d, 0.4, 1.25) * _suelta((0.25 - d) / (pen * p["rendijas"] * 0.42) * 0.5 + 0.5)
    # El aire no está quieto: el humo pasa despacio por la luz.
    nube = _ruido_suave(semilla, "humo", ah, aw, ah / 4.5) + 0.6 * _ruido_suave(semilla, "humo-fino", ah, aw, ah / 14)
    corre = (t * 0.055 * ah, t * 0.032 * ah)
    humo = np.clip(1 + 0.38 * _tomar(nube, yy * 0.8 - corre[0], xx * 0.8 + corre[1]), 0.25, 2)
    luz = 1.25 * luz * np.exp(-0.75 * np.clip(largo - 0.1, 0, None)) * (largo > 0)
    claro = np.array(COLORES_LUZ[p["luz"]][0], np.float32) ** 1.25
    velo = _ampliar((luz * humo * p["fuerza"] * 0.30).astype(np.float32), h, w)
    luz = _ampliar(luz.astype(np.float32), h, w)
    lum = _ampliar(_reducir(lin, 8) @ LUMA, h, w)
    cuarto = 1 - p["oscurece"] * 0.8 * (1 - 0.65 * np.exp(-lum / 0.045)) * (1 - 0.85 * np.clip(luz, 0, 1))
    sale = lin * (cuarto + p["fuerza"] * 1.9 * luz)[..., None] * (1 + (claro / claro.max() - 1) * 0.5 * np.clip(luz, 0, 1)[..., None])
    sale = sale + velo[..., None] * claro * (1 - 0.6 * np.clip(sale, 0, 1))
    if p["polvo"]:
        n = int(300 * asp * p["polvo"])
        mx, my, lejania, brilla = _motas(semilla, "polvo", n, t, asp, (0.022, 0.015), 0.07)
        ix, iy = np.clip((mx * h).astype(int), 0, w - 1), np.clip((my * h).astype(int), 0, h - 1)
        cerca = _azar(semilla, "polvo-cerca", np.arange(n)) ** 5        # casi todas en foco; unas pocas, cerca y borrosas
        radio = (0.0015 + 0.0014 * lejania + 0.010 * cerca) * h
        fuerza = brilla * (0.12 + 0.95 * luz[iy, ix]) * luz[iy, ix] * p["fuerza"] * 2.4 * (0.0035 / (0.0035 + 0.010 * cerca)) ** 1.1
        sale += _pintar_motas(h, w, mx, my, radio, fuerza)[..., None] * (0.5 + 0.5 * claro)
    return _gama(_hombro(sale, 0.7))


POR_DEFECTO["haz"] = {"desde": -1.0, "giro": 0.0, "ancho": 1.0, "rendijas": 4, "fuerza": 1.0, "oscurece": 0.5, "polvo": 1.0, "luz": "sol",
                      "fase": 0.0, "velocidad": 1.0}
RANGOS["haz"] = {"desde": (-1, 1), "giro": (-45, 45), "ancho": (0.2, 3), "rendijas": (1, 12), "fuerza": (0, 2), "oscurece": (0, 1),
                 "polvo": (0, 2), "luz": LUCES, "fase": (-1, 1), "velocidad": (0, 3)}


# ── La maqueta ─────────────────────────────────────────────────────────────

def maqueta(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    clave = ("maqueta", ctx.paso)
    if p["cuadros"]:   # a saltitos: cada paso repite su cuadro, como una animación con muñecos
        paso = int(math.floor(ctx.t * p["cuadros"] + 1e-6))
        guardado = ctx.estado.get(clave)
        if guardado is not None and guardado[0] == paso:
            return guardado[1].copy()
    lin = _lineal(img)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(p["giro"])
    d = ((yy - p["franja"] * h) * math.cos(a) + (xx - w / 2) * math.sin(a)) / h
    fuera = np.clip((np.abs(d) - p["ancho"] / 2) / 0.30, 0, 1.6)
    # El foco se abre de a poco: cuatro desenfoques, y cada punto entre los dos que le tocan.
    maximo = max(0.020 * h * p["foco"], 1e-3)
    radios = [0.0, maximo * 0.22, maximo * 0.55, maximo]
    brillan = lin * (1 + 1.1 * np.clip((lin.max(axis=2, keepdims=True) - 0.6) / 0.4, 0, 1))   # lo claro pesa más en el disco
    capas = [lin] + [_desenfoque_de_lente(brillan, r) for r in radios[1:]]
    r = np.minimum(fuera, 1.0) * maximo
    sale = np.zeros_like(lin)
    for k in range(4):
        antes = radios[k - 1] if k else -1.0
        despues = radios[k + 1] if k < 3 else maximo + 1.0
        sube = (r - antes) / max(radios[k] - antes, 1e-6) if k else np.ones_like(r)
        peso = np.clip(np.minimum(sube, (despues - r) / max(despues - radios[k], 1e-6)), 0, 1)
        sale += capas[k] * peso[..., None]
    # Pintada: colores subidos, luz de mesa y contraste.
    c = p["color"]
    x = _gama(_hombro(sale, 0.85))
    gris = (x @ LUMA)[..., None]
    x = gris + (x - gris) * (1 + 0.75 * c)
    x = np.clip(x, 0, 1)
    x = x * (1 - 0.35 * c) + 0.35 * c * (x * x * (3 - 2 * x)) * 1.12 + 0.02 * c
    x = np.clip(x, 0, 1).astype(np.float32)
    if p["cuadros"]:
        ctx.estado[clave] = (paso, x)
        return x.copy()
    return x


POR_DEFECTO["maqueta"] = {"franja": 0.58, "ancho": 0.16, "giro": 0.0, "foco": 1.0, "color": 0.7, "cuadros": 10}
RANGOS["maqueta"] = {"franja": (0, 1), "ancho": (0, 0.8), "giro": (-45, 45), "foco": (0, 2.5), "color": (0, 1), "cuadros": (0, 30)}


# ── La cámara en la mano ───────────────────────────────────────────────────

def _pose(p: dict, semilla: int, t: float) -> tuple[float, float, float, float]:
    """Hacia dónde mira la cámara en el segundo t: (de lado y de alto, en fracción del alto; giro en grados; acercamiento)."""
    n = lambda nombre, base, oct_=4: A.suave(semilla, nombre, t, base, oct_)   # noqa: E731
    x = p["pulso"] * 0.026 * n("mano-x", 0.23)
    y = p["pulso"] * 0.022 * n("mano-y", 0.27)
    g = p["pulso"] * 1.1 * n("mano-g", 0.19, 3)
    z = p["pulso"] * 0.012 * n("mano-z", 0.13, 2)
    if p["paso"]:   # un paso con cada pie: el cuerpo sube y baja en cada uno, y se va de lado cada dos
        f = p["cadencia"] * t
        u = f - math.floor(f)
        baja = math.cos(2 * math.pi * u) + 0.35 * math.exp(-u / 0.09) * math.cos(2 * math.pi * 3.2 * u)
        x += p["paso"] * 0.016 * math.sin(math.pi * f)
        y += p["paso"] * 0.013 * baja
        g += p["paso"] * 0.75 * math.sin(math.pi * f + 0.5)
        z += p["paso"] * 0.010 * math.sin(2 * math.pi * f + 1.0)
    if p["sacudida"]:
        x += p["sacudida"] * 0.045 * math.sin(2 * math.pi * 8.3 * t) * (0.6 + 0.4 * math.sin(2 * math.pi * 1.7 * t))
        y += p["sacudida"] * 0.038 * math.sin(2 * math.pi * 9.7 * t + 1.1)
        g += p["sacudida"] * 1.6 * math.sin(2 * math.pi * 7.1 * t + 2.0)
    return x, y, g, z


def mano(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from PIL import Image

    h, w = img.shape[:2]
    semilla = ctx.semilla * 100 + ctx.paso
    # Se acerca lo justo para que el borde no entre en el cuadro; lo que falte en un sacudón se refleja.
    cerca = 1 + p["acerca"] + 2.0 * (0.018 * p["pulso"] + 0.021 * p["paso"] + 0.02 * p["sacudida"])
    abierto = p["obturador"] / max(ctx.fps, 1.0)
    puntas = [_pose(p, semilla, ctx.t + (q - 0.5) * abierto) for q in (0.0, 0.5, 1.0)]
    recorre = max(math.hypot(b[0] - a[0], b[1] - a[1]) + abs(math.radians(b[2] - a[2])) * 0.6 for a, b in zip(puntas, puntas[1:])) * 2 * h
    n = int(np.clip(math.ceil(recorre / 1.8), 1, 11))
    m = int(0.08 * h)
    grande = np.pad(A._ocho_bits(img), ((m, m), (m, m), (0, 0)), mode="reflect")
    im = Image.fromarray(grande)
    suma = np.zeros((h, w, 3), np.float32)
    for k in range(n):
        x, y, giro, z = _pose(p, semilla, ctx.t + ((k + 0.5) / n - 0.5) * abierto)
        # Girar la cámara no es correr la foto: el lado hacia el que mira se agranda un poco (la perspectiva de una lente de f alto).
        f = 1.15 * h
        c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
        e = 1 / (cerca + z)
        px, py = x * h / f, y * h / f
        cx, cy = w / 2, h / 2
        # x' = (a·X + b·Y + c) / (g·X + h·Y + 1), con X, Y desde el centro de la salida.
        A0, B0, C0 = c * e, s * e, x * h
        D0, E0, F0 = -s * e, c * e, y * h
        G0, H0 = px * e / f, py * e / f
        k0 = 1 - G0 * cx - H0 * cy
        fila1 = (A0 + (cx + m) * G0, B0 + (cx + m) * H0, C0 - A0 * cx - B0 * cy + (cx + m) * k0)
        fila2 = (D0 + (cy + m) * G0, E0 + (cy + m) * H0, F0 - D0 * cx - E0 * cy + (cy + m) * k0)
        coef = [v / k0 for v in (*fila1, *fila2, G0, H0)]
        suma += _IDA[np.asarray(im.transform((w, h), Image.PERSPECTIVE, coef, Image.BICUBIC if n == 1 else Image.BILINEAR)).astype(np.uint16) * 257]
    return _gama(suma / n)


POR_DEFECTO["mano"] = {"pulso": 1.0, "paso": 0.0, "cadencia": 1.8, "sacudida": 0.0, "obturador": 0.5, "acerca": 0.0}
RANGOS["mano"] = {"pulso": (0, 4), "paso": (0, 3), "cadencia": (0.5, 4), "sacudida": (0, 2), "obturador": (0, 1), "acerca": (0, 0.5)}

# ── Lo que suena ───────────────────────────────────────────────────────────

def _golpes_de_gota(p: dict, semilla: int, desde: float, hasta: float) -> list[tuple[float, float]]:
    """Cuándo cae cada gota grande que se ve (segundo de la imagen, radio). Sólo las que entran en cualquier proporción."""
    if p["velocidad"] <= 0:
        return []
    j = np.arange(int(p["cantidad"] * QUIETAS * 0.56))
    periodo = 9 + 14 * _azar(semilla, "q-vuelta", j)
    desfase = _azar(semilla, "q-desfase", j) * periodo
    a, b = desde * p["velocidad"] + 40.0, hasta * p["velocidad"] + 40.0
    hay = []
    for c in range(int(a // 23), int(b // 9) + 2):
        t = c * periodo - desfase
        ok = (t >= a) & (t < b)
        if ok.any():
            r = 0.0019 * np.maximum(_azar(semilla, "q-r", j[ok], np.full(int(ok.sum()), c)), 1e-3) ** -0.62
            hay += [((x - 40.0) / p["velocidad"], min(q, 0.0155)) for x, q in zip(t[ok].tolist(), r.tolist()) if q > 0.0042]
    return sorted(hay)


def sonido(nombre: str, x: np.ndarray, p: dict, semilla: int, t0: float, sr: int, indice: int) -> np.ndarray:
    """La lluvia en el vidrio (cada golpe, una gota que se ve caer), la canción oída desde abajo del agua, el follaje con la
    misma ráfaga que mueve las hojas y el carro que pasa con sus faros. Los niveles, contra el de la canción [sin verificar]."""
    from . import ruidos as R

    if p.get("sonido", "ninguno") == "ninguno" or not len(x):
        return x
    rng = np.random.default_rng([semilla, A._num(nombre + "-sonido"), indice])
    m = R._Mezcla(x, t0, sr)
    t = t0 + np.arange(m.n) / sr
    s = semilla * 100 + p.get("_paso", 0)
    if nombre == "buceo":
        # El agua se lleva lo agudo, y más cuanto más hondo; las olas de arriba abren y cierran un poco lo que llega.
        corte = 260 + 800 * math.exp(-p["hondura"] / 9)
        hondo, menos = (R._filtrar(x, "lowpass", f, sr, 2) for f in (corte * 0.7, corte * 1.5))
        ola = (0.5 + 0.5 * R._suave_en(s, "ola", t, 0.25))[:, None]
        y = hondo * (1 - ola) + menos * ola
        y = 0.75 * y.mean(axis=1, keepdims=True) + 0.25 * y     # abajo no se sabe de qué lado viene
        roce = R._filtrar(rng.standard_normal(m.n), "bandpass", (60, 420), sr)
        return (y * 1.35 + (roce / (R._rms(roce) + 1e-9) * m.ref * R._db(-27))[:, None]).astype(np.float32)
    if nombre == "lluvia":
        lejos = R._filtrar(rng.standard_normal(m.n), "bandpass", (700, 7500), sr)
        m.encima += lejos / (R._rms(lejos) + 1e-9) * R._db(-27 + 11 * p["cantidad"]) * (1 + 0.25 * R._suave_en(s, "lluvia-va", t, 0.2))
        for cuando, radio in _golpes_de_gota(p, s, t0 - 0.1, t0 + m.n / sr):
            grande = radio / 0.0155
            n = int(0.05 * sr)
            tt = np.arange(n) / sr
            f = (2600 - 1500 * grande) * rng.uniform(0.85, 1.2)
            toque = np.sin(2 * np.pi * f * tt * (1 + 1.5 * tt)) * np.exp(-tt / (0.004 + 0.007 * grande)) + 0.5 * rng.standard_normal(n) * np.exp(-tt / 0.0015)
            m.poner(toque, cuando, -20 + 13 * grande)
        return m.salida()
    # La sombra: lo que la hace. Con `faros`, el carro; si no, las hojas.
    if p["faros"]:
        y = x.astype(np.float64)
        v = max(p["velocidad"], 1e-6)
        dura = min(p["faros"] * 0.8, 3.6) / v
        for k in range(math.floor(t0 * v / p["faros"]) - 1, math.ceil(t[-1] * v / p["faros"]) + 1):
            medio = k * p["faros"] / v + dura / 2
            d = (t - medio) / dura * 2.3
            if d[-1] < -3 or d[0] > 3:
                continue
            cerca = 1 / (1 + (2.2 * d) ** 2)
            ruedas, motor = R._filtrar(rng.standard_normal(m.n), "bandpass", (180, 1100), sr), R._filtrar(rng.standard_normal(m.n), "bandpass", (55, 160), sr)
            carro = (ruedas / (R._rms(ruedas) + 1e-9) * cerca ** 1.3 + 0.8 * motor / (R._rms(motor) + 1e-9) * cerca ** 0.8) * m.ref * R._db(-15)
            lado = np.clip(0.5 + 0.45 * np.tanh(1.5 * d) * (1 if k % 2 == 0 else -1), 0, 1)
            if y.shape[1] == 2:
                y += np.stack([carro * np.sqrt(1 - lado), carro * np.sqrt(lado)], axis=1) * 1.4
            else:
                y += carro[:, None]
        return y.astype(np.float32)
    rejilla = np.arange(t[0], t[-1] + 0.06, 0.05)
    sopla = np.interp(t, rejilla, [p["viento"] * _rafaga(s, u * p["velocidad"] + 20.0) for u in rejilla])
    hojas = R._filtrar(rng.standard_normal(m.n), "bandpass", (1800, 9000) if p["de"] != "palma" else (2500, 11000), sr)
    grumos = np.clip(R._filtrar(rng.standard_normal(m.n), "lowpass", 9, sr) * 60, -0.7, 2)
    m.encima += hojas / (R._rms(hojas) + 1e-9) * sopla ** 1.6 * (1 + 0.8 * grumos) * R._db(-25)
    return m.salida()


APARATOS = {"lluvia": lluvia, "sombra": sombra, "buceo": buceo, "haz": haz, "maqueta": maqueta, "mano": mano}
