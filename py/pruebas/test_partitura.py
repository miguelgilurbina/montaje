"""Pruebas de la partitura de la mesa (`py/montaje/partitura.py`) y de las varias cadenas en una pasada.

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
from montaje import partitura as P  # noqa: E402

con_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sin ffmpeg")
#: 16 golpes a 120: 4 compases de 2 s; el cuarto, el más fuerte, y el primero, el más suave.
MUSICA = {"beats": [0.5 * k for k in range(16)], "primeros_tiempos": [0.0, 2.0, 4.0, 6.0], "bpm": 120.0,
          "energia": [0.1] * 4 + [0.9] * 4 + [0.2] * 4 + [1.0] * 4, "secciones": [{"ini": 0, "fin": 4}, {"ini": 4, "fin": 8}]}
VHS, NIEVE, TINTAS = "vhs-de-la-casa", "antena-lejana", "colorizador-de-tintas"


def ventanas(texto: str) -> list:
    return [(c["nombre"], c["ventanas"], c["fundido"]) for c in P.leer(texto, MUSICA, 8.0)]


@pytest.mark.parametrize("cuando, quiere", [
    ("1 - 3.5", [(1.0, 3.5)]), ("0:01 - 0:03,5", [(1.0, 3.5)]), ("6 - fin", [(6.0, 8.0)]), ("5 a 99", [(5.0, 8.0)]), ("todo", [(0.0, 8.0)]),
    ("compas 2", [(2.0, 4.0)]), ("compás 2 - 3", [(2.0, 6.0)]), ("compases 3 - 4", [(4.0, 8.0)]), ("golpe 2 - 4", [(0.5, 2.0)]),
    ("seccion 2", [(4.0, 8.0)]), ("fuerte", [(6.0, 8.0)]), ("suave", [(0.0, 2.0)]),
    ("cada 2 compases", [(0.0, 4.0), (4.0, 8.0)]), ("cada 8 golpes", [(0.0, 4.0), (4.0, 8.0)]),
])
def test_cuando(cuando, quiere):
    assert ventanas(f"{cuando}   {VHS}") == [(VHS, quiere, 0.0)]


def test_los_compases_fuertes_que_van_seguidos_son_un_tramo():
    largo = {"beats": [0.5 * k for k in range(36)], "primeros_tiempos": [2.0 * k for k in range(9)], "bpm": 120.0,
             "energia": [e for e in (0.1, 0.2, 0.9, 0.95, 0.3, 0.2, 0.1, 0.8, 0.2) for _ in range(4)]}
    assert P.leer(f"fuerte {VHS}", largo, 18.0)[0]["ventanas"] == [(4.0, 8.0), (14.0, 16.0)]
    assert P.leer(f"suave {VHS}", largo, 18.0)[0]["ventanas"][0] == (0.0, 4.0)      # los que empatan entran juntos


def test_varias_cadenas_se_turnan():
    assert ventanas(f"cada 1 compas  {VHS}, limpio, {NIEVE}") == [
        (VHS, [(0.0, 2.0), (6.0, 8.0)], 0.0), ("limpio", [(2.0, 4.0)], 0.0), (NIEVE, [(4.0, 6.0)], 0.0)]


def test_el_fundido_de_cada_linea_y_el_de_todas():
    texto = f"todo {VHS}\n2 - 4 {NIEVE} fundido 0,5   # entra despacio\nfundido = 0.2\n"
    assert [f for _, _, f in ventanas(texto)] == [0.2, 0.5]


def test_lo_de_abajo_tapa_a_lo_de_arriba():
    capas = P.leer(f"todo {VHS}\ncompas 2 {NIEVE}\n3 - 5 limpio", MUSICA, 8.0)
    assert P.resumen(capas, 8.0) == [(0.0, 2.0, VHS), (2.0, 3.0, NIEVE), (3.0, 5.0, "limpio"), (5.0, 8.0, VHS)]


@pytest.mark.parametrize("linea, dice", [
    ("0 - 4 no-existe", "no hay un estilo"), ("4 - 2 limpio", "antes de empezar"), ("9 - 12 limpio", "después del final"),
    ("compas 40 limpio", "4 compases"), ("compas 0 limpio", "desde 1"), ("a veces limpio", "no entiendo"), ("0 - 3", "falta qué va"),
    (f"0 - 3 {VHS}, limpio", "se turnan"), ("", "vacía"),
])
def test_lo_que_no_se_entiende_se_dice_con_su_linea(linea, dice):
    with pytest.raises(ValueError, match=dice):
        P.leer("# título\n" + linea, MUSICA, 8.0)


@pytest.mark.parametrize("estilo, aparato", [("la-ventana-que-no-responde", "ventana"), ("el-escaner-que-se-mueve", "escaner"), ("pixeles-ordenados", "orden")])
def test_un_efecto_por_momentos_tiene_el_suyo_al_empezar(estilo, aparato):
    from montaje import averia

    c = P.leer(f"31 - 35 {estilo}", None, 60.0)[0]["cadena"]
    pasos, _, semilla = A.preparar(c)
    n = next(k for k, (nombre, _) in enumerate(pasos) if nombre == aparato)
    momentos = averia.momentos_en(semilla * 100 + n, aparato, 31.0, 35.0, pasos[n][1]["cada"], pasos[n][1]["dura"])
    assert any(31.0 - 0.06 <= a < 31.3 for a, _ in momentos), momentos


def test_sin_cancion_lo_dice():
    with pytest.raises(ValueError, match="golpes de la canción"):
        P.leer(f"fuerte {VHS}", None, 8.0)
    assert P.leer(f"0 - 3 {VHS}", None, 8.0)


def test_la_propuesta_se_puede_leer_y_deja_aire():
    texto = P.proponer(MUSICA, 8.0)
    tramos = P.resumen(P.leer(texto, MUSICA, 8.0), 8.0)
    assert sum(b - a for a, b, que in tramos if que == "limpio") >= 1.5
    assert texto == P.proponer(MUSICA, 8.0) and texto != P.proponer(MUSICA, 8.0, semilla=5)


# ── El motor: varias cadenas en una pasada ─────────────────────────────────

def video(ruta: Path, audio: bool = False) -> Path:
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=24:d=4"]
    if audio:
        cmd += ["-f", "lavfi", "-i", "sine=f=440:d=4:r=44100", "-c:a", "aac"]
    subprocess.run([*cmd, "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p", str(ruta)], check=True)
    return ruta


def cuadros(ruta: Path) -> np.ndarray:
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(crudo, np.uint8).reshape(-1, 90, 160, 3).astype(int)


@con_ffmpeg
def test_cada_cadena_va_en_su_tramo_y_parte_del_original(tmp_path):
    v = video(tmp_path / "v.mp4")
    negativo = [{"aparato": "pliegue", "dobleces": 0.0, "corrimiento": 0.5, "por": "canal"}]
    gris = [{"aparato": "pliegue", "dobleces": 0.0}]
    solo = {k: cuadros(A.procesar(v, tmp_path / f"{k}.mp4", c, callado=True, crf=0)) for k, c in (("n", negativo), ("g", gris))}
    juntas = cuadros(A.procesar(v, tmp_path / "j.mp4", None, callado=True, crf=0, pedazo=10, capas=[
        {"cadena": {"aparatos": negativo}, "ventanas": [(0.0, 3.0)], "fundido": 0.0}, {"cadena": {"aparatos": gris}, "ventanas": [(1.0, 2.0)], "fundido": 0.0},
        {"cadena": None, "ventanas": [(2.5, 2.75)], "fundido": 0.0}]))
    original = cuadros(A.procesar(v, tmp_path / "o.mp4", None, callado=True, crf=0, capas=[{"cadena": None, "ventanas": None, "fundido": 0.0}]))
    for desde, hasta, quiere in ((0, 24, solo["n"]), (24, 48, solo["g"]), (48, 60, solo["n"]), (60, 66, original), (66, 72, solo["n"]), (72, 96, original)):
        assert np.abs(juntas[desde:hasta] - quiere[desde:hasta]).mean() < 1.5, (desde, hasta)
    assert np.abs(solo["n"] - solo["g"]).mean() > 20


@con_ffmpeg
def test_una_memoria_que_se_abre_tarde_no_depende_de_los_pedazos(tmp_path):
    v = video(tmp_path / "v.mp4")
    eco = {"aparatos": [{"aparato": "tiempo", "mapa": "lado", "atras": 0.5}]}
    uno, otro = (cuadros(A.procesar(v, tmp_path / f"{p}.mp4", None, callado=True, crf=0, pedazo=p, capas=[
        {"cadena": eco, "ventanas": [(1.5, 3.0)], "fundido": 0.1}])) for p in (8, 48))
    assert np.abs(uno - otro).max() <= 2


@con_ffmpeg
def test_el_sonido_de_cada_cadena_va_en_su_tramo(tmp_path):
    import soundfile as sf

    v = video(tmp_path / "v.mp4", audio=True)
    aire = {"aparatos": [{"aparato": "antena", "nieve": 0.6, "sonido": "aire"}]}
    s = A.procesar(v, tmp_path / "s.mp4", None, callado=True, capas=[{"cadena": aire, "ventanas": [(1.0, 2.0)], "fundido": 0.0}])
    for n, r in (("antes", v), ("despues", s)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(r), "-ac", "1", "-ar", "44100", "-c:a", "pcm_f32le", str(tmp_path / f"{n}.wav")], check=True)
    (x, _), (y, _) = (sf.read(tmp_path / f"{n}.wav") for n in ("antes", "despues"))

    def otro_que_el_tono(z, a, b):
        e = np.abs(np.fft.rfft(z[int(a * 44100): int(b * 44100)] * np.hanning(int((b - a) * 44100)))) ** 2
        f = np.fft.rfftfreq(int((b - a) * 44100), 1 / 44100)
        return e[np.abs(f - 440) > 30].sum() / e.sum()

    assert otro_que_el_tono(y, 1.2, 1.8) > 20 * otro_que_el_tono(x, 1.2, 1.8)
    assert otro_que_el_tono(y, 2.4, 3.4) < 5 * otro_que_el_tono(x, 2.4, 3.4) + 1e-6
