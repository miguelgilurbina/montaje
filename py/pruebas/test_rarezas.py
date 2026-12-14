"""Pruebas de los aparatos raros (`py/montaje/rarezas.py`): la televisión de disco, la cámara de juguete de cassette, el
haz que dibuja contornos y la reacción que crece, con sus ruidos.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import rarezas as R  # noqa: E402
from montaje import ruidos as RU  # noqa: E402

H, W, FPS = 120, 200, 24.0


def escena(k: int) -> np.ndarray:
    """Un fondo a media luz, una mitad clara, un disco que camina y una cara oscura en la penumbra."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.full((H, W), 40.0, np.float32)
    img[:, 130:] = 190
    img[(xx - 60 - k % 30) ** 2 + (yy - 60) ** 2 < 26 ** 2] = 100
    return np.repeat(img[..., None], 3, axis=2).astype(np.uint8)


def correr(cadena, desde: int, hasta: int, de=escena, h: int = H, w: int = W) -> list[np.ndarray]:
    pasos, captura, semilla = A.preparar(cadena)
    ctx = A.Contexto(semilla, FPS, h, w)
    ctx.fin = 10.0
    sale = []
    for k in range(desde, hasta):
        ctx.k, ctx.t = k, k / FPS
        sale.append(A.procesar_cuadro(de(k), pasos, captura, ctx))
    return sale


@pytest.mark.parametrize("cadena", [
    [{"aparato": "nipkow", "zonas": 3, "pierde": 1.0, "por_minuto": 20.0}],
    [{"aparato": "camarita", "arrastre": 1.0}],
    [{"aparato": "camarita", "pilas": 0.7, "arrastre": 0.8, "clavijas": {"pilas": {"tramo": 0.3}}}],
    [{"aparato": "vectores", "persistencia": 0.8}],
    [{"aparato": "vectores", "tinta": "imagen", "puntos": 2.0}],
    [{"aparato": "reaccion", "ciclo": 2.0, "escala": 3.0}],
    [{"aparato": "reaccion", "modo": "coral", "ciclo": 2.0, "escala": 3.0, "clavijas": {"rapidez": {"lento": 0.4}}}],
    [{"aparato": "camarita"}, {"aparato": "reaccion", "modo": "mascara", "ciclo": 2.0, "escala": 3.0}],
])
def test_los_pedazos_no_dejan_costura(cadena):
    pasos, _, _ = A.preparar(cadena)
    cal = A.calentar(pasos, FPS)
    assert 0 < cal <= A.CALENTAR_MAX
    fin = 110
    entero, pedazo = correr(cadena, 0, fin)[-3:], correr(cadena, fin - 3 - cal, fin)[-3:]
    for a, b in zip(entero, pedazo):
        assert np.abs(a.astype(int) - b.astype(int)).max() <= 1     # el fósforo se olvida de a poco: a lo más, un nivel


# ── La televisión de disco ─────────────────────────────────────────────────

def test_el_disco_es_angosto_y_naranja():
    claro = np.full((H, W, 3), 225, np.uint8)
    sale = correr([{"aparato": "nipkow", "pierde": 0.0, "ruido": 0.0, "brillo": 0.0}], 0, 4, lambda k: claro)[-1].astype(float)
    columnas = np.flatnonzero(sale[..., 0].max(axis=0) > 60)
    alto = np.flatnonzero(sale[..., 0].max(axis=1) > 60)
    ancho = columnas[-1] - columnas[0] + 1
    assert 0.35 < ancho / (alto[-1] - alto[0] + 1) < 0.55                   # 3 a 7, más lo que se comba
    r, g, b = sale.reshape(-1, 3).sum(0)
    assert r > 1.8 * g > 1.8 * 1.5 * b


