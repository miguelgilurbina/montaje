"""La guía de síntesis: las siete formas clásicas de hacer video con perillas, y qué aparato de la mesa hace cada una.

Miguel la pidió el 2026-12-18 para aprender síntesis de video analógica y dirigir mejor la galería. Cada forma trae su
máquina, obras para buscar, los aparatos de montaje que la hacen (si se mueven en vivo en la consola o sólo al
renderizar), una muestra con una sola perilla girando de punta a punta (con un dial que gira al compás del video) y un
estilo de la galería que la usa. Al final, el mapa: cuántos estilos de la galería caen en cada forma.

    python montaje.py guia                        # arma la página; dibuja sólo lo que falte
    python montaje.py guia --rehacer              # vuelve a dibujar todas las muestras (después de tocar un aparato)
    python montaje.py guia --rehacer llave iman   # sólo esas
    python montaje.py guia --hoja                 # además, una hoja de contacto de las muestras, para mirarlas

El texto vive en `direccion/guia-sintesis.html` (la plantilla). Las cifras no se escriben a mano: al armar la página
salen de los estilos (cuántos caen en cada forma), de `lib/consola-gl.ts` (qué se ve en vivo) y de los aparatos (el
recorrido de cada perilla). Lo pesado queda fuera del repo, en `~/Videos/montaje/guia-sintesis/`: `fuentes/` (los
clips del probador, de ida y vuelta), `crudo/` (las muestras tal como salen de la mesa) y `pagina/` (la página con sus
videos livianos: se abre `pagina/index.html` en el navegador).
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

from .rutas import MEDIOS, RAIZ, salir

CARPETA = MEDIOS / "guia-sintesis"
PLANTILLA = RAIZ / "direccion" / "guia-sintesis.html"
BANCO = MEDIOS / "probador"       # los clips del probador (`python montaje.py probar --armar`)
MUESTRAS_GALERIA = MEDIOS / "estilos" / "probador"
T0, T1 = 0.6, 9.6                 # la perilla gira entre estos segundos de la muestra

# Las siete formas y los aparatos de la mesa que trabajan en cada una (la página dibuja sus fichas y el mapa con esto).
FORMAS = [
    {"n": "01", "nombre": "Generar sin cámara", "color": "#c0c0c0", "aparatos": ["oscilador", "pliegue", "contorno"]},
    {"n": "02", "nombre": "Colorear por brillo", "color": "#c0c010", "aparatos": ["colorizador", "pliegue"]},
    {"n": "03", "nombre": "La llave", "color": "#10c0c0", "aparatos": ["otra", "cruce", "consola"]},
    {"n": "04", "nombre": "Doblar el barrido", "color": "#10c010", "aparatos": ["iman", "relieve", "desplazar"]},
    {"n": "05", "nombre": "Realimentación", "color": "#c010c0", "aparatos": ["realimentacion"]},
    {"n": "06", "nombre": "Mezclar dos señales", "color": "#c01010", "aparatos": ["otra", "cruce", "consola"]},
    {"n": "07", "nombre": "Memoria de cuadros", "color": "#4848ff", "aparatos": ["consola", "tiempo"]},
]

# Cada muestra: un aparato solo sobre un clip del probador (de ida y vuelta, para que no salte), con una perilla que
# gira de `desde` a `hasta` entre T0 y T1. `entrada` None: sin material (el aparato dibuja solo). `otra`: el segundo
# video, para los modos que mezclan. Se eligieron mirando las hojas: el clip donde el giro se nota de verdad.
MUESTRAS: dict[str, dict] = {
    "oscilador": {"entrada": None, "aparatos": [{"aparato": "oscilador", "forma": "circulos", "cantidad": 2.0, "avance": 0.35}],
                  "perilla": "cantidad", "desde": 2.0, "hasta": 36.0},
    "colorizador": {"entrada": "natalia-06", "aparatos": [{"aparato": "colorizador", "bandas": 2}],
                    "perilla": "bandas", "desde": 2, "hasta": 14},
    "llave": {"entrada": "mj-069", "otra": "mj-053",
              "aparatos": [{"aparato": "otra", "entra": "llave", "donde": "claro", "umbral": 0.95, "suave": 0.15, "desde": 0.0}],
              "perilla": "umbral", "desde": 0.95, "hasta": 0.12},
    "iman": {"entrada": "mj-038", "aparatos": [{"aparato": "iman", "fuerza": 0.0, "radio": 0.42, "velocidad": 0.15}],
             "perilla": "fuerza", "desde": 0.0, "hasta": 2.0},
    "relieve": {"entrada": "mj-053", "aparatos": [{"aparato": "relieve", "lineas": 110, "altura": 0.0}],
                "perilla": "altura", "desde": 0.0, "hasta": 110.0},
    "realimentacion": {"entrada": "natalia-16",
                       "aparatos": [{"aparato": "realimentacion", "mezcla": 0.8, "zoom": 0.92, "giro": 5.0, "tono": 14.0}],
                       "perilla": "mezcla", "desde": 0.8, "hasta": 0.98},
    "cortina": {"entrada": "natalia-02", "otra": "mj-069",
                "aparatos": [{"aparato": "otra", "entra": "cortina", "forma": "lado", "posicion": 0.0, "desde": 0.0}],
                "perilla": "posicion", "desde": 0.0, "hasta": 1.0},
    "estrobo": {"entrada": "mj-038", "aparatos": [{"aparato": "consola", "efecto": "estrobo", "cuando": "siempre", "cada": 1}],
                "perilla": "cada", "desde": 1, "hasta": 14},
    "tiempo": {"entrada": "mj-049", "aparatos": [{"aparato": "tiempo", "mapa": "claro", "atras": 0.0}],
               "perilla": "atras", "desde": 0.0, "hasta": 1.6},
}

# Opciones de una perilla que la página nombra («el oscilador tiene cinco formas»): se leen del aparato.
OPCIONES = [("oscilador", "forma")]

# Las versiones livianas para la página: (ancho, crf, audio).
WEB_MUESTRA = (640, 27, False)
WEB_GALERIA = (640, 31, True)
POSTER_MUESTRA, POSTER_GALERIA = 7.2, 9.0   # en qué segundo se toma el cuadro que se ve antes de que corra


def _ffmpeg(*args: str) -> None:
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        salir(f"ffmpeg falló: {r.stderr.strip()[-400:]}")


def _al_dia(destino: Path, *origenes: Path) -> bool:
    return destino.exists() and all(destino.stat().st_mtime >= o.stat().st_mtime for o in origenes)


def clip(ident: str) -> Path:
    """Un clip del probador por su número (`natalia-06`, `mj-038`): los archivos llevan además su descripción."""
    for carpeta in ("clips", "clips-mj"):
        hallados = sorted((BANCO / carpeta).glob(f"{ident}*.mp4"))
        if hallados:
            return hallados[0]
    salir(f"no encuentro el clip «{ident}» en {BANCO} (el banco se arma con python montaje.py probar --armar)")


def fuente(ident: str) -> Path:
    """El clip de ida y vuelta: así la muestra dura el doble y no salta al empezar de nuevo."""
    destino = CARPETA / "fuentes" / f"{ident}.mp4"
    origen = clip(ident)
    if not _al_dia(destino, origen):
        destino.parent.mkdir(parents=True, exist_ok=True)
        _ffmpeg("-i", str(origen), "-filter_complex", "[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0[v]",
                "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", str(destino))
    return destino


def cadena_de(m: dict) -> dict:
    """La cadena de una muestra: su aparato, con la perilla grabada para que gire sola entre T0 y T1."""
    return {"aparatos": m["aparatos"],
            "automatizacion": [{"paso": 0, "perilla": m["perilla"], "puntos": [[T0, m["desde"]], [T1, m["hasta"]]]}]}


def dibujar(ident: str) -> Path:
    """Pasa la muestra por la mesa → crudo/<ident>.mp4 (lo mismo que `python montaje.py analogo … --cadena '<json>'`)."""
    from . import analogo, mezclador

    m = MUESTRAS[ident]
    destino = CARPETA / "crudo" / f"{ident}.mp4"
    destino.parent.mkdir(parents=True, exist_ok=True)
    cadena, _ = analogo.resolver_cadena(json.dumps(cadena_de(m)))
    if m.get("otra"):
        cadena = mezclador.con_archivo(cadena, str(fuente(m["otra"])), 0.0)
    print(f"→ {ident}", flush=True)
    if m["entrada"] is None:
        with tempfile.TemporaryDirectory() as tmp:
            negro = analogo.sin_material(Path(tmp), 10.4, "768x512", 24)
            analogo.procesar(negro, destino, cadena)
    else:
        analogo.procesar(fuente(m["entrada"]), destino, cadena)
    return destino


def liviano(origen: Path, video: Path, poster: Path, como: tuple[int, int, bool], segundo: float) -> None:
    """La versión para la página (chica, sin audio si no hace falta) y el cuadro que se ve antes de que corra."""
    ancho, crf, audio = como
    if not _al_dia(video, origen):
        video.parent.mkdir(parents=True, exist_ok=True)
        _ffmpeg("-i", str(origen), "-vf", f"scale={ancho}:-2", "-c:v", "libx264", "-crf", str(crf), "-preset", "slow",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                *(["-c:a", "aac", "-b:a", "80k"] if audio else ["-an"]), str(video))
    if not _al_dia(poster, origen):
        poster.parent.mkdir(parents=True, exist_ok=True)
        _ffmpeg("-ss", f"{segundo}", "-i", str(origen), "-frames:v", "1", "-vf", f"scale={ancho}:-2", "-q:v", "3", str(poster))


def vivos() -> list[str]:
    """Los aparatos que la consola muestra en vivo: las llaves de VIVOS en lib/consola-gl.ts."""
    gl = (RAIZ / "lib" / "consola-gl.ts").read_text(encoding="utf-8")
    bloque = gl[gl.index("export const VIVOS"):gl.index("export const EN_VIVO")]
    return re.findall(r"^  ([a-z_]+): \{", bloque, re.M)


def formas_de(paso: dict, aparatos: dict) -> set[str]:
    """En qué formas trabaja un paso de una cadena, según su aparato y su modo (lo que no dice, el valor de fábrica)."""
    a = paso.get("aparato")
    p = {**{k: v["defecto"] for k, v in aparatos.get(a, {}).get("perillas", {}).items()}, **paso}
    if a == "oscilador":
        return {"01", "03"} if p.get("entra") == "llave" else {"01"}
    if a == "contorno":
        return {"01"}
    if a in ("colorizador", "pliegue"):
        return {"02"}
    if a == "cruce":
        return {"06"} if p.get("donde", "todo") == "todo" else {"03"}
    if a == "otra":
        return {"03"} if p.get("entra") == "llave" else {"06"}
    if a == "consola":
        e = p.get("efecto")
        return {"07"} if e in ("estrobo", "multi") else {"03", "07"} if e == "llave" else {"06"}
    if a in ("iman", "relieve", "desplazar"):
        return {"04"}
    if a == "realimentacion":
        return {"05"}
    if a == "tiempo":
        return {"07"}
    return set()


def ejemplos_de_la_plantilla(html: str) -> list[str]:
    """Los estilos de la galería que la plantilla muestra (`data-g`), en orden."""
    return [x for g in re.findall(r'data-g="([^"]+)"', html) for x in g.split()]


def muestras_de_la_plantilla(html: str) -> list[str]:
    return [x for g in re.findall(r'data-m="([^"]+)"', html) for x in g.split()]


def datos(aparatos: dict | None = None) -> dict:
    """Todo lo que la página cuenta, medido ahora: nada de esto se escribe a mano."""
    from . import analogo
    from . import estilos as galeria

    aparatos = aparatos or analogo.aparatos_json()
    muestras = {}
    for ident, m in MUESTRAS.items():
        perilla = aparatos[m["aparatos"][0]["aparato"]]["perillas"][m["perilla"]]
        muestras[ident] = {"aparato": m["aparatos"][0]["aparato"], "perilla": m["perilla"], "desde": m["desde"],
                           "hasta": m["hasta"], "t0": T0, "t1": T1, "entero": perilla["entero"], "rango": perilla["rango"]}
    de_la_mesa = {a for f in FORMAS for a in f["aparatos"]}
    cuenta: dict[str, int] = {}
    por_forma: dict[str, list[str]] = {f["n"]: [] for f in FORMAS}
    ejemplos, con_cadena, todos = {}, 0, galeria.leer()
    for e in todos:
        cad = (e.get("tecnica") or {}).get("cadena")
        ejemplos[e["id"]] = {"nombre": e.get("nombre"), "frase": e.get("frase"), "estado": e.get("estado")}
        if not isinstance(cad, list):
            continue
        con_cadena += 1
        pasos = [c for c in cad if isinstance(c, dict)]
        for a in {c.get("aparato") for c in pasos} & de_la_mesa:
            cuenta[a] = cuenta.get(a, 0) + 1
        for fo in set().union(*(formas_de(c, aparatos) for c in pasos)) if pasos else set():
            por_forma[fo].append(e["id"])
    usados = ejemplos_de_la_plantilla(PLANTILLA.read_text(encoding="utf-8"))
    return {"formas": FORMAS, "muestras": muestras, "vivos": vivos(), "cuenta": cuenta, "por_forma": por_forma,
            "total": len(todos), "con_cadena": con_cadena, "con_sintesis": len(set().union(*por_forma.values())),
            "opciones": {f"{a}.{p}": aparatos[a]["perillas"][p]["rango"] for a, p in OPCIONES},
            "ejemplos": {k: ejemplos[k] for k in usados if k in ejemplos}}


def hoja(ids: list[str], salida: Path, momentos=(0.3, 2.8, 5.1, 7.4, 9.9), ancho: int = 240) -> Path:
    """Una fila por muestra, cinco momentos del giro de la perilla: para ver que cada una se mueve de verdad."""
    from PIL import Image, ImageDraw

    filas = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in ids:
            fila = []
            for n, t in enumerate(momentos):
                png = Path(tmp) / f"{i}-{n}.png"
                _ffmpeg("-ss", str(t), "-i", str(CARPETA / "crudo" / f"{i}.mp4"), "-frames:v", "1", "-vf", f"scale={ancho}:-2", str(png))
                with Image.open(png) as im:
                    fila.append(im.convert("RGB"))
            filas.append((i, fila))
    alto = filas[0][1][0].height
    lienzo = Image.new("RGB", (ancho * len(momentos) + 110, (alto + 6) * len(filas)), "#111")
    d = ImageDraw.Draw(lienzo)
    for r, (i, fila) in enumerate(filas):
        y = r * (alto + 6)
        d.text((6, y + alto // 2 - 6), i, fill="#ddd")
        for c, im in enumerate(fila):
            lienzo.paste(im, (110 + c * ancho, y))
    lienzo.save(salida)
    return salida


def armar(rehacer: list[str] | None = None, con_hoja: bool = False) -> Path:
    """La página entera: dibuja las muestras que falten (o las de `rehacer`; lista vacía = todas), hace sus versiones
    livianas y las de los estilos de la galería, y escribe pagina/index.html con los datos de ahora."""
    plantilla = PLANTILLA.read_text(encoding="utf-8")
    faltan = [x for x in muestras_de_la_plantilla(plantilla) if x not in MUESTRAS]
    if faltan:
        salir(f"la plantilla pide muestras que no existen: {', '.join(faltan)}")
    otras = [x for x in (rehacer or []) if x not in MUESTRAS]
    if otras:
        salir(f"no hay muestras {', '.join(otras)} (hay: {', '.join(MUESTRAS)})")
    pagina = CARPETA / "pagina"
    for ident in MUESTRAS:
        crudo = CARPETA / "crudo" / f"{ident}.mp4"
        if rehacer == [] or (rehacer and ident in rehacer) or not crudo.exists():
            dibujar(ident)
        liviano(crudo, pagina / "v" / f"m-{ident}.mp4", pagina / "p" / f"m-{ident}.jpg", WEB_MUESTRA, POSTER_MUESTRA)
    for ident in ejemplos_de_la_plantilla(plantilla):
        origen = MUESTRAS_GALERIA / f"{ident}.mp4"
        if not origen.exists():
            salir(f"falta la muestra del probador de «{ident}»: python montaje.py probar {ident}")
        liviano(origen, pagina / "v" / f"g-{ident}.mp4", pagina / "p" / f"g-{ident}.jpg", WEB_GALERIA, POSTER_GALERIA)
    d = datos()
    falta = set(ejemplos_de_la_plantilla(plantilla)) - set(d["ejemplos"])
    if falta:
        salir(f"la plantilla muestra estilos que no están en la galería: {', '.join(sorted(falta))}")
    destino = pagina / "index.html"
    destino.write_text(plantilla.replace("/*DATOS*/", json.dumps(d, ensure_ascii=False)), encoding="utf-8")
    print({f["n"]: len(d["por_forma"][f["n"]]) for f in FORMAS}, f"de {d['con_cadena']} estilos con cadena")
    if con_hoja:
        print(f"hoja: {hoja(list(MUESTRAS), CARPETA / 'hoja.png')}")
    print(f"→ {destino}")
    return destino


def cmd(a) -> None:
    """`python montaje.py guia …` (ver el encabezado de este archivo)."""
    rehacer = None if a.rehacer is None else list(a.rehacer)
    armar(rehacer, a.hoja)
