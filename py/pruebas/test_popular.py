"""Pruebas de la gráfica popular (`popular.py`) y del color hecho a mano (`anilinas.py`), con sus ruidos.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import anilinas as N  # noqa: E402
from montaje import popular as P  # noqa: E402
from montaje import ruidos as R  # noqa: E402

H, W, SR = 180, 270, 48000
TODOS = [*P.APARATOS, *N.APARATOS]


def escena(k: int = 0, ruido: float = 0.0) -> np.ndarray:
    """Un cielo, una tierra y una cabeza oscura con dos ojos, que camina `k` pixeles."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.where((yy < 110)[..., None], np.array([0.45, 0.62, 0.85], np.float32), np.array([0.75, 0.55, 0.30], np.float32))
    cabeza = np.hypot(xx - 120 - k, (yy - 90) * 0.85) < 45
    img[cabeza] = (0.30, 0.17, 0.11)
    for x in (105, 135):
        img[np.hypot(xx - x - k, yy - 80) < 6] = (0.85, 0.82, 0.78)
    img = img * (0.85 + 0.15 * xx / W)[..., None]
    if ruido:
        img = img + np.random.default_rng(k).normal(0, ruido, img.shape)
    return np.clip(img, 0, 1).astype(np.float32)


def ocho(img: np.ndarray) -> np.ndarray:
    return (img * 255 + 0.5).astype(np.uint8)


def correr(cadena, cuadros, desde: int = 0, fps: float = 24.0) -> dict[int, np.ndarray]:
    """Los `cuadros` ({k: imagen}) en orden por la cadena, desde el `desde`: como los recorre un pedazo del video."""
    pasos, captura, semilla = A.preparar(cadena)
    ctx = A.Contexto(semilla, fps, H, W)
    sale = {}
    for k in sorted(cuadros):
        if k >= desde:
            ctx.k, ctx.t = k, k / fps
            sale[k] = A.procesar_cuadro(cuadros[k], pasos, captura, ctx)
    return sale


def uno(cadena, img: np.ndarray, t: float = 0.0) -> np.ndarray:
    pasos, captura, semilla = A.preparar(cadena)
    ctx = A.Contexto(semilla, 24.0, H, W)
    ctx.t, ctx.k = t, round(t * 24)
    return A.procesar_cuadro(ocho(img), pasos, captura, ctx).astype(np.float32) / 255


# ── Lo de todos ────────────────────────────────────────────────────────────

