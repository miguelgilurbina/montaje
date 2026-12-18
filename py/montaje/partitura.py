"""La partitura de la mesa: qué cadena suena en cada momento del video, escrito en líneas.

Miguel, el 2026-12-14: «sacar más filtros y formas de editar y modificar video». La mesa le ponía una cadena a un video
entero, o a unas ventanas dadas a mano. La regla del tono dice que lo analógico va donde el guion lo pide, y eso es
editar: esto es el guion.

    # mi-video.mesa
    0 - 4            limpio
    4 - 8.5          roto-en-el-golpe
    compas 5 - 8     la-luz-llega-tarde       fundido 0.5
    fuerte           contorno-con-estela
    cada 4 compases  limpio, vhs-de-la-casa, limpio, mio.parche
    fundido = 0.2

    python montaje.py tocar video.mp4 mi-video.mesa [--golpes <p>] [--otra b.mp4]
    python montaje.py tocar video.mp4 mi-video.mesa --ver        # qué cae en cada segundo, sin renderizar
    python montaje.py tocar video.mp4 --proponer mi-video.mesa   # una para empezar, desde la canción

Cada línea dice **cuándo** y **qué**. Las de abajo tapan a las de arriba, como capas; donde no hay ninguna, el video va
tal cual. Qué: un estilo, una receta o un `.parche`, o `limpio`, que tapa con el video tal cual. Varias cadenas separadas
por coma se turnan.

| cuándo | |
|---|---|
| `4 - 8.5`, `1:04 - 1:10`, `30 - fin` | segundos, o minutos y segundos |
| `compas 5 - 8`, `compas 12` | los compases de la canción, del primero al último inclusive, contando desde 1 |
| `golpe 8 - 12` | lo mismo, con los golpes |
| `seccion 2` | una sección del análisis del proyecto (pide `--golpes`) |
| `fuerte`, `suave` | los compases del tercio de más, o de menos, energía de la canción |
| `cada 4 compases`, `cada 8 golpes` | el video entero en pedazos de ese largo: con varias cadenas, se turnan |
| `todo` | el video entero |

`fundido X` al final de una línea es cuánto tarda en entrar y salir, en segundos; `fundido = X`, el de todas las que no lo
dicen (0: corte). Entra antes de su comienzo y sale después de su fin, así dos seguidas se cruzan.

Una cadena que actúa por momentos (los pixeles que se ordenan, el escáner, la ventana que se cuelga) tiene el suyo justo al
empezar su tramo: se le busca la semilla que lo hace caer ahí.

Todo se procesa de una sola pasada desde el video original: ninguna cadena pasa por encima de otra ni se recomprime.
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from . import analogo as A
from . import clavijas as C
from .rutas import salir

LIMPIO = "limpio"
_T = r"(?:\d+:)?\d+(?:[.,]\d+)?"


def _segundos(texto: str, fin: float) -> float:
    texto = texto.strip().replace(",", ".")
    if texto == "fin":
        return fin
    m, _, s = texto.rpartition(":")
    return (int(m) * 60 if m else 0) + float(s)


def _compases(musica: dict, fin: float) -> list[tuple[float, float]]:
    p = [float(x) for x in musica["primeros_tiempos"] if x < fin]
    return list(zip(p, [*p[1:], fin]))


def _golpes(musica: dict, fin: float) -> list[tuple[float, float]]:
    b = [float(x) for x in musica["beats"] if x < fin]
    return list(zip(b, [*b[1:], fin]))


def _por_energia(musica: dict, fin: float, cual: str) -> list[tuple[float, float]]:
    """Los compases del tercio más fuerte, o más suave, juntando los que van seguidos."""
    beats, energia = np.asarray(musica["beats"], float), np.asarray(musica["energia"], float)
    compases = _compases(musica, fin)
    if not compases or len(energia) != len(beats) or np.ptp(energia) < 1e-6:
        raise ValueError(f"la canción no dice dónde va {cual}: no tiene energía por golpe")
    medias = np.array([energia[(beats >= a - 1e-3) & (beats < b - 1e-3)].mean() if np.any((beats >= a - 1e-3) & (beats < b - 1e-3)) else 0
                       for a, b in compases])
    # Un tercio de los compases, uno al menos; los que empatan en el borde entran juntos.
    cuantos = max(1, round(len(compases) / 3))
    orden = np.argsort(-medias if cual == "fuerte" else medias, kind="stable")
    corte = medias[orden[cuantos - 1]]
    elegidos = [x for x, e in zip(compases, medias) if (e >= corte - 1e-9 if cual == "fuerte" else e <= corte + 1e-9)]
    juntos: list[list[float]] = []
    for a, b in elegidos:
        if juntos and abs(juntos[-1][1] - a) < 1e-3:
            juntos[-1][1] = b
        else:
            juntos.append([a, b])
    return [(a, b) for a, b in juntos]


def _cuando(texto: str, musica: dict | None, fin: float) -> tuple[list[tuple[float, float]], bool]:
    """Los tramos que dice la parte de «cuándo», y si cada uno es un turno (para repartir varias cadenas)."""
    def pide_musica(que: str) -> dict:
        if musica is None:
            raise ValueError(f"`{que}` necesita los golpes de la canción: --golpes <proyecto>, o un video con audio")
        return musica

    if texto == "todo":
        return [(0.0, fin)], False
    if texto in ("fuerte", "suave"):
        return _por_energia(pide_musica(texto), fin, texto), True
    m = re.fullmatch(rf"({_T})\s*(?:-|a)\s*({_T}|fin)", texto)
    if m:
        a, b = _segundos(m[1], fin), _segundos(m[2], fin)
        if b <= a:
            raise ValueError(f"`{texto}` termina antes de empezar")
        if a >= fin:
            raise ValueError(f"`{texto}` empieza después del final ({fin:.1f} s)")
        return [(a, min(b, fin))], False
    m = re.fullmatch(r"(comp[aá]s(?:es)?|golpes?|secci[oó]n|secciones)\s+(\d+)(?:\s*(?:-|a)\s*(\d+))?", texto)
    if m:
        que = "compas" if m[1].startswith("comp") else "golpe" if m[1].startswith("golpe") else "seccion"
        mus = pide_musica(m[1])
        if que == "seccion":
            if not mus.get("secciones"):
                raise ValueError("`seccion` necesita el análisis de la canción: --golpes <proyecto>")
            lista = [(float(s["ini"]), min(fin, float(s["fin"]))) for s in mus["secciones"] if s["ini"] < fin]
        else:
            lista = _compases(mus, fin) if que == "compas" else _golpes(mus, fin)
        n, hasta = int(m[2]), int(m[3] or m[2])
        if not 1 <= n <= hasta:
            raise ValueError(f"`{texto}`: van desde 1, y del menor al mayor")
        if n > len(lista):
            raise ValueError(f"`{texto}`: la canción tiene {len(lista)} {'compases' if que == 'compas' else 'golpes' if que == 'golpe' else 'secciones'} en este video")
        return [(lista[n - 1][0], lista[min(hasta, len(lista)) - 1][1])], False
    m = re.fullmatch(r"cada\s+(\d+)\s+(comp[aá]s(?:es)?|golpes?)", texto)
    if m:
        paso = int(m[1])
        if paso < 1:
            raise ValueError(f"`{texto}`: de a uno o más")
        lista = (_compases if m[2].startswith("comp") else _golpes)(pide_musica(texto), fin)
        bloques = [lista[k: k + paso] for k in range(0, len(lista), paso)]
        return [(b[0][0], b[-1][1]) for b in bloques], True
    raise ValueError(f"no entiendo cuándo es «{texto}»")


_CUANDO = re.compile(rf"""\s*(
    todo\b | fuerte\b | suave\b
  | {_T}\s*(?:-|a)\s*(?:{_T}|fin\b)
  | (?:comp[aá]s(?:es)?|golpes?|secci[oó]n|secciones)\s+\d+(?:\s*(?:-|a)\s*\d+)?
  | cada\s+\d+\s+(?:comp[aá]s(?:es)?|golpes?)\b
)\s*:?\s*(.*)""", re.VERBOSE)


def leer(texto: str, musica: dict | None, fin: float, carpeta: Path | None = None) -> list[dict]:
    """Las capas de la partitura: [{nombre, cadena, ventanas, fundido, linea}], de abajo hacia arriba."""
    capas: list[dict] = []
    mal: list[str] = []
    comun = 0.0
    for n, cruda in enumerate(texto.splitlines(), 1):
        linea = cruda.split("#")[0].strip()
        if not linea:
            continue
        m = re.fullmatch(r"fundido\s*=\s*(\d+(?:[.,]\d+)?)", linea)
        if m:
            comun = float(m[1].replace(",", "."))
            continue
        propio = None
        m = re.search(r"\s+fundido\s+(\d+(?:[.,]\d+)?)\s*(?:s|segundos)?$", linea)
        if m:
            propio, linea = float(m[1].replace(",", ".")), linea[: m.start()]
        m = _CUANDO.fullmatch(linea)
        if not m:
            mal.append(f"línea {n}: no entiendo «{linea}»; va cuándo y qué: 4 - 8.5 roto-en-el-golpe")
            continue
        nombres = [x.strip() for x in m[2].split(",") if x.strip()]
        if not nombres:
            mal.append(f"línea {n}: falta qué va en «{m[1]}»: un estilo, un .parche o limpio")
            continue
        try:
            tramos, turnos = _cuando(re.sub(r"\s+", " ", m[1].strip()), musica, fin)
        except ValueError as err:
            mal.append(f"línea {n}: {err}")
            continue
        if not turnos and len(nombres) > 1:
            mal.append(f"línea {n}: varias cadenas se turnan en `cada`, `fuerte` o `suave`; en un solo tramo va una")
            continue
        for k, nombre in enumerate(nombres):
            suyos = tramos[k:: len(nombres)]
            if not suyos:
                continue
            try:
                capas.append({"nombre": nombre, "cadena": None if nombre == LIMPIO else al_empezar(_cadena(nombre, carpeta), suyos), "ventanas": suyos,
                              "fundido": propio, "linea": n})
            except SystemExit as err:
                mal.append(f"línea {n}: {str(err).removeprefix('montaje: ')}")
    if not capas and not mal:
        mal.append("la partitura está vacía")
    if mal:
        raise ValueError("\n".join(mal))
    for c in capas:
        c["fundido"] = comun if c["fundido"] is None else c["fundido"]
    return capas


def _cadena(nombre: str, carpeta: Path | None) -> dict:
    """Un estilo, una receta o un parche (al lado de la partitura, o en su ruta), comprobado."""
    if nombre.endswith(".parche") and carpeta is not None and (carpeta / nombre).is_file():
        nombre = str(carpeta / nombre)
    cadena, _ = A.resolver_cadena(nombre)
    A.preparar(cadena)
    return cadena


def al_empezar(cadena: dict, ventanas: list[tuple[float, float]]) -> dict:
    """La misma cadena con la semilla que pone su momento al comienzo de cada tramo (o lo más cerca que se pueda, si son
    varios). Los momentos salen de la semilla y del segundo: en un tramo de tres segundos podía tocar sólo descanso."""
    from . import averia

    pasos, _, propia = A.preparar(cadena)
    suyos = [(n, nombre, p) for n, (nombre, p) in enumerate(pasos) if nombre in averia.APARATOS and "cada" in p and "dura" in p]
    if not suyos:
        return cadena
    n, nombre, p = suyos[0]

    def espera(semilla: int) -> float:
        """Cuánto tarda en empezar el momento desde que se abre cada tramo (el tramo entero, si no hay ninguno)."""
        total = 0.0
        for a, b in ventanas:
            inicios = [i for i, _ in averia.momentos_en(semilla * 100 + n, nombre, a, b, p["cada"], p["dura"]) if i >= a - 0.05]
            total += min(min(inicios) - a, b - a) if inicios else b - a
        return total

    mejor = min([propia, *range(1, 400)], key=lambda s: (round(espera(s), 2), s != propia))
    return {**cadena, "semilla": mejor}


def arriba_en(capas: list[dict], t: float) -> str:
    """Qué se ve en el segundo t."""
    for c in reversed(capas):
        if any(a <= t < b for a, b in c["ventanas"]):
            return c["nombre"]
    return LIMPIO


def resumen(capas: list[dict], fin: float) -> list[tuple[float, float, str]]:
    """El video en tramos: desde, hasta y lo que se ve."""
    cortes = sorted({0.0, fin, *(x for c in capas for v in c["ventanas"] for x in v if 0 < x < fin)})
    sale: list[tuple[float, float, str]] = []
    for a, b in zip(cortes, cortes[1:]):
        que = arriba_en(capas, (a + b) / 2)
        if sale and sale[-1][2] == que:
            sale[-1] = (sale[-1][0], b, que)
        else:
            sale.append((a, b, que))
    return sale


# ── Una partitura para empezar ─────────────────────────────────────────────

def proponer(musica: dict, fin: float, semilla: int = 1, estilos: list[dict] | None = None) -> str:
    """Una partitura escrita desde la canción: lo suave, limpio; lo fuerte, con cadenas de energía alta que se turnan; y
    los cortes, con una que los vuelve transición si la hay. Es un punto de partida para editar a mano, no un veredicto:
    primero toma lo que Miguel ya aprobó."""
    from . import estilos as galeria

    todos = [e for e in (estilos if estilos is not None else galeria.leer())
             if e["tecnica"].get("comando") == "analogo" and not e["tecnica"].get("gesto") and e["material"] != "ninguno"
             and not any(a["aparato"] == "otra" for a in e["tecnica"]["cadena"]) and e["estado"] != "rechazado"]
    r = np.random.default_rng([semilla, len(musica["beats"])])

    def elegir(energias: tuple, cuantos: int) -> list[str]:
        buenos = [e for e in todos if e["energia"] in energias]
        orden = {"aprobado": 0, "a medias": 1}
        buenos.sort(key=lambda e: (orden.get(e["estado"], 1), r.random()))
        return [e["id"] for e in buenos[:cuantos]]

    altos, medios = elegir(("alta", "sigue", "sube"), 3), elegir(("media", "calma"), 1)
    compases = _compases(musica, fin)
    lineas = ["# una partitura para empezar, hecha desde la canción: se edita a mano", f"# {len(compases)} compases, {musica['bpm']:.0f} golpes por minuto",
              "fundido = 0.15", ""]
    try:
        _por_energia(musica, fin, "fuerte")
        lineas.append(f"{'fuerte':<16} {', '.join(altos)}")
    except ValueError:
        turnos = [x for id_ in altos for x in (LIMPIO, id_)]
        lineas.append(f"{'cada 4 compases':<16} {', '.join(turnos)}")
    if medios and len(compases) >= 4:
        lineas.append(f"{f'compas 1 - {min(2, len(compases))}':<16} {medios[0]}   fundido 0.8")
    if len(compases) >= 6:
        lineas.append(f"{f'compas {len(compases)}':<16} {LIMPIO}")
    return "\n".join(lineas) + "\n"


# ── El comando ─────────────────────────────────────────────────────────────

def _musica(entrada: Path, info: dict, golpes: str | None) -> dict | None:
    """La canción del proyecto, con sus secciones, o la que suena en el video, con la energía de cada golpe."""
    if golpes:
        from . import musica
        from .rutas import Proyecto

        m = musica.cargar(Proyecto(golpes))
        return {**A.musica_de(golpes), "secciones": m.get("secciones", [])}
    y = C._audio(entrada, info.get("desfase", 0.0)) if info.get("audio") else None
    m = C.pulso(y) if y is not None else None
    if m is None:
        return None
    volumen = C.envolventes(y)["volumen"]
    bordes = [*m["beats"], len(y) / C.SR]
    m["energia"] = [float(volumen[int(a / C.PASO_AUDIO): max(int(a / C.PASO_AUDIO) + 1, int(b / C.PASO_AUDIO))].mean()) if a / C.PASO_AUDIO < len(volumen) else 0.0
                    for a, b in zip(bordes, bordes[1:])]
    return m


def cmd(a) -> None:
    entrada = A.ruta_entrada(a.entrada)
    if A._es_foto(entrada):
        salir("una partitura va sobre un video")
    info = A._sonda(entrada)
    musica = _musica(entrada, info, a.golpes)
    fin = info["duracion"]
    if a.proponer:
        if musica is None:
            salir("para proponer una partitura hace falta una canción: un video con audio y pulso, o --golpes <proyecto>")
        destino = Path(a.proponer)
        if destino.exists():
            salir(f"{destino} ya existe: no lo piso")
        destino.write_text(proponer(musica, fin, a.semilla), encoding="utf-8")
        print(destino.read_text(encoding="utf-8"), end="")
        print(f"→ {destino}")
        return
    if not a.partitura:
        salir("falta la partitura (un archivo .mesa), o --proponer mi-video.mesa para empezar con una")
    ruta = Path(a.partitura)
    if not ruta.is_file():
        salir(f"no encuentro la partitura {ruta}")
    try:
        capas = leer(ruta.read_text(encoding="utf-8-sig"), musica, fin, ruta.parent)
    except ValueError as err:
        salir(f"{ruta.name} tiene errores:\n  " + str(err).replace("\n", "\n  "))
    if a.otra:
        from . import mezclador

        otra = str(A.ruta_entrada(a.otra))
        capas = [{**c, "cadena": mezclador.con_archivo(c["cadena"], otra, a.otra_desde) if c["cadena"] else None} for c in capas]
    tramos = resumen(capas, fin)
    limpio = sum(b - x for x, b, que in tramos if que == LIMPIO)
    for x, b, que in tramos:
        print(f"  {int(x // 60)}:{x % 60:05.2f} – {int(b // 60)}:{b % 60:05.2f}  {que}")
    print(f"{fin:.1f} s en {len(tramos)} tramos; tal cual, {100 * limpio / fin:.0f} %" + (f" · {musica['bpm']:.0f} golpes por minuto" if musica else ""))
    if a.ver:
        return
    destino = Path(a.salida) if a.salida else entrada.with_name(f"{entrada.stem}-{ruta.stem}.mp4")
    if destino.resolve() == entrada:
        salir("la salida no puede pisar la entrada")
    A.procesar(entrada, destino, None, alto=a.alto, hilos=a.hilos, musica=musica,
               desde=a.desde, hasta=a.hasta, capas=[{k: c[k] for k in ("cadena", "ventanas", "fundido")} for c in capas])
