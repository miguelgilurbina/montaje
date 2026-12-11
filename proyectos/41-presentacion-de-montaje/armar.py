"""La presentación de montaje, hecha con montaje (`proyecto.json` dice el material y los textos; GUION.md, el orden).

    python proyectos/41-presentacion-de-montaje/armar.py partes [--solo aparatos,consola]   # la música y lo que hace la mesa
    python proyectos/41-presentacion-de-montaje/armar.py consola           # la sesión y la captura del panel (corriendo)
    python proyectos/41-presentacion-de-montaje/armar.py props [--idioma en]   # para verla en el panel sin renderizar
    python proyectos/41-presentacion-de-montaje/armar.py video [--idioma en] [--desde s --hasta s]

Las partes las hace el motor: la música la escribe `componer` con su `forma` (una sección por escena, a 120 BPM: un
compás son dos segundos y cada aparato dura uno), y cada imagen pasa por la mesa (`analogo`) con su cadena de la
galería. La composición `Presentacion` de Remotion (src/presentacion/) las junta y dibuja lo demás con los componentes
del panel: el dial de la consola, la tira de la canción, la marca. Todo sale a `<medios>/41-presentacion-de-montaje/`.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "py"))

MEDIOS = Path(os.environ.get("MONTAJE_MEDIOS", Path.home() / "Videos" / "montaje"))
SALIDA = MEDIOS / AQUI.name
PARTES = SALIDA / "partes"
CFG = json.loads((AQUI / "proyecto.json").read_text(encoding="utf-8"))
PRES = CFG["presentacion"]
MATERIAL = MEDIOS / PRES["material"]
PYTHON = sys.executable
ALTO = 1080
BPM = CFG["componer"]["bpm"]
GOLPE = 60 / BPM
COMPAS = 4 * GOLPE
PANEL = "http://127.0.0.1:3310"
CHROME = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")

# Las escenas, en compases (la forma de la música dice lo mismo: una sección por escena; el cartón suma el compás que
# cierra en la tónica).
ESCENAS = [("sintonia", 2), ("marca", 2), ("aparatos", 8), ("consola", 6), ("agente", 6), ("transiciones", 5), ("galeria", 4), ("carton", 4)]
INICIO = {}
_t = 0
for _nombre, _compases in ESCENAS:
    INICIO[_nombre] = _t * COMPAS
    _t += _compases
# Lo que el motor tarda en asentarse (la cinta, el códec desde su cuadro clave): cada aparato se dibuja desde un
# segundo antes y la composición salta ese segundo.
CALENTAR = 1.0


def correr(*args, **kw) -> subprocess.CompletedProcess:
    print("·", " ".join(str(a) for a in args[:7]), "…" if len(args) > 7 else "", flush=True)
    return subprocess.run([str(a) for a in args], check=True, cwd=RAIZ, env={**os.environ, "PYTHONIOENCODING": "utf-8"}, **kw)


def analogo(entrada: Path, cadena, salida: Path, *extra, alto: int = ALTO) -> Path:
    salida.parent.mkdir(parents=True, exist_ok=True)
    texto = cadena if isinstance(cadena, str) else json.dumps(cadena)
    correr(PYTHON, "montaje.py", "analogo", entrada, "--cadena", texto, "--salida", salida, "--alto", alto, *extra)
    return salida


def estilo(cadena: str) -> dict:
    return json.loads((RAIZ / "estilos" / f"{cadena}.json").read_text(encoding="utf-8"))


def aparatos_de(cadena: str) -> list[str]:
    """Los aparatos de una cadena de la galería, en orden (los gestos traen su base aparte)."""
    t = estilo(cadena).get("tecnica", {})
    return [paso["aparato"] for paso in t.get("cadena", []) if isinstance(paso, dict) and "aparato" in paso]


def medidas(ruta: Path) -> tuple[int, int]:
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                        str(ruta)], capture_output=True, text=True, check=True)
    ancho, alto = r.stdout.strip().split(",")[:2]
    return int(ancho), int(alto)


def planos_de_transiciones(clips: list[str], compases: int) -> tuple[list[dict], list[str]]:
    """La galería de transiciones como planos de Planos.tsx (las mismas transiciones que dibuja el motor): la primera
    toma bajo el rótulo y, después del primer compás, una cada tres golpes, cada una entrando con la siguiente de la
    ronda (`transiciones.elegir`: las de siempre menos las que Miguel rechazó). Devuelve los planos y el nombre de
    cada transición, como en la galería de estilos (`transicion-<tipo>`)."""
    from montaje import transiciones as tr

    fpc = round(30 * 240 / BPM)
    golpe = fpc // 4
    total = compases * fpc
    entrada = round(0.8 * 30)
    inis = [0] + [fpc + k * 3 * golpe for k in range(len(clips) - 1)]
    pasos = [tr.elegir("ronda", "alterna", k) for k in range(len(clips) - 1)]   # cómo entra la toma k + 1
    planos, nombres = [], []
    for k, clip in enumerate(clips):
        ancho, alto = medidas(MATERIAL / clip)
        # Llenar la pantalla (cubrir) y acercarse un poco mientras dura.
        visto = 1920 / (max(1920 / ancho, 1080 / alto) * ancho)
        sigue = k + 1 < len(clips)
        fin = min(total, inis[k + 1] + entrada) if sigue else total
        p = {"id": f"transicion-{k}", "n": k, "ini": inis[k], "fin": fin, "entrada": entrada if k else 0,
             "img": f"material/{clip}", "fuente": [ancho, alto], "video": {"desde": 0.5},
             "camara": [{"t": 0, "e": [0.5, 0.5, visto]}, {"t": fin - inis[k], "e": [0.5, 0.5, visto * 0.9]}]}
        if k:
            tipo, hacia = pasos[k - 1]
            p["transicion"] = {"tipo": tipo, "dir": hacia, **({"centro": [0.5, 0.45]} if tipo == "iris" else {})}
            nombres.append(estilo(f"transicion-{tipo}")["nombre"])
        if sigue and pasos[k][0] in tr.EMPUJAN:
            p["empujada"] = {"cuadros": entrada, "dir": pasos[k][1]}
        planos.append(p)
    return planos, nombres


def duracion(ruta: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def ida_y_vuelta(clip: Path, segundos: float, destino: Path) -> Path:
    """Un clip corto (los de Midjourney duran ~5 s) estirado de ida y vuelta hasta durar lo pedido."""
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    correr("ffmpeg", "-v", "error", "-y", "-i", clip, "-filter_complex",
           "[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1[ida];[ida]loop=loop=3:size=32767[v]",
           "-map", "[v]", "-t", f"{segundos:.3f}", "-an", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", destino)
    return destino


def con_la_cancion(clip: Path, desde: float, segundos: float, destino: Path) -> Path:
    """El clip con el tramo de la canción que sonará mientras se vea (para lo que dibuja el sonido)."""
    musica = SALIDA / CFG["componer"]["archivo"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    correr("ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", clip, "-ss", f"{max(0.0, desde):.3f}", "-i", musica,
           "-t", f"{segundos:.3f}", "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "256k", destino)
    return destino


# ── La música ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def musica() -> dict:
    """La canción compuesta y su lectura sobre la rejilla exacta con que se compuso (un golpe cada medio segundo)."""
    archivo = SALIDA / CFG["componer"]["archivo"]
    if not archivo.exists():
        correr(PYTHON, "montaje.py", "componer", AQUI.name)
    y, sr = sf.read(archivo)
    y = y.mean(axis=1) if y.ndim > 1 else y
    dur = len(y) / sr
    golpes = [i * GOLPE for i in range(int(dur / GOLPE))]
    rms = [float(np.sqrt(np.mean(y[int(a * sr): int((a + GOLPE) * sr)] ** 2) + 1e-12)) for a in golpes]
    tope = max(rms)
    energia = [round(r / tope, 4) for r in rms]
    return {"archivo": CFG["componer"]["archivo"], "duracion": round(dur, 3), "bpm": BPM, "beats": [round(g, 4) for g in golpes],
            "energia": energia, "fase_compas": 0, "primeros_tiempos": [round(g, 4) for g in golpes[::4]], "secciones": []}


# ── Lo que hace la mesa ───────────────────────────────────────────────────────────────────────────────────────────────

def partes(solo: set[str] | None = None) -> None:
    """Lo que hace la mesa para cada escena; con `solo`, sólo esas (sintonia, aparatos, consola, agente, galeria)."""
    def hace(escena: str) -> bool:
        return solo is None or escena in solo

    musica()
    # 1. La sintonía: la imagen sale de la nieve mientras el dial se asienta en el 88.8 (lo grabado: el del teaser).
    if hace("sintonia"):
        s = PRES["sintonia"]
        auto = (AQUI / s["automatizacion"]).resolve()
        analogo(MATERIAL / s["clip"], [{"aparato": "antena", "nieve": 1.0, "sonido": "aire"},
                                       {"aparato": "dial", "inicio": True, "frecuencia": 88.8, "dura": 2.2, "sonido": "sintonia"},
                                       {"aparato": "pantalla", "sonido": "parlante"}],
                PARTES / "sintonia.mp4", "--hasta", f"{2 * COMPAS:.2f}", "--automatizacion", auto)

    # 2. Una imagen, todos los aparatos: un compás cada uno (y un segundo antes, para que se asiente).
    for i, a in enumerate(PRES["aparatos"] if hace("aparatos") else []):
        fuente = MATERIAL / a["clip"]
        if a.get("con_la_cancion"):
            suena = INICIO["aparatos"] + i * COMPAS - CALENTAR
            fuente = con_la_cancion(fuente, suena, COMPAS + CALENTAR + 0.2, PARTES / "fuentes" / f"aparato-{i + 1}.mp4")
            desde = 0.0
        else:
            desde = a["desde"]
        analogo(fuente, a["cadena"], PARTES / f"aparato-{i + 1}.mp4", "--desde", f"{desde:.2f}",
                "--hasta", f"{desde + COMPAS + CALENTAR + 0.1:.2f}")

    # 3. La consola: la imagen por la cinta y el tubo, con el tracking girado a mano (lo grabado, en proyecto.json).
    #    La franja del tracking perdido va y viene sola (el motor la pasea con un ruido lento): la semilla de la cadena
    #    se elige para que esté cuando el dial sube.
    if hace("consola"):
        c = PRES["consola"]
        largo = 6 * COMPAS + CALENTAR
        fuente = ida_y_vuelta(MATERIAL / c["clip"], largo + 0.5, PARTES / "fuentes" / "consola.mp4")
        grabado = PARTES / "consola-automatizacion.json"
        p = c["perilla"]
        grabado.write_text(json.dumps({"automatizacion": [{"paso": p["paso"], "perilla": p["nombre"],
                                                           "puntos": [[t + CALENTAR, v] for t, v in p["puntos"]]}]}), encoding="utf-8")
        analogo(fuente, {"aparatos": c["cadena"], "semilla": c.get("semilla", 1)}, PARTES / "consola.mp4",
                "--hasta", f"{largo:.2f}", "--automatizacion", grabado)

    # 4. Lo que pidió el agente.
    if hace("agente"):
        g = PRES["agente"]
        analogo(MATERIAL / g["clip"], g["cadena"], PARTES / "agente.mp4", "--hasta", "5.2")

    # 5. La galería: dieciséis estilos, chicos, cada uno sobre su imagen.
    for pieza in PRES["galeria"] if hace("galeria") else []:
        extra = ["--golpes", AQUI.name] if "pulso" in pieza["cadena"] else []
        analogo(MATERIAL / pieza["clip"], pieza["cadena"], PARTES / "galeria" / f"{pieza['cadena']}.mp4", "--hasta", "3.4", *extra,
                alto=360)
    print(f"→ {PARTES}")


# ── La consola: la sesión y su captura ────────────────────────────────────────────────────────────────────────────────

def consola() -> None:
    """Deja la sesión de la consola con la cadena de la escena y saca la captura del panel a doble densidad.

    La captura es la interfaz de verdad; encima, la composición pone el render del motor donde va la imagen y el dial
    del panel girando con lo grabado. Las cajas (`rects` en proyecto.json) se miden en el panel a 1920 × 1080."""
    c = PRES["consola"]
    fuente = PARTES / "fuentes" / "consola.mp4"
    if not fuente.exists():
        raise SystemExit("falta la fuente de la consola: corre primero `armar.py partes`")
    catalogo = json.loads(subprocess.run([PYTHON, "montaje.py", "analogo", "--aparatos"], cwd=RAIZ, capture_output=True, text=True,
                                         check=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout)
    aparatos = catalogo.get("aparatos", catalogo)
    modulos = []
    for i, paso in enumerate(c["cadena"]):
        info = aparatos[paso["aparato"]]
        perillas = {k: v.get("defecto") for k, v in info["perillas"].items()}
        perillas.update({k: v for k, v in paso.items() if k != "aparato"})
        modulos.append({"id": f"m{i}", "aparato": paso["aparato"], "perillas": perillas, "activo": True})
    sesion = {"version": 1, "fuente": fuente.relative_to(MEDIOS).as_posix(), "modulos": modulos, "auto": {}, "midi": [],
              "entrada": None, "salida": None, "semilla": c.get("semilla", 1)}
    destino = MEDIOS / "consola" / "sesiones" / f"{c['sesion']}.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(sesion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"→ {destino}")
    captura = PARTES / "consola.png"
    perfil = SALIDA / ".chrome"
    subprocess.run([str(CHROME), "--headless=new", "--hide-scrollbars", f"--user-data-dir={perfil}", "--window-size=1920,1080",
                    "--force-device-scale-factor=2", "--virtual-time-budget=9000", f"--screenshot={captura}",
                    f"{PANEL}/consola?sesion={c['sesion']}&toma=1"], check=True, capture_output=True)
    print(f"→ {captura}")


# ── El video ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def enlazar(origen: Path, destino: Path) -> None:
    """Remotion copia la carpeta pública entera y no sirve enlaces simbólicos: vínculos duros, que no ocupan."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        if os.path.samefile(origen, destino):
            return
        try:
            destino.unlink()
        except OSError:   # el panel lo está mostrando (Windows no borra un archivo abierto): queda el de antes
            return
    try:
        os.link(origen, destino)
    except OSError:
        shutil.copy2(origen, destino)


