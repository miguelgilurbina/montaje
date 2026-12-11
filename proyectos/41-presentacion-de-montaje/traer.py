"""Trae al proyecto los videos de Midjourney que Miguel bajó para la presentación y los nombra por escena.

    python proyectos/41-presentacion-de-montaje/traer.py <zip o carpeta> [<más archivos .mp4> …]

Midjourney los nombra «<usuario>_<prompt>_<trabajo>_<índice>.mp4»; la selección (número en su archivo, trabajo,
índice) está en `<medios>/41-presentacion-de-montaje/seleccion-midjourney.json`, que no va al repo. Cada video se copia
a `<medios>/41-presentacion-de-montaje/midjourney/<número>-<escena>.mp4`; los originales no se tocan.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

MEDIOS = Path(os.environ.get("MONTAJE_MEDIOS", Path.home() / "Videos" / "montaje"))
SALIDA = MEDIOS / "41-presentacion-de-montaje"
DESTINO = SALIDA / "midjourney"


def main(entradas: list[str]) -> None:
    sel = json.loads((SALIDA / "seleccion-midjourney.json").read_text(encoding="utf-8"))
    nombre = {}
    for escena, lista in sel.items():
        if isinstance(lista, list):
            for numero, trabajo, indice in lista:
                nombre[(trabajo, indice)] = f"{numero:03d}-{escena}.mp4"
    DESTINO.mkdir(parents=True, exist_ok=True)
    videos: list[Path] = []
    temporal = Path(tempfile.mkdtemp(prefix="mj-"))   # lo bajado se abre en su propia carpeta vacía
    for e in map(Path, entradas):
        if e.suffix.lower() == ".zip":
            with zipfile.ZipFile(e) as z:
                for miembro in z.namelist():
                    if miembro.lower().endswith(".mp4") and ".." not in miembro and not miembro.startswith(("/", "\\")):
                        z.extract(miembro, temporal)
            videos += temporal.rglob("*.mp4")
        elif e.is_dir():
            videos += e.glob("*.mp4")
        else:
            videos.append(e)
    puestos, sobran = [], []
    for v in videos:
        m = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})_(\d+)", v.name)
        clave = (m.group(1), int(m.group(2))) if m else None
        if clave in nombre:
            shutil.copy2(v, DESTINO / nombre[clave])
            puestos.append(nombre[clave])
        else:
            sobran.append(v.name)
    faltan = sorted(set(nombre.values()) - {p.name for p in DESTINO.glob("*.mp4")})
    print(f"{len(puestos)} copiados a {DESTINO}")
    if sobran:
        print("no son de la selección:", *sobran, sep="\n  ")
    if faltan:
        print("faltan:", *faltan, sep="\n  ")
    shutil.rmtree(temporal, ignore_errors=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
