"""El color hecho a mano y el de las féculas: la foto coloreada y el autocromo (dos aparatos de imagen de la mesa).

Miguel, el 2026-12-14: «sacar más filtros y formas de editar y modificar video». Es la otra mitad de K13 y el K15 de
PROPUESTAS.md.

- **`coloreada`**: la copia en blanco y negro pintada con anilinas y un algodón. Pocos frascos: cada cosa toma el más
  parecido a su color, parejo, y lo que casi no tiene color queda en gris. El color se sale (`salida`), el algodón deja
  su pasada, y la piel lleva un poco de carmín donde ya era más roja: labios y cachetes (`rubor`). Con `marco: album`, la
  copia de borde ondulado en la hoja negra, con sus esquineros.
- **`autocromo`**: la placa de color de 1907: granos de almidón teñidos de naranja, verde y violeta, con negro de humo
  entre medio. Cada grano deja pasar su color dos veces, al tomar la foto y al mirarla: de lejos los tres se suman, de
  cerca se ven. Al azar, los del mismo color se juntan en grumos. `grano`: cuánto se ven; `fecula`: de qué tamaño;
  `exposicion`: lo que se mueve se borra; `placa`: las manchas, las motas y la cinta del vidrio.

Los granos y las pinceladas no se mueven de un cuadro a otro: son la placa y el papel. `cuadros`: cuántas fotos por
segundo. Los colores y las proporciones son [sin verificar]: puntos de partida mirados en las hojas.
"""

from __future__ import annotations

import math

import numpy as np

from . import analogo as A
from .osciladores import _plano
from .pelicula import _ampliar, _desenfocar
from .popular import CUADROS, LUMA, _cuadros_de_memoria, _en_reposo, _extremos, _fijo, _guardado, _guiado, _impresion, _lab, _medida

POR_DEFECTO = {
    "coloreada": {"anilina": 0.8, "salida": 0.5, "rubor": 0.5, "vieja": 0.5, "marco": "album", "cuadros": 10},
    "autocromo": {"grano": 0.5, "fecula": 0.4, "color": 0.6, "luz": 0.5, "exposicion": 0.4, "placa": 0.5, "cuadros": 12},
}
RANGOS = {
    "coloreada": {"anilina": (0, 1), "salida": (0, 1), "rubor": (0, 1), "vieja": (0, 1), "marco": ("album", "ninguno"), "cuadros": CUADROS},
    "autocromo": {"grano": (0, 1), "fecula": (0, 1), "color": (0, 1), "luz": (0, 1), "exposicion": (0, 1), "placa": (0, 1), "cuadros": CUADROS},
}
CONSEJO = {n: f"sube los `cuadros` de {n}" for n in POR_DEFECTO}

#: Los frasquitos de anilina: el ángulo del color que les toca (en Oklab, en grados), cuánto abarca y lo que dejan pasar.
FRASCOS = [(18, 11, (0.94, 0.38, 0.34)), (50, 19, (1.00, 0.72, 0.56)), (92, 15, (0.98, 0.82, 0.42)), (138, 17, (0.62, 0.78, 0.44)),
           (225, 16, (0.50, 0.76, 0.92)), (262, 16, (0.46, 0.64, 0.95)), (318, 18, (0.84, 0.62, 0.84))]
CARMIN = (0.98, 0.50, 0.46)


def errores(nombre: str, a: dict) -> list[str]:
    return []


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    n = 0
    for i, (nombre, p) in enumerate(pasos):
        if nombre in APARATOS and (solo is None or i == solo):
            n = max(n, _cuadros_de_memoria(p, fps))
    return n


# ── La foto coloreada a mano ───────────────────────────────────────────────

