"""Pruebas de las clavijas (`py/montaje/clavijas.py`) y del parche (`py/montaje/parche.py`).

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
from montaje import clavijas as C  # noqa: E402
from montaje import estilos as galeria  # noqa: E402
from montaje import parche as P  # noqa: E402

con_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="sin ffmpeg")
MUSICA = {"beats": [0.5 * k for k in range(20)], "primeros_tiempos": [2.0 * k for k in range(5)], "energia": [1.0] * 20, "bpm": 120.0}


def cuadro(k: int = 0, alto: int = 120, ancho: int = 160) -> np.ndarray:
    yy, xx = np.mgrid[0:alto, 0:ancho]
    luz = 40 + 150 * np.exp(-((xx - ancho * (0.3 + 0.01 * k)) ** 2 + (yy - alto / 2) ** 2) / 600)
    return np.repeat(luz[..., None], 3, axis=2).astype(np.uint8)


def correr(cadena, desde: int, hasta: int, sonido=None, musica=MUSICA) -> list[np.ndarray]:
    pasos, captura, semilla = A.preparar(cadena)
    ctx = A.Contexto(semilla, 30.0, 120, 160)
    ctx.musica, ctx.sonido, ctx.fin = musica, sonido, 10.0
    sale = []
    for k in range(desde, hasta):
        ctx.k, ctx.t = k, k / 30
        sale.append(A.procesar_cuadro(cuadro(k), pasos, captura, ctx))
    return sale


# ── Lo que mueve ───────────────────────────────────────────────────────────

def test_cada_fuente_se_queda_en_su_rango_y_no_salta():
    rampa = {"paso": 0.01, **{b: np.linspace(0, 1, 1000) for b in C.BANDAS}}
    for fuente in ("lento", "rapido", "vaiven(3)", "vaiven(3, triangulo)", "azar(1)", "golpe", "compas", *C.BANDAS, "tramo"):
        v = np.array([C.valor(fuente, t, 1, MUSICA, rampa, 0.5, t / 10) for t in np.arange(0, 9.5, 0.01)])
        abajo = -1 if C.leer_fuente(fuente)[0] in C.VAIVENES else 0
        assert v.min() >= abajo - 1e-6 and v.max() <= 1 + 1e-6, fuente
        assert v.max() - v.min() > 0.5, fuente
        if fuente not in ("golpe", "compas"):   # el golpe sí sube de una vez
            assert np.abs(np.diff(v)).max() < 0.1, fuente


def test_el_golpe_sube_en_el_golpe_y_se_apaga_antes_del_siguiente():
    assert C.valor("golpe", 1.0, 1, MUSICA) == pytest.approx(1)
    assert C.valor("golpe", 1.49, 1, MUSICA) < 0.02
    assert C.valor("golpe(2)", 1.49, 1, MUSICA) > 0.05      # cada dos golpes, se apaga en el doble
    assert C.valor("golpe", 0.2, 1, {**MUSICA, "beats": [1.0, 1.5]}) == 0   # antes del primero no hay nada


def test_el_turno_cambia_en_el_golpe():
    v = [C.valor("turno", t, 1, MUSICA) for t in (0.1, 0.49, 0.51, 0.99, 1.01)]
    assert v == [0, 0, 1, 1, 0]
    assert [C.valor("turno(2)", t, 1, MUSICA) for t in (0.6, 1.1, 1.6, 2.1)] == [0, 1, 1, 0]


def test_el_azar_depende_de_la_semilla_y_es_el_mismo_siempre():
    uno = [C.valor("azar(1)", t, 1) for t in np.arange(0, 20, 0.5)]
    assert uno == [C.valor("azar(1)", t, 1) for t in np.arange(0, 20, 0.5)]
    assert uno != [C.valor("azar(1)", t, 2) for t in np.arange(0, 20, 0.5)]
    # Los turnos se reparten: ni todos de un lado ni repetidos.
    dados = np.array([C._dado(1, n) for n in range(500)])
    assert abs(dados.mean()) < 0.1 and 0.5 < dados.std() < 0.65 and len(set(dados.round(6))) == 500


def test_las_bandas_oyen_lo_suyo():
    t = np.arange(4 * C.SR) / C.SR
    y = np.zeros(len(t), np.float32)
    y[(t >= 0.5) & (t < 1.5)] = 0.5 * np.sin(2 * np.pi * 80 * t[(t >= 0.5) & (t < 1.5)])
    y[(t >= 2.5) & (t < 3.5)] = 0.5 * np.sin(2 * np.pi * 6000 * t[(t >= 2.5) & (t < 3.5)])
    e = C.envolventes(y)
    en = lambda banda, s: C.valor(banda, s, 1, sonido=e)   # noqa: E731
    assert en("bajo", 1.0) > 0.9 and en("bajo", 3.0) < 0.1
    assert en("agudo", 3.0) > 0.9 and en("agudo", 1.0) < 0.1
    assert en("volumen", 1.0) > 0.9 and en("volumen", 3.0) > 0.9 and en("volumen", 2.2) < 0.2


def test_el_pulso_del_audio_da_el_tempo_y_el_uno():
    """Una canción a 120 con la caja más fuerte que todo, en el dos y el cuatro, y el bajo y el acorde en el uno."""
    n, sr = 24, C.SR
    t = np.arange(n * sr) / sr
    y = np.zeros(len(t), np.float32)
    azar = np.random.default_rng(1)
    for k in range(n * 2):
        i = int(k * 0.5 * sr)
        u = np.arange(min(sr // 4, len(y) - i)) / sr
        y[i: i + len(u)] += 0.2 * azar.standard_normal(len(u)) * np.exp(-60 * u)     # un platillo en cada golpe
        if k % 4 == 0:
            y[i: i + len(u)] += 0.35 * np.sin(2 * np.pi * 65 * u) * np.exp(-6 * u)
        if k % 2:
            y[i: i + len(u)] += 0.6 * azar.standard_normal(len(u)) * np.exp(-30 * u)
    acorde = np.array([[220.0, 261.6, 329.6], [196.0, 246.9, 293.7]])[(t // 2).astype(int) % 2]
    y += 0.05 * np.sin(2 * np.pi * acorde * t[:, None]).sum(axis=1)
    m = C.pulso(y.astype(np.float32))
    assert abs(m["bpm"] - 120) < 0.5
    unos = np.array(m["primeros_tiempos"][1:-1])
    assert np.abs(unos - 2 * np.round(unos / 2)).max() < 0.06


# ── En la mesa ─────────────────────────────────────────────────────────────

def test_una_clavija_mueve_su_perilla_y_no_se_sale_del_rango():
    p = {"aparato": "cinta", "tracking": 0.2, "generaciones": 2,
         "clavijas": {"tracking": {"volumen": 0.5}, "generaciones": {"volumen": 2}, "retraso_croma": {"lento": 1}}}
    pasos, _, _ = A.preparar([p])
    ctx = A.Contexto(1, 30.0, 120, 160)
    for suena, quiere in ((0.0, 0.2), (0.4, 0.4), (1.0, 0.7)):
        ctx.k += 1
        ctx.sonido = {"paso": 0.01, **{b: np.array([suena, suena]) for b in C.BANDAS}}
        q = A._en_este_instante("cinta", pasos[0][1], ctx)
        assert q["tracking"] == pytest.approx(quiere)
    assert q["generaciones"] == 6 and isinstance(q["generaciones"], int)      # tope del rango, y sigue siendo entera
    assert q["retraso_croma"] == pytest.approx(0)                             # el «auto» se mueve alrededor del cero
    assert pasos[0][1]["tracking"] == 0.2                                     # lo fijo no cambia: lo lee lo que suena


def test_la_clavija_se_suma_a_lo_grabado_a_mano():
    cadena = {"aparatos": [{"aparato": "antena", "clavijas": {"nieve": {"golpe": 0.5}}}],
              "automatizacion": [{"paso": 0, "perilla": "nieve", "puntos": [[0, 0.0], [10, 0.4]]}]}
    pasos, _, _ = A.preparar(cadena)
    ctx = A.Contexto(1, 30.0, 120, 160)
    ctx.musica, ctx.k, ctx.t = MUSICA, 150, 5.0
    assert A._en_este_instante("antena", pasos[0][1], ctx)["nieve"] == pytest.approx(0.2 + 0.5)


def test_sin_clavijas_la_mesa_hace_lo_de_siempre():
    con = [{"aparato": "cinta", "clavijas": {"tracking": {"bajo": 0.0}}}, {"aparato": "pantalla"}]
    sin = [{"aparato": "cinta"}, {"aparato": "pantalla"}]
    callado = {"paso": 0.01, **{b: np.zeros(5) for b in C.BANDAS}}
    for a, b in zip(correr(con, 0, 3, callado), correr(sin, 0, 3)):
        assert np.array_equal(a, b)


@pytest.mark.parametrize("cadena", [
    [{"aparato": "realimentacion", "mezcla": 0.3, "clavijas": {"mezcla": {"golpe": 0.5}, "zoom": {"lento": 0.2}}}],
    [{"aparato": "pantalla", "clavijas": {"persistencia": {"azar(1)": 1.2}, "curva": {"rapido": 0.5}}}],
    [{"aparato": "iman", "clavijas": {"fuerza": {"golpe": 0.6}}}, {"aparato": "camara", "clavijas": {"estela": {"lento": 1}}}],
])
def test_los_pedazos_no_dejan_costura(cadena):
    """Desde el principio o desde la mitad (con lo que `calentar` pide), el mismo cuadro."""
    pasos, _, _ = A.preparar(cadena)
    cal = A.calentar(pasos, 30.0)
    assert cal > 0
    entero = correr(cadena, 0, 200)[-1]
    pedazo = correr(cadena, max(0, 199 - cal), 200)[-1]
    d = np.abs(entero.astype(int) - pedazo.astype(int))
    assert d.max() <= 8 and d.mean() < 0.5     # `calentar` deja por diseño un 1 % de lo que recuerda


def test_lo_grabado_que_sube_tambien_se_calienta_para_el_peor_caso():
    quieta = {"aparatos": [{"aparato": "realimentacion", "mezcla": 0.1}]}
    sube = {**quieta, "automatizacion": [{"paso": 0, "perilla": "mezcla", "puntos": [[0, 0.1], [5, 0.85]]}]}
    assert A.calentar(A.preparar(sube)[0]) > 3 * A.calentar(A.preparar(quieta)[0])


@pytest.mark.parametrize("clavijas, dice", [
    ({"trackin": {"bajo": 1}}, "no tiene esa perilla"),
    ({"formato": {"bajo": 1}}, "de opciones"),
    ({"tracking": {"bombo": 1}}, "no hay nada que mueva"),
    ({"tracking": {"bajo": 9}}, "entre −2 y 2"),
    ({"tracking": {"bajo": True}}, "entre −2 y 2"),
    ({"tracking": {}}, "lo que la mueve"),
    ({"tracking": {"vaiven(0)": 1}}, "desde 0,1 s"),
    ([], "un objeto"),
])
def test_lo_que_esta_mal_se_dice(clavijas, dice):
    mal = A.errores([{"aparato": "cinta", "clavijas": clavijas}])
    assert len(mal) == 1 and dice in mal[0], mal


def test_las_perillas_de_ritmo_no_se_mueven_solas():
    assert "cuenta el tiempo" in A.errores([{"aparato": "pelicula", "clavijas": {"cuadros": {"bajo": 1}}}])[0]
    # Todas las perillas que los aparatos usan para recordar están en la lista: moverlas cambiaría cuánto se calienta
    # de un cuadro a otro.
    for nombre in ("pelicula", "consola", "casetera", "compresion", "sensor", "imprenta"):
        assert C.DE_RITMO & set(A.POR_DEFECTO[nombre]), nombre


def test_la_realimentacion_no_se_queda_prendida_por_una_clavija():
    mal = A.errores([{"aparato": "realimentacion", "mezcla": 0.8, "clavijas": {"mezcla": {"golpe": 0.5}}}])
    assert mal and "no se apaga" in mal[0]


def test_un_gesto_encima_no_pierde_las_clavijas():
    base = [{"aparato": "cinta", "clavijas": {"tracking": {"bajo": 0.5}}}, {"aparato": "pantalla"}]
    junta = A.componer(base, [{"aparato": "casetera", "pausa": 4.0}, {"aparato": "consola"}])
    assert [a["aparato"] for a in junta] == ["consola", "cinta", "casetera", "pantalla"]
    assert A.preparar(junta)[0][1][1]["_clavijas"] == {"tracking": {"bajo": 0.5}}


@con_ffmpeg
def test_un_video_mudo_dice_que_le_falta(tmp_path):
    mudo = tmp_path / "mudo.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=160x120:r=30:d=1", "-pix_fmt", "yuv420p", str(mudo)], check=True)
    with pytest.raises(SystemExit, match="no tiene audio"):
        A.procesar(mudo, tmp_path / "x.mp4", [{"aparato": "cinta", "clavijas": {"tracking": {"bajo": 1}}}], callado=True)
    A.procesar(mudo, tmp_path / "y.mp4", [{"aparato": "cinta", "clavijas": {"tracking": {"rapido": 1}}}], callado=True)
    assert (tmp_path / "y.mp4").exists()


@con_ffmpeg
def test_el_bajo_del_video_mueve_la_imagen_cuando_suena(tmp_path):
    """De punta a punta: un video con un bajo de 1 a 2 s, y la nieve que sube con él."""
    v = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=160x120:r=30:d=3", "-f", "lavfi", "-i",
                    "aevalsrc='0.5*sin(2*PI*80*t)*between(t,1,2)':d=3:s=44100", "-pix_fmt", "yuv420p", "-c:a", "aac", str(v)], check=True)
    s = A.procesar(v, tmp_path / "s.mp4", [{"aparato": "antena", "nieve": 0.0, "clavijas": {"nieve": {"bajo": 0.6}}}], callado=True)
    crudo = subprocess.run(["ffmpeg", "-v", "error", "-i", str(s), "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    ruido = np.frombuffer(crudo, np.uint8).reshape(-1, 120, 160).astype(float).std(axis=(1, 2))
    assert ruido[40:55].mean() > 5 * ruido[5:25].mean()
    assert ruido[80:88].mean() < 2 * ruido[5:25].mean() + 1


# ── El parche ──────────────────────────────────────────────────────────────

def test_toda_la_galeria_va_y_vuelve_por_el_parche():
    n = 0
    for e in galeria.leer():
        if e["tecnica"].get("comando") != "analogo":
            continue
        c = A.cadena_de_tecnica(e["tecnica"])
        assert A.preparar(P.leer(P.escribir(c))) == A.preparar(c), e["id"]
        n += 1
    assert n > 50


def test_el_parche_dice_lo_que_la_cadena():
    texto = """# la cinta que se suelta con el bajo
