"""La marca de montaje (py/montaje/identidad.py) y los mundos de aparatos del panel (lib/mundos.ts)."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import analogo, identidad

RAIZ = Path(__file__).resolve().parents[2]


def test_la_marca_corta_y_empalma():
    g = identidad.geometria("MONTAJE")
    x, y, w, h = g["vista"]
    assert g["d"] and w > h > 0
    assert g["desfase"] > 0  # la mitad de arriba se corre a la derecha
    assert y < g["corte_arriba"] < g["corte_abajo"] < y + h  # el hueco queda dentro de las letras
    assert [b["color"] for b in g["barras"]] == identidad.FRANJA  # las siete barras, en el orden de la carta
    assert abs(g["barras"][0]["x"] - x) < 1e-6
    assert abs(g["barras"][-1]["x"] + g["barras"][-1]["ancho"] - (x + w)) < 1e-6


def test_el_svg_lleva_la_franja_dentro_de_las_letras():
    s = identidad.svg(identidad.geometria("MONTAJE"), identidad.CLARO)
    assert s.count("<rect") == 2 + len(identidad.FRANJA)  # los dos recortes y las barras
    assert 'clip-path="url(#le)"' in s and s.count("<use") == 3


def test_los_trazos_del_panel_estan_al_dia():
    """components/marca-trazos.ts lo genera `montaje.py identidad`: si cambia la marca, hay que volver a generarlo."""
    ts = (RAIZ / "components" / "marca-trazos.ts").read_text(encoding="utf-8")
    marca_ts = json.loads(re.search(r"export const MARCA = (\{.*?\}) as const;", ts).group(1))
    assert marca_ts["d"] == identidad.geometria("MONTAJE")["d"]


def test_cada_aparato_tiene_su_mundo():
    """lib/mundos.ts reparte los aparatos del motor en los siete mundos: ni falta ni sobra ninguno."""
    ts = (RAIZ / "lib" / "mundos.ts").read_text(encoding="utf-8")
    bloque = re.search(r"const DE: Record<string, Mundo> = \{(.*?)\};", ts, re.S).group(1)
    del_panel = set(re.findall(r"(\w+): '(?:senal|pelicula|camara|consola|luz|papel|aire)'", bloque))
    del_motor = set(analogo.aparatos_json())
    assert del_panel == del_motor
