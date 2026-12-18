"""Pruebas de la guía de síntesis (2026-12-18): que la plantilla, las muestras, los aparatos y la galería sigan
hablando de lo mismo. No dibujan nada: miran que lo que la página va a contar exista de verdad.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo as A  # noqa: E402
from montaje import estilos as galeria  # noqa: E402
from montaje import guia as G  # noqa: E402


@pytest.fixture(scope="module")
def aparatos():
    return A.aparatos_json()


def test_cada_muestra_gira_una_perilla_que_existe_dentro_de_su_recorrido(aparatos):
    for ident, m in G.MUESTRAS.items():
        aparato = m["aparatos"][0]["aparato"]
        assert aparato in aparatos, ident
        perilla = aparatos[aparato]["perillas"].get(m["perilla"])
        assert perilla is not None, f"{ident}: {aparato} no tiene la perilla {m['perilla']}"
        lo, hi = perilla["rango"]
        assert lo <= m["desde"] <= hi and lo <= m["hasta"] <= hi, ident
        assert m["desde"] != m["hasta"], ident


def test_las_cadenas_de_las_muestras_son_validas():
    for ident, m in G.MUESTRAS.items():
        assert A.errores(G.cadena_de(m)) == [], ident
        assert A.errores_de_automatizacion(G.cadena_de(m)) == [], ident


def test_la_plantilla_pide_muestras_y_estilos_que_existen():
    html = G.PLANTILLA.read_text(encoding="utf-8")
    assert html.count("/*DATOS*/") == 1
    assert set(G.muestras_de_la_plantilla(html)) == set(G.MUESTRAS)
    ids = {e["id"] for e in galeria.leer()}
    faltan = set(G.ejemplos_de_la_plantilla(html)) - ids
    assert not faltan, faltan
    secciones = set(__import__("re").findall(r'data-n="(\d\d)"', html))
    assert secciones == {f["n"] for f in G.FORMAS}


def test_cada_aparato_cuenta_en_una_forma_donde_figura(aparatos):
    """Lo que cuenta el mapa (formas_de) y lo que muestra cada ficha (FORMAS) no se contradicen."""
    figura = {f["n"]: set(f["aparatos"]) for f in G.FORMAS}
    todos = {a for f in G.FORMAS for a in f["aparatos"]}
    for a in todos:
        assert a in aparatos, a
        for fo in G.formas_de({"aparato": a}, aparatos):
            assert a in figura[fo], f"{a} cuenta en {fo} pero la ficha de {fo} no lo nombra"


def test_los_modos_cuentan_donde_trabajan(aparatos):
    f = lambda **p: G.formas_de(p, aparatos)  # noqa: E731
    assert f(aparato="otra", entra="llave") == {"03"}
    assert f(aparato="otra", entra="cortina") == {"06"}
    assert f(aparato="consola", efecto="estrobo") == {"07"}
    assert f(aparato="consola", efecto="llave") == {"03", "07"}
    assert f(aparato="oscilador", entra="llave") == {"01", "03"}
    assert f(aparato="cruce", donde="todo") == {"06"}
    assert f(aparato="cruce", donde="claro") == {"03"}
    assert f(aparato="cinta") == set()


def test_los_datos_se_miden(aparatos):
    d = G.datos(aparatos)
    assert d["total"] == len(galeria.leer())
    assert 0 < d["con_sintesis"] <= d["con_cadena"] <= d["total"]
    assert set(d["vivos"]) and all(v in aparatos for v in d["vivos"])
    assert all(m["rango"] for m in d["muestras"].values())
    json.dumps(d, ensure_ascii=False)   # va dentro de la página