@pytest.mark.parametrize("nombre", TODOS)
def test_desde_el_principio_y_desde_la_mitad_da_lo_mismo(nombre):
    """El pedazo que empieza a la mitad, calentado, entrega los mismos cuadros: no hay costura."""
    cadena = [{"aparato": nombre, "cuadros": 8}]
    if nombre == "multigrafo":
        cadena[0]["hoja"] = 0.7
    if nombre == "estencil":
        cadena[0]["pinta"] = 0.2
    cuadros = {k: ocho(escena(k // 2, 0.03)) for k in range(30)}
    entero = correr(cadena, cuadros)
    calienta = A.calentar(A.preparar(cadena)[0], 24.0)
    assert 9 <= calienta <= 12                                          # tres impresiones de tres cuadros
    mitad = correr(cadena, cuadros, desde=24 - calienta)
    assert all(np.array_equal(entero[k], mitad[k]) for k in range(24, 30))


@pytest.mark.parametrize("nombre", TODOS)
def test_lo_que_no_se_mueve_no_hierve(nombre):
    """Con una imagen quieta, la impresión siguiente es la misma: ni la pared, ni el grano, ni los bordes cambian."""
    quieta = {"picado": {"viento": 0.0}, "multigrafo": {"hoja": 0.0}}.get(nombre, {})
    cuadros = {k: ocho(escena()) for k in (10, 11, 12, 20, 40)}
    sale = correr([{"aparato": nombre, **quieta}], cuadros)
    assert all(np.array_equal(sale[10], x) for x in sale.values())


@pytest.mark.parametrize("nombre", TODOS)
def test_una_impresion_dura_lo_que_dicen_sus_cuadros(nombre):
    quieta = {"picado": {"viento": 0.0}, "multigrafo": {"hoja": 0.0}}.get(nombre, {})
    sale = correr([{"aparato": nombre, "cuadros": 8, **quieta}], {k: ocho(escena(3 * k)) for k in range(24, 28)})
    assert np.array_equal(sale[24], sale[26]) and not np.array_equal(sale[24], sale[27])


@pytest.mark.parametrize("nombre", TODOS)
def test_una_cara_oscura_en_la_penumbra_no_se_borra(nombre):
    """Los ojos de una cara morena, con la luz a un quinto, siguen distintos de la piel que los rodea."""
    sale = uno([{"aparato": nombre, **({"viento": 0.0} if nombre == "picado" else {})}], escena() * 0.22)
    lum = ndimage.uniform_filter(sale @ P.LUMA, 5)
    e = 0.925 if nombre == "multigrafo" else 1.0                         # la hoja va un poco achicada
    ojos = max(lum[int(H / 2 + (80 - H / 2) * e) + d, int(W / 2 + (x - W / 2) * e) + c] for x in (105, 135) for d in (-3, 0, 3) for c in (-3, 0, 3))
    piel = np.median(lum[int(H / 2 + 14 * e):int(H / 2 + 28 * e), 108:132])
    assert ojos - piel > 0.04


@pytest.mark.parametrize("nombre", TODOS)
def test_un_fundido_no_se_da_vuelta(nombre):
    """Un cuadro liso y claro sale más claro que uno liso y oscuro: estirar el brillo no puede volver negro un blanco."""
    claro, oscuro = (uno([{"aparato": nombre}], np.full((H, W, 3), v, np.float32))[60:120, 90:180].mean() for v in (0.97, 0.03))
    assert claro > oscuro + 0.25


def test_las_listas_de_colores_se_revisan():
    assert "de 1 a 4 colores" in A.errores([{"aparato": "estencil", "tintas": ["rojo"]}])[0]
    assert "de 2 a 3 colores" in A.errores([{"aparato": "afiche", "tintas": None}])[0]
    assert A.errores([{"aparato": "recorte", "papeles": ["#000000", "#ffffff"]}, {"aparato": "picado", "papeles": None}]) == []
    assert "un texto" in A.errores([{"aparato": "afiche", "texto": 88}])[0]


def test_lo_que_redibuja_la_hoja_entera_no_se_conecta():
    for nombre, perilla in (("multigrafo", "hoja"), ("estencil", "pinta"), ("autocromo", "fecula"), ("picado", "calado")):
        assert A.errores([{"aparato": nombre, "clavijas": {perilla: {"bajo": 0.5}}}]), perilla
    assert A.errores([{"aparato": "picado", "clavijas": {"viento": {"bajo": 0.5}}}]) == []


# ── El esténcil ────────────────────────────────────────────────────────────

def sueltas(hueco: np.ndarray) -> int:
    """Cuántos pedazos de plancha no llegan al borde: los que se caerían."""
    marcas, n = ndimage.label(~hueco)
    borde = set(marcas[0]) | set(marcas[-1]) | set(marcas[:, 0]) | set(marcas[:, -1])
    return len(set(range(1, n + 1)) - borde)


def test_los_puentes_sostienen_todas_las_islas():
    yy, xx = np.mgrid[0:160, 0:200]
    r = np.hypot(xx - 100, yy - 80)
    diana = ((r < 70) & (r > 50)) | ((r < 35) & (r > 18))              # una isla dentro de otra
    manchas = ndimage.gaussian_filter(np.random.default_rng(4).standard_normal((160, 200)), 6) > -0.004
    for hueco in (diana, manchas):
        assert sueltas(hueco) >= 2
        con = P.con_puentes(hueco, 4, 30)
        assert sueltas(con) == 0
        quitado = (hueco & ~con).sum() / hueco.sum()
        assert 0 < quitado < 0.12                                       # son tiras, no un tajo


def test_una_isla_chica_se_cae_y_queda_pintada():
    hueco = np.zeros((80, 80), bool)
    hueco[20:60, 20:60] = True
    hueco[38:41, 38:41] = False
    assert P.con_puentes(hueco, 3, 30)[38:41, 38:41].all()


def test_las_tintas_van_segun_la_pared():
    """En la cal todo lo que se pinta es sombra; en el bloque, la tinta clara va en las luces."""
    tonos = np.linspace(0, 1, 101)[None]
    cal = P._planchas(tonos, [P._rgb(c) for c in P.TINTAS_PARED["cal"]], P.BRILLO_PARED["cal"], 0.0)
    assert all(m[0, 0] and not m[0, 100] for m in cal) and cal[0].sum() > cal[1].sum() > cal[2].sum()
    hueso, rojo, negro = P._planchas(tonos, [P._rgb(c) for c in P.TINTAS_PARED["bloque"]], P.BRILLO_PARED["bloque"], 0.0)
    assert hueso[0, 100] and not hueso[0, 50] and rojo.sum() > negro.sum() > 0
    assert not (hueso | rojo | negro)[0, 60]                            # y en el medio, pared


def test_la_pared_empieza_limpia_y_se_pinta_plancha_por_plancha():
    cadena = [{"aparato": "estencil", "pinta": 0.5, "chorreo": 0.0}]
    limpia = uno([{"aparato": "estencil", "tintas": ["#000000"], "luces": -1.0}], np.ones((H, W, 3), np.float32))
    assert np.abs(uno(cadena, escena(), 0.1) - limpia).max() < 0.02
    cuando = P.pasadas({"pinta": 0.5}, 3)
    distancia = [np.abs(uno(cadena, escena(), a + b + 0.05) - limpia).mean() for a, b in cuando]
    assert distancia[0] < distancia[1] < distancia[2]
    assert np.allclose(uno(cadena, escena(), 30.0), uno([{"aparato": "estencil", "chorreo": 0.0}], escena()), atol=0.01)


def test_la_lata_suena_mientras_pinta():
    x = np.full((int(6 * SR), 2), 0.05, np.float32)
    p = {**P.POR_DEFECTO["estencil"], "pinta": 0.8, "sonido": "aerosol"}
    y = np.abs(R.estencil(x, p, 1, 0.0, SR, 0) - x)[:, 0]
    for a, b in P.pasadas(p, 3):
        assert y[int((a + 0.1) * SR):int((a + b - 0.1) * SR)].mean() > 0.002
    assert y[int((sum(P.pasadas(p, 3)[-1]) + 0.1) * SR):].max() == 0
    assert np.array_equal(R.estencil(x, {**p, "pinta": 0.0}, 1, 0.0, SR, 0), x)     # ya pintada, no suena


# ── El afiche ──────────────────────────────────────────────────────────────

def test_el_fondo_va_de_una_tinta_a_la_otra_y_se_corre():
    a, b = P._rgb("#e6b43c"), P._rgb("#2154c5")
    g = P._degradado([a, b], H, W, 90.0, 0.0, 0.5)
    assert np.abs(g[2].mean(0) - a).max() < 0.02 and np.abs(g[-3].mean(0) - b).max() < 0.02
    medio = P._degradado([a, b], H, W, 90.0, 0.6, 0.5)[H // 2].mean(0)
    assert np.abs(medio - b).sum() < np.abs(g[H // 2].mean(0) - b).sum()


def test_la_trama_cubre_mas_donde_es_mas_oscuro():
    xx = np.linspace(0, 1, W, dtype=np.float32)
    rampa = np.repeat(np.broadcast_to(xx, (H, W))[..., None], 3, 2)
    sale = uno([{"aparato": "afiche", "tintas": ["#e6b43c", "#e6b43c"]}], rampa) @ P.LUMA
    franjas = [sale[30:-30, a:a + 30].mean() for a in range(20, W - 50, 40)]
    assert all(y > x - 0.02 for x, y in zip(franjas, franjas[1:])) and franjas[-1] > franjas[0] + 0.35


def test_las_letras_llenan_el_ancho():
    t = P._letrero(["CURIANA RADIO"], 40, 250, "anton/Anton-Regular.ttf")
    columnas = np.flatnonzero(t.max(0) > 0.5)
    assert columnas[0] < 10 and columnas[-1] > 240
    sin, con = (uno([{"aparato": "afiche", "texto": x}], np.ones((H, W, 3), np.float32)) for x in ("", "RADIO"))
    assert (con[:45] @ P.LUMA).mean() < (sin[:45] @ P.LUMA).mean() - 0.08


# ── El multígrafo ──────────────────────────────────────────────────────────

def test_cada_hoja_sale_mas_palida_y_a_la_quinta_vuelve():
    cadena = [{"aparato": "multigrafo", "hoja": 1.0, "palida": 1.0, "torcida": 0.0, "transparenta": 0.0}]
    brillo = [uno(cadena, escena(), n + 0.9).mean() for n in range(6)]
    assert all(b > a + 0.005 for a, b in zip(brillo[:4], brillo[1:5]))
    assert brillo[5] == pytest.approx(brillo[0], abs=0.002)


def test_la_hoja_cae_y_suena_cuando_dice():
    assert P.hojas(2.0, 1.99)[0] == 0 and P.hojas(2.0, 4.1)[0] == 2 and P.hojas(0.0, 9.0)[0] == 0
    x = np.full((int(5 * SR), 2), 0.05, np.float32)
    p = {**P.POR_DEFECTO["multigrafo"], "hoja": 2.0, "sonido": "maquina"}
    y = np.abs(R.multigrafo(x, p, 1, 0.0, SR, 0) - x)[:, 0]
    assert y[int(1.85 * SR):int(2.4 * SR)].max() > 0.003 and y[int(3.85 * SR):int(4.4 * SR)].max() > 0.003
    assert y[:int(1.8 * SR)].max() == 0 and y[int(2.8 * SR):int(3.8 * SR)].max() == 0


# ── Los papeles ────────────────────────────────────────────────────────────

def test_el_recorte_usa_solo_sus_papeles_y_la_sombra_crece():
    papeles = ["#26396a", "#b64924", "#f3ead4"]
    plano = uno([{"aparato": "recorte", "papeles": papeles, "altura": 0.0}], escena())
    colores = np.stack([P._rgb(c) for c in papeles])
    lejos = np.abs(plano[:, :, None] - colores).max(-1).min(-1)
    assert (lejos < 0.12).mean() > 0.8
    alto = uno([{"aparato": "recorte", "papeles": papeles, "altura": 1.0}], escena())
    assert (alto.mean(2) < plano.mean(2) - 0.05).mean() > 0.01


def test_el_calado_no_suelta_pedazos_de_papel():
    """Entre agujero y agujero siempre queda papel: la bandera es una sola pieza aunque la imagen sea toda clara."""
    tam = np.ones((20, 30), np.float32)
    sale = np.empty((H * 3, W * 3, 3), np.float32)
    p = {**P.POR_DEFECTO["picado"], "viento": 0.0, "luz": 0.6}
    P._bandera(sale, tam, 0, H * 3, W * 3, P._rgb("#2154c5"), np.zeros(4), p, 0.0, 1)
    papel = (sale[..., 2] - sale[..., 0]) > 0.25
    marcas, n = ndimage.label(papel)
    assert np.bincount(marcas.ravel())[1:].max() > 0.97 * papel.sum()
    assert papel.mean() > 0.3


def test_el_viento_mece_mas_abajo_que_arriba():
    cadena = [{"aparato": "picado", "banderas": 1, "viento": 1.0}]
    a, b = (uno(cadena, escena(), t) for t in (1.0, 1.4))
    cambio = np.abs(a - b).mean((1, 2))
    assert cambio[-60:-20].mean() > 1.5 * cambio[8:30].mean()
    quieto = [uno([{"aparato": "picado", "viento": 0.0}], escena(), t) for t in (1.0, 1.4)]
    assert np.array_equal(*quieto)


# ── El color hecho a mano ──────────────────────────────────────────────────

def test_lo_gris_queda_gris_y_lo_rojo_se_pinta():
    plano = [{"aparato": "coloreada", "marco": "ninguno", "vieja": 0.0, "salida": 0.0}]
    rampa = np.repeat(np.linspace(0.1, 0.9, W, dtype=np.float32)[None, :, None], H, 0).repeat(3, 2)
    croma = np.hypot(*np.moveaxis(P._lab(uno(plano, rampa))[..., 1:], -1, 0))
    assert croma.max() < 0.05
    ropa = rampa.copy()
    ropa[60:120, 100:170] = (0.75, 0.15, 0.12)
    sale = uno(plano, ropa)
    assert sale[90, 135, 0] > sale[90, 135, 2] + 0.15 and abs(sale[90, 30, 0] - sale[90, 30, 2]) < 0.08


def test_el_color_se_sale_de_la_linea():
    img = np.repeat(np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None], W, 1).repeat(3, 2)
    img[60:120, 100:170] = (0.95, 0.45, 0.40)
    anchos = []
    for salida in (0.0, 1.0):
        sale = uno([{"aparato": "coloreada", "marco": "ninguno", "salida": salida}], img)
        anchos.append((sale[90, :, 0] - sale[90, :, 2] > 0.08).sum())
    assert anchos[1] > anchos[0] + 4


def test_el_grano_es_de_tres_colores_y_de_lejos_se_suma():
    cual, negro = N._mosaico(H, W, 3.0, 1)
    assert all(0.28 < (cual == g).mean() < 0.39 for g in range(3)) and 0.02 < (negro > 0.8).mean() < 0.4
    gris = uno([{"aparato": "autocromo", "placa": 0.0, "grano": 1.0}], np.full((H, W, 3), 0.5, np.float32))
    centro = gris[40:-40, 60:-60]
    assert centro.std((0, 1)).min() > 0.05                               # de cerca, granos de colores
    medio = centro.mean((0, 1))
    assert medio.max() - medio.min() < 0.14 and medio[0] > medio[1] > medio[2]   # de lejos, un gris tibio


def test_la_exposicion_larga_borra_lo_que_se_mueve():
    """Un punto que salta: con la exposición larga queda también, más flojo, donde estaba."""
    negro = np.zeros((H, W, 3), np.float32)
    cuadros = {}
    for n in range(3):
        x = negro.copy()
        x[80:100, 60 + 50 * n:80 + 50 * n] = 1
        cuadros[n * 2] = ocho(x)
    sale = {e: correr([{"aparato": "autocromo", "exposicion": e, "placa": 0.0, "cuadros": 12}], cuadros)[4] for e in (0.0, 1.0)}
    assert sale[1.0][80:100, 110:130].mean() > sale[0.0][80:100, 110:130].mean() + 15
