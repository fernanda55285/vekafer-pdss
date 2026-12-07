from __future__ import annotations

import flet as ft

from Login import vista_login
from navegacion import ventana_principal


def main(page: ft.Page) -> None:
    page.title = "Vekafer PDSS · Taller Modista"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.window.width = 1280
    page.window.height = 780
    page.window.min_width = 960
    page.window.min_height = 640

    def mostrar_login() -> None:
        page.controls.clear()
        page.add(vista_login(page, on_login_success=mostrar_app))
        page.update()

    def mostrar_app(usuario: dict) -> None:
        page.controls.clear()
        page.add(ventana_principal(
            page=page, usuario=usuario, on_logout=mostrar_login,
        ))
        page.update()

    mostrar_login()

if __name__ == "__main__":
    ft.run(main)
