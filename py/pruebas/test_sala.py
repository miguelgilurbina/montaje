"""Pruebas del perfil `sala` de `limpiar-voz` (`py/montaje/sala.py`), con una «voz» de la que se sabe todo: qué es
voz, qué es ruido y dónde está cada pausa.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import sala as S  # noqa: E402

SR = S.SR
con_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sin ffmpeg")


def db(y: np.ndarray) -> float:
    return float(10 * np.log10(np.mean(np.square(y, dtype=np.float64)) + 1e-20))


def voz(segundos: float = 12.0, semilla: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """Sílabas (armónicos con un tono que se mueve, y cada tanto una «s» sola, aguda y suave) en frases de 2 s con 1 s de
    pausa. Devuelve la voz (−30 dB) y una máscara de dónde suena."""
    azar = np.random.default_rng(semilla)
    n = int(segundos * SR)
    y, suena = np.zeros(n), np.zeros(n, bool)
    t = 0.5
    while t < segundos - 0.4:
        if (t - 0.5) % 3.0 > 2.0:
            t += 0.05
            continue
        dura = azar.uniform(0.12, 0.2)
        i, k = int(t * SR), int(dura * SR)
        x = np.arange(k) / SR
        if azar.random() < 0.2:
            s = np.diff(azar.standard_normal(k + 2), 2) * 0.05
        else:
            f = azar.uniform(110, 160)
            s = sum(np.sin(2 * np.pi * f * h * x + azar.uniform(0, 6)) / h for h in range(1, 30))
        y[i: i + k] = s[: n - i] * np.hanning(k)[: n - i]
        suena[i: i + k] = True
        t += dura + 0.02
    return (y * 10 ** (-30 / 20) / np.sqrt(np.mean(y[suena] ** 2))).astype(np.float32), suena


def sala_en_silencio(n: int, nivel: float, semilla: int = 9) -> np.ndarray:
    """Ruido de sala: más fuerte abajo que arriba, como el de verdad."""
    from scipy.signal import lfilter

    r = lfilter([1], [1, -0.97], np.random.default_rng(semilla).standard_normal(n))
    return (r * 10 ** (nivel / 20) / np.sqrt(np.mean(r ** 2))).astype(np.float32)


def fidelidad(x: np.ndarray, limpio: np.ndarray) -> float:
    """dB de voz sobre todo lo demás (SI-SDR)."""
    a = np.dot(x, limpio) / np.dot(limpio, limpio)
    return float(10 * np.log10(np.sum((a * limpio) ** 2) / np.sum((x - a * limpio) ** 2)))


def test_los_tramos_se_leen_en_segundos_o_en_minutos():
    assert S.leer_tramos("516.8-535.75, 9:32.3-9:37.3") == [(516.8, 535.75), (pytest.approx(572.3), pytest.approx(577.3))]
    for malo in ("516.8", "20-10", "a-b", "1-2-3"):
        with pytest.raises(SystemExit):
            S.leer_tramos(malo)


def test_la_pausa_elegida_no_trae_la_cola_de_la_voz_ni_silencio_digital():
    n = 6 * SR
    y = sala_en_silencio(n, -70)
    cola = np.exp(-np.arange(SR) / SR * 9) * 0.02 * np.random.default_rng(1).standard_normal(SR)
    y[: 2 * SR] += voz(2.0)[0]
    y[2 * SR: 3 * SR] += cola.astype(np.float32)          # la sala sigue sonando 1 s después de la frase
    y[int(5.0 * SR): int(5.5 * SR)] = 0                   # un corte mudo
    a, b = S.pausa_mas_quieta(y)
    assert 2.6 <= a and b <= 5.05, (a, b)


@pytest.mark.parametrize("ruido", [-70, -50, -40])
def test_el_ruido_baja_tambien_bajo_la_voz_con_cualquier_nivel(ruido):
    """`afftdn` con un piso fijo dejaba de restar cuando el ruido era fuerte: aquí sale de la muestra."""
    limpia, suena = voz()
    r = sala_en_silencio(len(limpia), ruido)
    sale = S.reducir_ruido(limpia + r, sala_en_silencio(SR, ruido, semilla=77), 10)
    assert len(sale) == len(limpia)
    quieto = ~np.convolve(suena, np.ones(4096), "same").astype(bool)
    assert -10.5 < db(sale[quieto]) - db(r[quieto]) < -5
    antes, ahora = fidelidad((limpia + r)[suena], limpia[suena]), fidelidad(sale[suena], limpia[suena])
    assert ahora > antes + (2 if ruido > -60 else -0.5), (antes, ahora)


def test_sin_ruido_la_voz_pasa_igual():
    limpia, suena = voz()
    sale = S.reducir_ruido(limpia, sala_en_silencio(SR, -95), 10)
    assert fidelidad(sale[suena], limpia[suena]) > 35


def test_las_pausas_bajan_lo_pedido_y_las_consonantes_no():
    limpia, suena = voz()
    y = limpia + sala_en_silencio(len(limpia), -70)
    g = S.ganancia_de_pausas(y, (2.7, 3.3), 12)
    g_db = 20 * np.log10(g)
    assert g_db.min() > -12.1
    assert g_db[int(2.8 * SR): int(3.2 * SR)].max() < -11    # el medio de una pausa, entero
    centro = suena & (np.abs(limpia) > 10 ** (-60 / 20))     # también las «s», que no tienen graves
    assert np.mean(g_db[centro] < -1) < 0.002


def test_el_mejor_microfono_gana_a_la_mezcla_que_se_cancela():
    limpia, _ = voz()
    k = round(SR / 2000 / 2)                                 # medio período de 2 kHz: ahí la mezcla se anula
    a = limpia + sala_en_silencio(len(limpia), -70, 1)
    b = np.roll(limpia, k) + sala_en_silencio(len(limpia), -60, 2)
    mejor, perdia = S.mejor_microfono(np.stack([b, a], axis=1))
    assert mejor == 1
    assert perdia > 2


def test_el_eco_baja_con_dos_microfonos():
    from scipy.signal import fftconvolve

    limpia, suena = voz(16)
    def sala(semilla, rt=0.8):
        t = np.arange(int(rt * SR)) / SR
        h = np.random.default_rng(semilla).standard_normal(len(t)) * 10 ** (-3 * t / rt)
        h[: int(0.002 * SR)] = 0
        h /= np.sqrt(np.sum(h ** 2))
        h[0] = 1
        return h
    H = [sala(1), sala(2)]
    y = np.stack([fftconvolve(limpia, h)[: len(limpia)] for h in H], axis=1) + 1e-5 * np.random.default_rng(3).standard_normal((len(limpia), 2))
    cerca = fftconvolve(limpia, H[0][: int(0.048 * SR)])[: len(limpia)]   # la voz y sus primeros rebotes
    sale = S.quitar_eco(y.astype(np.float32))
    assert sale.shape == y.shape
    assert fidelidad(sale[:, 0], cerca) > fidelidad(y[:, 0], cerca) + 3


def test_lo_suave_perdido_se_nota_aunque_las_bandas_no_cambien():
    limpia, suena = voz()
    y = limpia + sala_en_silencio(len(limpia), -70)
    e = np.repeat(S.nivel(y, 0.02, 0.01), int(0.01 * SR))
    e = np.concatenate([e, np.full(len(y) - len(e), e[-1])])
    comida = np.where(e < np.percentile(e, 90) - 12, y * 0.4, y)          # una compuerta torpe: baja 8 dB todo lo suave
    assert max(abs(v) for v in S.cambio_por_bandas(y, comida)[:3]) < 0.5
    assert S.suave_tocada(y, comida, -70) > 0.2
    assert S.suave_tocada(y, y, -70) == 0


# ── De punta a punta ────────────────────────────────────────────────────────

@pytest.fixture
def charla(tmp_path):
    """Un video como el de un celular: dos micrófonos y el sonido que empieza 80 ms después que la imagen."""
    limpia, _ = voz(9)
    y = np.stack([limpia + sala_en_silencio(len(limpia), -60, s) for s in (1, 2)], axis=1)
    sf.write(str(tmp_path / "a.wav"), y, SR, subtype="FLOAT")
    ruta = tmp_path / "charla.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=160x90:r=25:d=9.08", "-itsoffset", "0.08", "-i", str(tmp_path / "a.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-b:a", "256k",
                    "-metadata", "location=+00.0000-000.0000/", str(ruta)], check=True)
    return ruta


def imagen(ruta: Path) -> str:
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(ruta), "-map", "0:v:0", "-c", "copy", "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout


@con_ffmpeg
def test_el_video_vuelve_con_la_misma_imagen_y_el_sonido_en_su_lugar(charla, capsys):
    huella = hashlib.sha256(charla.read_bytes()).hexdigest()
    destino = S.limpiar(str(charla), video="")
    dicho = capsys.readouterr().out
    assert hashlib.sha256(charla.read_bytes()).hexdigest() == huella, "el original se tocó"
    final, antes = destino.with_suffix(".mp4"), destino.with_name("charla-sala-antes.wav")
    assert imagen(final) == imagen(charla)
    # La voz empieza 80 ms después que la imagen y ahí tiene que seguir. Se mide contra la grabación de origen y con otro
    # lector: con `leer` de los dos lados, un error en `leer` se daría la razón a sí mismo (pasó al escribir esto).
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(final), "-filter_complex", f"anullsrc=r={SR}:cl=mono:d=9[n];[n][0:a]amix=inputs=2:normalize=0[m]",
                    "-map", "[m]", "-ac", "1", "-c:a", "pcm_f32le", str(charla.with_name("puesto.wav"))], check=True)
    puesto, origen = (sf.read(str(charla.with_name(n)), dtype="float32", always_2d=True)[0].mean(axis=1) for n in ("puesto.wav", "a.wav"))
    assert abs(S.retraso(puesto, origen) - 0.08 * SR) < 0.002 * SR
    assert "aviso" not in dicho
    # A la misma sonoridad las dos, y la limpia con las pausas más abajo.
    a, d = (S.leer(r, canales=1)[:, 0] for r in (antes, destino))
    assert abs(S._sonoridad(antes)[0] + 16) < 0.3 and abs(S._sonoridad(destino)[0] + 16) < 0.3
    assert S.medir(d)["distancia"] > S.medir(a)["distancia"] + 5
    # Las coordenadas de dónde se grabó no pasan.
    datos = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "json", str(final)], capture_output=True, text=True).stdout)
    assert not [k for k in datos["format"].get("tags", {}) if "location" in k]


@con_ffmpeg
def test_los_tramos_se_unen_con_su_largo_exacto(charla, tmp_path):
    destino = S.limpiar(str(charla), salida=str(tmp_path / "t.wav"), tramos="3.5-5.5,0.4-1.9")
    assert len(S.leer(destino, canales=1)) == round(3.5 * SR)
    y = S.leer(charla, canales=1)[:, 0]
    junto = np.concatenate([y[round(3.5 * SR): round(5.5 * SR)], y[round(0.4 * SR): round(1.9 * SR)]])
    assert abs(S.retraso(S.leer(destino, canales=1)[:, 0], junto)) < 0.002 * SR


@con_ffmpeg
def test_lo_que_no_se_puede_se_dice(charla, tmp_path):
    for malo in (dict(tramos="1-2", video=""),                     # cortar la imagen obliga a recodificar
                 dict(tramos="1-200"),                             # pasa del final
                 dict(pausa="1-1.1"),                              # no alcanza para aprender el ruido
                 dict(salida=str(charla), video="")):              # pisaría el original
        with pytest.raises(SystemExit):
            S.limpiar(str(charla), **malo)


def test_el_cambio_por_bandas_mide_lo_que_cambio():
    from scipy.signal import butter, sosfiltfilt

    limpia, _ = voz()
    medios = sosfiltfilt(butter(4, (1000, 4000), "band", fs=SR, output="sos"), limpia)
    cambio = S.cambio_por_bandas(limpia, (limpia + medios).astype(np.float32))     # +6 dB sólo entre 1 y 4 kHz
    assert abs(cambio[0]) < 0.3 and abs(cambio[1]) < 0.7 and 5 < cambio[2] < 6.5
