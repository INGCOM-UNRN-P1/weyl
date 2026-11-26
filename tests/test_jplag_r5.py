"""Pruebas de soporte JPlag (ola R5) en weyl."""

from __future__ import annotations

import json
from pathlib import Path
from typer.testing import CliRunner

from weyl.cli import app


def test_weyl_doctor_y_cohort_jplag(tmp_path: Path, monkeypatch):
    runner = CliRunner()
    res_doc = runner.invoke(app, ["doctor", "--json"])
    assert res_doc.exit_code == 0
    data_doc = json.loads(res_doc.stdout)
    assert data_doc["ok"] is True
    assert any("JPlag" in c["componente"] for c in data_doc["componentes"])

    entregas = tmp_path / "entregas"
    entregas.mkdir()
    import yutani.jplag as jplag_mod
    monkeypatch.setattr(
        jplag_mod,
        "ejecutar_jplag",
        lambda d, lenguaje="c", codigo_base=None, umbral=0.9: [
            {"entrega_a": "a", "entrega_b": "b", "similitud_pct": 95.5, "coincidencias": 30, "tokens_a": 40, "tokens_b": 40}
        ],
    )
    res_coh = runner.invoke(app, ["cohort", str(entregas), "--engine", "jplag", "--lang", "java", "--json"])
    assert res_coh.exit_code == 0
    datos = json.loads(res_coh.stdout)
    assert datos["motor"] == "jplag"
    assert datos["matriz"]["a"]["b"] == 95.5