def _anilinas(chica: np.ndarray, rubor: float) -> tuple[np.ndarray, np.ndarray]:
    """Con qué frasco se pinta cada lugar (lo que deja pasar la anilina) y cuánta lleva. Pocos colores, parejos: el que
    pinta no copia el color, elige el frasco más parecido."""
    from scipy import ndimage

    hc = chica.shape[0]
    lab = _lab(chica)
    # El que pinta no le cree a la luz: del tinte que cubre la escena entera se descuenta un poco. Más sería peor: donde
    # manda un cielo, lo gris se volvería rojo.
    velo = np.median(lab[::3, ::3, 1:], axis=(0, 1))
    lab[..., 1:] -= velo * min(0.5, 0.010 / (float(np.hypot(*velo)) + 1e-6))
    r = max(2, round(hc * 0.035))
    a, b = (_guiado(lab[..., 0], lab[..., k], r, 0.004) for k in (1, 2))
    croma = np.hypot(a, b)
    angulo = np.degrees(np.arctan2(b, a)) % 360
    pesos = []
    for donde, abarca, _ in FRASCOS:
        d = np.abs((angulo - donde + 180) % 360 - 180)
        pesos.append(np.exp(-(d / abarca) ** 2) + 1e-5)
    pesos = np.stack(pesos, -1)
    pesos = pesos / pesos.sum(-1, keepdims=True)
    tinta = pesos @ np.array([c for *_, c in FRASCOS], np.float32)
    cuanta = np.clip((croma - 0.012) / 0.045, 0, 1)
    cuanta = cuanta * cuanta * (3 - 2 * cuanta)
    if rubor:   # los labios y los cachetes: donde la piel es más roja que la piel de al lado
        piel = (pesos[..., 1] + 0.5 * pesos[..., 0]) * cuanta
        fino = ndimage.gaussian_filter(lab[..., 1], hc / 240)
        mas = np.clip((fino - ndimage.gaussian_filter(lab[..., 1], hc / 14)) / 0.020 - 0.45, 0, 1)
        rojo = (np.clip(piel * 1.3, 0, 1) * mas * rubor)[..., None]
        tinta = tinta * (1 - rojo) + np.array(CARMIN, np.float32) * rojo
    return tinta.astype(np.float32), cuanta.astype(np.float32)


