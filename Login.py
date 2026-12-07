from __future__ import annotations

from typing import Callable
import flet as ft

import Conexion
from config.Permisos import get_permisos, normaliza_rol, verify_password


def vista_login(
    page: ft.Page,
    on_login_success: Callable[[dict], None],
) -> ft.Control:
    txt_usuario = ft.TextField(
        label="Usuario",
        prefix_icon=ft.Icons.PERSON_OUTLINED,
        color=ft.Colors.GREY_900,
        autofocus=True,
        border=ft.OutlineInputBorder(border_radius=10),
        width=300,
    )
    txt_password = ft.TextField(
        label="Contraseña",
        prefix_icon=ft.Icons.LOCK_OUTLINED,
        color=ft.Colors.GREY_900,
        password=True,
        can_reveal_password=True,
        border=ft.OutlineInputBorder(border_radius=10),
        width=300,
    )
    lbl_estado = ft.Text(value="", size=13, color=ft.Colors.RED_700)
    anillo = ft.ProgressRing(width=18, height=18, stroke_width=2.5, visible=False)

    btn_ingresar = ft.FilledButton(
        content=ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=8,
            controls=[
                ft.Icon(ft.Icons.ARROW_FORWARD, size=18),
                ft.Text("Iniciar sesión"),
            ],
        ),
        width=300,
        height=44,
        style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10)),
    )
    btn_test = ft.TextButton(
        content=ft.Text("Probar conexión a BD"),
        icon=ft.Icons.NETWORK_CHECK,
    )

    def mostrar(msg: str, color=ft.Colors.RED_700) -> None:
        lbl_estado.value = msg
        lbl_estado.color = color
        page.update()

    def probar_conexion(_e):
        ok, detalle = Conexion.db.test_connection()
        mostrar(
            ("✓ " if ok else "✗ ") + detalle,
            ft.Colors.GREEN_700 if ok else ft.Colors.RED_700,
        )

    def autenticar(_e):
        usuario = (txt_usuario.value or "").strip()
        password = (txt_password.value or "").strip()
        if not usuario or not password:
            mostrar("Ingresa usuario y contraseña.")
            return

        btn_ingresar.disabled = True
        anillo.visible = True
        mostrar("Validando…", ft.Colors.BLACK_87)

        try:
            reg = Conexion.db.fetch_one(
                "SELECT * FROM usuarios WHERE username = %s LIMIT 1",
                (usuario,),
            )
            if not reg or not verify_password(password, str(reg.get("password", ""))):
                mostrar("Usuario o contraseña incorrectos.")
                return

            rol = normaliza_rol(
                str(reg.get("rol") or reg.get("perfil") or reg.get("tipo") or "")
            )
            sesion = {
                "id":        reg.get("id"),
                "username":  reg.get("username"),
                "nombre":    reg.get("nombre") or reg.get("username"),
                "rol":       rol,
                "permisos":  get_permisos(rol),
            }
            on_login_success(sesion)

        except Conexion.DatabaseError as err:
            mostrar(str(err))
        finally:
            btn_ingresar.disabled = False
            anillo.visible = False
            page.update()

    txt_password.on_submit = autenticar
    btn_ingresar.on_click = autenticar
    btn_test.on_click = probar_conexion

    tarjeta = ft.Container(
        width=360,
        padding=24,
        border_radius=14,
        bgcolor=ft.Colors.WHITE,
        shadow=ft.BoxShadow(
            blur_radius=28, spread_radius=1,
            color=ft.Colors.with_opacity(0.15, ft.Colors.BLACK),
            offset=ft.Offset(0, 10),
        ),
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
            controls=[
                ft.Icon(ft.Icons.CUT, size=44, color=ft.Colors.INDIGO_600),
                ft.Text("Vekafer Sistema",
                        size=22, weight=ft.FontWeight.BOLD,
                        color=ft.Colors.GREY_900),
                ft.Text("PDSS · Taller Modista",
                        size=12, color=ft.Colors.BLACK_54),
                txt_usuario,
                txt_password,
                ft.Row(alignment=ft.MainAxisAlignment.CENTER,
                       controls=[anillo, lbl_estado]),
                btn_ingresar,
                btn_test,
            ],
        ),
    )

    return ft.Container(
        expand=True,
        alignment=ft.Alignment(0.0, 0.0),
        gradient=ft.LinearGradient(
            begin=ft.Alignment(-1.0, -1.0),
            end=ft.Alignment(1.0, 1.0),
            colors=[ft.Colors.INDIGO_50, ft.Colors.BLUE_GREY_100],
        ),
        content=tarjeta,
    )
