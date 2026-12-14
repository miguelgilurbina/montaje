"""Las clavijas: lo que mueve una perilla por su cuenta.

Miguel, el 2026-12-14: «me gustaría seguir viendo cómo seguir desarrollando las capacidades sintetizador de vídeo».
Hasta aquí una perilla de la mesa se quedaba donde la dejaba la cadena o repetía lo que grabó una mano en la consola.
Un sintetizador de video hace otra cosa: cualquier señal mueve cualquier perilla. El antecedente es la matriz de
clavijas del EMS Spectre (1974) y la perilla doble del LZX Vidiot: una para el valor, otra para cuánto entra lo que la
mueve.

Cada aparato de una cadena puede llevar las suyas:

    {"aparato": "cinta", "tracking": 0.1, "clavijas": {"tracking": {"bajo": 0.6}, "temblor": {"lento": 0.3, "golpe": 0.2}}}

La perilla vale lo que dice la cadena (o lo grabado en la consola) más la suma de lo que la mueve, sin salirse de su
rango. El número es **cuánto de su recorrido** se mueve: con 1, lo que va de 0 a 1 la lleva de punta a punta, y lo que
va y viene la lleva media punta a cada lado. Con signo menos, al revés.

## Lo que mueve

| nombre | qué es | entre |
|---|---|---|
| `lento`, `rapido` | un vaivén de 14 s y uno de 2,2 s | −1 y 1 |
| `vaiven(segundos, forma)` | el mismo, a medida; forma: `seno`, `triangulo`, `sierra` o `cuadrada` | −1 y 1 |
| `azar(segundos)` | un valor nuevo cada tanto (2 s), al que llega sin saltar | −1 y 1 |
| `golpe(cada)` | el golpe de la canción: sube de una vez y se apaga antes del siguiente; `cada` 2, 4… golpes | 0 y 1 |
| `turno(cada)` | 0 y 1 por turnos, cambiando en el golpe (o cada 2, 4…): para cortar entre dos cosas al compás | 0 o 1 |
| `compas` | lo mismo, en el primer tiempo de cada compás | 0 y 1 |
| `bajo`, `medio`, `agudo`, `volumen` | cuánto suena el audio del video, por bandas | 0 y 1 |
| `brillo` | cuánta luz tiene el cuadro que entra | 0 y 1 |
| `tramo` | de 0 al empezar el video a 1 al terminar | 0 y 1 |

Todo sale del segundo de la imagen, la semilla y el audio: el mismo video con la misma cadena da lo mismo, y los
pedazos que se procesan en paralelo no dejan costura. Lo que suena (el ruido de los aparatos) sigue en el valor fijo
de la perilla, como con la automatización.

Los golpes salen del proyecto (`--golpes`) o, si no se da, del audio del propio video.

`lib/clavijas.ts` hace lo mismo en la consola del panel: si cambia aquí, cambia allá (una prueba los compara).
"""

from __future__ import annotations

import math
import re
import subprocess
from pathlib import Path

import numpy as np

from .rutas import salir

FORMAS = ("seno", "triangulo", "sierra", "cuadrada")
BANDAS = {"bajo": (30, 160), "medio": (200, 2500), "agudo": (3500, 10000), "volumen": (30, 10000)}
#: Lo que cada uno acepta entre paréntesis y lo que vale si no se dice nada.
MUEVEN: dict[str, tuple] = {
    "lento": (), "rapido": (), "vaiven": (8.0, "seno"), "azar": (2.0,), "golpe": (1.0,), "turno": (1.0,), "compas": (),
    "bajo": (), "medio": (), "agudo": (), "volumen": (), "brillo": (), "tramo": (),
}
#: Los que van y vienen (−1 a 1): su número es de punta a punta, la mitad para cada lado.
VAIVENES = ("lento", "rapido", "vaiven", "azar")
CON_AUDIO = tuple(BANDAS)
CON_GOLPES = ("golpe", "turno", "compas")
PASO_AUDIO = 0.01   # s: cada cuánto se sabe cuánto suena
#: Las perillas con las que un aparato cuenta el tiempo (cada cuántos cuadros, cuánto dura, a qué velocidad): si se
#: movieran solas, la cuenta daría saltos. (Las últimas tres no son de tiempo: son la grilla de un calado o el tamaño de
#: un grano, y moverlas redibuja la hoja entera.)
DE_RITMO = {"cuadros", "gop", "busqueda", "cada", "celdas", "memoria", "por_minuto", "dura", "dura_golpes", "pausa", "pausa_dura",
            "rebobinar", "rebobinar_dura", "inicio", "quema", "quema_dura", "corrido", "corrido_dura", "cambio", "empalme", "cola",
            "ciclo", "intervalo", "poses", "revelado", "historia", "retardo_ms", "irregular", "velocidad", "rodar", "deriva",
            "sintonizar", "frecuencia", "quemado", "avance", "cadencia", "faros", "hoja", "pinta", "fecula", "calado", "banderas"}