def coloreada(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    from scipy import ndimage

    h, w = img.shape[:2]
    impresion = _impresion(ctx, p)
    semilla = ctx.semilla * 100 + ctx.paso
    clave = ("coloreada", ctx.paso)
    hecho = ctx.estado.get(clave)
    if hecho is not None and hecho[0] == impresion:
        return hecho[1].copy()
    album = p["marco"] == "album"
    vieja = p["vieja"]
    chica = _en_reposo(ctx, (*clave, "img"), impresion, _medida(img, 240))
    hc = chica.shape[0]
    tinta, cuanta = _anilinas(chica, p["rubor"])
    # Se sale: la mancha es más ancha que la cosa y cae un poco corrida.
    s = p["salida"]
    cuanta = _desenfocar(ndimage.maximum_filter(cuanta, 1 + 2 * round(s * hc / 120)), hc * (0.003 + 0.011 * s))
    tinta = _desenfocar(tinta, hc * (0.003 + 0.008 * s))
    corre = (round(0.010 * s * hc), round(0.008 * s * hc))
    cuanta, tinta = (np.roll(np.pad(z, [(8, 8), (8, 8)] + [(0, 0)] * (z.ndim - 2), mode="edge"), corre, (0, 1))[8:-8, 8:-8] for z in (cuanta, tinta))
    # La pincelada: el algodón pasa en diagonal y deja más tinta donde se levanta.
    def mano():
        n = np.random.default_rng([semilla, A._num("algodon")]).standard_normal((h // 3 + 2, w // 3 + 2)).astype(np.float32)
        n = ndimage.rotate(ndimage.gaussian_filter(np.pad(n, w // 8), (h / 330, h / 60)), 24, reshape=False, order=1)
        n = n[w // 8:-(w // 8), w // 8:-(w // 8)]
        n = _ampliar(n / (n.std() + 1e-6), h, w)
        return 0.45 * n + 0.75 * _fijo(h, w, h / 16, semilla, "charco")
    algodon = _guardado(("algodon", h, w, semilla), mano)
    cuanta = np.clip(_ampliar(cuanta, h, w) * (0.92 + 0.12 * algodon) * p["anilina"], 0, 1)
    # La foto: el blanco y negro de una copia de papel, con su crema y su negro tibio.
    lum = img @ LUMA
    a, b = _extremos(chica @ LUMA, 1, 0.25)
    lum = np.clip((lum - a) / (b - a), 0, 1) ** 0.86
    lum = lum * lum * (3 - 2 * lum) * 0.45 + lum * 0.55
    lum = lum + 0.012 * _fijo(h, w, 1.6, semilla, "plata")
    lum = 0.075 + 0.05 * vieja + lum * (0.865 - 0.06 * vieja)
    papel = np.array([1.0, 0.972 - 0.022 * vieja, 0.915 - 0.075 * vieja], np.float32)
    sale = np.empty((h, w, 3), np.float32)
    for c in range(3):
        t = _ampliar(tinta[..., c], h, w)
        gris = lum * papel[c]
        sale[..., c] = gris * (1 - cuanta * (1 - np.clip(t, 0, 1))) + 0.05 * cuanta * t * (1 - lum)
    if album:
        sale = _en_el_album(sale, round(vieja, 1), semilla)
    sale = np.clip(sale, 0, 1).astype(np.float32)
    ctx.estado[clave] = (impresion, sale)
    return sale.copy()


def _en_el_album(foto: np.ndarray, vieja: float, semilla: int) -> np.ndarray:
    """La copia de borde ondulado pegada en la hoja negra del álbum, con sus cuatro esquineros."""
    h, w = foto.shape[:2]

    def hacer():
        xx, yy = _plano(h, w)
        asp = w / h
        ex, ey, orla = 0.052, 0.045, 0.030
        # El borde de la copia: festón irregular, como cortado con la guillotina de ondas.
        ond = 0.0028 * np.sin(2 * np.pi * xx * 27) + 0.0010 * _fijo(h, w, h / 40, semilla, "orla")
        ond2 = 0.0028 * np.sin(2 * np.pi * yy * 27) + 0.0010 * _fijo(h, w, h / 40, semilla, "orla")
        d = np.minimum(np.minimum(xx - ex, asp - ex - xx) + ond2, np.minimum(yy - ey, 1 - ey - yy) + ond)
        copia = np.clip(d * h + 0.5, 0, 1)
        di = np.minimum(np.minimum(xx - ex, asp - ex - xx), np.minimum(yy - ey, 1 - ey - yy)) - orla
        ventana = np.clip(di * h + 0.5, 0, 1)
        sombra = np.clip(_desenfocar(np.roll(copia, (round(h * 0.006), round(h * 0.004)), (0, 1)), h / 110), 0, 1)
        hoja = np.array([0.115, 0.105, 0.10], np.float32) * (1 + 0.10 * _fijo(h, w, 1.6, semilla, "hoja") + 0.06 * _fijo(h, w, h / 8, semilla, "hoja-g"))[..., None]
        hoja = hoja * (1 - 0.55 * sombra[..., None])
        blanco = np.array([0.93, 0.905 - 0.015 * vieja, 0.84 - 0.05 * vieja], np.float32) * (1 + 0.010 * _fijo(h, w, 1.6, semilla, "baritado"))[..., None]
        # Los esquineros: triángulos de papel negro, apenas más claros que la hoja.
        lado = 0.088
        esquina = np.zeros((h, w), np.float32)
        for sx in (xx - ex, asp - ex - xx):
            for sy in (yy - ey, 1 - ey - yy):
                dd = np.minimum(np.minimum(sx + 0.010, sy + 0.010), (lado - sx - sy) * 0.7071)
                esquina = np.maximum(esquina, np.clip(dd * h + 0.5, 0, 1))
        somb_e = np.clip(_desenfocar(esquina, h / 260), 0, 1)
        return copia[..., None], ventana[..., None], hoja, blanco, esquina[..., None], somb_e[..., None]

    copia, ventana, hoja, blanco, esquina, sombra = _guardado(("album", h, w, semilla, vieja), hacer)
    sale = hoja * (1 - copia) + (blanco * (1 - ventana) + foto * ventana) * copia
    sale = sale * (1 - 0.35 * sombra * (1 - esquina))
    return sale * (1 - esquina) + np.array([0.175, 0.16, 0.15], np.float32) * esquina


# ── El autocromo ───────────────────────────────────────────────────────────

#: Lo que deja pasar cada fécula teñida: naranja, verde y violeta.
FECULAS = np.array([[0.98, 0.46, 0.17], [0.40, 0.82, 0.30], [0.38, 0.30, 0.95]], np.float32)


def _mosaico(h: int, w: int, tam: float, semilla: int) -> tuple[np.ndarray, np.ndarray]:
    """Los granos de la placa: qué fécula le tocó a cada punto y cuánto negro de humo hay (entre grano y grano). Al azar:
    por eso los del mismo color se juntan en grumos."""
    def hacer():
        # Un grano por casilla, corrido al azar: cada pixel busca los dos más cercanos entre los de las casillas vecinas.
        r = np.random.default_rng([semilla, A._num("feculas")])
        gh, gw = int(math.ceil(h / tam)) + 2, int(math.ceil(w / tam)) + 2
        py, px = r.random((2, gh, gw), dtype=np.float32)
        cual = r.integers(0, 3, (gh, gw), dtype=np.int8)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / tam + 1
        iy, ix = yy.astype(np.int32), xx.astype(np.int32)
        fy, fx = yy - iy, xx - ix
        d1, d2 = np.full((h, w), 9.0, np.float32), np.full((h, w), 9.0, np.float32)
        quien = np.zeros((h, w), np.int8)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                jy, jx = np.clip(iy + a, 0, gh - 1), np.clip(ix + b, 0, gw - 1)
                d = np.sqrt((py[jy, jx] + a - fy) ** 2 + (px[jy, jx] + b - fx) ** 2)
                gana = d < d1
                d2 = np.where(gana, d1, np.minimum(d2, d))
                quien = np.where(gana, cual[jy, jx], quien)
                d1 = np.where(gana, d, d1)
        return quien.astype(np.int64), np.clip(1 - (d2 - d1) / 0.34, 0, 1).astype(np.float32)
    return _guardado(("mosaico", h, w, round(tam, 2), semilla), hacer)


def autocromo(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    impresion = _impresion(ctx, p)
    semilla = ctx.semilla * 100 + ctx.paso
    clave = ("autocromo", ctx.paso)
    hecho = ctx.estado.get(clave)
    if hecho is None or hecho[0] != impresion:
        # La exposición larga: lo que se mueve se borra un poco.
        larga = _en_reposo(ctx, (*clave, "img"), impresion, _desenfocar(img, h / 900))
        e = 0.75 * p["exposicion"]
        hecho = (impresion, img * (1 - e) + larga * e)
        ctx.estado[clave] = hecho
    x = hecho[1]
    tam = (1.9 + 2.4 * p["fecula"]) * h / 720
    cual, negro = _mosaico(h, w, tam, semilla)
    # Detrás de cada grano la emulsión vio la escena por el filtro de ese grano, y se mira por el mismo filtro.
    filtro = FECULAS ** 0.95
    ve = FECULAS ** 1.5
    ve = ve / ve.sum(1, keepdims=True)
    # Sumar tres colores lava: lo que la placa devuelve se compensa antes, en lo que ve (`color`).
    gris = (x @ LUMA)[..., None]
    x = np.maximum(gris + (x - gris) * (0.6 + 2.9 * p["color"]), 0)
    # Las sombras se abren un poco: la placa era oscura, pero una cara en la penumbra tiene que quedar.
    pasa = (np.clip(x, 0, 1) ** 0.95) @ ve.T
    pasa = (0.03 + 0.97 * pasa) ** 0.86 * (1.1 + 0.6 * p["luz"])
    vidrios = filtro * (np.array([1.0, 0.94, 0.87], np.float32) / filtro.mean(0))
    # De lejos los tres colores se suman en el ojo; de cerca se ve cada grano. Esto es la distancia del medio.
    lejos = pasa @ (vidrios / 3)
    cerca = vidrios[cual] * np.take_along_axis(pasa, cual[..., None], 2) * (1.12 - 0.75 * negro)[..., None]
    k = 0.12 + 0.50 * p["grano"]
    sale = lejos + (cerca - lejos) * k
    placa = round(p["placa"], 1)
    sale = sale * _guardado(("vidrio", h, w, semilla, placa), lambda: _vidrio(h, w, placa, semilla))
    return np.clip(sale, 0, 1).astype(np.float32)


def _vidrio(h: int, w: int, placa: float, semilla: int) -> np.ndarray:
    """La placa a contraluz: la luz que cae hacia el borde, las manchas de la gelatina que se levantó y la cinta negra."""
    xx, yy = _plano(h, w)
    asp = w / h
    r = np.hypot((xx - 0.5 * asp) / asp, yy - 0.5) * 2
    luz = (1 - 0.40 * np.clip(r - 0.25, 0, 1) ** 1.6)[..., None] * np.array([1.0, 0.985, 0.95], np.float32)
    borde = np.minimum(np.minimum(xx, asp - xx), np.minimum(yy, 1 - yy))
    mancha = _fijo(h, w, h / 7, semilla, "gelatina") + 0.5 * _fijo(h, w, h / 28, semilla, "gelatina-fina")
    dano = np.clip((0.045 * placa + 0.030 * mancha * placa - borde) / 0.045, 0, 1) ** 1.5
    luz = luz * (1 - dano[..., None] * np.array([0.50, 0.12, 0.34], np.float32))        # verde donde entró la humedad
    cinta = np.clip((borde - 0.020 - 0.0012 * _fijo(h, w, h / 60, semilla, "cinta")) * h / 1.5, 0, 1) if placa else 1.0
    rng = np.random.default_rng([semilla, A._num("motas")])
    for _ in range(round(26 * placa)):                                                  # las motas sin emulsión
        cy, cx, rr = rng.random() * h, rng.random() * w, rng.uniform(0.7, 2.3) * h / 720
        a, b = slice(max(0, int(cy - 4 * rr)), int(cy + 4 * rr) + 1), slice(max(0, int(cx - 4 * rr)), int(cx + 4 * rr) + 1)
        gy, gx = np.mgrid[a, b]
        luz[a, b] *= (1 - 0.85 * np.clip(rr - np.hypot(gy - cy, gx - cx) + 0.5, 0, 1))[: luz[a, b].shape[0], : luz[a, b].shape[1], None]
    return (luz * (cinta[..., None] if placa else 1.0)).astype(np.float32)


APARATOS = {"coloreada": coloreada, "autocromo": autocromo}
