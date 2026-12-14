"""Pruebas de las pantallas (2026-12-14, `pantallas.py`): la vigilancia, los tableros, el teletexto, el cristal, las letras
y la vitrina. Lo que importa: que los pedazos no dejen costura, que la cuadrícula no hierva con el ruido de la imagen, que
cada mecanismo se mueva como dice y que lo que suena caiga donde se ve.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import pantallas as P  # noqa: E402

A._imagen()
RAIZ = Path(__file__).resolve().parents[2]
ESTILOS = ("cuatro-camaras", "cartel-de-bombillas", "tablero-de-discos", "tablero-de-paletas", "pagina-de-teletexto",
           "cuatro-verdes", "escrito-a-maquina", "vitrina-de-televisores")
CASOS = {
    "vigilancia": ("vigilancia", {"sin_senal": 8}),
    "una-camara": ("vigilancia", {"camaras": 1, "cuadros": 3, "noche": "todas"}),
    "bombillas": ("tablero", {"tecnica": "bombillas", "filas": 20}),
    "discos": ("tablero", {"tecnica": "discos", "filas": 24}),
    "paletas": ("tablero", {"tecnica": "paletas", "filas": 14, "cada": 1.0, "velocidad": 18}),
    "teletexto": ("teletexto", {}),
    "cristal": ("cristal", {"lineas": 72}),
    "maquina": ("letras", {"filas": 20}),
    "texto": ("letras", {"soporte": "texto", "filas": 20}),
    "vitrina": ("vitrina", {"filas": 2}),
}


def perillas(caso: str, **mas) -> tuple[str, dict]:
    aparato, propias = CASOS[caso]
    return aparato, {**P.POR_DEFECTO[aparato], **propias, **mas}


def escena(k: int, alto: int = 120, ancho: int = 180, ruido: float = 0.03, quieta: bool = False) -> np.ndarray:
    """Un disco claro que cruza un fondo en rampa, con ruido distinto en cada cuadro."""
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    x = ancho * (0.5 if quieta else 0.15 + (k % 60) / 80)
    disco = np.clip((alto / 4 - np.hypot(yy - alto / 2, xx - x)) / 3 + 0.5, 0, 1)
    base = np.stack([0.15 + 0.5 * xx / ancho, 0.2 + 0.4 * yy / alto, 0.5 - 0.3 * xx / ancho], -1)
    base = base * (1 - disco[..., None]) + np.array([0.95, 0.75, 0.45], np.float32) * disco[..., None]
    r = np.random.default_rng(1000 + k)
    return np.clip(base + ruido * r.standard_normal(base.shape), 0, 1).astype(np.float32)


def correr(caso: str, desde: int, hasta: int, fps: float = 24.0, cuadro=escena, **mas):
    """Los cuadros [desde, hasta) por el aparato, con un contexto recién abierto en `desde`."""
    aparato, p = perillas(caso, **mas)
    ctx = None
    for k in range(desde, hasta):
        img = cuadro(k)
        if ctx is None:
            ctx = A.Contexto(3, fps, *img.shape[:2])
        ctx.k, ctx.t = k, k / fps
        yield k, P.APARATOS[aparato](img, p, ctx), ctx


# ── Para todos ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("caso", CASOS)
def test_cada_uno_da_una_imagen_del_tamano_de_la_salida(caso):
    for alto, ancho in ((120, 180), (192, 108)):
        _, sale, _ = next(correr(caso, 0, 1, cuadro=lambda k: escena(k, alto, ancho)))
        assert sale.shape == (alto, ancho, 3) and sale.dtype == np.float32
        assert 0 <= sale.min() and sale.max() <= 1 and sale.std() > 0.02


@pytest.mark.parametrize("caso", CASOS)
def test_un_pedazo_que_empieza_por_la_mitad_no_deja_costura(caso):
    """Desde el principio y desde `calentar` cuadros antes, el mismo resultado: pixel por pixel."""
    aparato, p = perillas(caso)
    cal = P.calentar([(aparato, p)], 24.0)
    assert 0 < cal < 150
    corte = cal + 19
    entero = {k: s for k, s, _ in correr(caso, 0, corte + 8) if k >= corte}
    pedazo = {k: s for k, s, _ in correr(caso, corte - cal, corte + 8) if k >= corte}
    for k in entero:
        assert np.array_equal(entero[k], pedazo[k]), (caso, k)


def test_a_sesenta_cuadros_la_memoria_entra_en_el_tope():
    for caso in CASOS:
        aparato, p = perillas(caso)
        p = {**P.POR_DEFECTO[aparato], "tecnica": p.get("tecnica")} if aparato == "tablero" else P.POR_DEFECTO[aparato]
        assert P.calentar([(aparato, p)], 60.0) <= A.CALENTAR_MAX, caso


def _parpadeos(luces: np.ndarray, fps: float, umbral: float = 0.1) -> float:
    """Cuántas veces por segundo una luz sube y vuelve a bajar más de `umbral` (o al revés), en el peor segundo."""
    giros, extremo, sentido = [], luces[0], 0
    for k, v in enumerate(luces):
        if sentido >= 0 and v < extremo - umbral or sentido <= 0 and v > extremo + umbral:
            giros.append(k)
            sentido, extremo = (-1 if v < extremo else 1), v
        elif sentido * (v - extremo) > 0:
            extremo = v
    return max((sum(a <= g < a + fps for g in giros) / 2 for a in giros), default=0)


@pytest.mark.parametrize("caso", CASOS)
def test_no_parpadea_el_cuadro(caso):
    """De negro a claro y de vuelta cada segundo (lo peor para las paletas, que pasan por todos los colores): ningún
    noveno del cuadro sube y baja más de tres veces por segundo."""
    def golpe(k):
        return np.clip(escena(k, quieta=True) * 0.3 + (0.6 if (k // 24) % 2 else 0.0), 0, 1).astype(np.float32)

    zonas = []
    for _, sale, _ in correr(caso, 0, 96, cuadro=golpe):
        lum = (sale @ P.LUMA)[:120, :180].reshape(3, 40, 3, 60).mean((1, 3))
        zonas.append(lum.ravel())
    zonas = np.array(zonas)
    assert max(_parpadeos(zonas[:, z], 24.0) for z in range(9)) <= 3, caso


# ── Que no hierva ──────────────────────────────────────────────────────────

CELDAS = {"discos": lambda c: c.estado[("discos-turno", 0)]["ahora"], "teletexto": lambda c: c.estado[("teletexto", 0)][1],
          "cristal": lambda c: c.estado[("pantallas", "tono", 0)], "maquina": lambda c: c.estado[("letras", 0)][1]}


def _saltos(caso: str, cuadros: int = 72, quieta: bool = True) -> float:
    """Qué parte de las celdas cambia por segundo (después de acomodarse)."""
    vistas = [CELDAS[caso](ctx).copy()
              for k, _, ctx in correr(caso, 0, cuadros, cuadro=lambda k: escena(k, 240, 360, 0.04, quieta)) if k >= 36]
    return float(np.mean([(a != b).mean() for a, b in zip(vistas, vistas[1:])]) * 24)


@pytest.mark.parametrize("caso,tope", [("discos", 0.02), ("teletexto", 0.06), ("cristal", 0.06), ("maquina", 0.08)])
def test_una_imagen_quieta_con_ruido_casi_no_cambia(caso, tope, monkeypatch):
    con = _saltos(caso)

    def redondeo(ctx, nombre, v, maximo, *_):
        ctx.estado[("pantallas", nombre, 0)] = sale = np.clip(np.floor(v + 0.5), 0, maximo).astype(np.int8)
        return sale

    monkeypatch.setattr(P, "_promedio", lambda ctx, n, x, s: np.array(x, np.float32))
    monkeypatch.setattr(P, "_escalon", redondeo)
    monkeypatch.setattr(P, "_elegir", lambda ctx, n, e, *_: e.argmin(-1))
    sin = _saltos(caso)
    assert con < tope and con < 0.4 * sin, (caso, con, sin)


def test_pero_lo_que_se_mueve_cambia():
    for caso in CELDAS:
        assert _saltos(caso, quieta=False) > 0.12, caso


# ── La vigilancia ──────────────────────────────────────────────────────────

def test_las_camaras_se_actualizan_por_turnos():
    """Cuatro capturas por segundo y cuatro cámaras a 24 cuadros: nunca cambian dos a la vez, y cada una espera seis."""
    antes, cambios = None, {n: [] for n in range(4)}
    for k, _, ctx in correr("vigilancia", 0, 40, sin_senal=0, cuadros=4):
        img = ctx.estado[("vigilancia", 0)]["img"].copy()
        h, w = img.shape[0] // 2, img.shape[1] // 2
        if antes is not None:
            for n in range(4):
                y, x = n // 2 * (h + 2), n % 2 * (w + 2)
                if not np.array_equal(img[y:y + h - 2, x:x + w - 2], antes[y:y + h - 2, x:x + w - 2]):
                    cambios[n].append(k)
        antes = img
    todos = sorted(k for c in cambios.values() for k in c)
    assert len(todos) == len(set(todos)) and len(todos) > 20
    assert all(set(np.diff(c)) == {6} for c in cambios.values())


def test_la_que_se_queda_sin_senal_queda_azul():
    aparato, p = perillas("vigilancia", sin_senal=12, camaras=1)
    semilla = 300
    t = next(t for t in np.arange(0, 60, 0.25) if A.evento(semilla, "sin-senal-0", t, 12, P.DURA_CORTE) is not None)
    sale = P._una_camara(escena(0, 240, 360), 0, 240, 360, p, semilla, int(t * 4), float(t))
    r, g, b = np.median(sale.reshape(-1, 3), axis=0)
    assert b > 3 * r and b > 3 * g


# ── Los tableros ───────────────────────────────────────────────────────────

def test_la_bombilla_prende_rapido_y_se_apaga_despacio():
    def flash(k):
        img = np.full((120, 180, 3), 0.05, np.float32)
        img[:, 60:120] = 0.9 if 24 <= k < 48 else 0.05
        img[:, 120:] = 0.9                                             # algo siempre claro, para la exposición
        return img

    luz = {k: float((s @ P.LUMA)[40:80, 75:105].mean()) for k, s, _ in correr("bombillas", 0, 64, cuadro=flash, marco=False)}
    plena, nada = luz[47], luz[23]

    def parte(k):
        return (luz[k] - nada) / (plena - nada)

    assert parte(26) > 0.75                                            # a los tres cuadros de prenderse, casi toda
    assert parte(50) > 0.3                                             # a los tres de apagarse, todavía brilla
    assert parte(60) < 0.08


def test_el_marco_corre_sin_tocar_el_centro():
    b = np.full((20, 30), 0.4, np.float32)
    a, c = P._marco(b, 0.0), P._marco(b, 0.25)
    assert np.array_equal(a[2:-2, 2:-2], b[2:-2, 2:-2]) and not np.array_equal(a[0], c[0])
    apagadas = (a[0] < 0.5).mean()
    assert 0.25 < apagadas < 0.42                                      # una de cada tres


def test_un_disco_quieto_muestra_una_de_sus_dos_caras():
    claro, oscuro = (P._rgb(x) for x in P.DISCOS)
    for k, sale, ctx in correr("discos", 0, 60, cuadro=lambda k: escena(k, quieta=True, ruido=0)):
        pass
    rej = P._cuadradas(120, 180, 24)
    centros = sale[rej.y0 + rej.ch // 2::rej.ch, rej.x0 + rej.cw // 2::rej.cw][:rej.nf, :rej.nc]
    cara = ctx.estado[("discos-turno", 0)]["ahora"]
    assert set(np.unique(cara)) == {0, 1}
    assert np.abs(centros[cara == 1] - claro).max() < 0.2 and np.abs(centros[cara == 0] - oscuro).max() < 0.1


def test_las_paletas_solo_giran_hacia_adelante_y_llegan():
    """En cada turno, cada módulo pasa en orden por los colores que le faltan y termina en el suyo."""
    p = perillas("paletas")[1]
    assert A.errores([{"aparato": "tablero", "tecnica": "paletas", "cada": 0.8, "velocidad": 8}])     # no llegarían a tiempo
    colores = P._colores_paletas(p)
    rej = P._rejilla_paletas(120, 180, p["filas"])
    vistos = []
    for k, sale, ctx in correr("paletas", 0, 72):
        e = ctx.estado[("paletas-turno", 0)]
        if k % 24 == 23:                                               # al final del turno, todos en su color
            abajo = sale[rej.y0 + rej.ch * 3 // 4::rej.ch, rej.x0 + rej.cw // 2::rej.cw][:rej.nf, :rej.nc]
            tono = abajo / (abajo.sum(-1, keepdims=True) + 1e-6)
            meta = colores[e["ahora"]] / colores[e["ahora"]].sum(-1, keepdims=True)
            assert np.abs(tono - meta).max() < 0.02
            vistos.append(e["ahora"].copy())
    assert len(vistos) == 3 and (vistos[0] != vistos[1]).mean() > 0.05
    # En el medio del turno: el color que se ve está entre el de antes y el de ahora, contando hacia adelante.
    _, sale, ctx = list(correr("paletas", 0, 58))[-1]
    e, n = ctx.estado[("paletas-turno", 0)], len(colores)
    abajo = sale[rej.y0 + rej.ch * 3 // 4::rej.ch, rej.x0 + rej.cw // 2::rej.cw][:rej.nf, :rej.nc]
    tono = (abajo / (abajo.sum(-1, keepdims=True) + 1e-6))[..., None, :]
    visto = np.abs(tono - colores / colores.sum(-1, keepdims=True)).sum(-1).argmin(-1)
    assert ((visto - e["antes"]) % n <= (e["ahora"] - e["antes"]) % n).all() and (visto != e["ahora"]).any()


# ── El teletexto ───────────────────────────────────────────────────────────

def test_el_teletexto_tiene_ocho_colores_y_dos_por_lugar():
    for k, sale, ctx in correr("teletexto", 0, 30):
        pass
    color = ctx.estado[("teletexto", 0)][1]
    assert color.min() >= 0 and color.max() <= 7
    assert max(len(set(c)) for c in color.reshape(-1, 6)) == 2
    rej = P._rejilla_teletexto(120, 180)
    dentro = sale[rej.y0:rej.y0 + rej.nf * rej.ch, rej.x0:rej.x0 + rej.nc * rej.cw].reshape(-1, 3)
    assert len(np.unique(dentro.round(3), axis=0)) <= 8


def test_la_pagina_de_la_norma_en_cuatro_tercios():
    rej = P._rejilla_teletexto(960, 1280)
    assert (rej.nf, rej.nc) == (25, 40)
    assert P._rejilla_teletexto(1920, 1080).nc == 40                   # en vertical, las mismas columnas y más filas


def test_la_hora_del_teletexto_corre():
    _, p = perillas("teletexto")
    assert f"{P._reloj(p, 3.2):%H:%M:%S}" == "21:15:10"
    assert f"{P._reloj({**p, 'hora': '23:59:59'}, 1.0):%Y-%m-%d %H:%M:%S}" == "1998-08-15 00:00:00"


# ── El cristal y las letras ────────────────────────────────────────────────

def test_el_cristal_tiene_cuatro_tonos_y_tarda_en_cambiar():
    def salta(k):
        return np.full((144, 216, 3), 0.1, np.float32) if k < 40 else np.concatenate(
            [np.full((144, 108, 3), 0.9, np.float32), np.full((144, 108, 3), 0.1, np.float32)], axis=1)

    luz = {}
    for k, sale, ctx in correr("cristal", 0, 60, cuadro=salta, sombra=0):
        assert set(np.unique(ctx.estado[("pantallas", "tono", 0)])) <= {0, 1, 2, 3}
        luz[k] = float(sale[40:100, 20:90].mean())
    assert luz[39] < luz[41] < luz[43] < luz[59]                       # se aclara de a poco, no de golpe
    assert luz[41] - luz[39] < 0.7 * (luz[59] - luz[39])


def test_lo_oscuro_lleva_mas_tinta():
    rampa = np.repeat(np.linspace(0, 1, 180, dtype=np.float32)[None, :, None], 120, 0).repeat(3, 2)
    for _, sale, ctx in correr("maquina", 0, 2, cuadro=lambda k: rampa):
        pass
    lum = (sale @ P.LUMA).reshape(120, 6, 30).mean((0, 2))
    assert (np.diff(lum) > 0).all() and lum[-1] - lum[0] > 0.3


def test_lo_calido_va_en_rojo():
    def mitades(k):
        img = np.full((120, 180, 3), 0.25, np.float32)
        img[:, 90:] = (0.6, 0.12, 0.08)
        return img

    for _, _, ctx in correr("maquina", 0, 2, cuadro=mitades):
        pass
    roja = ctx.estado[("letras", 0)][2]
    medio = roja.shape[1] // 2
    assert roja[:, :medio - 1].mean() < 0.05 and roja[:, medio + 1:].mean() > 0.95


def test_en_el_texto_las_letras_no_cambian_nunca():
    """Sólo cambia cuánto se prenden: el dibujo de la letra es el mismo con la imagen clara o con la oscura."""
    fondo = P._rgb(P.TEXTO[0])
    dibujos = []
    for quieta in (True, False):
        for _, sale, _ in correr("texto", 0, 1, cuadro=lambda k: escena(k, quieta=quieta, ruido=0)):
            dibujos.append(np.abs(sale - fondo).sum(-1) > 0.12)
    rej = P._rejilla_letras(120, 180, 20)
    tinta = P._CACHE[("texto", rej.clave, P.POR_DEFECTO["letras"]["texto"])]
    for d in dibujos:
        dentro = d[rej.y0:rej.y0 + tinta.shape[0], rej.x0:rej.x0 + tinta.shape[1]]
        assert tinta[dentro].mean() > 2 * tinta[~dentro].mean()


# ── La vitrina ─────────────────────────────────────────────────────────────

def test_cada_televisor_llega_a_su_tiempo():
    """La imagen se aclara de golpe: los televisores no se aclaran todos en el mismo cuadro, y ninguno más tarde que el
    retraso pedido."""
    salto = 20
    _, tvs = P._armar_vitrina(240, 360, perillas("vitrina")[1], 300)
    luces = []
    for _, sale, _ in correr("vitrina", 0, 40, retraso=0.5, banda=0,
                             cuadro=lambda k: np.full((240, 360, 3), 0.7 if k >= salto else 0.1, np.float32)):
        luces.append([float((sale[tv["lugar"]] * tv["cubre"]).sum() / tv["cubre"].sum()) for tv in tvs])
    luces = np.array(luces)
    llega = [int(np.argmax(np.abs(np.diff(luces[:, i])))) + 1 for i in range(len(tvs))]
    assert len(set(llega)) >= 3
    assert min(llega) >= salto and max(llega) <= salto + 12


def test_los_televisores_no_se_pisan():
    for alto, ancho in ((540, 810), (1080, 608)):
        tvs = P._televisores(alto, ancho, 3, 100)
        assert len(tvs) >= 5
        ocupado = np.zeros((alto, ancho), int)
        for tv in tvs:
            ocupado[int(tv["y"]) + 1:int(tv["y"] + tv["h"]), int(tv["x"]) + 1:int(tv["x"] + tv["w"])] += 1
        assert ocupado.max() == 1 and ocupado.mean() > 0.7


# ── Lo que suena ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("caso", ["discos", "paletas"])
def test_el_tablero_suena_donde_se_mueve(caso, monkeypatch):
    """La imagen cambia una sola vez: los golpes caen ahí, uno por cada pieza que se mueve, y antes no suena nada."""
    fps, cambio = 24.0, 60

    def cuadro(k, alto, ancho):
        img = np.zeros((alto, ancho, 3), np.float32)
        img[:, : ancho // 2] = 0.9
        return img if k < cambio else img[:, ::-1]

    monkeypatch.setattr(A, "_sonda", lambda ruta: {"ancho": 180, "alto": 120, "fps_r": "24/1"})
    monkeypatch.setattr(A, "_leer", lambda ent, info, a, n, alto, ancho:
                        ((cuadro(k, alto, ancho) * 255).astype(np.uint8) for k in range(a, a + n)))
    _, p = perillas(caso, sonido="mecanismo")
    p = {**p, "_fps": fps, "_paso": 0, "_entrada": "nada.mp4"}
    golpes = P.golpes_del_tablero(p, 3, 0.0, 5.0)
    assert len(golpes) > 50
    tarda = 1.2 if caso == "discos" else p["cada"] + 1.0
    assert golpes.min() > cambio / fps and golpes.max() < cambio / fps + tarda
    sr = 48000
    x = np.zeros((5 * sr, 2), np.float32)
    y = P.sonido("tablero", x, p, 3, 0.0, sr, 0)
    assert np.abs(y[: int((cambio / fps) * sr)]).max() < 1e-6 and np.abs(y).max() > 1e-3
    assert np.array_equal(P.sonido("tablero", x, {**p, "sonido": "ninguno"}, 3, 0.0, sr, 0), x)


# ── Los estilos y lo que está mal ──────────────────────────────────────────

@pytest.mark.parametrize("id_", ESTILOS)
def test_los_estilos_se_pueden_usar(id_):
    e = json.loads((RAIZ / "estilos" / f"{id_}.json").read_text(encoding="utf-8"))
    assert A.errores(e["tecnica"]["cadena"]) == []
    assert e["estado"] != "aprobado" or e.get("veredicto")


@pytest.mark.parametrize("mala", [
    {"aparato": "vigilancia", "camaras": 3}, {"aparato": "vigilancia", "nombres": ["UNA"]},
    {"aparato": "vigilancia", "fecha": "ayer"}, {"aparato": "teletexto", "hora": "25:00:00"},
    {"aparato": "teletexto", "pie": ["A", "B", "C", "D", "E"]}, {"aparato": "cristal", "tintas": ["#000000"]},
    {"aparato": "letras", "texto": "  "}, {"aparato": "tablero", "tecnica": "discos", "tintas": ["#ffffff"]},
    {"aparato": "tablero", "marco": 1}])
def test_lo_que_esta_mal_se_dice(mala):
    assert A.errores([mala])
