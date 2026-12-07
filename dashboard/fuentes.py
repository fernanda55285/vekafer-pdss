from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Callable

import requests

import Conexion


TIMEOUT_API = 6                       # seg
TTL_CACHE_SEG = 15 * 60               # 15 min
UA = ("Vekafer-PDSS/1.0 "
      "(student project; +https://github.com/vekafer)")

# Caché en memoria: {clave: (timestamp, valor)}
_CACHE: dict[str, tuple[float, Any]] = {}


def _cached(clave: str, loader: Callable[[], Any]) -> Any:
    """Devuelve el valor cacheado si sigue vigente, o invoca loader()."""
    now = time.time()
    if clave in _CACHE:
        t, v = _CACHE[clave]
        if now - t < TTL_CACHE_SEG:
            return v
    v = loader()
    _CACHE[clave] = (now, v)
    return v


def _get_json(url: str) -> dict:
    """GET con User-Agent y timeout estándar."""
    r = requests.get(url, timeout=TIMEOUT_API,
                     headers={"User-Agent": UA, "Accept": "application/json"})
    r.raise_for_status()
    return r.json()

#  FUENTES MySQL  (locales · sin problema de cuota)
def pedidos_por_estado() -> list[dict[str, Any]]:
    return Conexion.db.fetch_all(
        "SELECT estado, COUNT(*) AS n "
        "FROM pedidos GROUP BY estado ORDER BY n DESC;"
    )


def stock_vs_min() -> list[dict[str, Any]]:
    return Conexion.db.fetch_all(
        "SELECT clave, nombre, stock, stock_min "
        "FROM insumos ORDER BY (stock - stock_min) ASC;"
    )


def ingresos_por_cliente(top: int = 5) -> list[dict[str, Any]]:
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
    return Conexion.db.fetch_all(
        """SELECT pr.nombre, COUNT(c.id) AS n_compras
           FROM proveedores pr
           LEFT JOIN compras c ON c.proveedor_id = pr.id
           GROUP BY pr.id, pr.nombre
           HAVING n_compras > 0
           ORDER BY n_compras DESC;"""
    )

#  FUENTE API 1 — USD→MXN (con fallback)
def _usd_mxn_frankfurter() -> list[tuple[str, float]]:
    hoy = date.today()
    hace = hoy - timedelta(days=30)
    url = (f"https://api.frankfurter.app/"
           f"{hace.isoformat()}..{hoy.isoformat()}?from=USD&to=MXN")
    data = _get_json(url)
    rates = data.get("rates", {})
    return sorted(
        [(f, float(v["MXN"])) for f, v in rates.items()],
        key=lambda x: x[0],
    )


def _usd_mxn_exchangerate() -> list[tuple[str, float]]:
    """
    Fallback: exchangerate-api.com SOLO da el valor actual (no histórico),
    así que devolvemos una sola observación con la fecha de hoy.
    """
    data = _get_json("https://open.er-api.com/v6/latest/USD")
    val = float(data.get("rates", {}).get("MXN", 0.0))
    if val == 0:
        raise RuntimeError("fallback sin MXN")
    return [(date.today().isoformat(), val)]


def usd_mxn_ultimos_30d() -> list[tuple[str, float]]:
    def _cargar():
        try:
            return _usd_mxn_frankfurter()
        except requests.HTTPError as e:
            # 429 u otro → fallback
            if e.response is not None and e.response.status_code == 429:
                return _usd_mxn_exchangerate()
            raise
        except requests.RequestException:
            return _usd_mxn_exchangerate()
    return _cached("usd_mxn_30d", _cargar)


#  FUENTE API 2 — Clima Xalapa (con fallback)
def _clima_openmeteo() -> list[dict[str, Any]]:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=19.5438&longitude=-96.9103"
        "&past_days=7&forecast_days=1"
        "&daily=temperature_2m_max,temperature_2m_min"
        "&timezone=America%2FMexico_City"
    )
    data = _get_json(url).get("daily", {})
    fechas = data.get("time", [])
    t_max = data.get("temperature_2m_max", [])
    t_min = data.get("temperature_2m_min", [])
    return [{"fecha": f, "t_max": tx, "t_min": tn}
            for f, tx, tn in zip(fechas, t_max, t_min)]


def _clima_wttr() -> list[dict[str, Any]]:
    """
    Fallback: wttr.in devuelve JSON con 3 días de pronóstico (sin past_days).
    Infraestructura distinta → rara vez saturada por la IP compartida de Render.
    """
    url = "https://wttr.in/Xalapa?format=j1"
    data = _get_json(url)
    out = []
    for dia in data.get("weather", []):
        out.append({
            "fecha": dia.get("date", ""),
            "t_max": float(dia.get("maxtempC", 0)),
            "t_min": float(dia.get("mintempC", 0)),
        })
    return out


def clima_xalapa_7d() -> list[dict[str, Any]]:
    def _cargar():
        try:
            return _clima_openmeteo()
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 429:
                return _clima_wttr()
            raise
        except requests.RequestException:
            return _clima_wttr()
    return _cached("clima_xalapa_7d", _cargar)


#  Utilidad opcional: limpiar caché manualmente
def limpiar_cache() -> None:
    """Forzar recarga completa en el próximo request."""
    _CACHE.clear()
