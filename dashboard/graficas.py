
from __future__ import annotations

from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt     # noqa: E402

# Paletas consistentes
COL_INDIGO = "#3F51B5"
COL_RED    = "#E53935"
COL_GREEN  = "#43A047"
COL_AMBER  = "#FFA000"
COL_TEAL   = "#00897B"
PIE_PALETA = ["#3F51B5", "#E53935", "#43A047", "#FFA000", "#00897B",
              "#8E24AA", "#1E88E5", "#F4511E", "#6D4C41"]

#Pedidos por estado (barras)
def fig_pedidos_por_estado(rows: list[dict[str, Any]]):
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    if not rows:
        ax.text(0.5, 0.5, "Sin pedidos", ha="center", va="center",
                transform=ax.transAxes, color="#90A4AE")
    else:
        estados = [r["estado"] for r in rows]
        valores = [int(r["n"]) for r in rows]
        barras = ax.bar(estados, valores, color=COL_INDIGO,
                        edgecolor="white", linewidth=1.2)
        for b, v in zip(barras, valores):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(),
                    str(v), ha="center", va="bottom", fontsize=9)
        ax.set_ylabel("Pedidos")
        ax.set_ylim(0, max(valores) * 1.25)
        plt.xticks(rotation=20, ha="right")
    ax.set_title("Pedidos por estado")
    return fig

#Stock vs stock_min (barras agrupadas, con alerta)
def fig_stock_vs_min(rows: list[dict[str, Any]]):
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    if not rows:
        ax.text(0.5, 0.5, "Sin insumos", ha="center", va="center",
                transform=ax.transAxes, color="#90A4AE")
    else:
        labels = [r["clave"] for r in rows]
        stock = [float(r["stock"]) for r in rows]
        smin  = [float(r["stock_min"]) for r in rows]

        import numpy as np
        x = np.arange(len(labels))
        w = 0.38
        b1 = ax.bar(x - w/2, stock, w, label="Stock actual", color=COL_INDIGO)
        ax.bar(x + w/2, smin,  w, label="Stock mínimo", color=COL_AMBER)

        # Resaltar barras donde stock <= stock_min
        for i, (s, m) in enumerate(zip(stock, smin)):
            if s <= m:
                b1[i].set_color(COL_RED)

        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=8)
        ax.set_ylabel("Unidades")
        ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Stock actual vs mínimo (rojo = faltante)")
    return fig

# Ingresos (anticipos) por cliente — Top N
def fig_ingresos_por_cliente(rows: list[dict[str, Any]]):
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    if not rows:
        ax.text(0.5, 0.5, "Sin anticipos", ha="center", va="center",
                transform=ax.transAxes, color="#90A4AE")
    else:
        nombres = [r["nombre"] for r in rows][::-1]
        totales = [float(r["total"]) for r in rows][::-1]
        barras = ax.barh(nombres, totales, color=COL_TEAL,
                         edgecolor="white", linewidth=1.2)
        for b, v in zip(barras, totales):
            ax.text(b.get_width(), b.get_y() + b.get_height() / 2,
                    f" ${v:,.0f}", va="center", fontsize=9)
        ax.set_xlabel("Total anticipos ($)")
    ax.set_title("Top clientes por anticipos")
    return fig

#Compras por proveedor (pastel)
def fig_compras_por_proveedor(rows: list[dict[str, Any]]):
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    if not rows:
        ax.text(0.5, 0.5, "Sin compras", ha="center", va="center",
                transform=ax.transAxes, color="#90A4AE")
    else:
        labels = [r["nombre"] for r in rows]
        tamanos = [int(r["n_compras"]) for r in rows]
        colores = PIE_PALETA[:len(labels)]
        ax.pie(
            tamanos, labels=labels, autopct="%1.0f%%",
            colors=colores, startangle=90,
            wedgeprops={"edgecolor": "white", "linewidth": 2},
            textprops={"fontsize": 9},
        )
        ax.axis("equal")
    ax.set_title("Participación de compras por proveedor")
    return fig

#USD/MXN últimos 30 días  (API)

def fig_usd_mxn(serie: list[tuple[str, float]]):
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    if not serie:
        ax.text(0.5, 0.5, "Fuente no disponible", ha="center", va="center",
                transform=ax.transAxes, color="#90A4AE")
    else:
        fechas = [f for f, _ in serie]
        valores = [v for _, v in serie]
        ax.plot(fechas, valores, color=COL_INDIGO, linewidth=2,
                marker="o", markersize=3)
        ax.fill_between(fechas, valores, min(valores),
                        color=COL_INDIGO, alpha=0.12)
        ax.set_ylabel("MXN por 1 USD")
        # mostrar sólo algunos ticks en X para que no se amontonen
        step = max(1, len(fechas) // 6)
        ax.set_xticks(fechas[::step])
        plt.xticks(rotation=35, ha="right", fontsize=8)
        ax.text(0.99, 0.02, f"min {min(valores):.2f}  ·  max {max(valores):.2f}",
                transform=ax.transAxes, ha="right", fontsize=8,
                color="#546E7A")
    ax.set_title("Tipo de cambio USD→MXN · 30 días")
    return fig

#Clima Xalapa últimos 7 días (API)
def fig_clima_xalapa(rows: list[dict[str, Any]]):
    fig, ax = plt.subplots(figsize=(5.4, 3.3))
    if not rows:
        ax.text(0.5, 0.5, "Fuente no disponible", ha="center", va="center",
                transform=ax.transAxes, color="#90A4AE")
    else:
        fechas = [r["fecha"][5:] for r in rows]  # MM-DD
        t_max = [r["t_max"] for r in rows]
        t_min = [r["t_min"] for r in rows]
        ax.plot(fechas, t_max, color=COL_RED, linewidth=2, marker="o",
                label="Máx")
        ax.plot(fechas, t_min, color=COL_INDIGO, linewidth=2, marker="o",
                label="Mín")
        ax.fill_between(fechas, t_min, t_max, color=COL_AMBER, alpha=0.15)
        ax.set_ylabel("°C")
        ax.legend(loc="upper left", fontsize=8)
        plt.xticks(rotation=0, fontsize=8)
    ax.set_title("Temperatura Xalapa · últimos 7 días")
    return fig
