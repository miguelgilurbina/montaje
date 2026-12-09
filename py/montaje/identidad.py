"""La identidad de montaje: su marca, MONTAJE cortado y empalmado, con la franja de barras dentro del corte.

No confundir con `marca.py`, que pone el logo de Curiana Radio dentro de los videos.

Dirección «E · El empalme con carta» del Manual de montaje (2026-11-24). La palabra va en Big Shoulders negra (900),
en contornos: el logo no depende de que la letra esté instalada. Se corta por la mitad de la altura de las
mayúsculas; la mitad de arriba se corre a la derecha y entre las dos queda un hueco por el que corre la franja (las
siete barras de la carta en valores de estudio), sólo dentro de las letras.

`python montaje.py identidad` escribe:

- `marca/montaje.svg` (letras claras, para fondos oscuros) y `marca/montaje-tinta.svg` (letras oscuras, para papel);
- `marca/isotipo.svg` (la M sola, cortada igual, sobre su cuadro) y `marca/isotipo-chico.svg` (bloques, para 32 px o
  menos; es también el ícono del panel, `app/icon.svg`);
- `components/marca-trazos.ts`, los mismos trazos para que el panel dibuje la marca en línea con su color.
"""
from __future__ import annotations

from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = RAIZ / "fuentes" / "big-shoulders" / "BigShoulders.ttf"

#: La franja: las barras al 75 % en valores de estudio (180 y 16), en el orden de la carta.
FRANJA = ["#b4b4b4", "#b4b410", "#10b4b4", "#10b410", "#b410b4", "#b41010", "#1010b4"]
CLARO = "#ececec"  # `texto` de la sala
TINTA = "#101010"  # `texto` del papel
HONDO = "#0a0a0a"  # `sala-hondo`

#: Proporciones, en fracciones de la altura de las mayúsculas (C).
DESFASE = 0.11  # cuánto se corre a la derecha la mitad de arriba
HUECO = 0.08  # alto del hueco entre las dos mitades (= alto de la franja)
AIRE = 0.02  # margen arriba y abajo para los sobrepasos de las letras redondas


def _n(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _fuente():
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont

    f = TTFont(str(FUENTE))
    return instantiateVariableFont(f, {"wght": 900, "opsz": 72})


def _kern(f, izq: str, der: str) -> float:
    """El kerning del par (izq, der) en el GPOS ya instanciado: pares de glifos (formato 1) o de clases (formato 2)."""
    if "GPOS" not in f:
        return 0
    gpos = f["GPOS"].table
    for fr in gpos.FeatureList.FeatureRecord:
        if fr.FeatureTag != "kern":
            continue
        for i in fr.Feature.LookupListIndex:
            lk = gpos.LookupList.Lookup[i]
            for st in lk.SubTable:
                tipo = lk.LookupType
                if tipo == 9:
                    tipo, st = st.ExtensionLookupType, st.ExtSubTable
                if tipo != 2 or izq not in st.Coverage.glyphs:
                    continue
                if st.Format == 1:
                    for par in st.PairSet[st.Coverage.glyphs.index(izq)].PairValueRecord:
                        if par.SecondGlyph == der:
                            return getattr(par.Value1, "XAdvance", 0) or 0
                else:
                    c1, c2 = st.ClassDef1.classDefs.get(izq, 0), st.ClassDef2.classDefs.get(der, 0)
                    v = getattr(st.Class1Record[c1].Class2Record[c2].Value1, "XAdvance", 0) or 0
                    if v:
                        return v
    return 0


def contornos(texto: str) -> dict:
    """El texto en contornos, con la línea de base en y = 0 y la y hacia abajo (como en SVG): {d, ancho, mayus}."""
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.pens.transformPen import TransformPen

    f = _fuente()
    cmap, glifos, metricas = f.getBestCmap(), f.getGlyphSet(), f["hmtx"]
    pluma = SVGPathPen(glifos, ntos=_n)
    x, antes = 0.0, None
    for ch in texto:
        g = cmap[ord(ch)]
        if antes:
            x += _kern(f, antes, g)
        glifos[g].draw(TransformPen(pluma, (1, 0, 0, -1, x, 0)))
        x += metricas[g][0]
        antes = g
    # El ancho real es el de la tinta, no el de los avances: el último lado derecho manda.
    from fontTools.pens.boundsPen import BoundsPen

    caja = BoundsPen(glifos)
    x2, antes = 0.0, None
    for ch in texto:
        g = cmap[ord(ch)]
        if antes:
            x2 += _kern(f, antes, g)
        glifos[g].draw(TransformPen(caja, (1, 0, 0, 1, x2, 0)))
        x2 += metricas[g][0]
        antes = g
    x0, y0, x1, y1 = caja.bounds
    return {"d": pluma.getCommands(), "x0": x0, "x1": x1, "abajo": -y0, "arriba": -y1, "mayus": f["OS/2"].sCapHeight}


def geometria(texto: str) -> dict:
    """Todo lo que hace falta para dibujar la marca: el lienzo, el corte, el desfase, el hueco y las barras."""
    c = contornos(texto)
    C = c["mayus"]
    dx, hueco = DESFASE * C, HUECO * C
    corte = -C / 2  # la mitad de la altura de las mayúsculas, desde la línea de base
    arriba, abajo = min(c["arriba"], -C) - AIRE * C, max(c["abajo"], 0) + AIRE * C
    x0, x1 = c["x0"], c["x1"] + dx
    barras, paso = [], (x1 - x0) / len(FRANJA)
    for i, color in enumerate(FRANJA):
        barras.append({"x": x0 + i * paso, "ancho": paso, "color": color})
    return {"d": c["d"], "vista": [x0, arriba, x1 - x0, abajo - arriba], "desfase": dx,
            "corte_arriba": corte - hueco / 2, "corte_abajo": corte + hueco / 2, "barras": barras}


def svg(g: dict, color: str, fondo: str | None = None, nombre: str = "MONTAJE") -> str:
    x, y, w, h = g["vista"]
    a, b = g["corte_arriba"], g["corte_abajo"]
    medio = g["desfase"] / 2
    barras = "".join(f'<rect x="{_n(r["x"])}" y="{_n(a)}" width="{_n(r["ancho"] + 0.5)}" height="{_n(b - a)}" fill="{r["color"]}"/>'
                     for r in g["barras"])
    caja = f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" fill="{fondo}"/>' if fondo else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="{_n(x)} {_n(y)} {_n(w)} {_n(h)}" role="img" aria-label="{nombre}">'
            f'<title>{nombre}</title>'
            f'<defs><path id="l" d="{g["d"]}"/>'
            f'<clipPath id="ar"><rect x="{_n(x - w)}" y="{_n(y - h)}" width="{_n(3 * w)}" height="{_n(a - y + h)}"/></clipPath>'
            f'<clipPath id="ab"><rect x="{_n(x - w)}" y="{_n(b)}" width="{_n(3 * w)}" height="{_n(y + 2 * h - b)}"/></clipPath>'
            f'<clipPath id="le"><use xlink:href="#l" href="#l" transform="translate({_n(medio)} 0)"/></clipPath></defs>'
            f'{caja}<g fill="{color}">'
            f'<g clip-path="url(#ar)"><use xlink:href="#l" href="#l" transform="translate({_n(g["desfase"])} 0)"/></g>'
            f'<g clip-path="url(#ab)"><use xlink:href="#l" href="#l"/></g></g>'
            f'<g clip-path="url(#le)">{barras}</g></svg>\n')