def test_una_vuelta_entera_de_fase_corre_una_linea():
    """La señal es una sola fila de líneas: atrasarse una línea entera es ver la imagen una línea al lado, no otra imagen."""
    rayas = np.zeros((H, W, 3), np.uint8)
    rayas[:, 100:] = 220
    base = {"aparato": "nipkow", "pierde": 0.0, "ruido": 0.0, "brillo": 0.0, "curva": 0.0}
    def borde(fase):
        x = correr([{**base, "fase": fase}], 0, 4, lambda k: rayas)[-1][H // 2, :, 0].astype(float)
        return int(np.flatnonzero(x > 110)[0])
    una_linea = 0.94 * H * R.PROPORCION / 30
    assert abs((borde(0.0) - borde(2.0)) - 2 * una_linea) <= 1.6


def test_media_fase_pone_la_barra_negra_en_el_medio():
    liso = np.full((H, W, 3), 128, np.uint8)
    cadena = [{"aparato": "nipkow", "pierde": 0.0, "ruido": 0.0, "brillo": 0.0, "fase": 0.5, "curva": 0.0}]
    x = correr(cadena, 0, 4, lambda k: liso)[-1][:, W // 2 - 8: W // 2 + 8, 0].astype(float).mean(axis=1)
    negra = int(np.argmin(x[15:-15])) + 15
    assert abs(negra - H / 2) < 6 and x[negra] < 0.5 * np.median(x[15:-15])


def test_cada_motor_se_escapa_por_su_cuenta():
    p = {**R.POR_DEFECTO["nipkow"], "pierde": 1.0, "por_minuto": 10.0}
    t = np.arange(0, 60, 1 / FPS)
    a, b = (R.fase_del_motor(t, p, 100, z) for z in (0, 1))
    assert np.abs(a).max() > 0.9 and np.abs(b).max() > 0.9
    assert np.corrcoef(np.abs(a) > 0.5, np.abs(b) > 0.5)[0, 1] < 0.5
    assert np.array_equal(R.fase_del_motor(t, {**p, "pierde": 0.0}, 100, 0), np.zeros(len(t), np.float32))
    assert R.escape(0.0, 2) == 0 and abs(R.escape(0.999, 2)) < 0.01         # se suelta y vuelve: no queda corrida


# ── La cámara de juguete ───────────────────────────────────────────────────

def test_la_camarita_es_gris_chica_y_con_marco_negro():
    sale = correr([{"aparato": "camarita", "cinta": 0.0}], 0, 2)[-1]
    assert np.ptp(sale.astype(int), axis=2).max() <= 14                     # gris, apenas frío
    assert sale[:11].max() == 0 and sale[-11:].max() == 0 and sale[:, :30].max() == 0
    assert sale[30:90, 60:140].std() > 20


def test_toma_quince_exposiciones_por_segundo():
    sale = correr([{"aparato": "camarita", "cinta": 0.0, "arrastre": 0.0}], 0, 25)
    cambia = sum(not np.array_equal(a, b) for a, b in zip(sale, sale[1:]))
    assert 14 <= cambia <= 15


def test_lo_claro_deja_fantasma():
    def punto(k):
        img = np.full((H, W, 3), 20, np.uint8)
        img[85:] = 250                                                      # algo claro y quieto, para la exposición
        x = 60 + 3 * k
        img[50:70, x:x + 8] = 250
        return img
    def detras(arrastre):
        return correr([{"aparato": "camarita", "cinta": 0.0, "filo": 0.0, "arrastre": arrastre}], 0, 14, punto)[-1][58:62, 70:90].mean()
    assert detras(1.0) > detras(0.0) + 20


def test_las_pilas_saltan_cuadros_y_apagan():
    def distintas(pilas):
        sale = correr([{"aparato": "camarita", "cinta": 0.0, "arrastre": 0.0, "pilas": pilas}], 0, 49)
        return np.mean([x.mean() for x in sale])
    assert distintas(1.0) < 1.0 < distintas(0.7) < distintas(0.0)
    assert sum(R._se_salta(100, n, 1.0) for n in range(60)) > 25
    assert not any(R._se_salta(100, n, 1.0) for n in range(0, 60, R.SALTOS))


# ── El haz ─────────────────────────────────────────────────────────────────

def test_el_haz_dibuja_los_bordes_y_nada_mas():
    quieto = escena(0)
    sale = correr([{"aparato": "vectores", "saltos": 0.0}], 0, 5, lambda k: quieto)[-1].astype(float).max(axis=2)
    assert sale[:, 127:133].max(axis=1).mean() > 150                        # el borde de la mitad clara, de arriba abajo
    assert sale[40:80, 165:190].max() < 25                                  # adentro de lo liso, nada


def test_el_recorrido_no_salta():
    """Con ruido nuevo en cada cuadro, los trazos quedan donde estaban: nada se mueve más de un par de puntos."""
    def con_ruido(k):
        r = np.random.default_rng(k)
        return np.clip(escena(0) + r.normal(0, 5, (H, W, 1)), 0, 255).astype(np.uint8)
    sale = correr([{"aparato": "vectores", "saltos": 0.0, "persistencia": 0.0}], 0, 12, con_ruido)[4:]
    from scipy import ndimage

    for a, b in zip(sale, sale[1:]):
        fuerte = b.max(axis=2) > 120
        cerca = ndimage.maximum_filter(a.max(axis=2), 7) > 60
        assert fuerte.sum() > 100 and (fuerte & ~cerca).sum() < 0.04 * fuerte.sum()


def test_una_cara_en_la_penumbra_tambien_se_dibuja():
    def penumbra(k):
        img = np.full((H, W, 3), 8, np.uint8)
        yy, xx = np.mgrid[0:H, 0:W]
        img[(xx - 70) ** 2 + (yy - 60) ** 2 < 24 ** 2] = 24
        img[:, 170:] = 220
        return img
    sale = correr([{"aparato": "vectores", "saltos": 0.0}], 0, 5, penumbra)[-1].max(axis=2)
    assert sale[56:64, 42:50].max() > 120


def test_sin_audio_la_onda_no_hace_nada():
    a = correr([{"aparato": "vectores", "onda": 1.0}], 0, 3)[-1]
    assert np.array_equal(a, correr([{"aparato": "vectores", "onda": 0.0}], 0, 3)[-1])


def test_el_orden_de_hilbert_no_salta():
    n = 64
    yy, xx = np.mgrid[0:n, 0:n]
    d = R._curva_de_hilbert((xx.ravel() + 0.5) / n, (yy.ravel() + 0.5) / n)
    assert len(set(d.tolist())) == n * n
    orden = np.argsort(d)
    pasos = np.abs(np.diff(xx.ravel()[orden])) + np.abs(np.diff(yy.ravel()[orden]))
    assert pasos.max() == 1


# ── La reacción ────────────────────────────────────────────────────────────

def test_la_piel_cubre_mas_donde_es_mas_oscuro():
    tres = np.zeros((H, W, 3), np.uint8)
    tres[:, :70], tres[:, 70:130], tres[:, 130:] = 20, 110, 230
    cadena = [{"aparato": "reaccion", "ciclo": 4.0, "escala": 3.0, "imagen": 1.0, "fuerza": 1.0, "relieve": 0.0,
               "tintas": ["#ffffff", "#ffffff", "#000000"]}]
    v, _ = _dibujo(cadena, tres)
    cubre = [(v[:, a:b] > 0.17).mean() for a, b in ((5, 60), (80, 120), (140, 195))]
    assert cubre[0] > cubre[1] + 0.1 > cubre[2] + 0.2


def _dibujo(cadena, img, t: float = 6.0):
    from montaje.pelicula import _ampliar

    pasos, _, semilla = A.preparar(cadena)
    ctx = A.Contexto(semilla, FPS, H, W)
    ctx.t, ctx.k = t, int(t * FPS)
    v, luz = R.dibujo(img.astype(np.float32) / 255, pasos[0][1], ctx)
    return _ampliar(v, H, W), luz


def test_los_turnos_de_la_piel_se_relevan_sin_hueco():
    for t in np.arange(0, 12, 0.05):
        hay = R.turnos(t, 6.0, "piel")
        assert abs(sum(x[2] for x in hay) - 1) < 1e-6
        assert all(0 <= t - desde <= 6.0 + 1e-6 for _, desde, ve in hay if ve > 0)
        assert all(ve == 0 for _, desde, ve in hay if t - desde < 1.5)      # el que recién brota todavía no se ve


def test_el_coral_crece_en_lo_oscuro_y_no_toca_lo_claro():
    dos = np.full((H, W, 3), 20, np.uint8)
    dos[:, W // 2:] = 230
    cadena = [{"aparato": "reaccion", "modo": "coral", "ciclo": 4.0, "escala": 2.0}]
    temprano, tarde = (_dibujo(cadena, dos, t)[0] for t in (0.4, 3.2))
    oscuro, claro = (slice(None), slice(0, W // 2 - 12)), (slice(None), slice(W // 2 + 12, None))
    assert (tarde[oscuro] > 0.12).mean() > (temprano[oscuro] > 0.12).mean() + 0.1
    assert (tarde[claro] > 0.12).mean() < 0.01


def test_la_mascara_deja_lo_demas_como_entro():
    cadena = [{"aparato": "oscilador", "cantidad": 0.5, "avance": 0.0}, {"aparato": "reaccion", "modo": "mascara", "ciclo": 2.0, "escala": 3.0, "fuerza": 1.0}]
    d = np.abs(correr(cadena, 60, 61)[-1].astype(int) - escena(60).astype(int)).max(axis=2)
    assert (d <= 1).mean() > 0.15 and (d > 20).mean() > 0.15


def test_no_parpadea():
    """Nada de esto prende y apaga el cuadro entero: la luz media cambia poco de un cuadro al siguiente."""
    for cadena in ([{"aparato": "nipkow", "zonas": 4}], [{"aparato": "camarita"}], [{"aparato": "vectores"}],
                   [{"aparato": "reaccion", "ciclo": 2.0, "escala": 3.0}]):
        media = np.array([x.mean() for x in correr(cadena, 10, 40)])
        assert np.abs(np.diff(media)).max() < 0.1 * 255, cadena


# ── Lo que está mal dicho, y lo que suena ──────────────────────────────────

@pytest.mark.parametrize("aparato", [
    {"aparato": "nipkow", "zonas": 2.5}, {"aparato": "nipkow", "lineas": 5}, {"aparato": "reaccion", "tintas": ["#ffffff"]},
    {"aparato": "vectores", "tinta": "rosa"}, {"aparato": "reaccion", "ciclo": 12.0}, {"aparato": "camarita", "clavijas": {"cuadros": {"bajo": 0.2}}},
])
def test_avisa_lo_que_esta_mal(aparato):
    assert A.errores([aparato])


def test_los_motores_suenan_y_las_pilas_apagan_la_cancion():
    sr = 48000
    t = np.arange(6 * sr) / sr
    x = np.repeat((0.2 * np.sin(2 * np.pi * 900 * t))[:, None], 2, axis=1).astype(np.float32)
    for nombre in ("nipkow", "camarita"):
        p = {**R.POR_DEFECTO[nombre], "_paso": 0, "_fin": 6.0}
        assert RU.sonido(nombre, x, p, 1, 0.0, sr, 0) is x                  # sin la perilla, no suena
        y = RU.sonido(nombre, x, {**p, "sonido": "motor"}, 1, 0.0, sr, 0)
        assert y.shape == x.shape and y.dtype == np.float32 and np.abs(y).max() < 1
        assert np.abs(y - x).mean() > 1e-3
    y = RU.sonido("camarita", x, {**p, "sonido": "motor", "_clavijas": {"pilas": {"tramo": 1.0}}}, 1, 0.0, sr, 0)
    assert np.sqrt((y[-sr // 2:] ** 2).mean()) < 0.5 * np.sqrt((y[: sr // 2] ** 2).mean())
