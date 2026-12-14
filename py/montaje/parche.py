"""El parche: una cadena de la mesa escrita para leerse, comparar dos versiones y pasársela a otro.

La cadena de verdad es JSON (la que guardan los estilos, las recetas y la consola). El parche dice lo mismo en líneas:
un aparato, y debajo sólo las perillas que no están en su valor de fábrica, cada una con lo que la mueve.

    # la cinta que se suelta con el bajo
    cinta
      formato = EP
      tracking = 0.1 + bajo*0.6
      temblor = 0.5 + vaiven(8, triangulo)*0.3 - golpe*0.2
    pantalla
      mascara = puntos
    semilla = 3

- `perilla = valor`: el valor fijo, y después lo que la mueve (`py/montaje/clavijas.py`), sumado o restado. Sin valor
  (`tracking = bajo*0.6`), parte del de fábrica.
- `perilla ~ [[0, 0.1], [2.5, 0.6]]`: lo grabado a mano en la consola, en pares [segundo, valor]; con `escalon` al
  final, a saltos.
- Las listas (las tintas, los fantasmas de la antena, los textos) van en JSON. `auto` es dejar que el aparato elija.
- `captura` y `semilla`, sin sangría, son de la cadena entera. Lo que sigue a `#` es un comentario (menos en un color).

    python montaje.py parche vhs-de-la-casa                # un estilo, una receta o una cadena JSON, escrito así
    python montaje.py parche mio.parche --json             # el parche, como cadena JSON
    python montaje.py analogo video.mp4 --cadena mio.parche
    python montaje.py analogo video.mp4 --cadena vhs-de-la-casa --clavija "cinta.tracking = bajo*0.6"
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from . import analogo as A
from . import clavijas as C
from .rutas import salir

_NUMERO = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_FUENTE = r"[a-zá-ú]+\s*(?:\([^()]*\))?"
_TERMINO = re.compile(rf"\s*([+-])?\s*({_FUENTE})\s*\*\s*({_NUMERO})")


def _numero(x: float) -> str:
    return f"{x:g}" if isinstance(x, int) or abs(x - round(x, 6)) < 1e-9 else repr(x)


def _valor_escrito(v) -> str:
    if v is None:
        return "auto"
    if isinstance(v, bool):
        return "sí" if v else "no"
    if isinstance(v, (int, float)):
        return _numero(v)
    if isinstance(v, str) and re.fullmatch(r"[\wá-úñ][\wá-úñ:. /-]*", v) and v not in ("auto", "sí", "si", "no") and not re.fullmatch(_NUMERO, v):
        return v
    return json.dumps(v, ensure_ascii=False)


def escribir(cadena) -> str:
    """Una cadena (la lista de aparatos, o el objeto completo) como parche."""
    c = A._normalizar_cadena(cadena)
    A._imagen()
    pistas = A._pistas_por_paso(c)
    lineas = []
    for n, a in enumerate(c["aparatos"]):
        nombre = a["aparato"]
        lineas.append(nombre)
        defecto = A.POR_DEFECTO[nombre]
        conectadas = a.get("clavijas") or {}
        grabadas = {p["perilla"]: p for p in pistas.get(n, [])}
        for k in defecto:
            dicho = k in a and a[k] != defecto[k]
            if not dicho and k not in conectadas and k not in grabadas:
                continue
            mueve = "".join(f" {'-' if q < 0 else '+'} {f}*{_numero(abs(q))}" for f, q in conectadas.get(k, {}).items())
            if dicho or mueve:
                lineas.append(f"  {k} = {_valor_escrito(a.get(k, defecto[k]))}{mueve}")
            if k in grabadas:
                g = grabadas[k]
                lineas.append(f"  {k} ~ {json.dumps(g['puntos'], ensure_ascii=False)}" + (" escalon" if g.get("curva") == "escalon" else ""))
    if c.get("captura", "peine") != "peine":
        lineas.append(f"captura = {c['captura']}")
    if c.get("semilla", 1) != 1:
        lineas.append(f"semilla = {c['semilla']}")
    return "\n".join(lineas) + "\n"


def _sin_comentario(linea: str) -> str:
    """Quita el comentario: un # al comienzo o después de un espacio, si no abre un color (#e6b43c) ni está entre comillas."""
    entre = False
    for i, x in enumerate(linea):
        if x == '"' and (i == 0 or linea[i - 1] != "\\"):
            entre = not entre
        if x == "#" and not entre and (i == 0 or linea[i - 1].isspace()) and not re.match(r"#[0-9a-fA-F]{6}\b", linea[i:]):
            return linea[:i]
    return linea