def isotipo_chico(color: str = CLARO, fondo: str = HONDO) -> str:
    """La M simplificada para 32 px o menos: dos bloques corridos y cuatro barras de la franja en el hueco."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 120" role="img" aria-label="montaje">'
            f'<rect width="120" height="120" fill="{fondo}"/>'
            f'<rect x="24" y="14" width="84" height="38" fill="{color}"/><rect x="12" y="68" width="84" height="38" fill="{color}"/>'
            f'<rect x="12" y="54" width="24" height="12" fill="{FRANJA[1]}"/><rect x="36" y="54" width="24" height="12" fill="{FRANJA[2]}"/>'
            f'<rect x="60" y="54" width="24" height="12" fill="{FRANJA[4]}"/><rect x="84" y="54" width="24" height="12" fill="{FRANJA[6]}"/>'
            '</svg>\n')


def isotipo(color: str = CLARO, fondo: str = HONDO) -> str:
    """La M sola, cortada igual, centrada en un cuadro."""
    g = geometria("M")
    x, y, w, h = g["vista"]
    lado = max(w, h) * 1.36
    cx, cy = x + w / 2, y + h / 2
    g["vista"] = [cx - lado / 2, cy - lado / 2, lado, lado]
    return svg(g, color, fondo, "montaje")


def ts(marca: dict, m: dict) -> str:
    """Los trazos para el panel (components/Marca.tsx): un archivo generado, no se edita a mano."""
    import json

    def limpio(g):
        return {"d": g["d"], "vista": [round(v, 1) for v in g["vista"]], "desfase": round(g["desfase"], 1),
                "corteArriba": round(g["corte_arriba"], 1), "corteAbajo": round(g["corte_abajo"], 1),
                "barras": [{"x": round(b["x"], 1), "ancho": round(b["ancho"], 1), "color": b["color"]} for b in g["barras"]]}

    return ("// Generado por `python montaje.py identidad` (py/montaje/identidad.py): no se edita a mano.\n"
            "// Los trazos de la marca (MONTAJE en Big Shoulders 900, en contornos) y de la M sola.\n\n"
            f"export const MARCA = {json.dumps(limpio(marca), ensure_ascii=False)} as const;\n\n"
            f"export const EME = {json.dumps(limpio(m), ensure_ascii=False)} as const;\n")


def escribir() -> list[Path]:
    """Escribe los SVG de la marca, el ícono del panel y los trazos para el panel. Devuelve lo escrito."""
    marca = geometria("MONTAJE")
    eme = geometria("M")
    carpeta = RAIZ / "marca"
    carpeta.mkdir(exist_ok=True)
    salidas = {
        carpeta / "montaje.svg": svg(marca, CLARO),
        carpeta / "montaje-tinta.svg": svg(marca, TINTA),
        carpeta / "isotipo.svg": isotipo(),
        carpeta / "isotipo-chico.svg": isotipo_chico(),
        RAIZ / "app" / "icon.svg": isotipo_chico(),
        RAIZ / "components" / "marca-trazos.ts": ts(marca, eme),
    }
    for ruta, texto in salidas.items():
        ruta.write_text(texto, encoding="utf-8", newline="\n")
    return list(salidas)