def leer_fuente(texto: str) -> tuple[str, tuple]:
    """«vaiven(8, triangulo)» → («vaiven», (8.0, «triangulo»)). Lanza ValueError con lo que está mal."""
    m = re.fullmatch(r"\s*([a-zá-ú]+)\s*(?:\(([^()]*)\))?\s*", str(texto))
    if not m or m.group(1) not in MUEVEN:
        raise ValueError(f"no hay nada que mueva llamado «{texto}» (hay: {', '.join(MUEVEN)})")
    nombre, dentro = m.group(1), m.group(2)
    fabrica = MUEVEN[nombre]
    dados = [x.strip() for x in dentro.split(",")] if dentro and dentro.strip() else []
    if len(dados) > len(fabrica):
        raise ValueError(f"`{nombre}` lleva {f'a lo más {len(fabrica)}' if fabrica else 'cero'} valores entre paréntesis")
    valores = list(fabrica)
    for i, x in enumerate(dados):
        if isinstance(fabrica[i], str):
            if x not in FORMAS:
                raise ValueError(f"la forma de `{nombre}` es {' / '.join(FORMAS)}, no «{x}»")
            valores[i] = x
        else:
            try:
                valores[i] = float(x)
            except ValueError:
                raise ValueError(f"`{nombre}({dentro})`: «{x}» no es un número") from None
            if not valores[i] >= (1 if nombre in ("golpe", "turno") else 0.1):
                raise ValueError(f"`{nombre}({x})`: va desde {'1 golpe' if nombre in ('golpe', 'turno') else '0,1 s'}")
    if nombre in ("golpe", "turno") and valores[0] != int(valores[0]):
        raise ValueError(f"`{nombre}(cada)`: un número entero de golpes")
    return nombre, tuple(valores)


def errores(nombre: str, a: dict, defecto: dict, rangos: dict) -> list[str]:
    """Lo que está mal en las clavijas de un aparato (`a`: el aparato como va en la cadena)."""
    c = a.get("clavijas")
    if c is None:
        return []
    if not isinstance(c, dict):
        return [f"{nombre}.clavijas: un objeto {{perilla: {{lo que la mueve: cuánto}}}}"]
    mal = []
    for perilla, mueven in c.items():
        donde = f"{nombre}.clavijas.{perilla}"
        r = rangos.get(perilla)
        if perilla not in defecto:
            mal.append(f"{donde}: {nombre} no tiene esa perilla (tiene: {', '.join(defecto)})")
            continue
        if r is None or isinstance(r[0], str):
            mal.append(f"{donde}: esa perilla es de opciones; una clavija sólo mueve números")
            continue
        if perilla in DE_RITMO:
            mal.append(f"{donde}: con esa perilla el aparato cuenta el tiempo; si se mueve sola, la imagen salta")
            continue
        if not isinstance(mueven, dict) or not mueven:
            mal.append(f"{donde}: {{lo que la mueve: cuánto}}, p. ej. {{\"bajo\": 0.5}}")
            continue
        for fuente, cuanto in mueven.items():
            try:
                leer_fuente(fuente)
            except ValueError as err:
                mal.append(f"{donde}: {err}")
            if isinstance(cuanto, bool) or not isinstance(cuanto, (int, float)) or not -2 <= cuanto <= 2:
                mal.append(f"{donde}: cuánto la mueve `{fuente}` va entre −2 y 2, no {cuanto!r}")
    return mal