def _leer_valor(texto: str, defecto):
    """El lado derecho de `perilla = …`: (el valor, o ... si no se dice; lo que la mueve)."""
    texto = texto.strip()
    if texto[:1] in "[{\"":
        try:
            return json.loads(texto), {}
        except json.JSONDecodeError as err:
            raise ValueError(f"«{texto}» no es JSON válido ({err.msg})") from None
    if isinstance(defecto, str) or isinstance(defecto, bool):   # una opción, una fecha, un sí o un no
        if isinstance(defecto, bool):
            if texto not in ("sí", "si", "no"):
                raise ValueError(f"va sí o no, no «{texto}»")
            return texto != "no", {}
        return texto, {}
    m = re.match(rf"({_NUMERO}|auto)(?=\s*(?:[+-]|$))", texto)
    fijo, resto = ..., texto
    if m:
        fijo, resto = m.group(1), texto[m.end():]
    mueven: dict = {}
    pos = 0
    while pos < len(resto) and resto[pos:].strip():
        t = _TERMINO.match(resto, pos)
        if not t or (t.group(1) is None and (pos > 0 or fijo is not ...)):
            if fijo is ... and not mueven and not isinstance(defecto, (int, float)) and re.fullmatch(r"[\wá-úñ-]+", texto):
                return texto, {}   # una perilla que de fábrica no dice nada y acepta un nombre
            raise ValueError(f"no entiendo «{resto[pos:].strip()}»: va un número y lo que la mueve, `0.1 + bajo*0.5 - vaiven(8)*0.2`")
        fuente = re.sub(r"\s*,\s*", ", ", re.sub(r"\s+", "", t.group(2)))
        C.leer_fuente(fuente)
        if fuente in mueven:
            raise ValueError(f"`{fuente}` está dos veces")
        mueven[fuente] = float(t.group(3)) * (-1 if t.group(1) == "-" else 1)
        pos = t.end()
    if fijo is ...:
        return ..., mueven
    if fijo == "auto":
        return None, mueven
    return (int(fijo) if re.fullmatch(r"[-+]?\d+", fijo) else float(fijo)), mueven


def leer(texto: str) -> dict:
    """Un parche como cadena. Si algo no se entiende, lo dice todo junto con su número de línea."""
    A._imagen()
    aparatos: list[dict] = []
    c: dict = {"aparatos": aparatos}
    pistas, mal = [], []
    for n, cruda in enumerate(texto.splitlines(), 1):
        linea = _sin_comentario(cruda).rstrip()
        if not linea.strip():
            continue
        m = re.fullmatch(r"(\s*)([\wá-úñ]+)\s*(?:([=~])\s*(.*))?", linea)
        if not m:
            mal.append(f"línea {n}: no entiendo «{linea.strip()}»")
            continue
        _, nombre, signo, derecha = m.groups()
        if signo is None:
            if nombre not in A.APARATOS:
                mal.append(f"línea {n}: no hay un aparato «{nombre}»")
            aparatos.append({"aparato": nombre})
            continue
        if signo == "=" and nombre in ("captura", "semilla") and not (aparatos and m.group(1) and nombre in A.POR_DEFECTO.get(aparatos[-1]["aparato"], {})):
            c[nombre] = int(derecha) if nombre == "semilla" and derecha.strip().isdigit() else derecha.strip()
            continue
        if not aparatos:
            mal.append(f"línea {n}: `{nombre}` no tiene aparato; primero va el aparato, y debajo sus perillas")
            continue
        a = aparatos[-1]
        defecto = A.POR_DEFECTO.get(a["aparato"], {})
        if a["aparato"] in A.APARATOS and nombre not in defecto:
            mal.append(f"línea {n}: {a['aparato']} no tiene la perilla `{nombre}` (tiene: {', '.join(defecto)})")
            continue
        try:
            if signo == "~":
                curva = None
                if derecha.rstrip().endswith("escalon"):
                    derecha, curva = derecha.rstrip()[: -len("escalon")], "escalon"
                pistas.append({"paso": len(aparatos) - 1, "perilla": nombre, "puntos": json.loads(derecha), **({"curva": curva} if curva else {})})
                continue
            v, mueven = _leer_valor(derecha, defecto.get(nombre))
        except (ValueError, json.JSONDecodeError) as err:
            mal.append(f"línea {n}: {nombre}: {err}")
            continue
        if v is not ...:
            a[nombre] = float(v) if isinstance(v, int) and not isinstance(v, bool) and isinstance(defecto.get(nombre), float) else v
        if mueven:
            a.setdefault("clavijas", {})[nombre] = mueven
    if pistas:
        c["automatizacion"] = pistas
    if not aparatos and not mal:
        mal.append("el parche no tiene aparatos")
    if not mal:
        mal = A.errores(c)
    if mal:
        raise ValueError("\n".join(mal))
    return c


