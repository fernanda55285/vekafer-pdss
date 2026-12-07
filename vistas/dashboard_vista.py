from __future__ import annotations

import threading
from typing import Callable

import flet as ft

from components.mpl_helper import fig_to_flet_image, set_vekafer_style
from dashboard import fuentes, graficas

set_vekafer_style()

#Tarjeta genérica con estados: cargando / éxito / error
def _tarjeta(
    page: ft.Page,
    titulo: str,
    fuente_chip: str,
    loader_fn: Callable,            # retorna los datos
    plot_fn: Callable,              # recibe datos → Figure
) -> tuple[ft.Control, Callable[[], None]]:
    """
    Devuelve (control, trigger_refresh).  trigger_refresh() vuelve a
    cargar los datos en segundo plano y actualiza la tarjeta.
    """
    color_chip = (
        ft.Colors.INDIGO_100 if fuente_chip == "MySQL"
        else ft.Colors.TEAL_100
    )

    contenedor = ft.Container(
        height=300,
        alignment=ft.Alignment(0.0, 0.0),
        content=ft.ProgressRing(width=28, height=28, stroke_width=3),
    )

    def _cargar():
        # Estado: cargando
        contenedor.content = ft.ProgressRing(
            width=28, height=28, stroke_width=3
        )
        page.update()

        try:
            datos = loader_fn()
            fig = plot_fn(datos)
            contenedor.content = fig_to_flet_image(fig, 420, 260)
        except Exception as err:
            contenedor.content = ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.ERROR_OUTLINE,
                            color=ft.Colors.RED_400, size=32),
                    ft.Text("No se pudo cargar",
                            color=ft.Colors.RED_700,
                            weight=ft.FontWeight.BOLD),
                    ft.Text(str(err)[:160],
                            color=ft.Colors.BLACK_54, size=11,
                            text_align=ft.TextAlign.CENTER),
                ],
            )
        page.update()

    def disparar_refresh():
        # Descarga en hilo para no bloquear la UI (APIs pueden tardar)
        threading.Thread(target=_cargar, daemon=True).start()

    tarjeta = ft.Container(
        width=440,
        padding=12,
        bgcolor=ft.Colors.WHITE,
        border=ft.Border.all(1, ft.Colors.BLACK_12),
        border_radius=12,
        content=ft.Column(
            spacing=6,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Text(titulo, size=13,
                                weight=ft.FontWeight.BOLD),
                        ft.Container(
                            padding=ft.Padding(8, 2, 8, 2),
                            bgcolor=color_chip,
                            border_radius=10,
                            content=ft.Text(
                                fuente_chip, size=10,
                                color=ft.Colors.BLACK_87,
                                weight=ft.FontWeight.W_600,
                            ),
                        ),
                    ],
                ),
                contenedor,
            ],
        ),
    )
    return tarjeta, disparar_refresh

#  Vista principal
def vista_dashboard(page: ft.Page, usuario: dict) -> ft.Control:
    tarjetas_y_refresh = [
        _tarjeta(page, "Pedidos por estado", "MySQL",
                 fuentes.pedidos_por_estado,
                 graficas.fig_pedidos_por_estado),
        _tarjeta(page, "Stock actual vs mínimo", "MySQL",
                 fuentes.stock_vs_min,
                 graficas.fig_stock_vs_min),
        _tarjeta(page, "Top clientes · anticipos", "MySQL",
                 lambda: fuentes.ingresos_por_cliente(5),
                 graficas.fig_ingresos_por_cliente),
        _tarjeta(page, "Compras por proveedor", "MySQL",
                 fuentes.compras_por_proveedor,
                 graficas.fig_compras_por_proveedor),
        _tarjeta(page, "Tipo de cambio USD→MXN · 30d", "API",
                 fuentes.usd_mxn_ultimos_30d,
                 graficas.fig_usd_mxn),
        _tarjeta(page, "Clima en Xalapa · 7d", "API",
                 fuentes.clima_xalapa_7d,
                 graficas.fig_clima_xalapa),
    ]

    tarjetas = [t for t, _r in tarjetas_y_refresh]
    refreshers = [r for _t, r in tarjetas_y_refresh]

    def refrescar_todo(_e=None):
        for r in refreshers:
            r()

    grid = ft.Row(
        wrap=True, spacing=12, run_spacing=12,
        controls=tarjetas,
    )

    header = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        controls=[
            ft.Row(spacing=8, controls=[
                ft.Icon(ft.Icons.DASHBOARD, color=ft.Colors.INDIGO_700),
                ft.Text("Dashboard · Vekafer PDSS",
                        size=20, weight=ft.FontWeight.BOLD),
            ]),
            ft.FilledButton("Actualizar todo", icon=ft.Icons.REFRESH,
                            on_click=refrescar_todo),
        ],
    )

    # Dispara la carga inicial en background (en cuanto la vista se monta)
    def _cargar_inicial(_e=None):
        refrescar_todo()

    # Hilo arrancado al construir la vista:
    threading.Thread(target=_cargar_inicial, daemon=True).start()

    return ft.Container(
        expand=True,
        padding=12,
        bgcolor=ft.Colors.BLUE_GREY_50,
        content=ft.Column(
            expand=True, spacing=12, scroll=ft.ScrollMode.AUTO,
            controls=[header, grid],
        ),
    )
