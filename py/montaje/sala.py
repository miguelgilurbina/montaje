"""La voz grabada en una sala: una charla o una entrevista, con el celular lejos de quien habla.

Es el perfil `sala` de `limpiar-voz`. El otro (`voz`, en `voz.py`) es para una voz en off grabada de cerca: calla
del todo lo que no es palabra, y en una sala ese silencio total suena picado. Aquí:

1. **El mejor micrófono.** Un celular graba con dos, separados unos centímetros. Mezclarlos a mono los cancela en parte
   justo donde se entienden las consonantes (en la charla del experimento 42, 3,7 dB menos entre 1 y 4 kHz). Se usa el
   que más separa la voz del ruido; si cada canal es una persona distinta, `--canal mezcla`.
2. **El ruido debajo de la voz.** Se aprende cómo suena la sala en una pausa (la más quieta cerca de los tramos, o la
   que diga `--pausa`) y se resta de toda la grabación, banda por banda y también mientras se habla. Es la reducción
   clásica de Ephraim y Malah (1984 y 1985), escrita aquí: `afftdn` de ffmpeg atrasa el sonido 25 ms y necesita el
   nivel del ruido a mano.
3. **Las pausas, más bajas pero no mudas.** Bajan a lo sumo `atenuar` dB, y según cuánto sobresalen del ruido: la cola
   de una palabra se apaga sola y la sala se sigue oyendo. No hace falta la transcripción.
4. **Tono y nivel.** Menos graves de sala, más presencia, compresión leve y sonoridad pareja.

El **eco** es optativo (`--eco`): predicción lineal con retardo (WPE; Nakatani y otros, 2010), sin modelo ni descarga.
Pide una grabación con dos micrófonos; con uno hace poco.

    python montaje.py limpiar-voz charla.mp4 --perfil sala --video
    python montaje.py limpiar-voz charla.mp4 --perfil sala --tramos 8:36.8-8:55.7,9:32.3-9:37.3 --video clip.mp4

Deja `<nombre>-sala.wav` y `<nombre>-sala-antes.wav`, los dos a la misma sonoridad para compararlos (si una versión
suena más fuerte, parece mejor). Con `--video`, también el video con el audio cambiado y la imagen sin recodificar.
El original no se toca. Claude no oye: estas medidas dicen qué cambió, no si suena bien.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from .rutas import MEDIOS, salir

SR = 48000
CERCA = 60.0  # s: la pausa de muestra se busca a esta distancia de los tramos, como mucho
PAUSA = 0.8   # s que dura la pausa de muestra
BANDAS = ((90, 250), (250, 1000), (1000, 4000), (4000, 8000))
# El tono: lo que se probó en la charla del experimento 42.
TONO = ("equalizer=f=250:t=o:w=1.2:g=-4,equalizer=f=3200:t=o:w=1.5:g=4,equalizer=f=6500:t=o:w=1.5:g=2,"
        "acompressor=threshold=-24dB:ratio=3:attack=10:release=200:makeup=2")


# ── Leer y escribir ─────────────────────────────────────────────────────────

def segundos(texto: str) -> float:
    """«516.8», «8:36.8» o «1:02:03» en segundos."""
    partes = texto.strip().split(":")
    try:
        if not 1 <= len(partes) <= 3:
            raise ValueError
        return sum(float(p) * 60 ** k for k, p in enumerate(reversed(partes)))
    except ValueError:
        salir(f"«{texto}» no es un tiempo: va en segundos (516.8) o en minutos y segundos (8:36.8)")


def leer_tramos(texto: str) -> list[tuple[float, float]]:
    """«516.8-535.75,9:32.3-9:37.3» en pares de segundos, en el orden en que se van a oír."""
    tramos = []
    for parte in texto.split(","):
        bordes = parte.split("-")
        if len(bordes) != 2:
            salir(f"«{parte.strip()}» no es un tramo: va desde-hasta, separados por coma (516.8-535.75,572.3-577.3)")
        a, b = segundos(bordes[0]), segundos(bordes[1])
        if b <= a:
            salir(f"el tramo «{parte.strip()}» termina antes de empezar")
        tramos.append((a, b))
    return tramos


def sondear(ruta: Path) -> dict:
    """Canales del audio, duración y si trae imagen (la carátula de una canción no cuenta)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,channels:stream_disposition=attached_pic:format=duration",
                        "-of", "json", str(ruta)], capture_output=True, text=True, encoding="utf-8")
    d = json.loads(r.stdout or "{}")
    audio = [s for s in d.get("streams", []) if s.get("codec_type") == "audio"]
    if not audio:
        salir(f"{ruta.name} no tiene sonido")
    video = any(s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic") for s in d["streams"])
    return {"canales": int(audio[0]["channels"]), "dura": float(d["format"]["duration"]), "video": video}


def leer(ruta: Path, desde: float = 0.0, hasta: float | None = None, canales: int | None = None) -> np.ndarray:
    """El sonido en el tiempo de la imagen, muestras × canales. En un celular el audio suele empezar unas centésimas
    después que la imagen: `first_pts=0` deja ese hueco en su lugar; sin él, el audio nuevo iría adelantado."""
    canales = canales or min(2, sondear(ruta)["canales"])
    orden = ["ffmpeg", "-v", "error", "-ss", f"{desde:.6f}"]
    if hasta is not None:
        orden += ["-t", f"{hasta - desde:.6f}"]
    orden += ["-i", str(ruta), "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", str(canales), "-ar", str(SR), "-f", "f32le", "-"]
    crudo = subprocess.run(orden, capture_output=True, check=True).stdout
    return np.frombuffer(crudo, dtype=np.float32).reshape(-1, canales)


def _escribir(ruta: Path, y: np.ndarray) -> None:
    import soundfile as sf

    sf.write(str(ruta), y.astype(np.float32), SR, subtype="FLOAT")


def _filtrar(y: np.ndarray, filtros: str, carpeta: Path) -> np.ndarray:
    import soundfile as sf

    a, b = carpeta / "entra.wav", carpeta / "sale.wav"
    _escribir(a, y)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-af", filtros, "-ar", str(SR), "-c:a", "pcm_f32le", str(b)], check=True)
    return sf.read(str(b), dtype="float32")[0]


def _sonoridad(ruta: Path) -> tuple[float, float]:
    """LUFS y pico (dBTP) de un archivo. Con `ebur128`, que da lo mismo que `loudnorm` en catorce veces menos tiempo."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", str(ruta), "-af", "ebur128=framelog=quiet:peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    resumen = r.stderr[r.stderr.rindex("Summary:"):]
    lufs, pico = (re.search(p, resumen) for p in (r"I:\s+(-?[\d.]+|-?inf) LUFS", r"Peak:\s+(-?[\d.]+|-?inf) dBFS"))
    valor = float(lufs.group(1))
    # −70 es el piso de la medida: no hay nada que oír.
    return (valor if valor > -70 else -np.inf), float(pico.group(1))


def _a_nivel(y: np.ndarray, lufs: float, carpeta: Path) -> np.ndarray:
    """Toda la grabación a `lufs` con una sola ganancia (nada que suba y baje, como haría `loudnorm` por su cuenta) y
    los picos bajo −1,5 dBTP."""
    medida = carpeta / "nivel.wav"
    tope = 10 ** (-1.6 / 20)
    ganancia, z = 0.0, y
    for _ in range(7):
        _escribir(medida, z)
        hay, _pico = _sonoridad(medida)
        if not np.isfinite(hay):
            salir("no se oye nada en esos tramos: todo es silencio")
        # Con picos altos el limitador se come parte de la ganancia: se mide y se corrige.
        if abs(lufs - hay) < 0.1 and z is not y:
            break
        ganancia += lufs - hay
        # `latency=1`: sin eso el limitador atrasa el sonido lo que dura su ataque.
        z = _filtrar(y, f"volume={ganancia:.3f}dB,aresample=192000,alimiter=limit={tope:.4f}:level=disabled:latency=1,aresample={SR}", carpeta)
    return z


# ── Medir ───────────────────────────────────────────────────────────────────

def _db(x):
    return 10 * np.log10(np.maximum(x, 1e-14))


def nivel(y: np.ndarray, ventana: float = 0.02, paso: float = 0.01, banda: tuple[float, float] | None = None) -> np.ndarray:
    """Nivel (dB) en ventanas de `ventana` s cada `paso` s (la ventana, un múltiplo del paso), en toda la señal o en una
    banda. De a minutos: una charla entera en doble precisión no cabe en un computador modesto."""
    h, veces = int(paso * SR), round(ventana / paso)
    pasos = len(y) // h
    if pasos < veces:
        return _db(np.array([np.mean(np.square(y, dtype=np.float64))]))
    energia = np.empty(pasos)
    tanda, borde = round(60 / paso), SR // 2
    if banda:
        from scipy.signal import butter, sosfiltfilt

        sos = butter(4, banda, "band", fs=SR, output="sos")
    for k in range(0, pasos, tanda):
        a, b = k * h, min(pasos, k + tanda) * h
        if banda:
            # Medio segundo de más a cada lado, para que el filtro no note el corte.
            c = max(0, a - borde)
            x = sosfiltfilt(sos, y[c: b + borde])[a - c: b - c]
        else:
            x = y[a:b]
        energia[k: k + tanda] = np.mean(np.square(x, dtype=np.float64).reshape(-1, h), axis=1)
    return _db(np.convolve(energia, np.ones(veces) / veces, "valid"))


def medir(y: np.ndarray) -> dict:
    """La voz (percentil 90) y las pausas (percentil 10) en ventanas de 50 ms."""
    e = nivel(y, 0.05, 0.05)
    voz, pausas = np.percentile(e, 90), np.percentile(e, 10)
    return {"voz": float(voz), "pausas": float(pausas), "distancia": float(voz - pausas)}


def cambio_por_bandas(antes: np.ndarray, despues: np.ndarray) -> list[float]:
    """Cuántos dB cambió cada banda mientras se habla (donde `antes` está a menos de 15 dB de la voz)."""
    e = nivel(antes, 0.05, 0.05)
    habla = np.flatnonzero(e > np.percentile(e, 90) - 15)
    w = int(0.05 * SR)
    f = np.fft.rfftfreq(w, 1 / SR)

    def potencias(x):
        suma = np.zeros(len(f))
        for k in range(0, len(habla), 1024):
            trozos = np.stack([x[i * w: (i + 1) * w] for i in habla[k: k + 1024]])
            suma += np.sum(np.abs(np.fft.rfft(trozos * np.hanning(w), axis=1)) ** 2, axis=0)
        return np.array([suma[(f >= a) & (f < b)].sum() for a, b in BANDAS])

    return [float(v) for v in _db(potencias(despues)) - _db(potencias(antes))]


def suave_tocada(antes: np.ndarray, despues: np.ndarray, ruido: float) -> float:
    """De lo que suena claro pero suave (entre la mitad de la distancia ruido-voz y 15 dB bajo la voz), qué parte bajó más
    de 3 dB. El cambio por bandas no lo ve: es un promedio y lo mandan las vocales. Ahí se pierden las consonantes.
    `ruido`: el nivel de la pausa de muestra, en la misma banda (100–9.000 Hz)."""
    n = min(len(antes), len(despues))
    a, d = (nivel(x[:n], 0.02, 0.01, (100, 9000)) for x in (antes, despues))
    voz = np.percentile(a, 90)
    suave = (a > ruido + 0.5 * (voz - ruido)) & (a < voz - 15)
    return float(np.mean((d - a)[suave] < -3)) if suave.any() else 0.0


def retraso(nuevo: np.ndarray, viejo: np.ndarray) -> int:
    """Cuántas muestras va atrasado `nuevo` respecto de `viejo` (negativo: va adelantado), por correlación cruzada. Alcanza
    con el minuto del medio."""
    largo = min(len(nuevo), len(viejo))
    a = max(0, (largo - 60 * SR) // 2)
    nuevo, viejo = nuevo[a: a + 60 * SR], viejo[a: a + 60 * SR]
    n = 1 << int(np.ceil(np.log2(len(nuevo) + len(viejo))))
    c = np.fft.irfft(np.fft.rfft(nuevo, n) * np.conj(np.fft.rfft(viejo, n)), n)
    k = int(np.argmax(np.abs(c)))
    return k - n if k > n // 2 else k


# ── Las cuatro herramientas ─────────────────────────────────────────────────

def pausa_mas_quieta(y: np.ndarray, dura: float = PAUSA) -> tuple[float, float]:
    """La ventana de `dura` s con menos energía. Va la más baja, no la primera que aparezca: justo después de una frase
    todavía suena la cola de la voz, y un perfil con voz adentro resta voz. El silencio digital (un corte, el comienzo
    del archivo) no enseña nada y se salta."""
    if len(y) < dura * SR:
        salir(f"la grabación es más corta que la pausa de muestra ({dura} s)")
    e = nivel(y, dura, 0.05)
    # Un pedazo mudo dentro de la ventana también la baja: se mide el nivel de cada décima.
    mudo = nivel(y, 0.1, 0.05) < -110
    toca = np.array([mudo[k: k + round(dura / 0.05)].any() for k in range(len(e))])
    e = np.where(toca, np.inf, e)
    if not np.isfinite(e).any():
        salir("no hay ninguna pausa con sonido de sala: indica una con --pausa desde-hasta")
    a = float(np.argmin(e) * 0.05)
    return a, a + dura


def mejor_microfono(y: np.ndarray) -> tuple[int, float]:
    """Qué canal separa más la voz del ruido entre 1 y 4 kHz (donde se entienden las consonantes), y cuántos dB de voz
    perdía ahí la mezcla de los dos respecto de ese canal."""
    def voz_y_distancia(x):
        e = nivel(x, banda=(1000, 4000))
        e = e[e > -110]
        return (np.percentile(e, 90), np.percentile(e, 90) - np.percentile(e, 5)) if len(e) else (-140.0, 0.0)

    medidas = [voz_y_distancia(y[:, c]) for c in range(y.shape[1])]
    mejor = int(np.argmax([m[1] for m in medidas]))
    return mejor, float(medidas[mejor][0] - voz_y_distancia(y.mean(axis=1))[0])


def reducir_ruido(y: np.ndarray, muestra: np.ndarray, baja: float = 10.0, memoria: float = 0.97, n: int = 2048) -> np.ndarray:
    """Resta de `y` el ruido que suena en `muestra`, también debajo de la voz; ningún punto baja más de `baja` dB.

    Para cada banda y cada instante estima cuánto hay de voz y cuánto de ruido, y baja lo que es ruido (estimador de la
    amplitud logarítmica de Ephraim y Malah). La estimación arrastra `memoria` de la ventana anterior: sin eso quedan
    puntos sueltos que suenan como campanitas (el «ruido musical»). Va de a bloques, para una charla entera en memoria.
    """
    from scipy.special import exp1

    paso = n // 4
    ventana = np.sqrt(np.hanning(n + 1)[:-1])
    escala = np.sum(ventana ** 2) / paso  # con 4 ventanas encimadas, análisis × síntesis suma esto

    def cuadros(x):
        return np.lib.stride_tricks.sliding_window_view(x, n)[::paso]

    perfil = np.maximum(np.mean(np.abs(np.fft.rfft(cuadros(np.asarray(muestra, np.float64)) * ventana, axis=1)) ** 2, axis=0), 1e-20)
    x = np.concatenate([np.zeros(n, np.float32), np.asarray(y, np.float32), np.zeros(2 * n, np.float32)])
    C = cuadros(x)
    sale = np.zeros(len(x), np.float32)
    piso = 10 ** (-baja / 20)
    previa = None
    for k in range(0, len(C), 4096):
        Y = np.fft.rfft(C[k: k + 4096] * ventana, axis=1)
        for i, fila in enumerate(np.abs(Y) ** 2):
            sobre = np.minimum(fila / perfil, 1e8)            # señal sobre ruido, en esta ventana
            nueva = np.maximum(sobre - 1, 0)
            hay = nueva if previa is None else memoria * previa + (1 - memoria) * nueva
            hay = np.maximum(hay, 10 ** -2.5)
            g = hay / (1 + hay)
            g = np.minimum(g * np.exp(0.5 * exp1(np.maximum(g * sobre, 1e-8))), 1.0)
            previa = g ** 2 * sobre
            Y[i] *= np.maximum(g, piso)
        for i, t in enumerate(np.fft.irfft(Y, n, axis=1) * ventana):
            a = (k + i) * paso
            sale[a: a + n] += t
    return (sale[n: n + len(y)] / escala).astype(np.float32)


def ganancia_de_pausas(y: np.ndarray, pausa: tuple[float, float], atenuar: float = 12.0,
                       antes: float = 0.05, despues: float = 0.1) -> np.ndarray:
    """La ganancia, muestra a muestra, que baja las pausas `atenuar` dB como mucho.

    El umbral sale de la grabación: va entre el nivel del ruido (la pausa de muestra) y el de la voz. Lo que está en el
    cuarto de abajo de esa distancia baja entero; de la mitad para arriba no se toca; en el medio, en proporción, así la
    cola de la sala se apaga más rápido pero no se corta. Se mira en la banda del habla y en la de las eses (una «s» o
    una «f» no tienen graves) y basta con que una esté abierta. Se abre `antes` s antes de la voz y tarda `despues` s en
    cerrar: un sonido suave pegado a una palabra es parte de la palabra."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d

    paso = 0.01
    i = int(pausa[0] / paso)
    j = max(i + 5, int((pausa[1] - 0.02) / paso))
    abierta = None
    for banda in ((100, 4000), (4000, 9000)):
        e = nivel(y, 0.02, paso, banda)
        ruido = np.mean(e[i:j])
        distancia = max(np.percentile(e, 90) - ruido, 6.0)
        donde = np.clip(((e - ruido) / distancia - 0.25) / 0.3, 0, 1)
        abierta = donde if abierta is None else np.maximum(abierta, donde)
    suave = 5  # ventanas de 10 ms del fundido
    a, d = round(antes / paso) + suave // 2, round(despues / paso) + suave // 2
    abierta = maximum_filter1d(abierta, a + d + 1, origin=(d - a) // 2, mode="nearest")
    abierta = uniform_filter1d(uniform_filter1d(abierta, suave, mode="nearest"), suave, mode="nearest")
    t = np.arange(len(abierta)) * paso + 0.01
    baja = -atenuar * (1 - abierta)
    g = np.empty(len(y), np.float32)
    for k in range(0, len(y), 60 * SR):
        donde = np.arange(k, min(len(y), k + 60 * SR)) / SR
        g[k: k + 60 * SR] = 10 ** (np.interp(donde, t, baja) / 20)
    return g


def quitar_eco(y: np.ndarray, ventana: int = 3072, retardo: int = 3, largo: int = 10, vueltas: int = 3, bloque: float = 60.0) -> np.ndarray:
    """La cola de la sala, fuera: predice cada instante con lo que sonó entre 50 y 200 ms antes en todos los micrófonos y
    resta lo predicho (WPE). El retardo protege a la voz, que no se parece a sí misma 50 ms después; el eco sí se parece a
    la voz que lo causó. De a bloques, porque el celular o quien habla se mueven. `y`: muestras × canales."""
    from scipy.signal import istft, stft

    if y.shape[1] < 2:
        print("aviso: con un solo micrófono, --eco hace poco")
    paso = ventana // 4
    sale = np.zeros_like(y, dtype=np.float32)
    w, borde = int(bloque * SR), int(0.5 * SR)
    for ini in range(0, len(y), w):
        a, b = max(0, ini - borde), min(len(y), ini + w + borde)
        _, _, Y = stft(y[a:b].T, SR, nperseg=ventana, noverlap=ventana - paso)
        D, F, T = Y.shape
        if T > 4 * largo * D:
            for k in range(F):
                de = Y[:, k]
                pasado = np.zeros((D * largo, T), complex)
                for q in range(largo):
                    pasado[q * D: (q + 1) * D, retardo + q:] = de[:, : T - retardo - q]
                x = de
                for _ in range(vueltas):
                    potencia = np.mean(np.abs(x) ** 2, axis=0)
                    pesado = pasado / np.maximum(potencia, 1e-3 * potencia.mean() + 1e-20)
                    R = pesado @ pasado.conj().T
                    R += np.eye(len(R)) * (1e-6 * np.trace(R).real / len(R) + 1e-20)
                    x = de - np.linalg.solve(R, pesado @ de.conj().T).conj().T @ pasado
                Y[:, k] = x
        z = istft(Y, SR, nperseg=ventana, noverlap=ventana - paso)[1].T[: b - a]
        fin = min(len(y), ini + w)
        sale[ini:fin] = z[ini - a: fin - a]
    return sale


# ── El comando ──────────────────────────────────────────────────────────────

def unir(y: np.ndarray, tramos: list[tuple[float, float]], borde: float = 0.008) -> np.ndarray:
    """Los tramos uno detrás de otro, cada uno con su largo exacto (el video que los espera no se corre) y un fundido de
    8 ms en cada punta para que el corte no chasquee."""
    k = int(borde * SR)
    rampa = np.sin(np.linspace(0, np.pi / 2, k)) ** 2
    pedazos = []
    for a, b in tramos:
        p = y[round(a * SR): round(b * SR)].copy()
        if len(tramos) > 1 and len(p) > 2 * k:
            p[:k] *= rampa
            p[-k:] *= rampa[::-1]
        pedazos.append(p)
    return np.concatenate(pedazos)


def _poner_en_video(video: Path, audio: Path, destino: Path) -> None:
    """El mismo video con otro sonido: la imagen se copia tal cual. Los datos del archivo no pasan (el celular guarda ahí
    las coordenadas de dónde se grabó)."""
    dura = sondear(video)["dura"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                    "-af", f"apad=whole_dur={dura:.3f}", "-c:a", "aac", "-b:a", "192k", "-map_metadata", "-1", "-movflags", "+faststart",
                    str(destino)], check=True)


def limpiar(archivo: str, salida: str | None = None, tramos: str | None = None, pausa: str | None = None, reducir: float = 10.0,
            atenuar: float = 12.0, canal: str = "auto", eco: bool = False, video: str | None = None, lufs: float = -16.0) -> Path:
    origen = _ubicar(archivo)
    info = sondear(origen)
    lista = leer_tramos(tramos) if tramos else [(0.0, info["dura"])]
    if tramos and max(b for _, b in lista) > info["dura"] + 0.05:
        salir(f"hay un tramo que pasa del final ({origen.name} dura {info['dura']:.1f} s)")
    sobre = _video_de_destino(origen, info, video, bool(tramos))
    destino = (Path(salida) if Path(salida).is_absolute() else MEDIOS / salida) if salida else origen.with_name(origen.stem + "-sala.wav")
    destino = destino.with_suffix(".wav")
    crudo = destino.with_name(destino.stem + "-antes.wav")
    final = destino.with_suffix(sobre.suffix if sobre.suffix.lower() in (".mp4", ".mov", ".m4v", ".mkv") else ".mkv") if sobre else None
    if {origen, sobre} & {destino, crudo, final} - {None}:
        salir("la salida pisaría un archivo de entrada: elige otro nombre con --salida")

    # Sólo lo que hace falta: los tramos y un minuto a cada lado, donde se busca la pausa.
    desde = max(0.0, min(a for a, _ in lista) - CERCA) if tramos else 0.0
    hasta = min(info["dura"], max(b for _, b in lista) + CERCA) if tramos else info["dura"]
    muestra = leer_tramos(pausa)[0] if pausa else None
    if muestra:
        if muestra[1] - muestra[0] < 0.2:
            salir("la pausa de muestra dura menos de 0,2 s: no alcanza para saber cómo suena la sala")
        desde, hasta = max(0.0, min(desde, muestra[0])), min(info["dura"], max(hasta, muestra[1]))
    y = leer(origen, desde, hasta, min(2, info["canales"]))
    lista = [(a - desde, b - desde) for a, b in lista]
    if not tramos:
        lista = [(0.0, len(y) / SR)]

    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        original = y.mean(axis=1)
        if eco:
            y = quitar_eco(y)
        y, dicho = _elegir_canal(y, canal)
        y = _filtrar(y, "highpass=f=90,adeclick=window=55:overlap=75:threshold=2", carpeta)
        sucia = y
        if muestra:
            muestra = (muestra[0] - desde, muestra[1] - desde)
        else:
            muestra = pausa_mas_quieta(y)
        ruido = y[round(muestra[0] * SR): round(muestra[1] * SR)]
        g = ganancia_de_pausas(y, muestra, atenuar)
        y = reducir_ruido(y, ruido, reducir) * g

        limpia, sin_limpiar = unir(y, lista), unir(sucia, lista)
        bandas = cambio_por_bandas(sin_limpiar, limpia)
        tocada = suave_tocada(sin_limpiar, limpia, float(np.mean(nivel(ruido, 0.02, 0.01, (100, 9000)))))
        # El compresor trabaja con un umbral fijo: se llega a él siempre con la misma sonoridad.
        limpia = _a_nivel(_filtrar(_a_nivel(limpia, -24.0, carpeta), TONO, carpeta), lufs, carpeta)
        antes = _a_nivel(unir(original, lista), lufs, carpeta)
        corrido = retraso(limpia, antes)

        import soundfile as sf

        destino.parent.mkdir(parents=True, exist_ok=True)
        for ruta, x in ((destino, limpia), (crudo, antes)):
            sf.write(str(ruta), x, SR, subtype="PCM_24")
        fuerte, pico = _sonoridad(destino)

    print(dicho)
    print(f"pausa de muestra: {_hora(desde + muestra[0])} a {_hora(desde + muestra[1])} ({_coma(medir(ruido)['voz'])} dB en el original)")
    print(f"{'':8}{'voz':>8}{'pausas':>9}{'distancia':>11}   (dB, las dos a {_coma(lufs)} LUFS)")
    for nombre, x in (("antes", antes), ("limpia", limpia)):
        m = medir(x)
        print(f"{nombre:8}{_coma(m['voz']):>8}{_coma(m['pausas']):>9}{_coma(m['distancia']):>11}")
    print("lo que la limpieza le cambió a la voz, sin contar el tono: "
          + " · ".join(f"{a}–{b} Hz {_coma(d, signo=True)}" for (a, b), d in zip(BANDAS, bandas)) + " dB")
    print(f"sonidos suaves que bajaron más de 3 dB: {_coma(100 * tocada)} %" + ("  (aviso: puede faltar alguna consonante; prueba con menos --reducir)" if tocada > 0.03 else ""))
    if abs(corrido) > 0.002 * SR:
        print(f"aviso: la versión limpia va corrida {_coma(corrido / SR * 1000)} ms respecto del original")
    print(f"→ {destino}  ({_coma(fuerte)} LUFS, pico {_coma(pico)} dBTP)\n→ {crudo}  (sin limpiar, a la misma sonoridad, para comparar)")
    if sobre:
        _poner_en_video(sobre, destino, final)
        _revisar_video(final, sobre, limpia)
    return destino


def _ubicar(archivo: str) -> Path:
    ruta = Path(archivo)
    if not ruta.is_absolute():
        ruta = MEDIOS / archivo if (MEDIOS / archivo).is_file() else ruta.resolve()
    if not ruta.is_file():
        salir(f"no existe {ruta}")
    return ruta


def _video_de_destino(origen: Path, info: dict, video: str | None, con_tramos: bool) -> Path | None:
    if video is None:
        return None
    if video:
        otro = _ubicar(video)
        if not sondear(otro)["video"]:
            salir(f"{otro.name} no tiene imagen")
        return otro
    if con_tramos:
        salir("con --tramos, --video necesita el video ya cortado (--video clip.mp4): cortar la imagen en el cuadro justo obliga a recodificarla")
    if not info["video"]:
        salir(f"{origen.name} no tiene imagen: --video es para una entrada de video, o --video clip.mp4")
    return origen


def _elegir_canal(y: np.ndarray, canal: str) -> tuple[np.ndarray, str]:
    if y.shape[1] == 1:
        return y[:, 0], "micrófono: uno solo"
    if canal == "mezcla":
        return y.mean(axis=1), "micrófono: los dos mezclados"
    mejor, perdia = mejor_microfono(y)
    if canal == "auto":
        return y[:, mejor], f"micrófono: el {mejor + 1} de 2 (mezclarlos le quitaba {_coma(perdia)} dB a la voz entre 1 y 4 kHz)"
    return y[:, int(canal) - 1], f"micrófono: el {canal} de 2, como se pidió" + ("" if mejor + 1 == int(canal) else f" (el {mejor + 1} separa más la voz del ruido)")


def _revisar_video(final: Path, sobre: Path, limpia: np.ndarray) -> None:
    """Que el sonido nuevo haya quedado en su lugar: se compara con el que traía el video."""
    nuevo, viejo = leer(final, canales=1)[:, 0], leer(sobre, canales=1)[:, 0]
    corrido = retraso(nuevo, viejo) / SR * 1000
    print(f"→ {final}  (la imagen, copiada sin recodificar; sonido a {_coma(corrido, signo=True)} ms del que traía)")
    if abs(corrido) > 20:
        print("aviso: son más de 20 ms. Revisa que el video sea el de esos tramos, en ese orden; si ya traía el sonido procesado, puede venir corrido de antes")
    sobra = len(limpia) / SR - sondear(sobre)["dura"]
    if sobra > 0.05:
        print(f"aviso: el sonido dura {_coma(sobra)} s más que el video")


def _hora(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:04.1f}".replace(".", ",")


def _coma(x: float, signo: bool = False) -> str:
    x = round(float(x), 1) + 0.0
    return (f"{x:+.1f}" if signo else f"{x:.1f}").replace(".", ",").replace("-", "−")
