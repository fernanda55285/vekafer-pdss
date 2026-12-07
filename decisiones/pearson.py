from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy import stats

import Conexion

@dataclass
class ResultadoPearson:
    titulo: str
    labels: list[str]
    x: np.ndarray
    y: np.ndarray
    etiqueta_x: str
    etiqueta_y: str
    r: float
    p: float
    interpretacion: str


#Presets
def _preset_clientes() -> ResultadoPearson:
   #Cliente pedidos vs total anticipos.
    rows = Conexion.db.fetch_all(
        """SELECT c.nombre AS etiqueta,
                  COUNT(p.id)              AS n_pedidos,
                  COALESCE(SUM(p.anticipo),0) AS total_anticipo
           FROM clientes c
           LEFT JOIN pedidos p ON p.cliente_id = c.id
           GROUP BY c.id, c.nombre
           HAVING n_pedidos > 0
           ORDER BY c.nombre;"""
    )
    labels = [r["etiqueta"] for r in rows]
    x = np.array([r["n_pedidos"] for r in rows], dtype=float)
    y = np.array([float(r["total_anticipo"]) for r in rows])
    return _calcular(
        "Clientes: # pedidos vs total anticipos",
        labels, x, y,
        "Número de pedidos", "Total anticipos ($)",
    )

def _preset_insumos() -> ResultadoPearson:
    #insumo stock actual vs precio unitario.
    rows = Conexion.db.fetch_all(
        "SELECT nombre AS etiqueta, stock, precio_unitario "
        "FROM insumos WHERE stock IS NOT NULL ORDER BY nombre;"
    )
    labels = [r["etiqueta"] for r in rows]
    x = np.array([float(r["stock"]) for r in rows])
    y = np.array([float(r["precio_unitario"]) for r in rows])
    return _calcular(
        "Insumos: stock vs precio unitario",
        labels, x, y,
        "Stock actual", "Precio unitario ($)",
    )

def _preset_proveedores() -> ResultadoPearson:
    #proveedor insumos distintos suministrados vs compras
    rows = Conexion.db.fetch_all(
        """SELECT pr.nombre AS etiqueta,
                  (SELECT COUNT(DISTINCT pi.insumo_clave)
                     FROM proveedor_insumos pi WHERE pi.proveedor_id = pr.id)
                       AS n_insumos,
                  (SELECT COUNT(*) FROM compras c WHERE c.proveedor_id = pr.id)
                       AS n_compras
           FROM proveedores pr
           ORDER BY pr.nombre;"""
    )
    labels = [r["etiqueta"] for r in rows]
    x = np.array([float(r["n_insumos"]) for r in rows])
    y = np.array([float(r["n_compras"]) for r in rows])
    return _calcular(
        "Proveedores: variedad de insumos vs # de compras",
        labels, x, y,
        "Insumos distintos suministrados", "Número de compras",
    )

PRESETS: dict[str, Callable[[], ResultadoPearson]] = {
    "Clientes · pedidos vs anticipos":   _preset_clientes,
    "Insumos · stock vs precio":         _preset_insumos,
    "Proveedores · variedad vs compras": _preset_proveedores,
}

#Cálculo
def _calcular(
    titulo: str, labels: list[str],
    x: np.ndarray, y: np.ndarray,
    etiqueta_x: str, etiqueta_y: str,
) -> ResultadoPearson:
    if len(x) < 2 or np.std(x) == 0 or np.std(y) == 0:
        r, p = (float("nan"), float("nan"))
        interp = ("No hay suficientes observaciones o varianza "
                  "en las variables para calcular Pearson.")
    else:
        r, p = stats.pearsonr(x, y)
        interp = _interpretar(float(r), float(p), len(x))

    return ResultadoPearson(
        titulo=titulo, labels=labels, x=x, y=y,
        etiqueta_x=etiqueta_x, etiqueta_y=etiqueta_y,
        r=float(r), p=float(p), interpretacion=interp,
    )

def _interpretar(r: float, p: float, n: int) -> str:
    #Devuelve una lectura del coeficiente.
    abs_r = abs(r)
    if abs_r < 0.1:     fuerza = "prácticamente nula"
    elif abs_r < 0.3:   fuerza = "débil"
    elif abs_r < 0.5:   fuerza = "moderada baja"
    elif abs_r < 0.7:   fuerza = "moderada"
    elif abs_r < 0.9:   fuerza = "fuerte"
    else:               fuerza = "muy fuerte"

    direccion = "positiva" if r >= 0 else "negativa"
    significa = "significativa (p < 0.05)" if p < 0.05 else "no significativa (p ≥ 0.05)"
    return (f"Correlación {fuerza} {direccion} (r={r:.3f}), "
            f"{significa}, con n={n} observaciones.")
