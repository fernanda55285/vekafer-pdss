from __future__ import annotations

import os
import flet as ft

from main import main as app_main


def _port() -> int:
    """Render inyecta la variable PORT; local usamos 10000."""
    return int(os.environ.get("PORT", "10000"))


def _host() -> str:
    """Render requiere 0.0.0.0 para escuchar en todas las interfaces."""
    return os.environ.get("HOST", "0.0.0.0")


if __name__ == "__main__":
    # Flet 1.x — ft.run con view web + host + port
    ft.run(
        app_main,
        view=ft.AppView.WEB_BROWSER,
        host=_host(),
        port=_port(),
    )