def es_archivo(texto: str) -> Path | None:
    """La ruta, si `--cadena` es un archivo `.parche`."""
    if not texto.strip().endswith(".parche"):
        return None
    ruta = Path(texto.strip())
    if not ruta.is_file():
        salir(f"no encuentro el parche {ruta}")
    return ruta


def conectar(cadena: dict, texto: str) -> dict:
    """Una clavija más sobre una cadena: «cinta.tracking = bajo*0.6» (el primer aparato con ese nombre; `cinta2`, el
    segundo). Si la perilla ya se movía, se suman."""
    m = re.fullmatch(r"\s*([a-z_]+?)(\d*)\.(\w+)\s*(?:=\s*)?(.+)", texto)
    if not m:
        salir(f"«{texto}» no es una clavija: va aparato.perilla = bajo*0.6")
    nombre, cual, perilla, derecha = m.group(1), int(m.group(2) or 1), m.group(3), m.group(4)
    aparatos = json.loads(json.dumps(cadena["aparatos"]))
    iguales = [a for a in aparatos if a["aparato"] == nombre]
    if len(iguales) < cual:
        salir(f"«{texto}»: la cadena no tiene {'ese' if cual == 1 else 'tantos'} `{nombre}` (tiene: {', '.join(a['aparato'] for a in aparatos)})")
    a = iguales[cual - 1]
    try:
        v, mueven = _leer_valor(derecha, A.POR_DEFECTO[nombre].get(perilla))
    except ValueError as err:
        salir(f"«{texto}»: {err}")
    if v is not ...:
        a[perilla] = v
    if mueven:
        a.setdefault("clavijas", {}).setdefault(perilla, {}).update(mueven)
    return {**cadena, "aparatos": aparatos}


def cmd(a) -> None:
    ruta = es_archivo(a.cadena)
    texto = sys.stdin.read() if a.cadena == "-" else None
    if ruta or (texto is not None and not texto.lstrip().startswith(("[", "{"))):
        try:
            cadena = leer(ruta.read_text(encoding="utf-8-sig") if ruta else texto)
        except ValueError as err:
            salir(f"{ruta.name if ruta else 'el parche'} tiene errores:\n  " + str(err).replace("\n", "\n  "))
    elif texto is not None:
        cadena, _ = A.resolver_cadena(texto, a.gesto or [])
    else:
        cadena, _ = A.resolver_cadena(a.cadena, a.gesto or [])
    for x in a.clavija or []:
        cadena = conectar(cadena, x)
    A.preparar(cadena)   # que de verdad se pueda usar
    texto = json.dumps(cadena, ensure_ascii=False, indent=1) + "\n" if a.json else escribir(cadena)
    if a.salida:
        Path(a.salida).write_text(texto, encoding="utf-8")
        print(f"→ {a.salida}")
    else:
        print(texto, end="")