def props(idioma: str) -> dict:
    t = PRES["textos"][idioma]
    publico = SALIDA / ".publico"
    if publico.exists():
        shutil.rmtree(publico, ignore_errors=True)   # lo que el panel tenga abierto queda y se vuelve a enlazar
    for archivo in PARTES.rglob("*"):
        if archivo.is_file() and archivo.suffix in (".mp4", ".png"):
            enlazar(archivo, publico / "partes" / archivo.relative_to(PARTES))
    enlazar(SALIDA / CFG["componer"]["archivo"], publico / "audio" / "compuesta.wav")
    for familia in ("big-shoulders", "instrument-sans", "martian-mono"):
        for f in (RAIZ / "fuentes" / familia).glob("*.ttf"):
            enlazar(f, publico / "fuentes" / familia / f.name)
    for clip in PRES["transiciones"]["clips"]:
        enlazar(MATERIAL / clip, publico / "material" / clip)
    planos, transiciones = planos_de_transiciones(PRES["transiciones"]["clips"], dict(ESCENAS)["transiciones"])

    def pieza(cadena: str, archivo: str) -> dict:
        e = estilo(cadena)
        return {"archivo": archivo, "nombre": e["nombre"], "estado": e.get("estado", "propuesta"), "aparatos": aparatos_de(cadena)}

    c = PRES["consola"]
    g = PRES["agente"]
    escenas = [
        {"tipo": "video", "compases": 2, "archivo": "partes/sintonia.mp4", "volumen": 0.9},
        {"tipo": "marca", "compases": 2, "version": t["marca"]},
        {"tipo": "aparatos", "compases": 8, "rotulo": t["aparatos"], "calentar": CALENTAR,
         "piezas": [pieza(a["cadena"], f"partes/aparato-{i + 1}.mp4") for i, a in enumerate(PRES["aparatos"])]},
        {"tipo": "consola", "compases": 6, "rotulo": t["consola"], "captura": "partes/consola.png", "calentar": CALENTAR,
         "video": "partes/consola.mp4", "rects": c.get("rects"), "perilla": c["perilla"], "aparato": c["cadena"][c["perilla"]["paso"]]["aparato"],
         "pasos": t.get("consola_pasos", [])},
        {"tipo": "agente", "compases": 6, "rotulo": t["agente"], "pedido": g["pedido"][idioma], "cadena": g["cadena"],
         "estilo": pieza(g["cadena"], "partes/agente.mp4"), "clip": g["clip"],
         "frase": estilo(g["cadena"]).get("frase", "")},
        {"tipo": "transiciones", "compases": 5, "rotulo": t["transiciones"], "planos": planos, "nombres": transiciones},
        {"tipo": "galeria", "compases": 4, "rotulo": t["galeria"],
         "piezas": [pieza(p["cadena"], f"partes/galeria/{p['cadena']}.mp4") for p in PRES["galeria"]]},
        {"tipo": "carton", "compases": 4, "lineas": t["carton"], "repo": t["repo"]},
    ]
    return {"ancho": 1920, "alto": 1080, "fps": 30, "bpm": BPM, "idioma": idioma, "musica": "audio/compuesta.wav",
            "analisis": musica(), "veredicto": t["veredicto"], "escenas": escenas}


