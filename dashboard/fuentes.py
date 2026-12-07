from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

import requests

import Conexion

TIMEOUT_API = 6 

#FUENTES MySQL (vistas dinámicas)

def pedidos_por_estado() -> list[dict[str, Any]]:
    """[{'estado': 'Pagado', 'n': 2}, ...]"""
    return Conexion.db.fetch_all(
        "SELECT estado, COUNT(*) AS n "
        "FROM pedidos GROUP BY estado ORDER BY n DESC;"
    )

def stock_vs_min() -> list[dict[str, Any]]:
    """Comparativa stock actual vs mínimo (para detectar faltantes)."""
    return Conexion.db.fetch_all(
        "SELECT clave, nombre, stock, stock_min "
        "FROM insumos ORDER BY (stock - stock_min) ASC;"
    )

def ingresos_por_cliente(top: int = 5) -> list[dict[str, Any]]:
    """
    Top-N clientes por anticipos acumulados.
    Útil para saber a quién priorizar.
    """
    return Conexion.db.fetch_all(
        """SELECT c.nombre,
                  COALESCE(SUM(p.anticipo), 0) AS total,
                  COUNT(p.id)                   AS n_pedidos
           FROM clientes c
           LEFT JOIN pedidos p ON p.cliente_id = c.id
           GROUP BY c.id, c.nombre
           HAVING total > 0
           ORDER BY total DESC
           LIMIT %s;""",
        (int(top),),
    )

def compras_por_proveedor() -> list[dict[str, Any]]:
    """Número de compras por proveedor (para ver dependencia)."""
    return Conexion.db.fetch_all(
        """SELECT pr.nombre, COUNT(c.id) AS n_compras
           FROM proveedores pr
           LEFT JOIN compras c ON c.proveedor_id = pr.id
           GROUP BY pr.id, pr.nombre
           HAVING n_compras > 0
           ORDER BY n_compras DESC;"""
    )

#FUENTES API (dinámicas)
def usd_mxn_ultimos_30d() -> list[tuple[str, float]]:
    """
    Serie diaria USD→MXN desde api.frankfurter.app (sin API key).
    Importa al negocio porque muchas telas se importan.
    """
    hoy = date.today()
    hace_30 = hoy - timedelta(days=30)
    url = (
        f"https://api.frankfurter.app/"
        f"{hace_30.isoformat()}..{hoy.isoformat()}"
        f"?from=USD&to=MXN"
    )
    r = requests.get(url, timeout=TIMEOUT_API)
    r.raise_for_status()
    data = r.json()
    rates = data.get("rates", {})
    serie = sorted(
        [(fecha, float(v["MXN"])) for fecha, v in rates.items()],
        key=lambda x: x[0],
    )
    return serie


def clima_xalapa_7d() -> list[dict[str, Any]]:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=19.5438&longitude=-96.9103"
        "&past_days=7&forecast_days=1"
        "&daily=temperature_2m_max,temperature_2m_min"
        "&timezone=America%2FMexico_City"
    )
    r = requests.get(url, timeout=TIMEOUT_API)
    r.raise_for_status()
    data = r.json().get("daily", {})
    fechas = data.get("time", [])
    t_max = data.get("temperature_2m_max", [])
    t_min = data.get("temperature_2m_min", [])
    return [
        {"fecha": f, "t_max": tx, "t_min": tn}
        for f, tx, tn in zip(fechas, t_max, t_min)
    ]
