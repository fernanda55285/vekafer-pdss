from __future__ import annotations

import flet as ft
import numpy as np

from components.mpl_helper import fig_to_flet_image, set_vekafer_style
from decisiones import eoq as mod_eoq
from decisiones import ia_predictor as mod_ia
from decisiones import pearson as mod_pear
from decisiones import topsis as mod_top

set_vekafer_style()


def _mostrar_alerta(page: ft.Page, mensaje: str) -> None:
    sb = ft.SnackBar(
        content=ft.Text(mensaje),
        bgcolor=ft.Colors.RED_700,
        open=True,
    )
    page.overlay.append(sb)
    page.update()


# Pearson
def _tab_pearson(page: ft.Page) -> ft.Control:
    dd_preset = ft.Dropdown(
        label="Análisis",
        value=list(mod_pear.PRESETS.keys())[0],
        options=[ft.dropdown.Option(k) for k in mod_pear.PRESETS.keys()],
        width=360,
    )
    lbl_r = ft.Text("r = ?", size=14, weight=ft.FontWeight.BOLD)
    lbl_p = ft.Text("p = ?", size=12, color=ft.Colors.BLACK_54)
    lbl_interp = ft.Text("", size=13, color=ft.Colors.BLACK_87)
    contenedor_grafico = ft.Container()

    def ejecutar(_e=None):
        key = dd_preset.value or list(mod_pear.PRESETS.keys())[0]
        try:
            res = mod_pear.PRESETS[key]()
        except Exception as err:
            _mostrar_alerta(page, f"Error: {err}")
            return

        lbl_r.value = f"r = {res.r:.3f}" if np.isfinite(res.r) else "r = N/D"
        lbl_p.value = f"p = {res.p:.4f}" if np.isfinite(res.p) else "p = N/D"
        lbl_interp.value = res.interpretacion

        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.4, 3.8))
        if len(res.x) > 0:
            ax.scatter(res.x, res.y, s=60, color="#3F51B5",
                       edgecolor="white", linewidth=1.2, zorder=3)
            for lbl, xi, yi in zip(res.labels, res.x, res.y):
                ax.annotate(lbl, (xi, yi), fontsize=8,
                            xytext=(5, 5), textcoords="offset points",
                            color="#455A64")
            if len(res.x) >= 2 and np.std(res.x) > 0:
                m, b = np.polyfit(res.x, res.y, 1)
                xr = np.linspace(res.x.min(), res.x.max(), 50)
                ax.plot(xr, m * xr + b, color="#E53935",
                        linewidth=1.5, label=f"y={m:.2f}x+{b:.2f}")
                ax.legend(loc="best", fontsize=8)
        ax.set_xlabel(res.etiqueta_x)
        ax.set_ylabel(res.etiqueta_y)
        ax.set_title(res.titulo)
        contenedor_grafico.content = fig_to_flet_image(fig, 640, 380)
        page.update()

    btn_calcular = ft.FilledButton("Calcular", icon=ft.Icons.PLAY_ARROW,
                                   on_click=ejecutar)

    return ft.Container(
        padding=16,
        content=ft.Column(spacing=12, controls=[
            ft.Row(controls=[dd_preset, btn_calcular], spacing=10,
                   alignment=ft.MainAxisAlignment.START),
            ft.Row(controls=[lbl_r, lbl_p], spacing=24),
            lbl_interp,
            contenedor_grafico,
        ]),
    )