cinta            # la de la casa
  formato = EP
  tracking = 0.1 + bajo*0.6
  temblor = vaiven(8, triangulo)*0.3 - golpe(2)*0.2
  retraso_croma = auto + lento*0.1
antena
  nieve ~ [[0, 0.1], [2.5, 0.6]]
  fantasma = [[1.2, 0.3]]
colorizador
  tintas = ["#07090d", "#e6b43c"]   # dos
captura = muesca
semilla = 3
"""
    c = P.leer(texto)
    assert c["semilla"] == 3 and c["captura"] == "muesca"
    cinta = c["aparatos"][0]
    assert cinta["formato"] == "EP" and cinta["tracking"] == 0.1 and "temblor" not in cinta and cinta["retraso_croma"] is None
    assert cinta["clavijas"] == {"tracking": {"bajo": 0.6}, "temblor": {"vaiven(8, triangulo)": 0.3, "golpe(2)": -0.2}, "retraso_croma": {"lento": 0.1}}
    assert c["automatizacion"] == [{"paso": 1, "perilla": "nieve", "puntos": [[0, 0.1], [2.5, 0.6]]}]
    assert P.leer(P.escribir(c)) == {**c, "aparatos": P.leer(P.escribir(c))["aparatos"]}
    assert A.preparar(P.leer(P.escribir(c))) == A.preparar(c)


@pytest.mark.parametrize("texto, dice", [
    ("tracking = 1", "no tiene aparato"), ("cinto", "no hay un aparato"), ("cinta\n  trackin = 1", "línea 2"),
    ("cinta\n  tracking = 0.1 bajo*2", "no entiendo"), ("cinta\n  tracking = 0.1 + bajo", "no entiendo"),
    ("cinta\n  svideo = quizás", "sí o no"), ("cinta\n  tracking = 4", "entre 0 y 1"), ("", "no tiene aparatos"),
    ("cinta\n  tracking = 0.1 + bajo*0.2 + bajo*0.3", "dos veces"),
])
def test_el_parche_dice_que_no_entiende(texto, dice):
    with pytest.raises(ValueError, match=dice):
        P.leer(texto)


def test_una_clavija_encima_de_una_cadena():
    base = {"aparatos": [{"aparato": "cinta", "clavijas": {"tracking": {"bajo": 0.2}}}, {"aparato": "cinta"}]}
    c = P.conectar(P.conectar(base, "cinta.tracking = golpe*0.3"), "cinta2.desgaste = 0.4 + lento*0.2")
    assert c["aparatos"][0]["clavijas"] == {"tracking": {"bajo": 0.2, "golpe": 0.3}}
    assert c["aparatos"][1]["desgaste"] == 0.4 and c["aparatos"][1]["clavijas"] == {"desgaste": {"lento": 0.2}}
    assert base["aparatos"][0]["clavijas"] == {"tracking": {"bajo": 0.2}}      # la de partida no cambia
    with pytest.raises(SystemExit):
        P.conectar(base, "antena.nieve = bajo*1")
    json.dumps(c)


# ── El navegador hace lo mismo ─────────────────────────────────────────────

@pytest.mark.skipif(shutil.which("node") is None, reason="sin node")
def test_la_consola_mueve_las_perillas_igual_que_el_motor(tmp_path):
    raiz = Path(__file__).resolve().parents[2]
    rampa = [round(0.5 + 0.5 * np.sin(k / 37), 4) for k in range(1000)]
    sonido = {"paso": 0.01, "bajo": rampa, "medio": rampa[::-1], "agudo": rampa, "volumen": rampa, **MUSICA}
    fuentes = ["lento", "rapido", "vaiven(3)", "vaiven(3, triangulo)", "vaiven(2.5, sierra)", "vaiven(1.7, cuadrada)", "azar(1)", "azar(0.7)",
               "golpe", "golpe(2)", "turno", "turno(3)", "compas", "bajo", "medio", "brillo", "tramo"]
    tiempos = [round(0.137 * k, 4) for k in range(70)]
    guion = tmp_path / "compara.mts"
    guion.write_text(
        f"import {{valorDe, movida}} from {json.dumps((raiz / 'lib' / 'clavijas.ts').as_uri())};\n"
        f"const s = {json.dumps(sonido)}, f = {json.dumps(fuentes)}, ts = {json.dumps(tiempos)};\n"
        "const de = (t: number, semilla: number) => ({t, semilla, sonido: s, brillo: 0.3, tramo: t / 10});\n"
        "console.log(JSON.stringify({valores: f.map((x: string) => ts.map((t: number) => valorDe(x, de(t, 7)))),\n"
        "  movidas: ts.map((t: number) => movida(2, 1, 6, true, {bajo: 0.6, 'vaiven(3)': -0.8}, de(t, 7)))}));\n", encoding="utf-8")
    r = subprocess.run(["node", "--experimental-strip-types", "--no-warnings", str(guion)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-800:]
    d = json.loads(r.stdout)
    son = {"paso": 0.01, **{b: np.array(sonido[b]) for b in C.BANDAS}}
    for fuente, navegador in zip(fuentes, d["valores"]):
        motor = [C.valor(fuente, t, 7, MUSICA, son, 0.3, t / 10) for t in tiempos]
        assert np.allclose(motor, navegador, atol=1e-6), fuente
    p = {"generaciones": 2, "_enteras": ["generaciones"]}
    motor = [C.mover(p, {"generaciones": (1, 6)}, {"generaciones": {"bajo": 0.6, "vaiven(3)": -0.8}},
                     lambda f, t=t: C.valor(f, t, 7, MUSICA, son))["generaciones"] for t in tiempos]
    assert motor == d["movidas"]
