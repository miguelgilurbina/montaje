"""La gráfica popular: las maneras baratas y callejeras de hacer una imagen (cinco aparatos de imagen de la mesa).

Miguel, el 2026-12-14: «sacar más filtros y formas de editar y modificar video». Es K13 de PROPUESTAS.md. Lo de adentro
se hace como se hacía: con planchas, rodillo y tijera. Las tintas por defecto son las del arte de Curiana
(`direccion/PALETA.md`).

- **`estencil`**: la imagen en pocas planchas recortadas, en aerosol sobre una pared de bloque o encalada (`pared`). Las
  tintas más oscuras que la pared van en las sombras y las más claras en las luces; lo del medio queda sin pintar. Las
  islas de cada plancha llevan su puente para no caerse (`puentes`); la pintura se cuela por debajo y se pasa del borde
  (`nube`) y chorrea (`chorreo`). Con `pinta`, la pared empieza limpia y cada plancha se pinta en esos segundos, a
  barridos de la lata.
- **`afiche`**: la foto en negro, en trama gruesa, sobre un fondo de dos o tres tintas que se mezclan en el rodillo (el
  degradado que en inglés llaman *split fountain*). `corre` empuja el degradado. Con `texto` y `pie`, letras de madera
  gastadas, cada línea estirada a todo el ancho (`/` separa las líneas).
- **`multigrafo`**: la hoja de mimeógrafo: el dibujo en línea y rayas, en violeta, azul o negro, pareja y floja, con el
  otro lado que se transparenta. Cada `hoja` segundos cae una copia nueva, torcida de otra manera y más pálida que la
  anterior (`palida`), hasta que a la quinta se cambia la matriz.
- **`recorte`**: papeles de color cortados y apilados, cada uno con su sombra. `altura`: cuánto se levantan.
- **`picado`**: la imagen calada en hojas de papel de seda colgadas de una cuerda, con la luz detrás y el viento
  (`viento`). Sólo hay cinco tamaños de sacabocados. El papel picado es costumbre de México: aquí está la técnica, no se
  la presenta como de otro lugar.

Cada impresión es un cuadro, `cuadros` por segundo, y entre una y otra nada se mueve (salvo el viento, la hoja que cae
y la lata que pinta). La pared, el papel y los defectos de la tinta son los mismos en todas: lo que hierve de un cuadro a
otro se lee como ruido de video, no como un material. Las formas salen de las últimas tres impresiones promediadas.

Los procedimientos están contados de memoria y mirados en las hojas, sin una fuente abierta: [sin verificar]. Con
`sonido`, suenan la lata del `estencil` mientras pinta y la máquina del `multigrafo` en cada hoja (`ruidos.py`).
"""

from __future__ import annotations

import math

import numpy as np

from . import analogo as A
from .osciladores import _plano
from .pelicula import _ampliar, _desenfocar, _grano

LUMA = np.array([0.299, 0.587, 0.114], np.float32)
PAREDES = ("bloque", "cal")
#: Cuánto brilla cada pared: lo que separa las tintas que van en las luces de las que van en las sombras.
BRILLO_PARED = {"bloque": 0.6, "cal": 0.9}
TINTAS_PARED = {"bloque": ["#f3ead4", "#b64924", "#0b0d12"], "cal": ["#e6b43c", "#b64924", "#26396a"]}
#: La tinta de la hoja. El violeta es el de los duplicadores de alcohol, primos del mimeógrafo [sin verificar].
TINTAS_HOJA = {"violeta": (0.40, 0.22, 0.64), "azul": (0.13, 0.22, 0.56), "negra": (0.14, 0.14, 0.17)}
PAPELES = ["#0b0d12", "#26396a", "#8f3b26", "#2154c5", "#b64924", "#c36712", "#c7c91c", "#e6b43c", "#f3ead4"]
BANDERAS = ["#b64924", "#2154c5", "#c36712", "#26396a", "#8f3b26"]

POR_DEFECTO = {
    "estencil": {"tintas": None, "pared": "bloque", "detalle": 0.7, "luces": 0.0, "puentes": 0.5, "nube": 0.5, "chorreo": 0.4,
                 "margen": 0.5, "pinta": 0.0, "cuadros": 8, "sonido": "ninguno"},
    "afiche": {"tintas": ["#e6b43c", "#b64924"], "giro": 90.0, "corre": 0.0, "funde": 0.6, "trama": 78, "negro": 0.0, "texto": "",
               "pie": "", "gastado": 0.5, "cuadros": 8},
    "multigrafo": {"tinta": "violeta", "hoja": 2.4, "palida": 0.5, "torcida": 0.5, "transparenta": 0.5, "texto": "", "cuadros": 6,
                   "sonido": "ninguno"},
    "recorte": {"papeles": None, "detalle": 0.7, "altura": 0.5, "color": 0.6, "cuadros": 8},
    "picado": {"papeles": None, "banderas": 3, "calado": 64, "viento": 0.5, "luz": 0.6, "cuadros": 10},
}
CUADROS = (0.5, 30)
RANGOS = {
    "estencil": {"pared": PAREDES, "detalle": (0, 1), "luces": (-1, 1), "puentes": (0, 1), "nube": (0, 1), "chorreo": (0, 1),
                 "margen": (0, 1), "pinta": (0, 6), "cuadros": CUADROS, "sonido": ("ninguno", "aerosol")},
    "afiche": {"giro": (-180, 180), "corre": (-1, 1), "funde": (0.02, 1), "trama": (30, 200), "negro": (-1, 1), "gastado": (0, 1),
               "cuadros": CUADROS},
    "multigrafo": {"tinta": tuple(TINTAS_HOJA), "hoja": (0, 20), "palida": (0, 1), "torcida": (0, 1), "transparenta": (0, 1),
                   "cuadros": CUADROS, "sonido": ("ninguno", "maquina")},
    "recorte": {"detalle": (0, 1), "altura": (0, 1), "color": (0, 1), "cuadros": CUADROS},
    "picado": {"banderas": (1, 7), "calado": (20, 110), "viento": (0, 1), "luz": (0, 1), "cuadros": CUADROS},
}
#: De cuántas impresiones sale lo que dibuja una plancha, y cuánto pesa cada una (la de ahora, la de antes…).
PESOS = (0.5, 0.3, 0.2)
REPOSO = len(PESOS)
#: Las listas de colores: (aparato, perilla) → cuántos.
COLORES = {("estencil", "tintas"): (1, 4), ("afiche", "tintas"): (2, 3), ("recorte", "papeles"): (2, 10), ("picado", "papeles"): (1, 7)}
CONSEJO = {n: f"sube los `cuadros` de {n}" for n in POR_DEFECTO}


def _rgb(hexa: str) -> np.ndarray:
    return np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)


def _es_color(h) -> bool:
    return isinstance(h, str) and len(h) == 7 and h[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in h[1:])


def errores(nombre: str, a: dict) -> list[str]:
    mal = []
    for (aparato, perilla), (pocos, muchos) in COLORES.items():
        v = a.get(perilla)
        if aparato == nombre and perilla in a and not (v is None and POR_DEFECTO[nombre][perilla] is None):
            if not isinstance(v, list) or not pocos <= len(v) <= muchos or not all(_es_color(h) for h in v):
                mal.append(f"{nombre}.{perilla}: de {pocos} a {muchos} colores #rrggbb")
    for perilla in ("texto", "pie"):
        if not isinstance(a.get(perilla, ""), str):
            mal.append(f"{nombre}.{perilla}: un texto")
    return mal


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    """Una impresión dura varios cuadros del video, sale del primero y promedia las dos de antes."""
    n = 0
    for i, (nombre, p) in enumerate(pasos):
        if nombre in APARATOS and (solo is None or i == solo):
            n = max(n, _cuadros_de_memoria(p, fps))
    return n