def fuentes_de(pasos: list[tuple[str, dict]]) -> set[str]:
    """Los nombres de lo que mueve algo en una cadena ya preparada."""
    return {leer_fuente(f)[0] for _, p in pasos for mueven in (p.get("_clavijas") or {}).values() for f in mueven}


# ── El valor en cada instante ───────────────────────────────────────────────

def _dado(semilla: int, n: int) -> float:
    """Un número entre −1 y 1 para el turno `n`: la misma cuenta de enteros aquí y en el navegador."""
    x = (semilla * 374761393 + (n & 0xFFFFFFFF) * 668265263) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFFFFFF) / 0xFFFFFFFF * 2 - 1


def onda(forma: str, u: float) -> float:
    """Un ciclo (u de 0 a 1) entre −1 y 1. Todas empiezan en 0 y subiendo, menos la sierra, que cruza el 0 a la mitad."""
    u -= math.floor(u)
    if forma == "seno":
        return math.sin(2 * math.pi * u)
    if forma == "triangulo":
        return 4 * u if u < 0.25 else 2 - 4 * u if u < 0.75 else 4 * u - 4
    if forma == "sierra":
        return 2 * u - 1
    return 1.0 if u < 0.5 else -1.0


def _desde_el_golpe(golpes, t: float, periodo: float) -> float:
    """1 en el golpe y apagándose: a un período del golpe queda el 1 %."""
    i = int(np.searchsorted(golpes, t + 1e-6, side="right")) - 1
    if i < 0:
        return 0.0
    return math.exp(-4.6 * (t - float(golpes[i])) / periodo)


