from __future__ import annotations

import io

import matplotlib
matplotlib.use("Agg")                 # backend sin GUI (seguro en escritorio y Render)
import matplotlib.pyplot as plt       # noqa: E402

import flet as ft                     # noqa: E402

def fig_to_flet_image(
    fig,
    width: int = 640,
    height: int = 380,
    dpi: int = 110,
) -> ft.Image:
    #Convierte una Figure de matplotlib a ft.Image (y la cierra).
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    return ft.Image(src=buf.getvalue(), width=width, height=height,
                    fit=ft.BoxFit.CONTAIN)


def set_vekafer_style() -> None:
    #Paleta y estilo para todas las gráficas.
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.edgecolor": "#CFD8DC",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "figure.autolayout": True,
    })