def solo_props(idioma: str) -> Path:
    """Lo que necesita el panel para dibujar la presentación sin renderizar (/presentacion)."""
    destino = SALIDA / f"props-{idioma}.json"
    destino.write_text(json.dumps(props(idioma), ensure_ascii=False), encoding="utf-8")
    print(f"→ {destino}   (en el panel: http://127.0.0.1:3310/presentacion{'?idioma=en' if idioma == 'en' else ''})")
    return destino


def video(idioma: str, desde: float | None, hasta: float | None) -> None:
    from montaje.publicar import _master

    datos = props(idioma)
    archivo_props = SALIDA / f"props-{idioma}.json"
    archivo_props.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    render = SALIDA / "render"
    render.mkdir(parents=True, exist_ok=True)
    sufijo = f"-{desde:g}-{hasta:g}" if desde is not None and hasta is not None else ""
    crudo = render / f".presentacion-{idioma}{sufijo}-crudo.mp4"
    rango = [f"--frames={round(desde * 30)}-{round(hasta * 30) - 1}"] if sufijo else []
    remotion = RAIZ / "node_modules" / ".bin" / ("remotion.cmd" if os.name == "nt" else "remotion")
    correr(remotion, "render", "src/index.ts", "Presentacion", crudo, f"--props={archivo_props}", f"--public-dir={SALIDA / '.publico'}",
           "--crf=17", "--jpeg-quality=95", "--offthreadvideo-cache-size-in-bytes=1500000000",
           # El primer cuadro de cada video tarda en salir si la máquina está ocupada (los 28 s de fábrica no alcanzaron).
           "--timeout=120000", *rango)
    # La mezcla a −14 LUFS y −1 dBTP, como `paquete`: una ganancia pareja, sin comprimir.
    filtro, medida = _master(crudo, -14.0, -1.0)
    destino = render / f"presentacion-{idioma}{sufijo}.mp4"
    correr("ffmpeg", "-v", "error", "-y", "-i", crudo, "-c:v", "copy", "-af", filtro, "-c:a", "aac", "-b:a", "256k",
           "-movflags", "+faststart", destino)
    print(f"entrada {float(medida['input_i']):.1f} LUFS, pico {float(medida['input_tp']):.1f} dBTP → −14 LUFS")
    print(f"→ {destino}")


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("que", choices=["partes", "consola", "props", "video"])
    a.add_argument("--idioma", default="es", choices=["es", "en"])
    a.add_argument("--desde", type=float)
    a.add_argument("--hasta", type=float)
    a.add_argument("--solo", help="con `partes`: sólo estas escenas, separadas por comas (p. ej. aparatos,consola)")
    x = a.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")   # las flechas «→» en una consola de Windows o en un archivo
    random.seed(41)
    if x.que == "partes":
        partes({e.strip() for e in x.solo.split(",") if e.strip()} if x.solo else None)
    elif x.que == "consola":
        consola()
    elif x.que == "props":
        solo_props(x.idioma)
    else:
        video(x.idioma, x.desde, x.hasta)


if __name__ == "__main__":
    main()
