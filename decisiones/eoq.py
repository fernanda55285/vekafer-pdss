# Modelo EOQ (Economic Order Quantity) y punto de reorden para insumos.

#Fórmulas clásicas:
  #  EOQ   = sqrt(2 · D · S / H)
  # N*    = D / EOQ                (pedidos óptimos por año)
  # T*    = 365 / N*               (días entre pedidos)
  #  ROP   = d · L + SS             (d = demanda diaria = D/365)
#Dónde:
 #   D  = demanda anual (unidades)
 #   S  = costo por pedido ($)      → suele incluir papeleo, envío
 #   H  = costo de mantener 1 unidad en inventario 1 año ($)
 #     calculamos como precio_unitario · porcentaje_H
 #   L  = lead time (días hasta recibir el pedido)
 #   SS = stock de seguridad (unidades)
    
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import numpy as np

import Conexion

@dataclass
class InsumoEOQ:
    clave: str
    nombre: str
    stock_actual: float
    stock_min: float
    precio_unitario: float
    demanda_historica: float    # unidades compradas en el último año

@dataclass
class ResultadoEOQ:
    eoq: float
    n_pedidos_anio: float
    dias_entre_pedidos: float
    rop: float
    costo_ordenar_anio: float
    costo_mantener_anio: float
    costo_total_anio: float
    q_curva: np.ndarray
    costo_curva: np.ndarray
    alerta_stock: str 

def cargar_insumos() -> list[InsumoEOQ]:
    rows = Conexion.db.fetch_all(
        """SELECT i.clave, i.nombre, i.stock, i.stock_min, i.precio_unitario,
                  COALESCE((
                      SELECT SUM(ci.cantidad)
                      FROM compra_items ci
                      JOIN compras c ON c.id = ci.compra_id
                      WHERE ci.insumo_clave = i.clave
                        AND c.fecha >= (CURDATE() - INTERVAL 365 DAY)
                  ), 0) AS demanda_365d
           FROM insumos i
           ORDER BY i.nombre;"""
    )
    return [
        InsumoEOQ(
            clave=r["clave"],
            nombre=r["nombre"],
            stock_actual=float(r["stock"] or 0),
            stock_min=float(r["stock_min"] or 0),
            precio_unitario=float(r["precio_unitario"] or 0),
            demanda_historica=float(r["demanda_365d"] or 0),
        ) for r in rows
    ]

def calcular(
    insumo: InsumoEOQ,
    D: float,            # demanda anual (unidades)
    S: float,            # costo por pedido ($)
    H_pct: float,        # porcentaje de H sobre precio_unitario, ej. 0.20
    L_dias: float,       # lead time
    SS: float,           # stock de seguridad
) -> ResultadoEOQ:
    if D <= 0 or S <= 0 or H_pct <= 0 or insumo.precio_unitario <= 0:
        raise ValueError(
            "D, S, H% y precio_unitario deben ser mayores que cero."
        )

    H = insumo.precio_unitario * H_pct
    eoq = math.sqrt(2 * D * S / H)
    n_pedidos = D / eoq
    dias_entre = 365.0 / n_pedidos if n_pedidos > 0 else float("inf")

    d_dia = D / 365.0
    rop = d_dia * L_dias + SS

    costo_ordenar  = (D / eoq) * S
    costo_mantener = (eoq / 2.0) * H
    costo_total    = costo_ordenar + costo_mantener

    # Curva de costo total vs tamaño del pedido Q (para graficar)
    q_min = max(1.0, eoq * 0.1)
    q_max = eoq * 3.0
    Q = np.linspace(q_min, q_max, 100)
    costo_Q = (D / Q) * S + (Q / 2.0) * H

    # Alerta de stock
    if insumo.stock_actual <= rop:
        alerta = (f"⚠ Stock actual ({insumo.stock_actual:g}) ≤ ROP ({rop:.1f}). "
                  f"Es momento de ordenar.")
    elif insumo.stock_actual <= insumo.stock_min:
        alerta = (f"⚠ Stock actual ({insumo.stock_actual:g}) ≤ stock mínimo "
                  f"({insumo.stock_min:g}). Nivel bajo.")
    else:
        alerta = f"✓ Stock actual ({insumo.stock_actual:g}) por encima del ROP."

    return ResultadoEOQ(
        eoq=eoq,
        n_pedidos_anio=n_pedidos,
        dias_entre_pedidos=dias_entre,
        rop=rop,
        costo_ordenar_anio=costo_ordenar,
        costo_mantener_anio=costo_mantener,
        costo_total_anio=costo_total,
        q_curva=Q,
        costo_curva=costo_Q,
        alerta_stock=alerta,
    )
