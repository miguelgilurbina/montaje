"""Pruebas del mezclador de dos videos (`py/montaje/mezclador.py`).

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import mezclador as Z  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sin ffmpeg")
H, W = 90, 160


def numerado(ruta: Path, cuadros: int, fps: int, base: int = 0, paso: int = 4, tam=(W, H)) -> Path:
    """Un video liso cuyo gris dice qué cuadro es."""
    ancho, alto = tam
    crudo = b"".join(np.full((alto, ancho, 3), base + paso * k, np.uint8).tobytes() for k in range(cuadros))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ancho}x{alto}", "-r", str(fps), "-i", "-",
                    "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p", str(ruta)], input=crudo, check=True)
    return ruta


def grises(ruta: Path) -> np.ndarray:
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(crudo, np.uint8).reshape(-1, H, W).astype(float)


def test_b_va_cuadro_a_cuadro_y_da_la_vuelta(tmp_path):
    b = Z.Segundo(numerado(tmp_path / "b.mp4", 30, 30), W, H, 30.0)
    assert [round(b.cuadro(n)[0, 0, 0] / 4) for n in (0, 1, 2, 2, 28, 29, 30, 31, 10)] == [0, 1, 2, 2, 28, 29, 0, 1, 10]
    b.cerrar()


def test_b_a_otros_cuadros_por_segundo_va_a_su_velocidad(tmp_path):
    b = Z.Segundo(numerado(tmp_path / "b.mp4", 30, 15, paso=8), W, H, 30.0)      # dos segundos a 15
    assert b.total == 60
    assert [round(b.cuadro(n)[0, 0, 0] / 8) for n in (0, 20, 40, 58)] == [0, 10, 20, 29]
    b.cerrar()


def test_b_llena_el_cuadro_de_a_sin_deformarse(tmp_path):
    alto = tmp_path / "alto.mp4"       # vertical, con una franja blanca al medio
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=90x160:r=30:d=1,drawbox=x=0:y=60:w=90:h=40:color=white:t=fill",
                    "-pix_fmt", "yuv420p", str(alto)], check=True)
    b = Z.Segundo(alto, W, H, 30.0)
    x = b.cuadro(0)[..., 0]
    b.cerrar()
    assert x.shape == (H, W) and x[:, 0].min() < 20 and x[H // 2].min() > 235    # ni barras a los lados ni recorte de más
    assert abs((x[:, W // 2] > 128).sum() - 40 * W / 90) <= 3


def test_el_video_entero_no_tiene_costuras(tmp_path):
    """Con B por número de cuadro, da lo mismo en cuántos pedazos se procese."""
    a, b = numerado(tmp_path / "a.mp4", 60, 30, base=200, paso=0), numerado(tmp_path / "b.mp4", 45, 30)
    s = A.procesar(a, tmp_path / "s.mp4", [{"aparato": "otra", "archivo": str(b), "desde": 0.0}], callado=True, pedazo=8, crf=0)
    g = grises(s)[:, H // 2, W // 2]
    esperado = np.array([4 * (k % 45) for k in range(60)])
    assert np.abs(g - esperado).max() <= 3


def test_por_turnos_corta_en_el_golpe(tmp_path):
    a, b = numerado(tmp_path / "a.mp4", 60, 30, base=200, paso=0), numerado(tmp_path / "b.mp4", 60, 30, base=20, paso=0)
    musica = {"beats": [0.0, 0.5, 1.0, 1.5], "primeros_tiempos": [0.0], "energia": [1.0] * 4, "bpm": 120.0}
    s = A.procesar(a, tmp_path / "s.mp4", [{"aparato": "otra", "archivo": str(b), "mezcla": 0.0, "clavijas": {"mezcla": {"turno": 1}}}],
                   callado=True, musica=musica)
    es_b = grises(s)[:, H // 2, W // 2] < 100
    assert es_b.tolist() == [False] * 15 + [True] * 15 + [False] * 15 + [True] * 15


@pytest.mark.parametrize("forma", Z.FORMAS)
def test_la_cortina_va_de_nada_a_todo(forma):
    p = {**Z.POR_DEFECTO["otra"], "forma": forma}
    for cantidad in (1.0, 7.0):
        parte = [Z.cortina({**p, "cantidad": cantidad, "posicion": x}, H, W).mean() for x in (0.0, 0.25, 0.5, 0.75, 1.0)]
        assert parte[0] == 0 and parte[-1] == 1 and all(b > a for a, b in zip(parte, parte[1:])), (forma, cantidad, parte)


def test_la_llave_deja_a_donde_no_dice():
    ctx = A.Contexto(1, 30.0, H, W)
    ctx.original = np.zeros((H, W, 3), np.float32) + 0.5
    a = np.full((H, W, 3), 0.9, np.float32)
    a[:, : W // 2] = 0.05
    x = Z.otra(a, {**Z.POR_DEFECTO["otra"], "entra": "llave", "donde": "oscuro", "umbral": 0.4, "suave": 0.05}, ctx)
    assert np.allclose(x[:, : W // 2 - 8], 0.5, atol=0.01) and np.allclose(x[:, W // 2 + 8:], 0.9, atol=0.01)


def test_sin_archivo_b_es_el_mismo_video_mas_adelante(tmp_path):
    a = numerado(tmp_path / "a.mp4", 60, 30)
    s = A.procesar(a, tmp_path / "s.mp4", [{"aparato": "otra", "desde": 0.5}], callado=True, crf=0)
    g = grises(s)[:, H // 2, W // 2]
    assert abs(g[10] - 4 * 25) <= 3 and abs(g[50] - 4 * 5) <= 3                  # y al final, da la vuelta


def test_lo_que_falta_se_dice(tmp_path):
    assert "no encuentro" in A.errores([{"aparato": "otra", "archivo": "no-existe.mp4"}])[0]
    c = Z.con_archivo({"aparatos": [{"aparato": "cinta"}, {"aparato": "otra"}, {"aparato": "otra", "archivo": "x.mp4"}]}, "b.mp4")
    assert [a.get("archivo") for a in c["aparatos"]] == [None, "b.mp4", "x.mp4"]
    # El `desde` de un estilo es para mezclarse consigo mismo: con otro video, se empieza por su principio.
    c = Z.con_archivo({"aparatos": [{"aparato": "otra", "desde": 10.5}]}, "b.mp4")
    assert c["aparatos"][0]["desde"] == 0.0
