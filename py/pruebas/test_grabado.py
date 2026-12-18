"""Pruebas del grabado (`grabado.py`): que las líneas no tiemblen, que cubran lo que dice el tono, que los pedazos se
cosan sin marca, y que la plancha que se talla suene donde se ve.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import grabado as G  # noqa: E402
from montaje import ruidos as R  # noqa: E402

SR = 48000
FPS = 24.0


def imagen(alto: int = 180, ancho: int = 270) -> np.ndarray:
    """Una bola con luz de un lado sobre un fondo que se oscurece: formas y tonos, sin ruido."""
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    x, y = (xx - 0.42 * ancho) / (0.3 * alto), (yy - 0.5 * alto) / (0.3 * alto)
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    luz = np.where(x * x + y * y < 1, 0.12 + 0.8 * np.clip(-0.5 * x - 0.4 * y + 0.75 * z, 0, 1), 0.75 - 0.5 * xx / ancho)
    return np.repeat(luz[..., None], 3, axis=-1).astype(np.float32)


def perillas(**p) -> dict:
    return {**G.POR_DEFECTO["grabado"], "lineas": 45, **p}


def correr(cuadros, p: dict, desde: int = 0, hasta: int | None = None) -> list[np.ndarray]:
    """El aparato solo, cuadro a cuadro, con su memoria."""
    ctx = A.Contexto(1, FPS, *cuadros[0].shape[:2])
    sale = []
    for k in range(desde, hasta if hasta is not None else len(cuadros)):
        ctx.k, ctx.t = k, k / FPS
        sale.append(G.grabado(cuadros[k], p, ctx))
    return sale


def con_grano(img: np.ndarray, n: int, desvio: float = 0.02) -> list[np.ndarray]:
    r = np.random.default_rng(3)
    return [np.clip(img + desvio * r.standard_normal(img.shape[:2])[..., None], 0, 1).astype(np.float32) for _ in range(n)]


def saltan(a: np.ndarray, b: np.ndarray) -> float:
    """Qué parte de los pixeles pasa de papel a tinta, o al revés."""
    return float((np.abs(a - b).mean(-1) > 0.45).mean())


# ── Que no tiemble ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("tecnica", G.TECNICAS)
def test_con_la_imagen_quieta_las_lineas_no_se_mueven(tecnica):
    """Una foto con grano nuevo en cada cuadro: entre una plancha y la siguiente casi nada cambia de papel a tinta."""
    p = perillas(tecnica=tecnica, planchas=0)
    sale = correr(con_grano(imagen(), 12), p)
    assert np.mean([saltan(a, b) for a, b in zip(sale[7:], sale[8:])]) < 0.01


def test_la_memoria_apaga_el_grano():
    cuadros = con_grano(imagen(), 12)
    cambio = {}
    for memoria in (0.0, 0.25):
        sale = correr(cuadros, perillas(memoria=memoria, planchas=0))
        cambio[memoria] = np.mean([np.abs(a - b).mean() for a, b in zip(sale[7:], sale[8:])])
    assert cambio[0.25] < 0.7 * cambio[0.0]


def test_lo_que_cambia_en_una_esquina_no_corre_las_lineas_de_la_otra():
    """El ancla: sin ella, la ecuación reparte el cambio por todo el cuadro y la plancha entera se corre."""
    a = np.full((360, 540), 0.5, np.float32)
    b = a.copy()
    b[20:100, 20:100] = 1.0
    p = perillas()
    lejos = (slice(260, 360), slice(400, 540))
    u0, u1 = (G._doblez(x, p, 8.0, -8.0)[0] for x in (a, b))
    assert np.abs(u1 - u0)[20:100, 20:100].max() > 0.3          # ahí sí se dobla
    assert np.abs(u1 - u0)[lejos].max() < 0.05                  # lejos, ni una vigésima de línea


def test_lo_que_se_mueve_no_deja_estela():
    fondo, barra = np.full((90, 120), 0.8, np.float32), np.full((90, 120), 0.8, np.float32)
    barra[:, 40:60] = 0.1
    t = G._promediar([barra, barra, barra, fondo])
    assert np.abs(t - fondo).max() < 0.01


def test_un_corte_vacia_la_memoria():
    e: dict = {}
    for k in range(5):
        G._recordar(np.full((40, 60), 0.2, np.float32), 6, e, k)
    assert len(G._recordar(np.full((40, 60), 0.9, np.float32), 6, e, 5)) == 1


def test_una_plancha_dura_lo_que_dice():
    cuadros = con_grano(imagen(), 10, 0.05)
    sale = correr(cuadros, perillas(planchas=8))                # a 24 por segundo: tres cuadros cada una
    assert np.array_equal(sale[3], sale[4]) and np.array_equal(sale[4], sale[5])
    assert not np.array_equal(sale[5], sale[6])


@pytest.mark.parametrize("p", [{"planchas": 8}, {"planchas": 0, "tecnica": "madera"}, {"planchas": 5, "tecnica": "picado"},
                               {"planchas": 12, "tallar": 0.5, "cada": 1.0, "margen": 0.05}])
def test_los_pedazos_se_cosen_sin_marca(p):
    """Procesar desde el principio o desde la mitad (calentando lo que dice `calentar`) da lo mismo."""
    cadena = [{"aparato": "grabado", "lineas": 40, **p}]
    pasos, captura, semilla = A.preparar(cadena)
    r = np.random.default_rng(5)
    base = imagen(120, 180)
    cuadros = [A._ocho_bits(np.roll(base, 2 * k, 1) + 0.03 * r.standard_normal((120, 180, 1))) for k in range(40)]
    cal = A.calentar(pasos, FPS)

    def tramo(desde, a, b):
        ctx = A.Contexto(semilla, FPS, 120, 180)
        sale = []
        for k in range(desde, b):
            ctx.k, ctx.t = k, k / FPS
            x = A.procesar_cuadro(cuadros[k], pasos, captura, ctx)
            if k >= a:
                sale.append(x)
        return np.stack(sale)

    for a in (25, 31):
        assert np.array_equal(tramo(0, a, a + 6), tramo(a - cal, a, a + 6))


# ── Que cubra lo que dice el tono ──────────────────────────────────────────

def test_las_tallas_cruzadas_cubren_lo_que_dice_el_tono():
    h, w, paso = 240, 360, 9.0
    cero = np.zeros((1, 1), np.float32)
    for tono in (0.12, 0.3, 0.55, 0.8):
        papel = np.ones((h, w), np.float32)
        for parte, giro in zip(G._repartir(np.full((h, w), tono, np.float32), 0.6), (0.0, 52.0, -47.0)):
            papel *= 1 - G._talla(parte, G._rejilla(h, w, paso, giro, 1.0, 1), (cero, cero, cero), paso, 6.0)
        assert abs(1 - papel.mean() - tono) < 0.05, tono


def test_los_golpes_cubren_lo_que_dice_el_tono_y_no_dejan_claros():
    from scipy.spatial import cKDTree

    g = G._golpes(240, 360, 8.0, 1)
    cubre, cantidad = G._escala_de_puntos(g, 8.0, 1)
    for tono in (0.1, 0.35, 0.7):
        x = np.full((240, 360), np.interp(tono, cubre, cantidad), np.float32)
        assert abs(G._puntos(x, g, 8.0).mean() - tono) < 0.04, tono
    lugares, turno = G._lugares(1)
    r = np.random.default_rng(0).random((20000, 2))
    for q in (0.1, 0.5, 1.0):                                   # con pocos o con todos, repartidos
        puntos = lugares[turno < q]
        hueco = cKDTree(puntos, boxsize=1.0).query(r)[0].max() * np.sqrt(len(puntos))
        assert hueco < 1.25, (q, hueco)


def test_la_linea_engorda_con_la_sombra_y_sigue_la_forma():
    img = imagen()
    recta, forma = (correr([img], perillas(guia=g, planchas=0, contorno=0, cruzado=0))[0] for g in ("recta", "forma"))
    assert np.abs(recta - forma).mean() > 0.05                  # la bola dobla las líneas
    sombra, luz = forma[110:130, 135:150].mean(), forma[60:80, 85:100].mean()
    assert sombra < 0.6 * luz


# ── Las técnicas ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("tecnica", G.TECNICAS)
@pytest.mark.parametrize("dibuja", ("sombra", "luz"))
def test_cada_tecnica_deja_dos_tintas(tecnica, dibuja):
    img = imagen()
    tintas = ["#f3ead4", "#07090d"] if dibuja == "sombra" else ["#07090d", "#e6b43c"]
    sale = correr([img], perillas(tecnica=tecnica, dibuja=dibuja, tintas=tintas, papel=0.0))[0]
    assert sale.shape == img.shape and sale.dtype == np.float32 and 0 <= sale.min() and sale.max() <= 1
    papel, tinta = G._rgb(tintas[0]), G._rgb(tintas[1])
    cerca = np.minimum(np.abs(sale - papel).max(-1), np.abs(sale - tinta).max(-1)) < 0.16
    assert cerca.mean() > 0.6                                   # papel o tinta, no grises
    # Lo claro de la imagen sigue siendo lo claro de la estampa.
    assert sale[60:80, 85:100].mean() > sale[110:130, 135:150].mean()


def test_la_tercera_tinta_es_la_plancha_del_tono():
    tintas = ["#f3ead4", "#07090d", "#c36712"]
    sale = correr([imagen()], perillas(tecnica="madera", tintas=tintas, papel=0.0))[0]
    ocre = np.abs(sale - G._rgb(tintas[2])).max(-1) < 0.06
    assert 0.1 < ocre.mean() < 0.8


def test_el_margen_deja_papel_alrededor():
    sale = correr([imagen() * 0.2], perillas(margen=0.1, papel=0.0))[0]
    assert np.abs(sale[2:8, 20:-20] - G._rgb(G.HUESO)).max() < 0.02


def test_el_margen_se_puede_mover():
    """Con una clavija en el margen, la memoria trae cuadros de otra medida."""
    ctx = A.Contexto(1, FPS, 180, 270)
    for k in range(8):
        ctx.k, ctx.t = k, k / FPS
        sale = G.grabado(imagen(), perillas(margen=0.04 + 0.01 * k), ctx)
    assert sale.shape == (180, 270, 3) and np.isfinite(sale).all()


def test_lo_que_no_se_puede():
    assert A.errores([{"aparato": "grabado"}]) == []
    assert A.errores([{"aparato": "grabado", "tintas": ["#f3ead4"]}])
    assert A.errores([{"aparato": "grabado", "tallar": 5, "cada": 3}])
    assert A.errores([{"aparato": "grabado", "tecnica": "litografia"}])


# ── La plancha que se talla ────────────────────────────────────────────────

def test_la_plancha_empieza_en_papel_y_termina_entera():
    img = imagen()
    p = perillas(tallar=2.0, cada=4.0, planchas=0)
    tinta = [1 - x.mean() for x in correr([img] * 60, p)]
    entera = correr([img], perillas(planchas=0))[0]
    limpio = 1 - correr([np.ones_like(img)], perillas(planchas=0))[0].mean()
    assert tinta[0] - limpio < 0.1 * (1 - entera.mean() - limpio)
    assert all(b >= a - 0.01 for a, b in zip(tinta, tinta[1:]))          # la tinta sólo suma
    ctx = A.Contexto(1, FPS, *img.shape[:2])
    ctx.k, ctx.t = 60, 2.5
    assert np.array_equal(G.grabado(img, p, ctx), entera)


def test_el_buril_suena_mientras_se_talla_y_calla_despues():
    r = np.random.default_rng(1)
    x = (0.1 * r.standard_normal((10 * SR, 2))).astype(np.float32)
    for tecnica in G.TECNICAS:
        p = perillas(tecnica=tecnica, tallar=2.0, cada=5.0, sonido="buril", _paso=0)
        d = np.abs(R.grabado(x, p, 1, 0.0, SR, 0) - x).max(1)
        for j in (0, 1):
            talla, prensa, quieta = (d[int((5 * j + a) * SR):int((5 * j + b) * SR)] for a, b in ((0.1, 1.9), (2.0, 2.1), (2.6, 4.9)))
            assert talla.max() > 0.005 and prensa.max() > 0.005, (tecnica, j)
            assert quieta.max() < 1e-6, (tecnica, j)
        assert all(G.avance(t, p) is not None for t, _, _ in R.trazos_en(p, 100, 0.0, 10.0))
    callado = perillas(tallar=0.0, sonido="buril", _paso=0)
    assert np.array_equal(R.grabado(x, callado, 1, 0.0, SR, 0), x)


# ── Los rasgos: una cara en penumbra ───────────────────────────────────────

CARA = (slice(60, 200), slice(120, 240))


def penumbra(alto: int = 360, ancho: int = 540) -> np.ndarray:
    """Una cara de piel oscura en un cuarto oscuro, con los ojos y la boca un poco más oscuros que la piel, y una ventana y
    una camisa claras que se llevan casi todos los tonos."""
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)

    def bulto(y, x, ry, rx):
        return np.clip(1.6 - 1.6 * np.hypot((yy - y) / ry, (xx - x) / rx), 0, 1)

    img = np.full((alto, ancho), 0.05, np.float32)
    img += 0.11 * bulto(130, 180, 72, 54)
    for x in (160, 202):
        img -= 0.05 * bulto(112, x, 7, 13)                          # los ojos
    img += 0.05 * bulto(130, 181, 8, 6)                             # la punta de la nariz
    img -= 0.05 * bulto(142, 181, 5, 15)
    img += 0.10 * bulto(162, 181, 6, 22)                            # los dientes
    img = np.maximum(img, 0.75 * bulto(330, 180, 130, 150))         # la camisa
    img[30:150, 380:500] = 0.85                                     # la ventana
    return np.repeat(np.clip(img, 0, 1)[..., None], 3, axis=-1)


def estructura(img: np.ndarray, estampa: np.ndarray, donde=CARA) -> float:
    """Cuánto de los ojos, la nariz y la boca queda en la estampa: la correlación, por ventanas, en la banda de los rasgos."""
    from scipy.ndimage import gaussian_filter as g

    a, b = np.log(img.mean(-1)[donde] + 0.03), estampa.mean(-1)[donde]
    a, b = (g(x, 3.0) - g(x, 10.0) for x in (a, b))
    m = [g(x, 12.0) for x in (a, b, a * a, b * b, a * b)]
    return float(((m[4] - m[0] * m[1] + 1e-5) / (np.sqrt(np.maximum((m[2] - m[0] ** 2) * (m[3] - m[1] ** 2), 0)) + 1e-5)).mean())


@pytest.mark.parametrize("tecnica,lineas,gana", (("cobre", 60, 0.012), ("madera", 34, 0.04), ("acido", 55, 0.02), ("picado", 60, 0.02)))
def test_los_rasgos_de_una_cara_en_penumbra_no_se_pierden(tecnica, lineas, gana):
    """Con líneas gruesas para el tamaño de la cara, la perilla deja más de los ojos, la nariz y la boca."""
    img = penumbra()
    sin, con = (estructura(img, correr([img], perillas(tecnica=tecnica, lineas=lineas, rasgos=r, planchas=0))[0]) for r in (0.0, 1.0))
    assert con > sin + gana, (sin, con)


def test_los_rasgos_no_inventan_grano_ni_tocan_lo_que_ya_se_ve():
    """En lo liso y donde el tono ya tiene contraste, la perilla no hace nada; sin ella, el dibujo es el tono solo."""
    r = np.random.default_rng(2)
    liso = np.full((270, 405), 0.12, np.float32) + 0.004 * r.standard_normal((270, 405)).astype(np.float32)
    liso[:, 300:] = 0.8
    franjas = np.where((np.arange(405) // 14) % 2, 0.7, 0.15)[None, :].repeat(270, 0).astype(np.float32)
    for lum, donde in ((liso, (slice(60, 210), slice(60, 220))), (franjas, (slice(60, 210), slice(80, 320)))):
        p = perillas(rasgos=1.0)
        d = G._mirar(lum, p, (float(lum.min()), float(lum.max())))
        assert np.abs(d.tono - G._tono(lum, p, (float(lum.min()), float(lum.max())))[0])[donde].max() < 0.02
        assert np.abs(d.rasgo)[donde].max() < 0.1 and d.fino[donde].max() < 0.02
    assert G._mirar(liso, perillas(rasgos=0.0), (0.1, 0.8))[1:] == (None, None)


def test_la_cara_tampoco_tiembla():
    sale = correr(con_grano(penumbra(), 10, 0.01), perillas(lineas=90, planchas=0))
    assert np.mean([saltan(a[CARA], b[CARA]) for a, b in zip(sale[6:], sale[7:])]) < 0.01
