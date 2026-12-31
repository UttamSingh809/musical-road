from __future__ import annotations

import builtins
import sys

from typer.testing import CliRunner

from audio_musical_road.cli import app


def test_serve_help_exits_zero() -> None:
    result = CliRunner().invoke(app, ["serve", "--help"])
    assert result.exit_code == 0
    assert "Run the local FastAPI workbench server" in result.stdout


def test_serve_missing_uvicorn_exits_one(monkeypatch) -> None:
    original_import = builtins.__import__

    def import_without_uvicorn(name, *args, **kwargs):
        if name == "uvicorn":
            raise ImportError("uvicorn unavailable")
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", import_without_uvicorn)
    monkeypatch.delitem(sys.modules, "uvicorn", raising=False)

    result = CliRunner().invoke(app, ["serve"])
    assert result.exit_code == 1
    assert "uv sync --extra web" in result.stderr
