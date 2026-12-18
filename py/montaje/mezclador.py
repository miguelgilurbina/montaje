"""El mezclador: un segundo video en la mesa (un aparato de imagen).

Miguel, el 2026-12-14: «sacar más filtros y formas de editar y modificar video». Una consola de mezcla es A y B; la mesa
tenía sólo A. `otra` trae B a ese lugar de la cadena: lo que viene después (la cinta, el tubo) les pasa a los dos juntos,
como en un estudio.

    python montaje.py analogo a.mp4 --otra b.mp4 --cadena otra-imagen-en-las-sombras
    python montaje.py analogo a.mp4 --otra b.mp4 --cadena a-y-b-por-turnos --golpes <p>

Cómo entra B (`entra`):

- `sola`: B tapa a A, y `mezcla` es el fundido entre los dos. Con una clavija en `turno`, es un corte en el golpe.
- `suma`, `producto`, `diferencia`, `mas_claro`, `mas_oscuro`: los dos a la vez, punto por punto.
- `llave`: B asoma sólo en una parte de A (`donde`: lo oscuro, lo claro, lo que se mueve, lo que tiene color, los bordes).
- `cortina`: B entra hasta `posicion` por un lado, desde arriba, en diagonal, en círculo, en rombo o como un reloj; con
  `cantidad`, en muchas a la vez (una persiana). La posición es la perilla para girar, grabar o conectar.
- `sin_sincronia`: las dos señales sumadas sin un reloj en común, como cuando se enchufan mal dos videos: la segunda rueda
  con sus barras de borrado y su color gira. Es K21 de PROPUESTAS.md, dibujado en la imagen y no en la señal.

B empieza en su segundo `desde` cuando empieza la salida, y da la vuelta si es más corto. Va recortado al cuadro de A. Su
sonido no entra. Sin archivo, B es el mismo video, `desde` segundos más adelante: un video que se mezcla consigo mismo.
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path

import numpy as np

from . import analogo as A
from . import mapas
from .rutas import MEDIOS

ENTRA = ("sola", "suma", "producto", "diferencia", "mas_claro", "mas_oscuro", "llave", "cortina", "sin_sincronia")
FORMAS = ("lado", "arriba", "diagonal", "circulo", "rombo", "reloj")
LUMA = np.array([0.299, 0.587, 0.114], np.float32)

POR_DEFECTO = {
    "otra": {"archivo": "", "desde": 3.0, "entra": "sola", "mezcla": 1.0, "donde": "oscuro", "umbral": 0.4, "suave": 0.2, "al_reves": False,
             "forma": "lado", "posicion": 0.5, "cantidad": 1.0, "fase": 0.0},
}
RANGOS = {
    "otra": {"desde": (0, 600), "entra": ENTRA, "mezcla": (0, 1), "donde": mapas.DONDE[1:], "umbral": (0, 1), "suave": (0, 1),
             "forma": FORMAS, "posicion": (0, 1), "cantidad": (1, 40), "fase": (-1, 1)},
}
CONSEJO: dict[str, str] = {}


def _ruta(archivo: str) -> Path | None:
    r = Path(archivo)
    return next((x for x in (r, MEDIOS / r) if x.is_file()), None)


def errores(nombre: str, a: dict) -> list[str]:
    archivo = a.get("archivo", "")
    if not isinstance(archivo, str):
        return ["otra.archivo: la ruta de un video o una foto (o nada: el mismo video)"]
    if archivo and _ruta(archivo) is None:
        return [f"otra.archivo: no encuentro «{archivo}» (ni como ruta ni dentro de los medios)"]
    if not isinstance(a.get("al_reves", False), bool):
        return ["otra.al_reves: sí o no"]
    return []


def calentar(pasos: list[tuple[str, dict]], fps: float, solo: int | None = None) -> int:
    return max([mapas.CUADROS_DE_MOVIMIENTO + 1 for i, (nombre, p) in enumerate(pasos)
                if nombre == "otra" and p["entra"] == "llave" and p["donde"] == "movimiento" and (solo is None or i == solo)], default=0)


# ── El segundo video ───────────────────────────────────────────────────────

class Segundo:
    """Los cuadros de B, por número, al tamaño y los cuadros por segundo de A. Se piden casi siempre de a uno y en orden:
    mientras sea así, un solo ffmpeg los va entregando; si se salta (otro pedazo, la vuelta), se abre de nuevo."""

    def __init__(self, ruta: Path, ancho: int, alto: int, fps: float):
        self.ruta, self.ancho, self.alto, self.fps = ruta, ancho, alto, fps
        self.proc = None
        self.sigue = -1
        self.ultimo: np.ndarray | None = None
        if A._es_foto(ruta):
            from PIL import Image, ImageOps

            self.total = 0
            self.ultimo = np.asarray(ImageOps.fit(ImageOps.exif_transpose(Image.open(ruta)).convert("RGB"), (ancho, alto), Image.LANCZOS))
        else:
            self.info = A._sonda(ruta)
            self.total = max(1, int(math.floor(self.info["duracion"] * fps + 1e-3)))

    def _abrir(self, n: int) -> None:
        self.cerrar()
        filtro = (f"fps={self.fps:.6f},scale={self.ancho}:{self.alto}:force_original_aspect_ratio=increase:flags=bicubic,"
                  f"crop={self.ancho}:{self.alto},format=rgb24")
        self.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{self.info.get('desfase', 0.0) + n / self.fps:.6f}", "-i", str(self.ruta),
                                      "-vf", filtro, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.sigue = n

    def cuadro(self, n: int) -> np.ndarray:
        if not self.total:
            return self.ultimo
        n %= self.total
        if n == self.sigue - 1 and self.ultimo is not None:
            return self.ultimo
        if n != self.sigue or self.proc is None:
            self._abrir(n)
        tam = self.ancho * self.alto * 3
        b = self.proc.stdout.read(tam)
        if len(b) == tam:
            self.ultimo = np.frombuffer(b, np.uint8).reshape(self.alto, self.ancho, 3)
        elif self.ultimo is None:   # se acabó un cuadro antes de lo que dice su duración, y no hay otro que mostrar
            if n == 0:
                raise RuntimeError(f"no salió ningún cuadro de {self.ruta.name}")
            self._abrir(0)
            return self.cuadro(0)
        self.sigue = n + 1
        return self.ultimo

    def cerrar(self) -> None:
        if self.proc is not None:
            self.proc.stdout.close()
            self.proc.kill()
            self.proc.wait()
            self.proc = None

    def __del__(self):
        try:
            self.cerrar()
        except Exception:   # al apagarse el intérprete no queda a quién avisarle
            pass


def _la_otra(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    h, w = img.shape[:2]
    ruta = _ruta(p["archivo"]) if p["archivo"] else (Path(ctx.entrada) if ctx.entrada else None)
    if ruta is None:
        return ctx.original if ctx.original is not None else img
    clave = ("otra", ctx.paso)
    lector = ctx.estado.get(clave)
    if lector is None or (lector.ruta, lector.ancho, lector.alto) != (ruta, w, h):
        lector = ctx.estado[clave] = Segundo(ruta, w, h, ctx.fps)
    # Sin archivo, B va `desde` segundos adelante de A, estén donde estén; con archivo, empieza con la salida.
    t = ctx.t + p["desde"] if not p["archivo"] else ctx.t - ctx.inicio + p["desde"]
    return lector.cuadro(int(math.floor(t * ctx.fps + 1e-3))).astype(np.float32) / 255


# ── Cómo entra ─────────────────────────────────────────────────────────────

def cortina(p: dict, h: int, w: int) -> np.ndarray:
    """Cuánto de B hay en cada punto (0 a 1) con la cortina en `posicion`."""
    from .osciladores import _plano

    xx, yy = _plano(h, w)
    asp = w / h
    x, y = xx / asp, yy
    if p["forma"] == "lado":
        g = x
    elif p["forma"] == "arriba":
        g = y
    elif p["forma"] == "diagonal":
        g = (x + y) / 2
    elif p["forma"] == "circulo":
        g = np.hypot(xx - asp / 2, yy - 0.5) / math.hypot(asp / 2, 0.5)
    elif p["forma"] == "rombo":
        g = (np.abs(xx - asp / 2) + np.abs(yy - 0.5)) / (asp / 2 + 0.5)
    else:   # el reloj: desde las doce, hacia la derecha
        g = (np.arctan2(xx - asp / 2, 0.5 - yy) / (2 * np.pi)) % 1.0
    n = max(1, round(p["cantidad"]))
    if n > 1 or p["fase"]:
        g = (g * n + p["fase"]) % 1.0
    # El borde blando cabe entero a los dos lados: en 0 no hay nada de B y en 1 no queda nada de A.
    ancho = max(p["suave"] * 0.5, 1.5 * n / h)
    u = np.clip((p["posicion"] * (1 + ancho) - g) / ancho, 0, 1)
    return u * u * (3 - 2 * u)


def _sin_sincronia(a: np.ndarray, b: np.ndarray, ctx) -> np.ndarray:
    h, w = a.shape[:2]
    # La segunda señal rueda y se corre: donde terminó su cuadro (o su línea) viene su borrado, negro.
    rueda = (0.11 * ctx.t + 0.25 * ctx.suave("rueda", 0.15)) % 1.0
    corre = (0.05 * ctx.t + 0.2 * ctx.suave("corre", 0.1)) % 1.0
    tuerce = 0.10 * ctx.suave("tuerce", 0.2)
    filas = (np.arange(h) / h + rueda) % 1.0 * 1.09
    cols = (np.arange(w)[None, :] / w + corre + tuerce * filas[:, None]) % 1.0 * 1.14
    fi = np.minimum((filas * h).astype(int), h - 1)
    ci = np.minimum((cols * w).astype(int), w - 1)
    otra = b[fi[:, None], ci] * ((filas < 1)[:, None] & (cols < 1))[..., None]
    # Su subportadora no es la de la primera: el color gira despacio.
    g = 2 * np.pi * 0.23 * ctx.t
    y, i, q = A.a_yiq(otra)
    i, q = math.cos(g) * i - math.sin(g) * q, math.sin(g) * i + math.cos(g) * q
    return np.clip(0.66 * a + 0.62 * A.a_rgb(y, i, q), 0, 1)


def otra(img: np.ndarray, p: dict, ctx) -> np.ndarray:
    m = p["mezcla"]
    entra = p["entra"]
    if m <= 0 or (entra == "cortina" and p["posicion"] <= 0):
        # B sigue corriendo aunque no se vea: no hace falta leerlo, sus cuadros se piden por número.
        return img
    b = _la_otra(img, p, ctx)
    if entra == "sola":
        sale = b
    elif entra == "suma":
        sale = 1 - (1 - img) * (1 - b)
    elif entra == "producto":
        sale = img * b
    elif entra == "diferencia":
        sale = np.abs(img - b)
    elif entra == "mas_claro":
        sale = np.where((b @ LUMA)[..., None] > (img @ LUMA)[..., None], b, img)
    elif entra == "mas_oscuro":
        sale = np.where((b @ LUMA)[..., None] < (img @ LUMA)[..., None], b, img)
    elif entra == "llave":
        k = mapas.mapa_de(p["donde"], img, p["umbral"], p["suave"], ctx)
        k = (1 - k if p["al_reves"] else k)[..., None]
        sale = img * (1 - k) + b * k
    elif entra == "cortina":
        k = cortina(p, *img.shape[:2])[..., None]
        sale = img * (1 - k) + b * k
    else:
        sale = _sin_sincronia(img, b, ctx)
    return (sale if m >= 1 else img * (1 - m) + sale * m).astype(np.float32)


APARATOS = {"otra": otra}


def con_archivo(cadena: dict, archivo: str, desde: float = 0.0) -> dict:
    """La cadena con ese video en cada `otra` que no diga el suyo (`--otra`), desde su segundo `desde`. El `desde` de la
    cadena no cuenta aquí: decía cuánto más adelante iba el mismo video consigo mismo."""
    aparatos = [{**a, "archivo": archivo, "desde": desde} if a.get("aparato") == "otra" and not a.get("archivo") else a for a in cadena["aparatos"]]
    return {**cadena, "aparatos": aparatos}
