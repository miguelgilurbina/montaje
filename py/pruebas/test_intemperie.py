"""Pruebas de la intemperie (`py/montaje/intemperie.py`): la lluvia en el vidrio, la sombra que cae, el fondo del mar, el
haz con polvo, la maqueta y la cámara en la mano; y lo que suenan.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import intemperie as I  # noqa: E402

SR = 48000
NOMBRES = tuple(I.APARATOS)


def imagen(alto: int = 120, ancho: int = 180, semilla: int = 1) -> np.ndarray:
    r = np.random.default_rng(semilla)
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    base = np.stack([xx / ancho, yy / alto, 0.5 + 0.5 * np.sin(xx / 9)], -1)
    return np.clip(base * 0.7 + 0.1 + 0.1 * r.random((alto, ancho, 3)), 0, 1).astype(np.float32)


def lisa(valor, alto: int = 120, ancho: int = 180) -> np.ndarray:
    return np.broadcast_to(np.asarray(valor, np.float32), (alto, ancho, 3)).copy()


def contexto(img: np.ndarray, t: float = 0.0, fps: float = 24.0) -> A.Contexto:
    c = A.Contexto(1, fps, *img.shape[:2])
    c.t, c.k = t, int(round(t * fps))
    return c


def con(nombre: str, **perillas) -> dict:
    assert set(perillas) <= set(I.POR_DEFECTO[nombre]), perillas
    return {**I.POR_DEFECTO[nombre], **perillas}


def pasar(nombre: str, img: np.ndarray, t: float = 2.0, **perillas) -> np.ndarray:
    return I.APARATOS[nombre](img, con(nombre, **perillas), contexto(img, t))


# ── Lo que vale para los seis ──────────────────────────────────────────────

@pytest.mark.parametrize("nombre", NOMBRES)
def test_da_una_imagen_del_mismo_tamano_con_cualquier_perilla(nombre):
    img = imagen(91, 133)   # impares: lo que trabaja a la mitad o a un tercio no puede perder el borde
    r = np.random.default_rng(3)
    casos = [{}] + [{k: (v[0] if cual == 0 else v[1]) for k, v in I.RANGOS[nombre].items() if not isinstance(v[0], str)} for cual in (0, 1)]
    for _ in range(4):
        casos.append({k: (str(r.choice(v)) if isinstance(v[0], str) else type(I.POR_DEFECTO[nombre][k])(r.uniform(*v))) for k, v in I.RANGOS[nombre].items()})
    for caso in casos:
        for t in (0.0, 3.7):
            sale = pasar(nombre, img, t, **caso)
            assert sale.shape == img.shape and sale.dtype == np.float32, caso
            assert np.isfinite(sale).all() and sale.min() >= 0 and sale.max() <= 1, caso


@pytest.mark.parametrize("nombre, quieto", [
    ("lluvia", {"cantidad": 0, "foco": 0, "vaho": 0}), ("sombra", {"fuerza": 0, "sol": 0}), ("mano", {"pulso": 0}),
    ("haz", {"fuerza": 0, "oscurece": 0}), ("maqueta", {"foco": 0, "color": 0, "cuadros": 0}),
    ("buceo", {"hondura": 0, "redes": 0, "rayos": 0, "turbia": 0})])
def test_sin_sus_perillas_casi_no_toca_la_imagen(nombre, quieto):
    img = imagen() * 0.6   # sin blancos: el hombro de las luces no entra
    sale = pasar(nombre, img, 2.0, **quieto)
    if nombre == "buceo":   # la cámara abre para lo oscuro: se compara sin eso
        sale = sale * (img.mean() / sale.mean())
    assert np.abs(sale - img).mean() < 0.02


@pytest.mark.parametrize("nombre", NOMBRES)
def test_un_pedazo_que_empieza_a_la_mitad_da_lo_mismo(nombre):
    """Los pedazos se procesan en paralelo: desde el principio, o desde la mitad con lo que `calentar` pide antes."""
    cadena = [{"aparato": nombre, **({"cuadros": 7} if nombre == "maqueta" else {}), **({"paso": 1.0, "sacudida": 0.4} if nombre == "mano" else {})}]
    pasos, captura, semilla = A.preparar(cadena)
    fps, desde, hasta = 24.0, 40, 46
    cuadros = [(imagen(60, 90, k) * 255).astype(np.uint8) for k in range(hasta)]

    def correr(primero: int) -> list[np.ndarray]:
        ctx = A.Contexto(semilla, fps, 60, 90)
        salen = []
        for k in range(primero, hasta):
            ctx.k, ctx.t = k, k / fps
            salen.append(A.procesar_cuadro(cuadros[k], pasos, captura, ctx))
        return salen[-(hasta - desde):]

    entero, pedazo = correr(0), correr(desde - A.calentar(pasos, fps))
    assert all(np.array_equal(a, b) for a, b in zip(entero, pedazo))


def test_solo_la_maqueta_recuerda():
    for nombre in NOMBRES:
        assert (A.calentar(A.preparar([{"aparato": nombre}])[0], 24.0) > 0) == (nombre == "maqueta"), nombre


def test_lo_que_cuenta_el_tiempo_no_se_conecta():
    for nombre, perilla in (("lluvia", "velocidad"), ("sombra", "faros"), ("mano", "cadencia"), ("maqueta", "cuadros")):
        mal = A.errores([{"aparato": nombre, "clavijas": {perilla: {"bajo": 0.5}}}])
        assert mal and "cuenta el tiempo" in mal[0], (nombre, perilla)
    assert not A.errores([{"aparato": "sombra", "clavijas": {"fase": {"bajo": 0.5}}}])


@pytest.mark.parametrize("cadena", [
    [{"aparato": "sombra", "de": "persiana", "faros": 3, "fuerza": 1.0, "sol": 2.0}], [{"aparato": "sombra", "viento": 2.0}],
    [{"aparato": "buceo", "redes": 2.0}], [{"aparato": "lluvia", "cantidad": 1.0}]])
def test_el_cuadro_entero_no_parpadea(cadena):
    """Menos de tres idas y vueltas por segundo de la luz del cuadro (cuentan las de más de un 10 % del blanco)."""
    img = lisa(0.5, 60, 90)
    pasos, _, _ = A.preparar(cadena)
    luz = np.array([I.APARATOS[pasos[0][0]](img, pasos[0][1], contexto(img, k / 24)).mean() for k in range(24 * 7)])
    vueltas, extremo, sube = [], luz[0], None
    for k, v in enumerate(luz):
        if sube is None or (v > extremo) == sube:
            sube, extremo = (v > extremo if abs(v - extremo) > 0.1 else sube), v if sube is not None or abs(v - extremo) > 0.1 else extremo
        elif abs(v - extremo) > 0.1:
            vueltas.append(k)
            sube, extremo = not sube, v
    assert all(sum(a <= v < a + 24 for v in vueltas) < 6 for a in range(len(luz)))


# ── La lluvia ──────────────────────────────────────────────────────────────

def test_adentro_de_una_gota_la_escena_esta_dada_vuelta():
    img = lisa(0.1, 360, 540)
    img[:180] = 0.9                                     # el cielo claro arriba, el suelo oscuro abajo
    p = con("lluvia", foco=0, vaho=0, brillo=0, cantidad=0.35, gota=2.0)
    bien, vistas = 0, 0
    for t in (2.0, 7.0, 13.0, 21.0):
        sale = I.lluvia(img, p, contexto(img, t))
        x, y, r = I._quietas(p, 100, t + 40.0, 1.5, I._corredoras(p, 100, t + 40.0, 1.5))
        for a, b, q in zip(x * 360, y * 360, r * 360):
            solas = np.sum(np.hypot(x * 360 - a, y * 360 - b) < 1.3 * (q + r * 360)) == 1
            if q > 5 and solas and 20 < a < 520 and 120 < b < 240:      # cerca del horizonte, que es lo que se tiene que ver
                arriba, abajo = sale[int(b - 0.45 * q), int(a)].mean(), sale[int(b + 0.45 * q), int(a)].mean()
                vistas += 1
                bien += abajo > arriba + 0.1
    assert vistas >= 8 and bien >= 0.85 * vistas


def test_la_gota_que_corre_solo_baja_y_se_traga_lo_que_encuentra():
    p = con("lluvia", cantidad=1.0)
    for c in range(6):
        k = I._camino(100, 3, c)
        assert (np.diff(k["y"]) >= 0).all() and (np.diff(k["t"]) > 0).all() and k["y"][-1] > 1.1
    corren = I._corredoras(p, 100, 45.0, 1.5)
    todas = {(round(float(a), 5), round(float(b), 5)) for a, b, _ in zip(*I._quietas(p, 100, 45.0, 1.5, []))}
    quedan = {(round(float(a), 5), round(float(b), 5)) for a, b, _ in zip(*I._quietas(p, 100, 45.0, 1.5, corren))}
    assert quedan < todas                                # se llevó algunas, y no puso ninguna
    for k in corren:                                     # y por donde acaba de pasar no queda ninguna de las de antes
        y = k["ahora"] - 1.5 * k["r"]
        if y < k["y0"] + 0.1 or y > 1:
            continue
        x = float(np.interp(y, k["y"], k["x"]))
        paso = 45.0 - k["edad"] + float(np.interp(y, k["y"], k["t"]))
        if 45.0 - paso < 0.3:
            assert not any(np.hypot(a - x, b - y) < 0.4 * k["r"] for a, b in quedan)


def test_al_subir_la_cantidad_no_se_mueven_las_que_estaban():
    menos, mas = (I._quietas(con("lluvia", cantidad=c), 100, 45.0, 1.5, []) for c in (0.4, 0.6))
    a, b = ({(round(float(x), 5), round(float(y), 5)) for x, y, _ in zip(*q)} for q in (menos, mas))
    assert a < b


def test_cada_golpe_que_suena_es_una_gota_que_se_ve_caer():
    p = con("lluvia", sonido="lluvia", velocidad=1.3)
    golpes = I._golpes_de_gota(p, 100, 2.0, 4.0)
    assert len(golpes) > 5
    for cuando, _ in golpes[:12]:
        lugares = []
        for t in (cuando - 0.01, cuando + 0.12):
            q = I._quietas(p, 100, t * p["velocidad"] + 40.0, 1.5, [])
            lugares.append({(round(float(x), 5), round(float(y), 5)) for x, y, r in zip(*q) if r > 0.004 * p["gota"] * 0.6})
        assert lugares[1] - lugares[0]


# ── La sombra ──────────────────────────────────────────────────────────────

def test_lo_que_ya_estaba_oscuro_pierde_menos_en_la_sombra():
    """Una cara en penumbra no se puede ir a negro porque le cae la sombra de una hoja."""
    quedan = []
    for v in (0.15, 0.7):
        img = lisa(v)
        sale = pasar("sombra", img, 0.0, de="persiana", faros=10.0, fuerza=1.0)      # entre carro y carro: todo en sombra
        quedan.append(float((sale ** 2.2).mean() / (img ** 2.2).mean()))
    assert quedan[0] > 0.45 and quedan[1] < 0.35


def test_el_carro_cruza_de_un_lado_al_otro_y_vuelve_la_noche():
    img = lisa(0.5, 120, 200)
    centros = []
    for t in (0.9, 1.4, 1.8, 2.2, 2.7):
        luz = pasar("sombra", img, t, de="ventana", faros=8.0, luz="faro", giro=0.0).mean(axis=(0, 2))
        luz = luz - luz.min()
        centros.append(float((luz * np.arange(200)).sum() / luz.sum()))
    assert all(a < b for a, b in zip(centros, centros[1:])) or all(a > b for a, b in zip(centros, centros[1:]))
    de_noche, pasa = pasar("sombra", img, 6.0, de="ventana", faros=8.0), pasar("sombra", img, 1.8, de="ventana", faros=8.0)
    assert de_noche.std() < 0.05 and pasa.mean() > de_noche.mean() + 0.1


def test_la_sombra_no_cae_en_el_cielo():
    img = np.array([0.5, 0.36, 0.22], np.float32) * (0.5 + 0.7 * np.random.default_rng(2).random((240, 360, 1), dtype=np.float32))
    img[:110] = (0.25, 0.45, 0.75)                      # un cielo azul y liso arriba de algo con textura
    con_, sin = pasar("sombra", img, cielo=1.0), pasar("sombra", img, cielo=0.0)
    assert np.abs(con_[:80] - img[:80]).mean() < 0.02 < np.abs(sin[:80] - img[:80]).mean()
    assert np.abs(con_[150:] - sin[150:]).mean() < 0.005


def test_las_hojas_se_mecen_y_sin_viento_no():
    img = lisa(0.5)
    for de in ("hojas", "palma"):
        a, b = pasar("sombra", img, 2.0, de=de), pasar("sombra", img, 2.6, de=de)
        c, d = pasar("sombra", img, 2.0, de=de, viento=0.0), pasar("sombra", img, 2.6, de=de, viento=0.0)
        assert a.std() > 0.04                           # hay luz y sombra de verdad
        assert np.abs(a - b).mean() > 0.005 and np.allclose(c, d, atol=1e-5)


# ── El fondo del mar ───────────────────────────────────────────────────────

def test_el_agua_se_come_el_rojo_y_mas_cuanto_mas_hondo():
    img = lisa(0.5)
    partes = []
    for hondura in (1.0, 5.0, 15.0):
        r, _, b = pasar("buceo", img, redes=0, rayos=0, turbia=0, hondura=hondura).mean(axis=(0, 1))
        partes.append(r / b)
    assert partes[0] > partes[1] > partes[2] and partes[2] < 0.5


def test_la_red_de_luz_no_inventa_luz_y_se_repite_sin_costura():
    red = I._redes(100, 30.0)
    assert abs(float(red.mean()) - 1) < 1e-3             # cada rayo que se fue de un lugar llegó a otro
    assert red.max() > 3 and np.median(red) < 1          # hilos muy claros sobre un fondo más oscuro que el promedio
    costura, adentro = np.abs(red[0] - red[-1]).mean(), np.abs(np.diff(red, axis=0)).mean()
    assert costura < 2 * adentro


# ── El haz, la maqueta y la mano ───────────────────────────────────────────

def test_el_polvo_solo_brilla_adentro_del_haz():
    img = lisa(0.05, 240, 360)
    sin, limpio, sucio = (pasar("haz", img, oscurece=0, fuerza=f, polvo=q) for f, q in ((0, 0), (1.5, 0), (1.5, 2)))
    haz, motas = np.abs(limpio - sin).max(axis=2), np.abs(sucio - limpio).max(axis=2)
    assert motas.max() > 0.1
    assert motas[haz < 1e-4].max() < 0.02


def test_la_maqueta_deja_nitida_la_franja_y_anda_a_saltitos():
    img = np.random.default_rng(1).random((240, 360, 3)).astype(np.float32) * 0.5
    sale = pasar("maqueta", img, franja=0.5, ancho=0.2, color=0, cuadros=0)
    detalle = lambda x: float(np.abs(np.diff(x, axis=1)).mean())   # noqa: E731
    assert detalle(sale[110:130]) > 0.95 * detalle(img[110:130])
    assert detalle(sale[:20]) < 0.2 * detalle(img[:20])
    ctx, p = contexto(img), con("maqueta", cuadros=8)
    vistos = []
    for k in range(24):
        ctx.k, ctx.t = k, k / 24
        vistos.append(I.maqueta(imagen(60, 90, k), p, ctx))
    assert sum(not np.array_equal(a, b) for a, b in zip(vistos, vistos[1:])) == 7


def test_la_camara_en_la_mano_mueve_una_foto_y_no_muestra_el_borde():
    img = imagen(180, 270)
    a, b = pasar("mano", img, 1.0), pasar("mano", img, 1.5)
    assert np.abs(a - b).mean() > 0.01
    clara = lisa(0.8, 180, 270)
    for t in np.arange(0, 4, 0.37):
        assert pasar("mano", clara, float(t), pulso=4, paso=3, sacudida=2).min() > 0.79


def test_el_barrido_crece_con_el_obturador():
    img = imagen(180, 270)
    filos = [np.abs(np.diff(pasar("mano", img, 1.0, pulso=0, sacudida=1.5, obturador=o), axis=1)).mean() for o in (0.0, 1.0)]
    assert filos[1] < 0.8 * filos[0]


# ── Lo que suena ───────────────────────────────────────────────────────────

def cancion(segundos: float = 8.0) -> np.ndarray:
    t = np.arange(int(segundos * SR)) / SR
    m = (0.2 * np.sin(2 * np.pi * 110 * t) + 0.08 * np.random.default_rng(1).standard_normal(len(t))).astype(np.float32)
    return np.stack([m, m], axis=1)


def agudos(y: np.ndarray) -> float:
    e = np.abs(np.fft.rfft(y[:, 0])) ** 2
    return float(e[int(3000 * len(y) / SR):].sum())


def test_sin_sonido_el_audio_pasa_igual_y_con_sonido_no():
    x = cancion(3)
    for nombre in ("lluvia", "sombra", "buceo"):
        p = {**con(nombre), "_paso": 0}
        assert I.sonido(nombre, x, p, 1, 0.0, SR, 0) is x
        y = I.sonido(nombre, x, {**p, "sonido": I.RANGOS[nombre]["sonido"][1]}, 1, 0.0, SR, 0)
        assert y.shape == x.shape and y.dtype == np.float32 and np.isfinite(y).all() and np.abs(y - x).max() > 0.01


def test_bajo_el_agua_se_van_los_agudos():
    x = cancion(3)
    cerca, hondo = (I.sonido("buceo", x, {**con("buceo", hondura=h, sonido="sumergido"), "_paso": 0}, 1, 0.0, SR, 0) for h in (2.0, 20.0))
    assert agudos(hondo) < agudos(cerca) < 0.2 * agudos(x)


def test_el_carro_se_oye_cuando_pasa_y_del_lado_por_donde_va():
    x = np.zeros((int(8 * SR), 2), np.float32)
    y = I.sonido("sombra", x, {**con("sombra", de="persiana", faros=8.0, sonido="ambiente"), "_paso": 0}, 1, 0.0, SR, 0)
    nivel = lambda a, b, c=slice(None): float(np.sqrt(np.mean(y[int(a * SR):int(b * SR), c] ** 2)))   # noqa: E731
    assert nivel(1.5, 2.1) > 3 * nivel(6.0, 7.0)                 # pasa a los 1,8 s, con la luz al medio
    antes, despues = nivel(0.6, 1.1, 0) / nivel(0.6, 1.1, 1), nivel(2.5, 3.0, 0) / nivel(2.5, 3.0, 1)
    img = lisa(0.5, 120, 200)
    luz = [pasar("sombra", img, t, de="ventana", faros=8.0, giro=0.0).mean(axis=(0, 2)) for t in (0.9, 2.7)]
    izquierda = [u[:100].mean() > u[100:].mean() for u in luz]
    assert izquierda[0] != izquierda[1]
    assert [antes > 1, despues > 1] == izquierda