def valor(fuente: str, t: float, semilla: int, musica: dict | None = None, sonido: dict | None = None,
          brillo: float = 0.0, tramo: float = 0.0) -> float:
    """Cuánto vale lo que mueve, en el segundo `t`."""
    nombre, args = leer_fuente(fuente)
    if nombre == "lento":
        return onda("seno", t / 14)
    if nombre == "rapido":
        return onda("seno", t / 2.2)
    if nombre == "vaiven":
        return onda(args[1], t / args[0])
    if nombre == "azar":
        n = math.floor(t / args[0])
        u = min(1.0, (t / args[0] - n) / 0.4)   # llega en el 40 % del turno y ahí se queda
        u = u * u * (3 - 2 * u)
        a, b = _dado(semilla, n - 1), _dado(semilla, n)
        return a + (b - a) * u
    if nombre == "golpe":
        if not musica or not len(musica["beats"]):
            return 0.0
        return _desde_el_golpe(musica["beats"][:: int(args[0])], t, int(args[0]) * 60 / musica["bpm"])
    if nombre == "turno":
        if not musica or not len(musica["beats"]):
            return 0.0
        n = int(np.searchsorted(musica["beats"], t + 1e-6, side="right")) - 1
        return float(max(n, 0) // int(args[0]) % 2)
    if nombre == "compas":
        if not musica or not len(musica["primeros_tiempos"]):
            return 0.0
        return _desde_el_golpe(musica["primeros_tiempos"], t, 4 * 60 / musica["bpm"])
    if nombre == "brillo":
        return brillo
    if nombre == "tramo":
        return tramo
    if not sonido:
        return 0.0
    e = sonido[nombre]
    x = min(max(t / sonido["paso"], 0.0), len(e) - 1.0)
    i = int(x)
    return float(e[i] + (e[min(i + 1, len(e) - 1)] - e[i]) * (x - i))


def mover(p: dict, rangos: dict, clavijas: dict, de) -> dict:
    """Las perillas de un aparato con lo que las mueve encima. `de(fuente)` da el valor de cada una en este instante."""
    sale = dict(p)
    for perilla, mueven in clavijas.items():
        minimo, maximo = rangos[perilla]
        v = p[perilla]
        if v is None:   # el «auto» de alguna perilla: se mueve alrededor del cero, o del medio si el cero no está
            v = 0.0 if minimo <= 0 <= maximo else (minimo + maximo) / 2
        recorrido = maximo - minimo
        for fuente, cuanto in mueven.items():
            mitad = 0.5 if leer_fuente(fuente)[0] in VAIVENES else 1.0
            v += cuanto * mitad * recorrido * de(fuente)
        v = min(maximo, max(minimo, v))
        sale[perilla] = int(math.floor(v + 0.5)) if perilla in p.get("_enteras", ()) else float(v)
    return sale


def extremos(p: dict, rangos: dict, clavijas: dict) -> list[dict]:
    """Las perillas en lo más bajo y en lo más alto a donde las pueden llevar sus clavijas (para saber cuánto recuerda
    el aparato en el peor caso)."""
    return [mover(p, rangos, {k: {f: abs(c) * s for f, c in m.items()} for k, m in clavijas.items()}, lambda _f: 1.0)
            for s in (1, -1)]


# ── Lo que suena ────────────────────────────────────────────────────────────

SR = 22050


def _audio(entrada: Path, desfase: float) -> np.ndarray | None:
    """El audio de un video en mono, con el segundo 0 en el primer cuadro. None si no tiene."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(entrada), "-vn", "-af", "aresample=async=1:first_pts=0",
                        "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
    if r.returncode or len(r.stdout) < 4 * SR // 10:
        return None
    return np.frombuffer(r.stdout, np.float32)[int(round(desfase * SR)):]


def envolventes(y: np.ndarray) -> dict:
    """Cuánto suena cada banda, cada 10 ms, de 0 a 1: el 5 % más callado es 0 y el 5 % más fuerte, 1. Sube de una vez
    y baja despacio (0,15 s), como la aguja de un medidor: sin eso la perilla tirita."""
    h, n = int(SR * PASO_AUDIO), 2048
    x = np.concatenate([np.zeros(n // 2, np.float32), y, np.zeros(n, np.float32)])
    cuadros = np.lib.stride_tricks.sliding_window_view(x, n)[::h][: max(2, len(y) // h + 1)]
    f = np.fft.rfftfreq(n, 1 / SR)
    ventana = np.hanning(n).astype(np.float32)
    donde = {b: (f >= lo) & (f < hi) for b, (lo, hi) in BANDAS.items()}
    crudas = {b: np.empty(len(cuadros), np.float32) for b in BANDAS}
    for k in range(0, len(cuadros), 2000):
        P = np.abs(np.fft.rfft(cuadros[k: k + 2000] * ventana, axis=1)) ** 2
        for b, d in donde.items():
            crudas[b][k: k + 2000] = np.sqrt(P[:, d].sum(axis=1))
    sale: dict = {"paso": PASO_AUDIO}
    cae = math.exp(-PASO_AUDIO / 0.15)
    for b, e in crudas.items():
        lo, hi = np.percentile(e, [5, 95])
        e = np.clip((e - lo) / (hi - lo), 0, 1) if hi - lo > 1e-6 else np.zeros_like(e)
        suave = np.empty_like(e)
        v = 0.0
        for i, x_ in enumerate(e):
            v = max(float(x_), v * cae)
            suave[i] = v
        sale[b] = suave
    return sale


def _el_uno(y: np.ndarray, beats: np.ndarray, cuadros: np.ndarray) -> int:
    """Cuál de cada cuatro golpes es el primero del compás: donde entra el bajo y cambia la armonía. El golpe más fuerte no
    sirve: suele ser la caja, en el dos o el cuatro. Con una canción sin bajo ni acordes es una apuesta."""
    import librosa

    bajo = envolventes(y)["bajo"]
    en = lambda t: bajo[np.clip((t / PASO_AUDIO).astype(int), 0, len(bajo) - 1)]   # noqa: E731
    entra = en(beats + 0.08) - en(beats - 0.06)
    croma = librosa.util.sync(librosa.feature.chroma_stft(y=y, sr=SR), cuadros)     # de un golpe al siguiente
    croma = croma / (np.linalg.norm(croma, axis=0) + 1e-9)
    cambia = 1 - np.sum(croma[:, 1:] * croma[:, :-1], axis=0)[: len(beats)]
    cambia = np.pad(cambia, (0, len(beats) - len(cambia)))
    puntos = [(x - x.mean()) / (x.std() + 1e-9) for x in (entra, cambia)]
    return int(np.argmax([sum(p[k::4].mean() for p in puntos) for k in range(4)]))


def pulso(y: np.ndarray) -> dict | None:
    """Los golpes del audio de un video (lo mismo que `musica_de`, sin proyecto). None si no hay un pulso claro."""
    import librosa

    ataque = librosa.onset.onset_strength(y=y, sr=SR)
    if not np.any(ataque > 0):
        return None
    tempo, cuadros = librosa.beat.beat_track(onset_envelope=ataque, sr=SR, units="frames")
    beats = librosa.frames_to_time(cuadros, sr=SR)
    if len(beats) < 4:
        return None
    # El período, por la recta que pasa por todos los golpes: cada uno cae en una grilla de 23 ms, y la mediana de las
    # distancias redondea (daba 117 en una canción a 120, y al extenderlo hacia la intro se corría).
    periodo = float(np.polyfit(np.arange(len(beats)), beats, 1)[0])
    antes = np.arange(beats[0] - periodo, -0.05, -periodo)[::-1]
    fase = _el_uno(y, beats, cuadros)
    todos = np.maximum(np.concatenate([antes, beats]), 0)
    return {"beats": [round(float(b), 3) for b in todos], "primeros_tiempos": [round(float(b), 3) for b in todos[(len(antes) + fase) % 4:: 4]],
            "energia": [1.0] * len(todos), "bpm": round(60 / periodo, 2)}


def oir(entrada: Path, info: dict, fuentes: set[str], musica: dict | None) -> tuple[dict | None, dict | None]:
    """Lo que hace falta del audio para estas fuentes: (los golpes, las envolventes). Dice qué falta si no se puede."""
    pide_golpes = bool(fuentes & set(CON_GOLPES)) and musica is None
    pide_sonido = bool(fuentes & set(CON_AUDIO))
    if not pide_golpes and not pide_sonido:
        return musica, None
    y = _audio(entrada, info.get("desfase", 0.0)) if info.get("audio") else None
    if y is None:
        salir(f"{entrada.name} no tiene audio y la cadena lo necesita para {', '.join(sorted(fuentes & set(CON_AUDIO + CON_GOLPES)))}: "
              "usa `vaiven` o `azar`" + (", o --golpes <proyecto>" if pide_golpes else ""))
    if pide_golpes:
        musica = pulso(y)
        if musica is None:
            salir(f"no encontré un pulso en el audio de {entrada.name}: --golpes <proyecto>, o usa `bajo` o `volumen`")
    return musica, envolventes(y) if pide_sonido else None


def oir_para_la_consola(entrada: Path, info: dict) -> dict:
    """Las bandas y los golpes de un video, para la vista previa de la consola. Sin audio, o sin un pulso claro, lo
    que falta va en null (y la vista previa deja quieta la perilla; el render lo dice)."""
    y = _audio(entrada, info.get("desfase", 0.0)) if info.get("audio") else None
    e = envolventes(y) if y is not None else {"paso": PASO_AUDIO, **{b: [] for b in BANDAS}}
    m = pulso(y) if y is not None else None
    return {"paso": e["paso"], **{b: [round(float(x), 3) for x in e[b]] for b in BANDAS},
            "beats": m["beats"] if m else None, "primeros_tiempos": m["primeros_tiempos"] if m else None, "bpm": m["bpm"] if m else None}