# TOPSIS
def _tab_topsis(page: ft.Page) -> ft.Control:
    sliders: list[ft.Slider] = []
    labels_sliders: list[ft.Text] = []
    filas_sliders: list[ft.Control] = []
    for i, (nombre, tipo) in enumerate(mod_top.CRITERIOS):
        pesos_default = [0.4, 0.3, 0.1, 0.2]
        s = ft.Slider(min=0, max=1, divisions=20,
                      value=pesos_default[i], width=260,
                      label="{value}")
        lbl_val = ft.Text(f"{pesos_default[i]:.2f}", width=50)

        def _on_change(e, idx=i, lbl=lbl_val):
            lbl.value = f"{e.control.value:.2f}"
            page.update()
        s.on_change = _on_change

        sliders.append(s)
        labels_sliders.append(lbl_val)
        filas_sliders.append(ft.Row(
            spacing=10,
            controls=[
                ft.Container(width=180, content=ft.Text(
                    f"{nombre}  ({tipo})", size=12)),
                s, lbl_val,
            ],
        ))

    tabla_rank = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("#", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Proveedor", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Closeness C*", weight=ft.FontWeight.BOLD)),
        ],
        rows=[],
        border=ft.Border.all(1, ft.Colors.BLACK_12),
        border_radius=10,
    )
    contenedor_grafico = ft.Container()

    def ejecutar(_e=None):
        pesos = [s.value for s in sliders]
        try:
            res = mod_top.calcular(pesos)
        except Exception as err:
            _mostrar_alerta(page, f"Error: {err}")
            return

        tabla_rank.rows = [
            ft.DataRow(cells=[
                ft.DataCell(ft.Text(
                    f"{i+1}",
                    weight=ft.FontWeight.BOLD if i == 0 else None,
                    color=ft.Colors.GREEN_700 if i == 0 else None)),
                ft.DataCell(ft.Text(
                    nombre,
                    weight=ft.FontWeight.BOLD if i == 0 else None)),
                ft.DataCell(ft.Text(f"{c:.4f}")),
            ])
            for i, (nombre, c) in enumerate(res.ranking)
        ]

        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.4, 0.6 * max(len(res.ranking), 2) + 1))
        nombres_ord = [n for n, _ in res.ranking][::-1]
        valores_ord = [c for _, c in res.ranking][::-1]
        colores = ["#43A047" if i == len(valores_ord) - 1 else "#3F51B5"
                   for i in range(len(valores_ord))]
        ax.barh(nombres_ord, valores_ord, color=colores)
        ax.set_xlim(0, 1)
        ax.set_xlabel("Closeness C* (más alto = mejor)")
        ax.set_title("Ranking de proveedores (TOPSIS)")
        contenedor_grafico.content = fig_to_flet_image(
            fig, 640, 60 * max(len(res.ranking), 2) + 90
        )
        page.update()

    btn_calcular = ft.FilledButton("Calcular ranking",
                                   icon=ft.Icons.PLAY_ARROW,
                                   on_click=ejecutar)

    return ft.Container(
        padding=16,
        content=ft.Column(spacing=14, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Text("Ajusta el peso de cada criterio (0 = ignorar)",
                    size=13, color=ft.Colors.BLACK_54),
            *filas_sliders,
            btn_calcular,
            tabla_rank,
            contenedor_grafico,
        ]),
    )