def _cuadros_de_memoria(p: dict, fps: float) -> int:
    return int(math.ceil(REPOSO * max(1.0, fps / p["cuadros"]))) + 1


# ── Piezas ─────────────────────────────────────────────────────────────────

_CACHE: dict = {}


def _guardado(clave, hacer):
    """Lo que no cambia de un cuadro a otro (la pared, el papel, el grano) se hace una vez por tamaño."""
    v = _CACHE.pop(clave, None)
    if v is None:
        v = hacer()
    _CACHE[clave] = v                       # al final de la fila: lo que más tiempo lleva sin usarse es lo primero que se va
    while len(_CACHE) > 36:
        _CACHE.pop(next(iter(_CACHE)))
    return v


def _fijo(h: int, w: int, tam: float, semilla: int, nombre: str) -> np.ndarray:
    """Ruido quieto de desvío 1, con manchas de `tam` pixeles: el mismo en todos los cuadros."""
    return _guardado(("fijo", h, w, round(tam, 2), semilla, nombre),
                     lambda: _grano(np.random.default_rng([semilla, A._num(nombre)]), h, w, tam))


def _al_azar(h: int, w: int, semilla: int, nombre: str) -> np.ndarray:
    """Un número parejo entre 0 y 1 por pixel, quieto (el umbral de una salpicadura)."""
    return _guardado(("azar", h, w, semilla, nombre),
                     lambda: np.random.default_rng([semilla, A._num(nombre)]).random((h, w), dtype=np.float32))


def _medida(img: np.ndarray, alto: int) -> np.ndarray:
    """La imagen achicada a `alto` filas (o como viene, si ya es más chica)."""
    from PIL import Image

    h, w = img.shape[:2]
    if h <= alto:
        return img
    return np.asarray(Image.fromarray(A._ocho_bits(img)).resize((max(2, round(w * alto / h)), alto), Image.BOX), np.float32) / 255


def _estirar(m: np.ndarray, h: int, w: int) -> np.ndarray:
    """Una capa chica al tamaño del cuadro, con curva (bicúbica): el contorno no queda en escalera."""
    from PIL import Image

    return m if m.shape == (h, w) else np.asarray(Image.fromarray(m.astype(np.float32)).resize((w, h), Image.BICUBIC), np.float32)


def _impresion(ctx, p: dict) -> int:
    return int(math.floor(ctx.t * p["cuadros"] + 1e-6)) if p["cuadros"] < ctx.fps else ctx.k


def _en_reposo(ctx, clave, impresion: int, x: np.ndarray) -> np.ndarray:
    """`x` promediada con la de las dos impresiones de antes, que pesan menos. Nunca mira más atrás: un pedazo caliente
    llega a lo mismo."""
    hist = [(i, v) for i, v in ctx.estado.get(clave, []) if impresion - REPOSO < i < impresion] + [(impresion, x)]
    ctx.estado[clave] = hist
    total = sum(PESOS[impresion - i] for i, _ in hist)
    sale = x
    for i, v in hist[:-1]:                  # como diferencia con la de ahora: si nada se movió, da exactamente lo mismo
        sale = sale + np.float32(PESOS[impresion - i] / total) * (v - x)
    return sale


def _guiado(guia: np.ndarray, x: np.ndarray, r: int, eps: float) -> np.ndarray:
    """El filtro guiado: alisa adentro de cada cosa y respeta su borde."""
    from scipy import ndimage

    def caja(z):
        return ndimage.uniform_filter(z, 2 * r + 1, mode="nearest")

    mg, mx = caja(guia), caja(x)
    a = (caja(guia * x) - mg * mx) / (caja(guia * guia) - mg * mg + eps)
    return caja(a) * guia + caja(mx - a * mg)


def _extremos(lum: np.ndarray, cola: float, minimo: float) -> tuple[float, float]:
    """Lo más oscuro y lo más claro del cuadro, dejando afuera la `cola` por ciento de cada lado. En un cuadro casi liso (un
    fundido) el estirón se frena alrededor de su propio brillo: lo blanco sigue blanco y lo negro, negro."""
    a, b = (float(v) for v in np.percentile(lum[::2, ::2], (cola, 100 - cola)))
    a -= max(0.0, minimo - (b - a)) * min(1.0, (a + b) / 2)
    return a, max(b, a + minimo)


def _tonos(lum: np.ndarray, local: float, rasgos: float = 0.0) -> np.ndarray:
    """El brillo listo para cortar en pocas planchas: estirado entre lo más oscuro y lo más claro y, en parte (`local`),
    contra lo que tiene alrededor. Sin eso una cara morena en la penumbra cae entera en la plancha negra. `rasgos` hunde
    lo que es más oscuro que su vecindad inmediata: los ojos, la boca, el doblez de la ropa."""
    from scipy import ndimage

    a, b = _extremos(lum, 2, 0.12)
    e = np.clip((lum - a) / (b - a), 0, 1)
    s = lum.shape[0] / 12
    r = np.sqrt(e)                                     # lo que se ve en lo oscuro pesa como lo que se ve en lo claro
    media = ndimage.gaussian_filter(r, s, mode="nearest", truncate=2)
    desvio = np.sqrt(ndimage.gaussian_filter((r - media) ** 2, s, mode="nearest", truncate=2)) + 0.05
    sale = e * (1 - local) + (0.5 + 0.26 * (r - media) / desvio) * local
    if rasgos:
        cerca = ndimage.gaussian_filter(r, lum.shape[0] / 55, mode="nearest", truncate=2.5)
        fino = (r - cerca) / (0.4 * desvio + 0.03)
        sale = sale + rasgos * np.where(fino < 0, 0.26, 0.16) * np.clip(fino, -1.2, 1.2)
    # Con tope: lo que es oscuro en la escena se lee, pero no sube hasta la tinta más clara sólo por tener algo más oscuro al lado.
    return np.clip(np.minimum(sale, 0.2 + 0.8 * e), 0, 1)


def _sin_motas(m: np.ndarray, minimo: float) -> np.ndarray:
    """La máscara sin sus pedazos de menos de `minimo` pixeles: lo que titila de una impresión a otra."""
    from scipy import ndimage

    marcas, n = ndimage.label(m)
    if not n:
        return m
    chicas = np.bincount(marcas.ravel(), minlength=n + 1) < minimo
    chicas[0] = False
    return m & ~chicas[marcas]


def _cortada(m: np.ndarray, h: int, w: int, suave: float = 0.9) -> np.ndarray:
    """Una máscara chica al tamaño del cuadro, con el borde limpio de lo que se corta con cuchilla."""
    from scipy import ndimage

    x = _estirar(ndimage.gaussian_filter(m.astype(np.float32), suave), h, w)
    return np.clip((x - 0.5) * max(2.0, 1.3 * h / m.shape[0] * suave) + 0.5, 0, 1)


# ── El esténcil ────────────────────────────────────────────────────────────

