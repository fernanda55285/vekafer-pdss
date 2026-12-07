from __future__ import annotations

from typing import Callable
import flet as ft

from vistas.clientes_vista import vista_clientes
from vistas.proveedores_vista import vista_proveedores
from vistas.insumos_vista import vista_insumos
from vistas.pedidos_vista import vista_pedidos
from vistas.decisiones_vista import vista_decisiones
from vistas.dashboard_vista import vista_dashboard

def _placeholder(titulo: str, subtitulo: str = "Próximamente") -> ft.Control:
    return ft.Container(
        expand=True,
        alignment=ft.Alignment(0.0, 0.0),
        content=ft.Column(
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.Icon(ft.Icons.CONSTRUCTION, size=64,
                        color=ft.Colors.AMBER_700),
                ft.Text(titulo, size=22, weight=ft.FontWeight.BOLD),
                ft.Text(subtitulo, color=ft.Colors.BLACK_54),
            ],
        ),
    )


def ventana_principal(
    page: ft.Page,
    usuario: dict,
    on_logout: Callable[[], None],
) -> ft.Control:
    permisos: dict[str, bool] = usuario.get("permisos", {})
    contenedor_vista = ft.Container(expand=True, padding=16)

    # (icono, label, clave_permiso, builder_vista)
    menu_items: list[tuple[str, str, str, Callable[[], ft.Control]]] = [
        (ft.Icons.DASHBOARD,        "Dashboard",      "ver_dashboard",
         lambda: vista_dashboard(page, usuario)),
        (ft.Icons.PEOPLE,           "Clientes",       "ver_clientes",
         lambda: vista_clientes(page, usuario)),
        (ft.Icons.LOCAL_SHIPPING,   "Proveedores",    "ver_proveedores",
         lambda: vista_proveedores(page, usuario)),
        (ft.Icons.INVENTORY,        "Insumos",        "ver_insumos",
         lambda: vista_insumos(page, usuario)),
        (ft.Icons.RECEIPT_LONG,     "Pedidos",        "ver_pedidos",
         lambda: vista_pedidos(page, usuario)),
        (ft.Icons.INSIGHTS,         "Toma de decisiones", "ver_toma_decisiones",
         lambda: vista_decisiones(page, usuario)),
        (ft.Icons.SETTINGS,         "Configuración",  "ver_configuracion",
         lambda: _placeholder("Configuración", "Administrador")),
    ]

    visibles = [m for m in menu_items if permisos.get(m[2], False)]

    def cambiar_vista(idx: int):
        _ico, _lbl, _perm, builder = visibles[idx]
        contenedor_vista.content = builder()
        page.update()

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=90,
        min_extended_width=220,
        extended=True,
        destinations=[
            ft.NavigationRailDestination(
                icon=ico, selected_icon=ico, label=lbl
            )
            for ico, lbl, _perm, _b in visibles
        ],
        on_change=lambda e: cambiar_vista(e.control.selected_index),
    )

    encabezado = ft.Container(
        padding=ft.Padding(16, 10, 16, 10),
        bgcolor=ft.Colors.INDIGO_700,
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(spacing=8, controls=[
                    ft.Icon(ft.Icons.CUT, color=ft.Colors.WHITE),
                    ft.Text("Vekafer PDSS", color=ft.Colors.WHITE,
                            weight=ft.FontWeight.BOLD, size=18),
                ]),
                ft.Row(spacing=12, controls=[
                    ft.Text(
                        f"{usuario.get('nombre','')}  ·  {usuario.get('rol','')}",
                        color=ft.Colors.WHITE_70,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.LOGOUT,
                        icon_color=ft.Colors.WHITE,
                        tooltip="Cerrar sesión",
                        on_click=lambda _e: on_logout(),
                    ),
                ]),
            ],
        ),
    )

    if visibles:
        contenedor_vista.content = visibles[0][3]()
    else:
        contenedor_vista.content = _placeholder(
            "Sin accesos", "Tu rol no tiene módulos habilitados."
        )

    return ft.Column(
        expand=True,
        spacing=0,
        controls=[
            encabezado,
            ft.Row(
                expand=True,
                spacing=0,
                controls=[
                    rail,
                    ft.VerticalDivider(width=1),
                    contenedor_vista,
                ],
            ),
        ],
    )
