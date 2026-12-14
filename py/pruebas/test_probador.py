"""El registro del probador (`py/montaje/probador.py`): dos probadores a la vez no se borran.

    python -m pytest py/pruebas -q
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from montaje import probador as P  # noqa: E402
from montaje.rutas import leer_json  # noqa: E402


def test_dos_probadores_a_la_vez_no_se_borran(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "REGISTRO", tmp_path / "registro.json")
    P.anotar({"de-antes": {"n": 0}})
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda k: P.anotar({f"estilo-{k}": {"n": k}}), range(24)))
    r = leer_json(P.REGISTRO)
    assert len(r) == 25 and r["estilo-7"] == {"n": 7} and r["de-antes"] == {"n": 0}
    assert [x.name for x in tmp_path.iterdir()] == ["registro.json"]      # ni turnos ni archivos a medias
