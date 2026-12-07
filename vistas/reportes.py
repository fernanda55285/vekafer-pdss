from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from typing import Iterable

REPORTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reports_out")
os.makedirs(REPORTS_DIR, exist_ok=True)

def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")

#Importar PDF
def exportar_pdf(
    titulo: str,
    columnas: Iterable[tuple[str, str]],   # [(label, key), ...]
    filas: Iterable[dict],
) -> str:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    )

    columnas = list(columnas)
    filas = list(filas)
    nombre = f"{titulo.replace(' ', '_')}_{_timestamp()}.pdf"
    ruta = os.path.join(REPORTS_DIR, nombre)

    doc = SimpleDocTemplate(ruta, pagesize=landscape(letter),
                            title=f"Vekafer · {titulo}")
    estilos = getSampleStyleSheet()
    partes = [
        Paragraph(f"<b>Vekafer PDSS — {titulo}</b>", estilos["Title"]),
        Paragraph(
            datetime.now().strftime("Generado: %d/%m/%Y %H:%M"),
            estilos["Normal"],
        ),
        Spacer(1, 10),
    ]

    encabezados = [lbl for lbl, _k in columnas]
    data = [encabezados]
    for row in filas:
        data.append([str(row.get(k, "") or "") for _lbl, k in columnas])

    tabla = Table(data, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3F51B5")),
        ("TEXTCOLOR",  (0, 0), (-1, 0), colors.whitesmoke),
        ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.whitesmoke, colors.HexColor("#EEF1FA")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    partes.append(tabla)
    partes.append(Spacer(1, 10))
    partes.append(Paragraph(
        f"<i>Total de registros: {len(filas)}</i>", estilos["Normal"]
    ))

    doc.build(partes)
    return ruta

#Abrir carpeta reportes_out.
def abrir_carpeta_reportes() -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(REPORTS_DIR)        # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", REPORTS_DIR])
        else:
            subprocess.Popen(["xdg-open", REPORTS_DIR])
    except Exception:
        pass
