"""Pruebas de la avería (`averia.py`, 2026-12-14): los pixeles ordenados, el JPEG gastado, el escáner, la lectura mala y la
ventana que deja su rastro; y sus ruidos.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import averia as V  # noqa: E402
from montaje import ruidos as R  # noqa: E402

SR = 48000
FPS = 24.0
#: Un momento por aparato, corto, para que las pruebas no esperen.
CORTOS = {"orden": {"cada": 2.0, "dura": 1.4, "memoria": 0.2},
          "regrabado": {"cada": 2.0, "dura": 1.4, "veces": 12, "alto": 120},
          "escaner": {"cada": 2.0, "dura": 1.5},
          "lectura": {"cada": 2.0, "dura": 1.4, "lineas": 90},
          "ventana": {"cada": 2.0, "dura": 1.4}}


def perillas(nombre: str, **mas) -> dict:
    return {**V.POR_DEFECTO[nombre], **CORTOS[nombre], **mas}


def imagen(alto: int = 90, ancho: int = 136, t: float = 0.0) -> np.ndarray:
    """Una escena que se mueve: un degradado, una mancha clara que camina y una trama."""
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    mancha = np.exp(-(((xx - 40 - 12 * t) ** 2 + (yy - 45) ** 2) / 300))
    base = np.stack([0.2 + 0.4 * xx / ancho, 0.15 + 0.5 * yy / alto, 0.35 + 0.2 * np.sin(xx / 5 + t)], -1)
    return np.clip(base + 0.6 * mancha[..., None], 0, 1).astype(np.float32)


def correr(nombre: str, p: dict, k0: int, k1: int, semilla: int = 3, escena=imagen) -> dict[int, np.ndarray]:
    ctx = A.Contexto(semilla, FPS, 90, 136)
    sale = {}
    for k in range(k0, k1):
        ctx.k, ctx.t = k, k / FPS
        sale[k] = V.APARATOS[nombre](escena(t=k / FPS), p, ctx)
    return sale


def del_momento(nombre: str, p: dict, semilla: int = 3, n: int = 1) -> tuple[float, float]:
    a = V.inicio_de(semilla * 100, nombre, n, p["cada"], p["dura"])
    return a, a + p["dura"]


# ── El ritmo ───────────────────────────────────────────────────────────────

def test_entre_un_momento_y_otro_hay_descanso():
    for semilla in range(40):
        for cada, dura in ((5.0, 3.0), (4.0, 1.6), (7.0, 4.0), (2.0, 1.4)):
            m = V.momentos_en(semilla, "orden", 0.0, 60.0, cada, dura)
            assert len(m) >= 60 / cada - 1
            descansos = [b[0] - a[1] for a, b in zip(m, m[1:])]
            assert min(descansos) >= min(V.DESCANSO, cada - dura) - 1e-9


def test_lo_que_suena_y_lo_que_se_ve_son_los_mismos_momentos():
    p = perillas("escaner")
    dentro = [t for t in np.arange(0, 12, 1 / FPS) if V.momento(300, "escaner", t, p["cada"], p["dura"])]
    de_ruidos = V.momentos_en(300, "escaner", 0.0, 12.0, p["cada"], p["dura"])
    assert dentro and all(any(a <= t < b for a, b in de_ruidos) for t in dentro)


@pytest.mark.parametrize("nombre", list(V.APARATOS))
def test_en_el_descanso_no_se_toca_ni_un_pixel(nombre):
    p = perillas(nombre)
    sale = correr(nombre, p, 0, 144)
    quietos = [k for k in sale if V.momento(300, nombre, k / FPS, p["cada"], p["dura"]) is None]
    rotos = [k for k in sale if k not in quietos]
    assert len(quietos) > 12 and len(rotos) > 48
    assert all(np.array_equal(sale[k], imagen(t=k / FPS)) for k in quietos)
    assert np.mean([np.abs(sale[k] - imagen(t=k / FPS)).mean() for k in rotos]) > 0.01   # y en el momento, sí


@pytest.mark.parametrize("nombre", list(V.APARATOS))
def test_un_pedazo_no_deja_costura(nombre):
    """Procesar desde el principio o desde la mitad de un momento (con lo que pide `calentar`) da lo mismo."""
    p = perillas(nombre)
    a, b = del_momento(nombre, p)
    corte = int((0.6 * a + 0.4 * b) * FPS)
    cal = V.calentar([(nombre, p)], FPS)
    entero = correr(nombre, p, 0, corte + 30)
    pedazo = correr(nombre, p, max(0, corte - cal), corte + 30)
    assert all(np.array_equal(entero[k], pedazo[k]) for k in range(corte, corte + 30))


def test_si_algo_recuerda_calentar_lo_dice():
    for nombre in ("regrabado", "escaner", "ventana"):
        p = perillas(nombre)
        assert V.calentar([(nombre, p)], FPS) >= p["dura"] * FPS
    assert V.calentar([("lectura", perillas("lectura"))], FPS) == 0
    assert V.calentar([("orden", perillas("orden", memoria=0.5))], FPS) == 12


def test_cada_que_no_deja_descanso_es_un_error():
    for nombre in V.APARATOS:
        assert not A.errores([{"aparato": nombre}]), nombre
        assert A.errores([{"aparato": nombre, "cada": 3.0, "dura": 3.0}]), nombre
    assert not A.errores([{"aparato": "orden", "cada": 0}]) and A.errores([{"aparato": "escaner", "cada": 0}])


# ── Los pixeles ordenados ──────────────────────────────────────────────────

def test_ordenar_no_pierde_ni_repite_pixeles():
    r = np.random.default_rng(1)
    img = r.random((20, 60, 3)).astype(np.float32)
    clave = img @ V.LUMA
    donde = r.random((20, 60)) < 0.8
    corte = np.zeros_like(donde)
    corte[:, 30] = True
    for avance in (0.0, 0.3, 0.7, 1.0):
        sale = V.ordenar(img, clave, donde, corte, np.full(20, avance))
        for y in range(20):
            assert np.array_equal(np.sort(sale[y, :, 0]), np.sort(img[y, :, 0]))
        assert np.array_equal(sale[~donde], img[~donde])          # lo de afuera no se mueve
    assert np.array_equal(V.ordenar(img, clave, donde, corte, np.zeros(20)), img)


def test_cada_tramo_queda_de_menos_a_mas():
    r = np.random.default_rng(2)
    img = np.repeat(r.random((8, 50, 1)), 3, -1).astype(np.float32)
    donde = np.ones((8, 50), bool)
    donde[:, 20] = False
    sale = V.ordenar(img, img[..., 0], donde, np.zeros_like(donde), np.ones(8))[..., 0]
    assert np.all(np.diff(sale[:, :20], axis=1) >= -1e-3) and np.all(np.diff(sale[:, 21:], axis=1) >= -1e-3)


def test_el_orden_no_hierve():
    """Con una escena quieta y el ruido de un video, los tramos no bailan: lo que cambia es del orden del ruido."""
    def con_ruido(t: float) -> np.ndarray:
        r = np.random.default_rng(int(round(t * FPS)))
        return np.clip(imagen() + 0.012 * r.standard_normal((90, 136, 3)), 0, 1).astype(np.float32)

    sale = correr("orden", perillas("orden", cada=0, memoria=0.4), 0, 24, escena=con_ruido)
    cambia = np.mean([np.abs(sale[k + 1] - sale[k]).mean() for k in range(12, 23)])
    entra = np.mean([np.abs(con_ruido((k + 1) / FPS) - con_ruido(k / FPS)).mean() for k in range(12, 23)])
    assert cambia < 2.0 * entra


# ── El JPEG, el escáner, la lectura y la ventana ───────────────────────────

def test_cada_guardada_gasta_mas():
    """Guardado sin mover la cuadrícula se queda quieto enseguida; corrida, sigue perdiendo."""
    from PIL import Image

    origen = Image.fromarray(A._ocho_bits(imagen(96, 144)))
    lejos = lambda a, b: float(np.abs(np.asarray(a, np.float32) - np.asarray(b, np.float32)).mean())  # noqa: E731
    r = np.random.default_rng(1)
    quieta, corrida, medidas = origen, origen, []
    for n in range(60):
        quieta = V.guardar(quieta, 30, 0, 0, 0.0, 2.0)
        dx, dy = r.integers(0, 8, 2)
        corrida = V.guardar(corrida, 30, int(dx), int(dy), 0.0, 2.0)
        if n in (4, 59):
            medidas.append((lejos(quieta, origen), lejos(corrida, origen)))
    assert corrida.size == origen.size
    assert medidas[1][1] > 1.5 * medidas[0][1] and medidas[1][1] > 1.5 * medidas[1][0]


def test_sin_mano_el_escaner_copia_la_foto():
    p = perillas("escaner", arrastre=0.0, onda=0.0, giro=0.0)
    a, b = del_momento("escaner", p)
    k = int((a + (V.QUEDA + 0.03) * (b - a)) * FPS) + 1          # la copia entera, quieta
    quieta = lambda t: imagen()  # noqa: E731
    assert np.abs(correr("escaner", p, 0, k + 1, escena=quieta)[k] - imagen()).max() < 0.02
    movida = correr("escaner", perillas("escaner"), 0, k + 1, escena=quieta)[k]
    assert np.abs(movida - imagen()).mean() > 0.01


def test_la_foto_empieza_en_su_lugar_y_el_color_se_separa_donde_se_mueve():
    s, baja, lado, gira = V.mano(300, 7, perillas("escaner"))
    arriba = s < 0.08
    assert np.abs(baja[arriba]).max() < 0.02 and np.abs(lado[arriba]).max() < 1e-6 and np.abs(gira[arriba]).max() < 1e-6
    gris = np.repeat(imagen()[..., :1], 3, -1)
    copia = V._filas_del_vidrio(gris, gris, 0, 90, V.mano(300, 7, perillas("escaner")), 1.0)
    separados = np.abs(copia[..., 0] - copia[..., 2])[:, 12:-12].mean(1)
    assert separados[:5].max() < 0.001 and separados.max() > 0.01


def test_leer_con_otro_ancho_tumba_la_imagen():
    datos = A._ocho_bits(imagen())
    assert np.array_equal(V.con_otro_ancho(datos, 0), datos)
    tres = V.con_otro_ancho(datos, 3)                            # un pixel de más: cada fila, una columna más allá
    for y in (1, 10, 40):
        assert np.array_equal(tres[y, :136 - y], datos[y, y:])
    uno = V.con_otro_ancho(datos, 1)                             # un byte: además, los colores cambian de lugar
    assert np.array_equal(uno[1, :-1, 0], datos[1, :-1, 1]) and np.array_equal(uno[1, :-1, 2], datos[1, 1:, 0])


def test_los_intentos_se_acercan_y_no_parpadean():
    p = perillas("lectura", dura=2.4, cada=5.0)
    for ident in range(1_000_000, 1_000_020):
        intentos = V.anchos(p, 300, ident)
        assert abs(intentos[-1]) == 1 and abs(intentos[0]) > abs(intentos[-2])
    for error in V.ERRORES:
        for dura in (0.5, 1.4, 2.4, 6.0):
            assert V.saltos({**p, "error": error, "dura": dura}) / dura < 3


def test_la_paleta_cambia_el_tono_y_no_la_luz():
    """Por eso se reconoce y no destella: cada color se cambia por uno de luz parecida."""
    datos = A._ocho_bits(imagen())
    p = perillas("lectura", error="paleta", fuerza=0.7)
    for ident in range(6):
        sale = V._con_otra_paleta(datos, p, 300, ident).astype(np.float32) / 255
        antes = datos.astype(np.float32) / 255
        luz = [V._desenfocar((x @ V.LUMA)[..., None], 4.0)[..., 0] for x in (antes, sale)]
        assert np.corrcoef(luz[0].ravel(), luz[1].ravel())[0, 1] > 0.9
        assert abs(float(luz[0].mean() - luz[1].mean())) < 0.08
        assert np.abs(sale - antes).mean() > 0.08


def test_la_memoria_rota_deja_parte_de_la_imagen():
    datos = A._ocho_bits(imagen())
    p = perillas("lectura", error="memoria", fuerza=0.8)
    iguales = [float((V._memoria_repetida(datos, p, 300, i, 2, 3) == datos).all(-1).mean()) for i in range(20)]
    assert 0.15 < np.mean(iguales) < 0.9


@pytest.mark.parametrize("movimiento", V.MOVIMIENTOS)
def test_la_ventana_deja_rastro_y_no_se_sale(movimiento):
    p = perillas("ventana", movimiento=movimiento, tamano=0.3)
    a, b = del_momento("ventana", p)
    ks = [int((a + f * (b - a)) * FPS) + 1 for f in (0.05, 0.4, 0.8)]
    sale = correr("ventana", p, 0, ks[-1] + 1)
    fondo = imagen(t=ks[0] / FPS)
    tapado = [float((np.abs(sale[k] - fondo).max(-1) > 0.06).mean()) for k in ks]
    assert tapado[0] < tapado[1] < tapado[2]                     # lo que tapó, tapado se queda
    for ident in range(20):
        c = V.camino(300, ident, movimiento, 3.0, (0.8, 0.5))
        assert c.min() >= 0 and c[:, 0].max() <= 0.8 and c[:, 1].max() <= 0.5


# ── Lo que suena ───────────────────────────────────────────────────────────

def test_el_motor_suena_cuando_baja_la_luz():
    x = 0.05 * np.random.default_rng(1).standard_normal((12 * SR, 2)).astype(np.float32)
    p = {**perillas("escaner"), "sonido": "motor", "_paso": 0}
    y = R.escaner(x, p, 3, 0.0, SR, 0)
    puesto = np.abs(y - x).max(-1)
    momentos = V.momentos_en(300, "escaner", 0.0, 12.0, p["cada"], p["dura"])
    for a, b in momentos:
        m = slice(int((a + 0.2 * (b - a)) * SR), int((a + 0.6 * (b - a)) * SR))
        assert puesto[m].max() > 0.002
    for (_, b), (a, _) in zip(momentos, momentos[1:]):           # y en el descanso, callado
        if a - b > 0.45:
            assert puesto[int((b + 0.4) * SR):int(a * SR) - 1].max() < 1e-6
    assert np.array_equal(R.escaner(x, perillas("escaner"), 3, 0.0, SR, 0), x)


def test_la_cancion_se_queda_pegada_y_sigue_donde_iba():
    t = np.arange(10 * SR) / SR
    x = np.repeat((0.2 * np.sin(2 * np.pi * (200 + 60 * t) * t))[:, None], 2, 1).astype(np.float32)
    p = {**perillas("ventana", cada=4.0), "sonido": "cuelgue", "_paso": 0}
    y = R.ventana(x, p, 3, 0.0, SR, 0)
    a = int(round(V.momentos_en(300, "ventana", 0.0, 10.0, p["cada"], p["dura"])[0][0] * SR))
    n = int(R.BUFER * SR)
    assert np.allclose(y[a:a + n], 0.8 * x[a - n:a], atol=1e-5)
    assert np.allclose(y[a + n:a + 2 * n], y[a:a + n], atol=1e-5)
    fin = a + int(R.CUELGUE * SR)
    assert np.array_equal(y[fin:fin + SR // 2], x[fin:fin + SR // 2])


# ── En la mesa ─────────────────────────────────────────────────────────────

def test_los_cinco_estan_en_la_mesa_y_su_imagen_sale_bien():
    for nombre in V.APARATOS:
        pasos, captura, semilla = A.preparar([{"aparato": nombre, **{k: v for k, v in CORTOS[nombre].items()}}])
        ctx = A.Contexto(semilla, FPS, 90, 136)
        for k in range(0, 60, 3):
            ctx.k, ctx.t = k, k / FPS
            sale = A.procesar_cuadro(A._ocho_bits(imagen(t=ctx.t)), pasos, captura, ctx)
            assert sale.shape == (90, 136, 3) and sale.dtype == np.uint8