# EOQ + ROP
def _tab_eoq(page: ft.Page) -> ft.Control:
    insumos = mod_eoq.cargar_insumos()
    if not insumos:
        return ft.Container(
            padding=24,
            content=ft.Text("No hay insumos registrados.",
                            color=ft.Colors.RED_700),
        )

    mapa = {i.clave: i for i in insumos}

    dd_insumo = ft.Dropdown(
        label="Insumo",
        value=insumos[0].clave,
        options=[ft.dropdown.Option(key=i.clave,
                                    text=f"{i.clave} — {i.nombre}")
                 for i in insumos],
        width=320,
    )
    tf_D = ft.TextField(label="Demanda anual D", width=130,
                        value=str(int(insumos[0].demanda_historica or 100)),
                        keyboard_type=ft.KeyboardType.NUMBER)
    tf_S = ft.TextField(label="Costo pedido S ($)", width=140,
                        value="150", keyboard_type=ft.KeyboardType.NUMBER)
    tf_Hpct = ft.TextField(label="H% del precio", width=120,
                           value="0.25", keyboard_type=ft.KeyboardType.NUMBER)
    tf_L = ft.TextField(label="Lead time (días)", width=130,
                        value="7", keyboard_type=ft.KeyboardType.NUMBER)
    tf_SS = ft.TextField(label="Stock seguridad", width=130,
                         value=str(int(insumos[0].stock_min)),
                         keyboard_type=ft.KeyboardType.NUMBER)

    def on_insumo_change(_e):
        key = dd_insumo.value
        if key in mapa:
            tf_D.value = str(int(mapa[key].demanda_historica or 100))
            tf_SS.value = str(int(mapa[key].stock_min))
            page.update()
    dd_insumo.on_change = on_insumo_change

    lbl_eoq = ft.Text("", size=20, weight=ft.FontWeight.BOLD,
                      color=ft.Colors.INDIGO_700)
    lbl_rop = ft.Text("", size=16, color=ft.Colors.INDIGO_700)
    lbl_n = ft.Text("")
    lbl_t = ft.Text("")
    lbl_costos = ft.Text("")
    lbl_alerta = ft.Text("", size=13, weight=ft.FontWeight.W_600)
    contenedor_grafico = ft.Container()

    def ejecutar(_e=None):
        try:
            D = float(tf_D.value or 0)
            S = float(tf_S.value or 0)
            Hp = float(tf_Hpct.value or 0)
            L = float(tf_L.value or 0)
            SS = float(tf_SS.value or 0)
            insumo = mapa[dd_insumo.value]
            res = mod_eoq.calcular(insumo, D, S, Hp, L, SS)
        except Exception as err:
            _mostrar_alerta(page, f"Error: {err}")
            return

        lbl_eoq.value = f"EOQ = {res.eoq:,.1f} unidades"
        lbl_rop.value = f"ROP = {res.rop:,.1f} unidades"
        lbl_n.value = f"Pedidos óptimos al año: {res.n_pedidos_anio:.2f}"
        lbl_t.value = f"Días entre pedidos: {res.dias_entre_pedidos:.1f}"
        lbl_costos.value = (
            f"Costo ordenar/año: ${res.costo_ordenar_anio:,.2f}   ·   "
            f"Costo mantener/año: ${res.costo_mantener_anio:,.2f}   ·   "
            f"TOTAL: ${res.costo_total_anio:,.2f}"
        )
        lbl_alerta.value = res.alerta_stock
        lbl_alerta.color = (
            ft.Colors.RED_700 if res.alerta_stock.startswith("⚠")
            else ft.Colors.GREEN_700
        )

        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.4, 3.8))
        ax.plot(res.q_curva, res.costo_curva, color="#3F51B5", linewidth=2,
                label="Costo total")
        ax.axvline(res.eoq, color="#E53935", linestyle="--",
                   label=f"EOQ = {res.eoq:.1f}")
        ax.scatter([res.eoq], [res.costo_total_anio], color="#E53935",
                   zorder=5, s=60)
        ax.set_xlabel("Tamaño del pedido Q (unidades)")
        ax.set_ylabel("Costo anual ($)")
        ax.set_title(f"Costo total vs Q — {insumo.nombre}")
        ax.legend()
        contenedor_grafico.content = fig_to_flet_image(fig, 640, 380)
        page.update()

    btn = ft.FilledButton("Calcular EOQ", icon=ft.Icons.PLAY_ARROW,
                          on_click=ejecutar)

    return ft.Container(
        padding=16,
        content=ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Row(controls=[dd_insumo], wrap=True),
            ft.Row(controls=[tf_D, tf_S, tf_Hpct, tf_L, tf_SS, btn],
                   wrap=True, spacing=8),
            ft.Divider(),
            ft.Row(controls=[lbl_eoq, lbl_rop], spacing=30),
            lbl_n, lbl_t, lbl_costos, lbl_alerta,
            contenedor_grafico,
        ]),
    )