def con_puentes(hueco: np.ndarray, ancho: int, minimo: float) -> np.ndarray:
    """La plancha (`hueco`: por dónde pasa la pintura) con los puentes que sostienen sus islas. Lo que queda rodeado de
    hueco se caería al recortar: si es chico, se cae (queda pintado); si es grande, una tira lo une con el resto de la
    plancha por el camino más corto. Al final no queda nada suelto."""
    from scipy import ndimage

    sale = hueco.copy()
    h, w = hueco.shape
    marcas, n = ndimage.label(~hueco)
    if not n:
        return sale
    areas = np.bincount(marcas.ravel(), minlength=n + 1)
    firme = np.zeros(n + 1, bool)                      # lo que toca el borde: el cuerpo de la plancha
    for lado in (marcas[0], marcas[-1], marcas[:, 0], marcas[:, -1]):
        firme[lado] = True
    firme[0] = False
    sueltas = [i for i in range(1, n + 1) if not firme[i]]
    chicas = np.zeros(n + 1, bool)
    chicas[[i for i in sueltas if areas[i] < minimo]] = True
    sale |= chicas[marcas]
    paso = max(2, h // 45)                             # el puente va en una grilla: no camina con cada impresión
    cajas = ndimage.find_objects(marcas)
    for i in sorted((i for i in sueltas if areas[i] >= minimo), key=lambda i: -areas[i]):
        ys, xs = cajas[i - 1]
        isla = marcas[ys, xs] == i
        caminos = []
        for vertical in (True, False):
            z = isla if vertical else isla.T
            o_lin, o_pro = (xs.start, ys.start) if vertical else (ys.start, xs.start)
            lineas = np.flatnonzero(z.any(axis=0))
            centro = o_lin + (lineas[0] + lineas[-1]) / 2
            c = int(lineas[np.argmin(np.abs(lineas + o_lin - round(centro / paso) * paso))])
            dentro = np.flatnonzero(z[:, c])
            fila = marcas[:, c + o_lin] if vertical else marcas[c + o_lin]
            for arriba in (True, False):
                desde = o_pro + (dentro[0] if arriba else dentro[-1])
                resto = fila[:desde][::-1] if arriba else fila[desde + 1:]
                llega = np.flatnonzero(firme[resto])
                largo = int(llega[0]) if len(llega) else len(resto)
                caminos.append((largo // paso, not vertical, not arriba, c + o_lin, desde, largo))
        caminos.sort()
        dos = caminos[:1] + ([x for x in caminos[1:] if x[0] * paso < h / 5][:1] if areas[i] > 8 * minimo else [])
        for _, acostado, abajo, c, desde, largo in dos:
            a, b = (desde, desde + largo + 1) if abajo else (desde - largo, desde + 1)
            c0 = max(0, c - ancho // 2)
            if acostado:
                sale[c0:c0 + ancho, a:b] = False
            else:
                sale[a:b, c0:c0 + ancho] = False
        firme[i] = True
    return sale


def _pared(tipo: str, h: int, w: int, semilla: int) -> np.ndarray:
    """La pared, quieta: de bloque (su pega, sus poros) o encalada (la brocha, los remiendos, una grieta)."""
    xx, yy = _plano(h, w)
    ruido = [_fijo(h, w, max(1.0, h * f), semilla, f"pared-{f}") for f in (0.0016, 0.006, 0.03, 0.2)]
    if tipo == "bloque":
        alto, ancho = 1 / 5.4, 2 / 5.4
        fila = np.floor((yy + 0.07) / alto)
        v = (yy + 0.07) / alto - fila
        u = (xx + 0.11) / ancho + 0.5 * (fila % 2)
        col = np.floor(u)
        u = u - col
        # Cuánto falta para la pega, en alturas del cuadro, con el borde comido.
        d = np.minimum(np.minimum(v, 1 - v) * alto, np.minimum(u, 1 - u) * ancho) + 0.0011 * ruido[1]
        pega = np.clip((0.0085 - d) / 0.003, 0, 1)
        r = np.random.default_rng([semilla, A._num("bloques")])
        tabla = r.normal(0, 0.035, (16, 16)).astype(np.float32)
        cada = tabla[fila.astype(int) % 16, col.astype(int) % 16]
        arista = np.clip((0.016 - d) / 0.008, 0, 1) * (1 - pega)
        luz = np.where(v < 0.5, 1.0, -1.0)
        poros = np.clip(-ruido[1] - 1.7, 0, 1) * 0.30 + np.clip(-ruido[0] - 1.5, 0, 1) * 0.14
        tono = 0.60 + cada + 0.022 * ruido[0] + 0.02 * ruido[2] + 0.025 * ruido[3] + 0.05 * arista * luz - poros * (1 - pega)
        tono = tono * (1 - pega) + pega * (0.50 + 0.03 * ruido[1] + 0.02 * ruido[0])
        color = np.array([1.0, 0.972, 0.93], np.float32)
    else:
        from scipy import ndimage

        # La brocha: pasadas cruzadas, unas paradas y otras acostadas, por manchones.
        r = np.random.default_rng([semilla, A._num("brocha")])
        pasadas = []
        for s in ((h / 620, h / 34), (h / 34, h / 620)):
            z = ndimage.gaussian_filter(r.standard_normal((h, w)).astype(np.float32), s)
            pasadas.append(z / (z.std() + 1e-6))
        manchon = np.clip(0.5 + 0.8 * _fijo(h, w, h / 6, semilla, "manchon"), 0, 1)
        brocha = pasadas[0] * manchon + pasadas[1] * (1 - manchon)
        bulto = ndimage.gaussian_filter(_fijo(h, w, h / 60, semilla, "bulto") + 0.6 * ruido[1], h / 360)
        relieve = ndimage.sobel(bulto, axis=0) + 0.5 * ndimage.sobel(bulto, axis=1)
        relieve = relieve / (relieve.std() + 1e-6)
        tono = 0.885 + 0.008 * ruido[0] + 0.008 * brocha + 0.020 * relieve + 0.016 * ruido[3]
        pelada = np.clip(1.1 * _fijo(h, w, h / 9, semilla, "pelada") + 0.5 * ruido[2] - 1.9, 0, 1)             # donde la cal se fue
        tono = tono - 0.16 * np.clip(pelada * 4, 0, 1) - 0.05 * np.clip(1 - np.abs(pelada - 0.05) * 30, 0, 1)
        grieta = np.abs(xx - 0.24 * w / h - 0.02 * ruido[3] - 0.006 * ruido[2] - 0.12 * yy) / 0.0016
        tono = tono - 0.22 * np.clip(1 - grieta, 0, 1) * np.clip((0.52 - yy) * 8, 0, 1)
        color = np.array([1.0, 0.982, 0.94], np.float32)
    tono = tono * (1.04 - 0.10 * yy)                                                         # el sol viene de arriba
    return (np.clip(tono, 0.02, 1)[..., None] * color).astype(np.float32)


def _planchas(tonos: np.ndarray, tintas: list[np.ndarray], pared: float, luces: float) -> list[np.ndarray]:
    """Por dónde pasa cada tinta. Las más oscuras que la pared van en las sombras; las más claras, en las luces; lo del
    medio queda sin pintar: es pared."""
    brillo = [float(t @ LUMA) for t in tintas]
    oscuras = sorted((b, i) for i, b in enumerate(brillo) if b < pared)
    claras = sorted((-b, i) for i, b in enumerate(brillo) if b >= pared)
    sale: list = [None] * len(tintas)
    arriba = 0.46 if len(oscuras) < 3 else 0.58
    for (_, i), u in zip(oscuras, np.linspace(0.27, arriba, len(oscuras)) if len(oscuras) > 1 else [0.40]):
        sale[i] = tonos < u + 0.15 * luces
    for (_, i), u in zip(claras, np.linspace(0.80, 0.66, len(claras)) if len(claras) > 1 else [0.68]):
        sale[i] = tonos > u - 0.15 * luces
    return sale


def _gotas(m: np.ndarray, semilla: int, n: int, cuanto: float) -> list[tuple[float, float, float, float]]:
    """Los chorreones de una plancha ya pintada: (x, y, largo, ancho), en alturas del cuadro. Cada uno tiene su columna y
    su altura preferida, fijas: cuelga del borde de pintura más cercano."""
    h, w = m.shape
    r = np.random.default_rng([semilla, A._num("gotas")])
    sale = []
    for x, y, largo, ancho in zip(r.uniform(0.06, 0.94, n), r.uniform(0.15, 0.85, n), r.uniform(0.3, 1.0, n) ** 1.6, r.uniform(0.6, 1.2, n)):
        col = m[:, int(x * w)].astype(np.int8)
        cambios = np.flatnonzero(np.diff(np.concatenate([[0], col, [0]])))
        tramos = [(a, b) for a, b in zip(cambios[::2], cambios[1::2]) if b - a > h / 14 and b < h - 2]
        if not tramos:
            continue
        a, b = min(tramos, key=lambda ab: abs(ab[1] - y * h))
        if abs(b - y * h) < h * 0.22:
            sale.append((x * w / h, (b - 2) / h, 0.30 * largo * cuanto * min(1.0, (b - a) / (h / 5)), 0.0042 * ancho))
    return sale


def _pintar_gotas(sale: np.ndarray, gotas, crece: float = 1.0) -> None:
    """Los chorreones sobre la cobertura `sale`: una línea que se afina y termina en su gota."""
    h, w = sale.shape
    for x, y, largo, ancho in gotas:
        largo = largo * crece
        if largo * h < 3:
            continue
        g = max(1.2, ancho * h)
        x0, x1 = max(0, int(x * h - 4 * g)), min(w, int(x * h + 4 * g) + 1)
        y0, y1 = max(0, int(y * h)), min(h, int((y + largo) * h + 2 * g) + 1)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        v = np.clip((yy - y * h) / (largo * h), 0, 1)
        radio = g * (0.62 + 0.9 * np.exp(-v * 9) + 0.35 * np.exp(-(((v - 1) * largo * h) / (1.6 * g)) ** 2))
        dx = xx - x * h - 0.5 * g * np.sin(v * 5 + x * 40)
        cola = np.maximum(0, yy - (y + largo) * h)
        sale[y0:y1, x0:x1] = np.maximum(sale[y0:y1, x0:x1], np.clip(radio - np.hypot(dx, cola) + 0.5, 0, 1) * 0.96)


#: Los barridos de la lata por plancha, y lo que se espera entre una plancha y la otra (para cambiarla y agitar).
BARRIDOS, ENTRE_PLANCHAS = 5, 0.45


def pasadas(p: dict, planchas: int) -> list[tuple[float, float]]:
    """Cuándo se pinta cada plancha, en segundos desde el principio: lo mismo mira la imagen y el sonido."""
    if p["pinta"] <= 0:
        return []
    return [(ENTRE_PLANCHAS + n * (p["pinta"] + ENTRE_PLANCHAS), p["pinta"]) for n in range(planchas)]


def _la_mano(h: int, w: int, u: float, semilla: int) -> np.ndarray:
    """Cuánta pintura cayó cuando la lata va por `u` (0 a 1) de su recorrido: barridos de ida y vuelta, de arriba abajo,
    cada uno más denso al medio. En grueso: no tiene detalle."""
    gh, gw = h // 6, w // 6
    xx, yy = _plano(gh, gw)
    asp = w / h
    sale = np.zeros((gh, gw), np.float32)
    for k in range(BARRIDOS):
        x = xx / asp if k % 2 == 0 else 1 - xx / asp
        centro = (k + 0.5) / BARRIDOS + 0.03 * np.sin(xx * 4.2 + 2.1 * k + semilla % 7)
        llega = np.clip((u * (1 + 0.5 / BARRIDOS) * BARRIDOS - k) * 1.25 - x * 1.1 - 0.02, 0, 0.16) / 0.16
        sale += llega * np.exp(-((yy - centro) / (0.62 / BARRIDOS)) ** 2) * 1.35
    return np.maximum(_ampliar(sale, h, w), 0)


def estencil(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    impresion = _impresion(ctx, p)
    semilla = ctx.semilla * 100 + ctx.paso
    clave = ("estencil", ctx.paso)
    pared = _guardado(("pared", p["pared"], h, w, semilla), lambda: _pared(p["pared"], h, w, semilla))
    tintas = [_rgb(x) for x in (p["tintas"] or TINTAS_PARED[p["pared"]])]
    hecho = ctx.estado.get(clave)
    if hecho is None or hecho[0] != impresion:
        chica = _medida(img, 450)
        hc, wc = chica.shape[:2]
        lum = chica @ LUMA
        d = p["detalle"]
        lum = _en_reposo(ctx, (*clave, "lum"), impresion, _desenfocar(lum, hc / 400))
        tonos = _tonos(lum, 0.5, 1.0)
        tonos = _desenfocar(_guiado(tonos, tonos, round(hc * (0.006 + 0.014 * (1 - d))), 0.006 + 0.034 * (1 - d)), hc * (0.0015 + 0.0046 * (1 - d)))
        minimo = hc * wc * (0.0001 + 0.0009 * (1 - d))
        m_borde = 0.075 * p["margen"]
        yy, xx = np.mgrid[0:hc, 0:wc].astype(np.float32) / hc
        adentro = np.minimum(np.minimum(yy, 1 - yy), np.minimum(xx, wc / hc - xx)) > m_borde
        capas = []
        for n, m in enumerate(_planchas(tonos, tintas, BRILLO_PARED[p["pared"]], p["luces"])):
            m = _sin_motas(m & adentro, minimo)
            if p["puentes"]:
                m = con_puentes(m, max(2, round(hc * (0.004 + 0.008 * p["puentes"]))), minimo * 1.5)
            capas.append((_cortada(m, h, w), _gotas(m, semilla * 10 + n, round(14 * p["chorreo"]), p["chorreo"]), m))
        hecho = (impresion, capas, {})
        ctx.estado[clave] = hecho
    capas, listas = hecho[1], hecho[2]

    def cobertura(n: int) -> tuple[np.ndarray, np.ndarray]:
        """Lo que pintó la plancha `n` (sin gotas) y la nube que se coló por debajo y se pasó del borde."""
        if n not in listas:
            corte, _, m = capas[n]
            chico = _medida_plana(m.astype(np.float32))
            cerca = np.maximum(_ampliar(_desenfocar(chico, chico.shape[0] / 60), h, w), 0)
            lejos = np.maximum(_ampliar(_desenfocar(chico, chico.shape[0] / 18), h, w), 0)
            azar = _al_azar(h, w, semilla, f"rocio-{n}")
            nube = p["nube"] * (0.55 * cerca ** 1.5 + 0.35 * lejos ** 1.5)
            rocio = np.clip((nube * 0.9 - azar) * 6, 0, 1) * 0.75 + nube * 0.35                # puntitos, y un velo
            pareja = 0.965 + 0.02 * _fijo(h, w, h / 30, semilla, f"mano-{n}") + 0.012 * _fijo(h, w, 1.5, semilla, f"grano-{n}")
            listas[n] = np.clip(np.maximum(corte * pareja, rocio), 0, 1).astype(np.float32)
        return listas[n]

    relieve = _guardado(("relieve", p["pared"], h, w, semilla), lambda: np.clip(
        (pared @ LUMA) / (_desenfocar(pared @ LUMA, h / 45) + 1e-3), 0.5, 1.25) ** 0.9)
    cuando = pasadas(p, len(tintas))
    if cuando and ctx.t - ctx.inicio > sum(cuando[-1]) + 2.5:   # ya está toda pintada, y lo que tenía que chorrear chorreó
        cuando = []
    if not cuando and "entera" in listas:
        return listas["entera"].copy()
    sale = pared.copy()
    for n, tinta in enumerate(tintas):
        c = cobertura(n)
        crece = 1.0
        if cuando:
            t = ctx.t - ctx.inicio - cuando[n][0]
            if t <= 0:
                break
            if t < cuando[n][1]:
                cae = _la_mano(h, w, t / cuando[n][1], semilla + n)
                c = c * np.clip(cae * 1.7 - 0.75 * _al_azar(h, w, semilla, "pasada") * np.clip(1.5 - cae, 0, 1), 0, 1)
            crece = float(np.clip((t - 0.6 * cuando[n][1]) / 2.5, 0, 1)) ** 0.6
        if capas[n][1]:
            c = c.copy()
            _pintar_gotas(c, capas[n][1], crece)
        sale = sale * (1 - c[..., None]) + (tinta * relieve[..., None]) * c[..., None]
    sale = np.clip(sale, 0, 1).astype(np.float32)
    if not cuando:
        listas["entera"] = sale
        return sale.copy()
    return sale


def _medida_plana(m: np.ndarray) -> np.ndarray:
    """Una capa a un cuarto, promediando (para las nubes, que no tienen detalle)."""
    h, w = m.shape[0] // 4 * 4, m.shape[1] // 4 * 4
    return m[:h, :w].reshape(h // 4, 4, w // 4, 4).mean(axis=(1, 3))


# ── El afiche ──────────────────────────────────────────────────────────────

def _puntos_fijos(h: int, w: int, celda: float, angulo: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """La trama de puntos: de qué pixel toma cada uno su tono y a qué distancia está del centro de su punto."""
    def hacer():
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        c, s = math.cos(math.radians(angulo)), math.sin(math.radians(angulo))
        u, v = (xx * c + yy * s) / celda, (-xx * s + yy * c) / celda
        iu, iv = np.floor(u) + 0.5, np.floor(v) + 0.5
        return (np.clip((iu * s + iv * c) * celda, 0, h - 1).astype(np.int32), np.clip((iu * c - iv * s) * celda, 0, w - 1).astype(np.int32),
                np.hypot(u - iu, v - iv).astype(np.float32))
    return _guardado(("puntos", h, w, round(celda, 2), angulo), hacer)


def _letrero(lineas: list[str], h: int, w: int, fuente: str) -> np.ndarray:
    """Las líneas a todo lo ancho, cada una estirada a su caja, como las tipografías de madera de distinto ancho que el
    cajista elegía para que cada línea llenara la forma."""
    from PIL import Image, ImageDraw, ImageFont

    def hacer():
        sale = np.zeros((h, w), np.float32)
        letra = ImageFont.truetype(str(A.RAIZ / "fuentes" / fuente), 240)
        alto, aire = h / len(lineas), 0.10
        for n, texto in enumerate(lineas):
            x0, y0, x1, y1 = letra.getbbox(texto)
            m = Image.new("L", (max(1, x1 - x0), max(1, y1 - y0)), 0)
            ImageDraw.Draw(m).text((-x0, -y0), texto, font=letra, fill=255)
            hh = max(4, int(alto * (1 - aire)))
            ww = min(w, int(m.width * hh / m.height * 1.7))     # una letra se ensancha hasta cierto punto
            t = np.asarray(m.resize((ww, hh), Image.LANCZOS), np.float32) / 255
            y, x = int(n * alto + alto * aire / 2), (w - ww) // 2
            sale[y:y + hh, x:x + ww] = np.maximum(sale[y:y + hh, x:x + ww], t)
        return sale
    return _guardado(("letrero", tuple(lineas), h, w, fuente), hacer)


def _degradado(tintas: list[np.ndarray], h: int, w: int, giro: float, corre: float, funde: float) -> np.ndarray:
    """Dos o tres tintas puestas lado a lado en el mismo tintero: el rodillo las mezcla donde se juntan."""
    xx, yy = _plano(h, w)
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro))
    u = (xx - 0.5 * w / h) * c + (yy - 0.5) * s
    u = u / (abs(c) * w / h + abs(s)) + 0.5 + 0.35 * corre + 0.012 * np.sin(yy * 7 + xx * 5)
    n = len(tintas)
    sale = np.broadcast_to(tintas[0], (h, w, 3)).astype(np.float32)
    for k in range(1, n):
        a = np.clip((u - k / n) / (funde / max(1, n - 1) * 1.0) + 0.5, 0, 1)
        a = (a * a * (3 - 2 * a))[..., None]
        sale = sale * (1 - a) + tintas[k] * a
    return sale


def afiche(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    impresion = _impresion(ctx, p)
    semilla = ctx.semilla * 100 + ctx.paso
    clave = ("afiche", ctx.paso)
    margen = round(0.032 * h)
    hh, ww = h - 2 * margen, w - 2 * margen
    arriba = round(hh * 0.20) if p["texto"].strip() else 0
    abajo = round(hh * 0.10) if p["pie"].strip() else 0
    hecho = ctx.estado.get(clave)
    if hecho is None or hecho[0] != impresion:
        from PIL import Image, ImageOps

        alto, ancho = hh - arriba - abajo, ww
        foto = ImageOps.fit(Image.fromarray(A._ocho_bits(img)), (ancho, alto), Image.BICUBIC, centering=(0.5, 0.22))
        foto = np.asarray(foto, np.float32) / 255
        chica = _medida(foto, min(alto, 450))
        lum = _en_reposo(ctx, (*clave, "lum"), impresion, chica @ LUMA)
        oscuro = np.clip((1 - _tonos(lum, 0.35, 0.9) - 0.25 + 0.22 * p["negro"]) / 0.66, 0, 1)
        oscuro = _estirar(oscuro.astype(np.float32), alto, ancho)
        celda = round(4 * h / p["trama"]) / 4
        cy, cx, d = _puntos_fijos(alto, ancho, celda, 45.0)
        tono = np.clip(oscuro[cy, cx], 0, 1)
        # El punto crece hasta tocarse con los vecinos; de ahí en más lo que queda es el hueco, que se cierra.
        radio = np.where(tono < 0.02, 0.0, np.sqrt(tono / math.pi) * (1 + 0.28 * np.clip(tono - 0.5, 0, 0.5) * 2))
        negro = np.zeros((hh, ww), np.float32)
        # Adentro del punto manda también el detalle de la foto: la trama gruesa sola se come los ojos.
        fino = np.clip((oscuro - tono) * 0.9, -0.22, 0.22)
        negro[arriba:arriba + alto] = np.clip((radio + fino - d) * celda + 0.5, 0, 1)
        hecho = (impresion, negro)
        ctx.estado[clave] = hecho
    ajuste = tuple(round(p[k], 4) for k in ("giro", "corre", "funde", "gastado"))
    if len(hecho) == 4 and hecho[2] == ajuste:
        return hecho[3].copy()
    negro = hecho[1].copy()
    g = p["gastado"]
    for texto, a, b in ((p["texto"], 0, arriba), (p["pie"], hh - abajo, hh)):
        if b > a:
            aire = round(0.02 * h)
            lineas = [x.strip().upper() for x in texto.split("/") if x.strip()]
            t = _letrero(lineas, b - a - aire // 2, ww - 2 * aire, "anton/Anton-Regular.ttf")
            y = a + aire // 4
            # La madera gastada: la veta que no entinta, los golpes del borde.
            veta = _guardado(("veta", h, w, semilla), lambda: _veta(h, w, semilla))[y:y + t.shape[0], aire:aire + t.shape[1]]
            mella = _fijo(h, w, h / 90, semilla, "mella")[y:y + t.shape[0], aire:aire + t.shape[1]]
            t = np.clip((t - 0.5 - g * 0.10 * mella) * 4 + 0.5, 0, 1) * (1 - np.clip(g * veta, 0, 0.92))
            negro[y:y + t.shape[0], aire:aire + t.shape[1]] = np.maximum(negro[y:y + t.shape[0], aire:aire + t.shape[1]], t)
    papel = _guardado(("papel-afiche", h, w, semilla), lambda: (
        _rgb("#efe7d3") * (1 + 0.016 * _fijo(h, w, 1.6, semilla, "fibra") + 0.012 * _fijo(h, w, h / 14, semilla, "pulpa"))[..., None]))
    fondo = _degradado([_rgb(x) for x in p["tintas"]], hh, ww, p["giro"], p["corre"], p["funde"])
    manto = _guardado(("manto", hh, ww, semilla), lambda: np.clip(
        0.955 + 0.03 * _fijo(hh, ww, h / 45, semilla, "rodillo") + 0.02 * _fijo(hh, ww, 1.4, semilla, "poro"), 0, 1))
    adentro = np.s_[margen:margen + hh, margen:margen + ww]
    sale = papel.copy()
    base = papel[adentro] * (1 - manto[..., None]) + fondo * manto[..., None]
    tinta = np.clip(0.93 + 0.03 * _fijo(hh, ww, h / 60, semilla, "negro") + 0.03 * _fijo(hh, ww, 1.4, semilla, "negro-fino"), 0, 1) * negro
    sale[adentro] = base * (1 - tinta[..., None]) + np.array([0.055, 0.05, 0.055], np.float32) * tinta[..., None]
    sale = np.clip(sale, 0, 1).astype(np.float32)
    ctx.estado[clave] = (impresion, hecho[1], ajuste, sale)
    return sale.copy()


def _veta(h: int, w: int, semilla: int) -> np.ndarray:
    """Las líneas largas de la madera que ya no toman tinta."""
    from scipy import ndimage

    r = np.random.default_rng([semilla, A._num("veta")])
    x = ndimage.gaussian_filter(r.standard_normal((h, w)).astype(np.float32), (max(0.5, h / 1100), w / 34))
    x = x / (x.std() + 1e-6)
    y = _fijo(h, w, h / 10, semilla, "veta-grande")
    return np.clip((x + 0.9 * y - 1.7) * 1.3, 0, 1)


# ── El multígrafo ──────────────────────────────────────────────────────────

def _a_maquina(texto: str, h: int, w: int) -> np.ndarray:
    """El pie escrito a máquina sobre el esténcil: cada golpe un poco más arriba, más abajo, más flojo."""
    from PIL import Image, ImageDraw, ImageFont

    def hacer():
        letra = ImageFont.truetype(str(A.RAIZ / "fuentes" / "special-elite" / "SpecialElite-Regular.ttf"), max(9, round(h * 0.036)))
        m = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(m)
        r = np.random.default_rng(A._num(texto))
        paso = d.textlength("m", font=letra) * 0.94
        x = (w - paso * len(texto)) / 2
        for c in texto:
            d.text((x, h * 0.945 + r.normal(0, h * 0.0011)), c, font=letra, fill=int(255 * r.uniform(0.72, 1)), anchor="ls")
            x += paso
        return np.asarray(m, np.float32) / 255
    return _guardado(("maquina", texto, h, w), hacer)


#: Cuánto tarda la hoja nueva en caer sobre la pila, en segundos.
CAE = 0.28


def hojas(hoja: float, t: float) -> tuple[int, float]:
    """Qué hoja está encima a los `t` segundos del principio, y hace cuánto cayó."""
    if hoja <= 0:
        return 0, t
    n = max(0, math.floor(t / hoja + 1e-6))
    return n, t - n * hoja


def multigrafo(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from PIL import Image
    from scipy import ndimage

    h, w = img.shape[:2]
    impresion = _impresion(ctx, p)
    semilla = ctx.semilla * 100 + ctx.paso
    clave = ("multigrafo", ctx.paso)
    tinta = np.array(TINTAS_HOJA[p["tinta"]], np.float32)
    hecho = ctx.estado.get(clave)
    if hecho is None or hecho[0] != impresion:
        chica = _medida(img, 540)
        lum = _en_reposo(ctx, (*clave, "lum"), impresion, chica @ LUMA)
        tonos = _tonos(lum, 0.45, 0.5)
        hc, wc = lum.shape
        # El dibujo: la línea donde algo oscuro toca algo claro, como pasada a mano con el punzón.
        r = np.sqrt(np.clip(lum, 0, 1))
        s = hc / 420
        d = ndimage.gaussian_filter(r, s) - 1.0 * ndimage.gaussian_filter(r, 1.9 * s)
        linea = np.clip((-d - 0.006) / 0.016, 0, 1)
        # El medio tono: rayas finas que engordan con lo oscuro (la aguja que quemaba el esténcil línea por línea).
        yy = np.arange(hc, dtype=np.float32)[:, None]
        raya = np.abs(((yy + 0.6 * _fijo(hc, wc, hc / 9, semilla, "raya")) * 108 / hc) % 1 - 0.5) * 2
        oscuro = np.clip((0.66 - _desenfocar(tonos, hc / 500)) / 0.5, 0, 1)
        tono = np.clip((oscuro * 1.05 - raya) * 2.2 + 0.2, 0, 1) * (oscuro > 0.04)
        cubre = _estirar(np.clip(np.maximum(linea, tono * 0.82), 0, 1).astype(np.float32), h, w)
        hecho = (impresion, np.clip(_desenfocar(cubre, h / 1500) * 1.06, 0, 1))
        ctx.estado[clave] = hecho
    cubre = hecho[1]
    n, hace = hojas(p["hoja"], max(0.0, ctx.t - ctx.inicio))
    quieta = (n, *(round(p[k], 4) for k in ("palida", "torcida", "transparenta"))) if hace >= CAE or not n else None
    if quieta and len(hecho) == 4 and hecho[2] == quieta:
        return hecho[3].copy()
    if p["texto"].strip():
        m = _a_maquina(p["texto"].strip(), h, w)
        banda = _guardado(("banda", h, w), lambda: np.clip((np.arange(h, dtype=np.float32)[:, None] / h - 0.885) / 0.01, 0, 1))
        cubre = cubre * (1 - banda) + np.clip(m * 1.15, 0, 1)
    # El rodillo no entinta parejo: franjas flojas, calvas, la orilla.
    entinta = _guardado(("entinta", h, w, semilla), lambda: np.clip(
        0.80 + 0.10 * _fijo(h, w, h / 5, semilla, "carga") + 0.05 * _fijo(h, w, h / 50, semilla, "calva") + 0.05 * _fijo(h, w, 1.5, semilla, "poro"), 0.1, 1))
    papel = _guardado(("bond", h, w, semilla), lambda: _rgb("#eee5cf") * (
        1 + 0.014 * _fijo(h, w, 1.5, semilla, "fibra") + 0.014 * _fijo(h, w, h / 20, semilla, "pulpa"))[..., None])

    def pagina(j: int) -> np.ndarray:
        # La matriz se gasta: cada hoja sale más pálida que la anterior, hasta que se cambia.
        fuerza = 1 - 0.62 * p["palida"] * ((j % 5) / 4) ** 0.8
        c = cubre * entinta * fuerza
        detras = _desenfocar_a_un_cuarto(cubre[:, ::-1], h / 260) * 0.17 * p["transparenta"]
        c = 1 - (1 - np.clip(c, 0, 1)) * (1 - detras * 0.9)
        return papel * (1 - c[..., None] * (1 - tinta * 0.96))

    def puesta(j: int) -> tuple[float, float, float]:
        r = np.random.default_rng([semilla, A._num("puesta"), j])
        return p["torcida"] * r.uniform(-2.6, 2.6), p["torcida"] * r.normal(0, 0.009) * h, p["torcida"] * r.normal(0, 0.007) * h

    mesa = _guardado(("mesa", h, w, semilla), lambda: np.clip(np.array([0.20, 0.145, 0.10], np.float32) * (
        1 + 0.10 * _veta(h, w, semilla) + 0.06 * _fijo(h, w, h / 6, semilla, "mesa") + 0.03 * _fijo(h, w, 1.4, semilla, "mesa-fina"))[..., None], 0, 1))
    sale = mesa.copy()
    escala = 1 - 0.075 * min(1.0, p["torcida"] * 2)
    cae = 1 - (1 - min(1.0, hace / CAE)) ** 3
    for j, dy in ([(n - 1, 0.0)] if n else []) + [(n, (1 - cae) * 1.05 * h if n else 0.0)]:
        giro, x0, y0 = puesta(j)
        a = math.radians(giro)
        c, s = math.cos(a) / escala, math.sin(a) / escala
        cx, cy = w / 2 + x0, h / 2 + y0 + dy
        afin = (c, s, w / 2 - c * cx - s * cy, -s, c, h / 2 + s * cx - c * cy)
        hoja_ = Image.fromarray(A._ocho_bits(pagina(j)))
        puesta_ = np.asarray(hoja_.transform((w, h), Image.AFFINE, afin, Image.BICUBIC), np.float32) / 255
        forma = np.asarray(Image.new("L", (w, h), 255).transform((w, h), Image.AFFINE, afin, Image.BILINEAR), np.float32) / 255
        sombra = _desenfocar_a_un_cuarto(np.roll(forma, (round(h * 0.006), round(h * 0.004)), (0, 1)), h / 90)
        sale = sale * (1 - 0.5 * sombra[..., None])
        sale = sale * (1 - forma[..., None]) + puesta_ * forma[..., None]
    sale = np.clip(sale, 0, 1).astype(np.float32)
    if quieta:
        ctx.estado[clave] = (impresion, hecho[1], quieta, sale)
        return sale.copy()
    return sale


def _desenfocar_a_un_cuarto(m: np.ndarray, sigma: float) -> np.ndarray:
    h, w = m.shape
    return np.clip(_ampliar(_desenfocar(_medida_plana(m), sigma / 4), h, w), 0, 1)


# ── El papel cortado ───────────────────────────────────────────────────────

def _lab(rgb: np.ndarray) -> np.ndarray:
    """Claridad y color donde una distancia es más o menos lo que ve el ojo (Oklab)."""
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((np.maximum(rgb, 0.04045) + 0.055) / 1.055) ** 2.4)
    lms = np.cbrt(lin @ np.array([[0.4122214708, 0.2119034982, 0.0883024619], [0.5363325363, 0.6806995451, 0.2817188376],
                                  [0.0514459929, 0.1073969566, 0.6299787005]], np.float32))
    return lms @ np.array([[0.2104542553, 1.9779984951, 0.0259040371], [0.7936177850, -2.4285922050, 0.7827717662],
                           [-0.0040720468, 0.4505937099, -0.8086757660]], np.float32)


def recorte(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from scipy import ndimage

    h, w = img.shape[:2]
    impresion = _impresion(ctx, p)
    semilla = ctx.semilla * 100 + ctx.paso
    clave = ("recorte", ctx.paso)
    colores = [_rgb(x) for x in (p["papeles"] or PAPELES)]
    colores.sort(key=lambda c: float(_lab(c)[0]))
    hecho = ctx.estado.get(clave)
    if hecho is None or hecho[0] != impresion:
        chica = _en_reposo(ctx, (*clave, "img"), impresion, _medida(img, 400))
        hc, wc = chica.shape[:2]
        d = p["detalle"]
        lum = chica @ LUMA
        tonos = _tonos(lum, 0.25, 0.6)
        r, eps = round(hc * (0.010 + 0.016 * (1 - d))), 0.008 + 0.03 * (1 - d)
        tonos = _guiado(tonos, tonos, r, eps)
        lab = _lab(chica)
        ab = np.stack([_guiado(tonos, lab[..., k], r, eps) for k in (1, 2)], -1)
        # Los tonos de la escena, repartidos entre el papel más oscuro y el más claro; el color, más vivo que en la foto.
        pal = _lab(np.stack(colores))
        L = pal[0, 0] + (pal[-1, 0] - pal[0, 0]) * np.clip(0.06 + 0.92 * tonos, 0, 1)
        ab = ab * (1 + 1.6 * p["color"])
        dist = np.stack([((L - c[0]) * 1.15) ** 2 + (0.25 + 1.5 * p["color"]) * ((ab - c[1:]) ** 2).sum(-1) for c in pal])
        dist = np.stack([ndimage.gaussian_filter(x, hc * (0.0035 + 0.006 * (1 - d))) for x in dist])
        cual = dist.argmin(0)
        capas = []
        minimo = hc * wc * (0.0005 + 0.0016 * (1 - d))
        for k in range(1, len(colores)):
            m = ~_sin_motas(~_sin_motas(cual >= k, minimo), minimo)
            capas.append(_cortada(m, h, w, 1.1) if m.any() else None)
        hecho = (impresion, _apilar(capas, colores, h, w, p["altura"], semilla))
        ctx.estado[clave] = hecho
    return hecho[1].copy()


def _apilar(capas: list, colores: list[np.ndarray], h: int, w: int, alto: float, semilla: int) -> np.ndarray:
    """Los papeles uno encima de otro, del más oscuro al más claro, cada uno con su sombra sobre los de abajo."""
    fibra = _guardado(("cartulina", h, w, semilla), lambda: 1 + 0.016 * _fijo(h, w, 1.6, semilla, "fibra") + 0.010 * _fijo(h, w, 4.0, semilla, "pulpa"))
    mota = _fijo(h, w, h / 4, semilla, "pliego")
    dy, dx = round(h * (0.002 + 0.010 * alto)), round(h * (0.0015 + 0.007 * alto))
    sale = np.zeros((3, h, w), np.float32)
    queda = np.ones((h, w), np.float32)      # cuánto se ve todavía de lo que está más abajo (se apila desde arriba)
    for k in range(len(colores) - 1, -1, -1):
        m = capas[k - 1] if k else None
        if k and m is None:
            continue
        pliego = np.roll(fibra, (31 * k, 57 * k), (0, 1)) + 0.012 * np.roll(mota, 97 * k, 1)
        ve = queda * pliego if m is None else queda * m * pliego
        for c in range(3):
            sale[c] += colores[k][c] * ve
        if m is None:
            break
        # El canto del papel, que agarra la luz del lado de arriba.
        sale[:, 1:, 1:] += 0.11 * np.maximum(m[1:, 1:] - m[:-1, :-1], 0) * queda[1:, 1:]
        corrida = np.zeros_like(m)
        corrida[dy:, dx:] = m[:h - dy, :w - dx]
        queda = queda * (1 - m) * (1 - (0.30 + 0.25 * alto) * _desenfocar_a_un_cuarto(corrida, h * (0.0025 + 0.010 * alto)))
    return np.clip(sale, 0, 1).transpose(1, 2, 0).astype(np.float32)


# ── El papel picado ────────────────────────────────────────────────────────

#: Los tamaños de sacabocados: el calado no sigue el tono a pulso, elige entre unos pocos.
SACABOCADOS = np.array([0.0, 0.34, 0.50, 0.66, 0.82, 1.0], np.float32)


def picado(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    asp = w / h
    impresion = _impresion(ctx, p)
    semilla = ctx.semilla * 100 + ctx.paso
    clave = ("picado", ctx.paso)
    filas = int(round(p["calado"]))
    columnas = int(math.ceil(filas * asp))
    hecho = ctx.estado.get(clave)
    if hecho is None or hecho[0] != impresion:
        from PIL import Image

        chica = _medida(img, 360)
        lum = _en_reposo(ctx, (*clave, "lum"), impresion, chica @ LUMA)
        tonos = _tonos(lum, 0.4, 0.9)
        grilla = np.asarray(Image.fromarray(tonos.astype(np.float32)).resize((columnas, filas), Image.BOX), np.float32)
        hecho = (impresion, SACABOCADOS[np.clip((grilla - 0.24) / 0.48 * 5.0 + 0.5, 0, 5).astype(int)])
        ctx.estado[clave] = hecho
    tam = hecho[1]
    n = int(round(p["banderas"]))
    papeles = [_rgb(c) for c in (p["papeles"] or BANDERAS)]
    fases = np.random.default_rng([semilla, A._num("viento")]).uniform(0, 2 * np.pi, (n, 4))
    sale = np.empty((h, w, 3), np.float32)
    orillas = [round(w * i / n) for i in range(n + 1)]
    for i, (x0, x1) in enumerate(zip(orillas, orillas[1:])):
        _bandera(sale[:, x0:x1], tam, x0, h, w, papeles[i % len(papeles)], fases[i], p, ctx.t, semilla)
    return np.clip(sale, 0, 1)


def _bandera(sale: np.ndarray, tam: np.ndarray, x0: int, h: int, w: int, papel: np.ndarray, fase, p: dict, t: float, semilla: int) -> None:
    """Una hoja colgada de la cuerda, en su franja del cuadro: se mece más abajo que arriba y lleva su pedazo de imagen."""
    asp, s = w / h, p["viento"]
    an = sale.shape[1]
    ancho, izq = an / h, x0 / h
    filas, columnas = tam.shape
    xx, yy = (z[:, x0:x0 + an] for z in _plano(h, w))
    vuelta = 2 * np.pi

    def liso(hacer) -> np.ndarray:
        """Lo que no tiene detalle (el viento, la luz) se calcula en grueso y se estira."""
        gh, gw = h // 10 + 2, an // 10 + 2
        gy, gx = np.mgrid[0:gh, 0:gw].astype(np.float32)
        return _ampliar(hacer(izq + (gx + 0.5) / gw * ancho, (gy + 0.5) / gh).astype(np.float32), h, an)

    def alto_en(x):
        return 0.028 + 0.016 * np.sin(np.pi * x / asp) + 0.0016 * s * math.sin(vuelta * 0.31 * t)

    def onda(x, y):
        v = np.clip((y - alto_en(x)) / 0.94, 0, 1.2)
        o = np.sin(vuelta * (0.42 * t - 0.55 * v) + fase[0]) + 0.5 * np.sin(vuelta * (0.93 * t - 1.1 * v) + fase[1])
        return s * v ** 1.4 * (0.011 * o + 0.008 * math.sin(vuelta * 0.17 * t))

    def doblez(x, y):
        v = np.clip((y - alto_en(x)) / 0.94, 0, 1.2)
        return np.sin(vuelta * (1.35 * (x - izq) / ancho + 0.35 * v - 0.5 * t) + fase[2]) * (0.25 + v)

    def sol(x, y):
        return np.clip(1 - np.hypot(x - 0.5 * asp, (y - 0.40) * 1.25) / (0.78 * asp), 0, 1)

    cuerda = alto_en(xx)
    dobla = liso(doblez)
    x = xx + liso(onda)
    baja = np.clip(yy - cuerda, 0, 1.2)
    y = yy + s * baja * (0.006 * dobla + 0.005 * math.sin(vuelta * 0.29 * t + fase[1]))
    u = (x - izq) / ancho
    v = (y - cuerda) / 0.94
    # La hoja: su orilla de los lados, el dobladillo de la cuerda, las ondas de abajo.
    borde = 0.016 / ancho
    ondas = max(4, round(ancho * 13))
    uo = np.clip((u - borde) / (1 - 2 * borde), 0, 1) * ondas
    fondo = 0.985 - 0.030 * np.abs(np.sin(np.pi * uo))
    lados = np.minimum(u - borde, 1 - borde - u) * ancho
    hoja_ = np.clip(lados * h + 0.5, 0, 1) * np.clip((fondo - v) * 0.94 * h + 0.5, 0, 1) * np.clip(v * 0.94 * h + 0.5, 0, 1)
    # El calado: pétalos que miran al centro de su flor, uno por casilla.
    cx, cy = x * filas, y * filas
    jx, jy = np.floor(cx), np.floor(cy)
    dx, dy = cx - jx - 0.5, cy - jy - 0.5
    kx, ky = np.clip(jx, 0, columnas - 1).astype(np.int32), np.clip(jy, 0, filas - 1).astype(np.int32)
    r = tam[ky, kx]
    par = 1.0 - 2.0 * ((kx + ky) & 1).astype(np.float32)
    largo, traves = (dx + par * dy) * 0.7071, np.abs(dx - par * dy) * 0.7071
    L2 = (0.64 * r) ** 2 + 1e-6
    hueco = np.clip((0.40 * r * (1 - largo * largo / L2) - traves) * h / filas + 0.5, 0, 1) * (largo * largo < L2)
    hueco = hueco * np.clip(np.minimum(np.minimum(lados, (fondo - 0.045 - v) * 0.94), (v - 0.035) * 0.94) * h, 0, 1)
    # El remate: un agujero en cada onda.
    ax, ay = (uo - np.floor(uo) - 0.5) * ancho / ondas, (v - 0.945) * 0.94
    hueco = np.maximum(hueco, np.clip((0.0085 - np.sqrt(ax * ax + ay * ay)) * h + 0.5, 0, 1))
    luz, sol_ = p["luz"], liso(sol)
    seda = _guardado(("seda", h, w, semilla), lambda: 0.022 * _fijo(h, w, 1.5, semilla, "seda") + 0.02 * _fijo(h, w, h / 9, semilla, "arruga"))
    # La luz que deja pasar el papel de seda: más viva cerca del sol, más llena de color en el doblez.
    claro = np.clip((0.66 + 0.16 * luz + 0.42 * luz * sol_) * (1 + 0.17 * s * dobla + seda[:, x0:x0 + an]), 0.1, 1.5)
    tapa = hoja_ * (1 - hueco)
    hilo = np.clip((0.0032 - np.abs(yy - cuerda)) * h + 0.5, 0, 1)
    for c, (cielo, orilla, cuerda_) in enumerate(zip((1.0, 0.975, 0.90), (0.95, 0.85, 0.66), (0.16, 0.11, 0.08))):
        detras = (orilla + (cielo - orilla) * np.minimum(1, 1.6 * sol_)) * (0.78 + 0.30 * luz)
        z = detras + (papel[c] * claro - detras) * tapa
        sale[..., c] = z + (cuerda_ - z) * hilo


APARATOS = {"estencil": estencil, "afiche": afiche, "multigrafo": multigrafo, "recorte": recorte, "picado": picado}
