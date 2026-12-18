"""Pruebas de los osciladores, el pliegue y el contorno (`py/montaje/osciladores.py`), y del video sin material.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import osciladores as O  # noqa: E402

con_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sin ffmpeg")
H, W = 120, 200


def ctx(t: float = 0.0) -> A.Contexto:
    c = A.Contexto(1, 30.0, H, W)
    c.t, c.k = t, int(t * 30)
    return c


def osc(img=None, t=0.0, **p) -> np.ndarray:
    img = np.zeros((H, W, 3), np.float32) if img is None else img
    return O.oscilador(img, {**O.POR_DEFECTO["oscilador"], "avance": 0.0, **p}, ctx(t))


def test_las_lineas_dan_las_vueltas_que_dice_la_perilla():
    for giro, perfil, quiere in ((0, lambda x: x[:, 0, 0], 6), (90, lambda x: x[0, :, 0], 6 * W / H)):
        x = perfil(osc(cantidad=6, giro=giro))
        assert np.argmax(np.abs(np.fft.rfft(x - x.mean()))) == pytest.approx(quiere, abs=1)
        assert x.min() < 0.02 and x.max() > 0.98


def test_los_rayos_no_tienen_costura():
    """Con una cantidad que no es entera, la vuelta no cerraría: se redondea."""
    x = osc(forma="rayos", cantidad=5.4)[..., 0]
    izquierda = x[:, : W // 2 - 10]
    arriba, abajo = izquierda[H // 2 - 1], izquierda[H // 2]     # a los dos lados del corte del arcotangente
    assert np.abs(arriba - abajo).max() < 0.25


def test_avanzar_una_vuelta_lo_deja_igual():
    a, b, c = osc(avance=0.5, t=0), osc(avance=0.5, t=2.0), osc(avance=0.5, t=1.0)
    assert np.allclose(a, b, atol=1e-3)
    assert np.allclose(a + c, 1, atol=1e-3)                      # media vuelta: el negativo
    assert np.allclose(osc(fase=0.5), c, atol=1e-3)              # y la fase es lo mismo, sin el tiempo


def test_lo_que_entra_tuerce_la_onda_por_sus_formas_y_no_por_su_textura():
    quieta = osc(cantidad=6, mueve=0.5)
    gris = np.full((H, W, 3), 0.125, np.float32)
    assert np.allclose(osc(gris, cantidad=6, mueve=0.5), osc(cantidad=6, fase=-0.25), atol=2e-3)   # 0,5 × 4 × 0,125
    grano = np.repeat(np.random.default_rng(1).random((H, W, 1)).astype(np.float32), 3, axis=2)
    aspera, suave = (np.abs(np.diff(osc(grano, cantidad=6, mueve=0.5, suave=s)[..., 0], axis=1)).mean() for s in (0.0, 0.6))
    assert suave < aspera / 4
    assert np.abs(np.diff(quieta[..., 0], axis=1)).max() < 1e-5


@pytest.mark.parametrize("entra", O.ENTRA)
def test_cada_manera_de_entrar_queda_entre_negro_y_blanco(entra):
    img = np.random.default_rng(2).random((H, W, 3)).astype(np.float32)
    x = osc(img, entra=entra, forma="nubes", cantidad=3)
    assert x.shape == img.shape and x.dtype == np.float32 and x.min() >= 0 and x.max() <= 1
    assert np.allclose(osc(img, entra=entra, mezcla=0.0), img)


def test_la_llave_solo_toca_lo_oscuro():
    img = np.full((H, W, 3), 0.8, np.float32)
    img[:, : W // 2] = 0.1
    x = osc(img, entra="llave", umbral=0.45)
    assert np.allclose(x[:, W // 2 + 2:], 0.8)
    assert x[:, : W // 2 - 2].std() > 0.3


def test_el_pliegue_dobla_la_curva():
    v = np.linspace(0, 1, 101)
    assert np.allclose(O.plegar(v * 0.999, 0), v, atol=2e-3)                    # sin dobleces, lo mismo
    uno = O.plegar(v * 0.999, 1)
    assert uno[50] > 0.99 and uno[0] == 0 and uno[-1] < 0.01                    # el blanco vuelve a negro
    siete = O.plegar(np.linspace(0, 0.999, 2000), 7)
    assert np.sum((siete[1:-1] > siete[:-2]) & (siete[1:-1] >= siete[2:])) == 4   # cuatro crestas
    img = np.random.default_rng(3).random((H, W, 3)).astype(np.float32)
    por_luz = O.pliegue(img, {**O.POR_DEFECTO["pliegue"]}, ctx())
    por_canal = O.pliegue(img, {**O.POR_DEFECTO["pliegue"], "por": "canal"}, ctx())
    assert np.allclose(por_luz[..., 0], por_luz[..., 2]) and not np.allclose(por_canal[..., 0], por_canal[..., 2], atol=0.1)


def test_el_contorno_esta_en_el_borde_y_tiene_su_color():
    img = np.zeros((H, W, 3), np.float32)
    img[:, W // 2:] = (0.9, 0.1, 0.1)
    x = O.contorno(img, {**O.POR_DEFECTO["contorno"], "fuerza": 2.0}, ctx())
    assert x[:, W // 2 - 1: W // 2 + 1, 0].min() > 0.9
    assert x[:, : W // 2 - 8].max() < 0.01 and x[:, W // 2 + 8:].max() < 0.01
    assert x[H // 2, W // 2, 0] > 1.5 * x[H // 2, W // 2, 2]


def test_uno_detras_de_otro_el_primero_mueve_al_segundo():
    solo = [{"aparato": "oscilador", "giro": 90, "avance": 0}]
    dos = [{"aparato": "oscilador", "forma": "circulos", "cantidad": 2, "avance": 0}, {"aparato": "oscilador", "giro": 90, "avance": 0, "mueve": 0.4}]
    negro = np.zeros((H, W, 3), np.uint8)
    a, b = (A.procesar_cuadro(negro, *A.preparar(c)[:2], ctx()) for c in (solo, dos))
    filas = lambda x: np.abs(x[10].astype(int) - x[H // 2].astype(int)).mean()   # noqa: E731
    assert filas(a) < 2 and filas(b) > 20          # las barras rectas dejan de serlo


def test_el_avance_no_se_conecta():
    assert "cuenta el tiempo" in A.errores([{"aparato": "oscilador", "clavijas": {"avance": {"bajo": 1}}}])[0]
    assert A.errores([{"aparato": "oscilador", "clavijas": {"fase": {"bajo": 1}}}]) == []


@con_ffmpeg
def test_un_video_sin_material_dura_y_suena_lo_pedido(tmp_path):
    tono = tmp_path / "tono.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "aevalsrc='0.5*sin(2*PI*80*t)*gt(mod(t,1),0.5)':d=6:s=44100", str(tono)], check=True)
    negro = A.sin_material(tmp_path, 2.0, "160x90", 24, tono, desde=1.0)
    s = A.procesar(negro, tmp_path / "s.mp4", [{"aparato": "oscilador", "clavijas": {"fase": {"bajo": 0.2}}}], callado=True)
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,nb_frames", "-of", "json", str(s)],
                                  capture_output=True, text=True, check=True).stdout)["streams"]
    v = next(x for x in d if x["codec_type"] == "video")
    assert (v["width"], v["height"], int(v["nb_frames"])) == (160, 90, 48)
    assert any(x["codec_type"] == "audio" for x in d)
    with pytest.raises(SystemExit):
        A.sin_material(tmp_path, 2.0, "grande", 24)