# Inteligencia Artificial (ML Predictivo + K-Means)
def _tab_ia(page: ft.Page) -> ft.Control:
    tf_cant = ft.TextField(label="Cantidad de prendas", width=160, value="2",
                           keyboard_type=ft.KeyboardType.NUMBER)
    dd_comp = ft.Dropdown(
        label="Complejidad de confección",
        value="2",
        width=260,
        options=[
            ft.dropdown.Option(key="1", text="1 — Básica (ajustes / bastillas)"),
            ft.dropdown.Option(key="2", text="2 — Media (vestido casual / traje)"),
            ft.dropdown.Option(key="3", text="3 — Alta (gala / bordado / medida)"),
        ],
    )
    tf_precio = ft.TextField(label="Precio base por prenda ($)", width=180,
                             value="850", keyboard_type=ft.KeyboardType.NUMBER)

    lbl_pred_dias = ft.Text("", size=20, weight=ft.FontWeight.BOLD,
                            color=ft.Colors.INDIGO_700)
    lbl_pred_costo = ft.Text("", size=16, weight=ft.FontWeight.W_600,
                             color=ft.Colors.INDIGO_700)
    lbl_riesgo = ft.Text("", size=13, weight=ft.FontWeight.BOLD)
    lbl_rec = ft.Text("", size=13, color=ft.Colors.BLACK_87)
    contenedor_graf_pred = ft.Container()

    tabla_clusters = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Insumo", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Stock / Mín", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Clúster IA", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("Acción recomendada", weight=ft.FontWeight.BOLD)),
        ],
        rows=[],
        border=ft.Border.all(1, ft.Colors.BLACK_12),
        border_radius=10,
    )
    contenedor_graf_km = ft.Container()

    def ejecutar_prediccion(_e=None):
        try:
            cant = max(1, int(float(tf_cant.value or 1)))
            comp = int(dd_comp.value or 2)
            precio = max(50.0, float(tf_precio.value or 500))
            res = mod_ia.entrenar_y_predecir_pedido(cant, comp, precio)
        except Exception as err:
            _mostrar_alerta(page, f"Error IA: {err}")
            return

        lbl_pred_dias.value = f"Entrega estimada: {res.dias_estimados:.1f} días"
        lbl_pred_costo.value = f"Cotización sugerida: ${res.costo_estimado:,.2f}"
        lbl_riesgo.value = (
            f"Riesgo: {res.riesgo_retraso}  ·  "
            f"Pedidos activos: {res.carga_taller_actual}  ·  "
            f"Precisión R²: {res.r2_modelo:.2f}"
        )
        lbl_riesgo.color = (
            ft.Colors.RED_700 if "ALTO" in res.riesgo_retraso
            else (ft.Colors.AMBER_800 if "MODERADO" in res.riesgo_retraso else ft.Colors.GREEN_700)
        )
        lbl_rec.value = f"Recomendación IA: {res.recomendacion}"

        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.4, 3.4))
        ax.scatter(res.historial_x, res.historial_y, color="#3F51B5",
                   label="Histórico taller", s=55, zorder=3)
        esfuerzo_nuevo = cant * comp
        ax.scatter([esfuerzo_nuevo], [res.dias_estimados], color="#E53935",
                   s=110, marker="*", zorder=5, label="Nuevo pedido (IA)")
        orden = np.argsort(res.historial_x)
        ax.plot(res.historial_x[orden], res.predicciones_hist[orden],
                color="#7986CB", linestyle="--", label="Curva aprendida")
        ax.set_xlabel("Índice de esfuerzo (Cantidad × Complejidad)")
        ax.set_ylabel("Días de entrega")
        ax.set_title("Predicción de entrega con Regresión Ridge (IA)")
        ax.legend(fontsize=8)
        contenedor_graf_pred.content = fig_to_flet_image(fig, 640, 340)
        page.update()

    def ejecutar_clustering(_e=None):
        try:
            res_km = mod_ia.segmentar_insumos_kmeans(k=3)
        except Exception as err:
            _mostrar_alerta(page, f"Error K-Means: {err}")
            return

        tabla_clusters.rows = [
            ft.DataRow(cells=[
                ft.DataCell(ft.Text(it.nombre, size=12)),
                ft.DataCell(ft.Text(f"{it.stock_actual:.0f} / {it.stock_min:.0f}", size=12)),
                ft.DataCell(ft.Text(
                    it.segmento,
                    size=12,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.RED_700 if "Crítico" in it.segmento
                    else (ft.Colors.GREEN_700 if "Óptima" in it.segmento else ft.Colors.INDIGO_700),
                )),
                ft.DataCell(ft.Text(it.accion_sugerida, size=12)),
            ])
            for it in res_km.items
        ]

        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.4, 3.4))
        colores_c = ["#E53935", "#43A047", "#3F51B5"]
        for c in range(len(res_km.centroides)):
            mask = res_km.etiquetas == c
            if np.any(mask):
                ax.scatter(res_km.puntos_norm[mask, 0], res_km.puntos_norm[mask, 1],
                           s=65, color=colores_c[c % 3], label=f"Grupo {c+1}")
        ax.scatter(res_km.centroides[:, 0], res_km.centroides[:, 1],
                   marker="X", s=140, color="#111111", label="Centroides IA")
        ax.set_xlabel("Cobertura de stock (normalizada)")
        ax.set_ylabel("Precio unitario (normalizado)")
        ax.set_title("Segmentación inteligente de inventario (K-Means)")
        ax.legend(fontsize=8)
        contenedor_graf_km.content = fig_to_flet_image(fig, 640, 340)
        page.update()

    btn_pred = ft.FilledButton("Predecir pedido (IA)", icon=ft.Icons.AUTO_AWESOME,
                               on_click=ejecutar_prediccion)
    btn_km = ft.FilledButton("Segmentar inventario (K-Means)", icon=ft.Icons.HUB,
                             on_click=ejecutar_clustering)

    return ft.Container(
        padding=16,
        content=ft.Column(spacing=14, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Text("1. Predicción de tiempos y cotización (Regresión Ridge)",
                    size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_700),
            ft.Row(controls=[tf_cant, dd_comp, tf_precio, btn_pred],
                   wrap=True, spacing=10),
            ft.Row(controls=[lbl_pred_dias, lbl_pred_costo], spacing=28),
            lbl_riesgo,
            lbl_rec,
            contenedor_graf_pred,
            ft.Divider(),
            ft.Text("2. Clasificación inteligente de insumos (K-Means Clustering)",
                    size=15, weight=ft.FontWeight.BOLD, color=ft.Colors.INDIGO_700),
            btn_km,
            tabla_clusters,
            contenedor_graf_km,
        ]),
    )


# Vista
def vista_decisiones(page: ft.Page, usuario: dict) -> ft.Control:
    tabs = ft.Tabs(
        length=4,
        selected_index=0,
        animation_duration=250,
        expand=True,
        content=ft.Column(
            expand=True,
            controls=[
                ft.TabBar(
                    tabs=[
                        ft.Tab(label="Pearson", icon=ft.Icons.TRENDING_UP),
                        ft.Tab(label="TOPSIS", icon=ft.Icons.LEADERBOARD),
                        ft.Tab(label="EOQ · ROP", icon=ft.Icons.INVENTORY_2),
                        ft.Tab(label="Asistente IA", icon=ft.Icons.PSYCHOLOGY),
                    ],
                ),
                ft.TabBarView(
                    expand=True,
                    controls=[
                        _tab_pearson(page),
                        _tab_topsis(page),
                        _tab_eoq(page),
                        _tab_ia(page),
                    ],
                ),
            ],
        ),
    )

    return ft.Container(
        expand=True,
        padding=12,
        content=ft.Column(expand=True, spacing=8, controls=[
            ft.Row(spacing=8, controls=[
                ft.Icon(ft.Icons.INSIGHTS, color=ft.Colors.INDIGO_700),
                ft.Text("Toma de decisiones",
                        size=20, weight=ft.FontWeight.BOLD),
            ]),
            tabs,
        ]),
    )
