"""
Generador de IDs con prefijo para las tablas que no usan AUTO_INCREMENT.

La BD real de Vekafer usa IDs tipo:
    clientes      -> CLI-001, CLI-002, ...
    proveedores   -> PRV-001, PRV-002, ...
    pedidos       -> PED-001, PED-002, ...
    compras       -> COM-001, COM-002, ...
    produccion    -> PROD-001, PROD-002, ...

Esta función consulta el MAX del número actual y devuelve el siguiente,
formateado con ceros a la izquierda.
"""
from __future__ import annotations

import Conexion


def siguiente_id(
    tabla: str,
    prefijo: str,
    campo_id: str = "id",
    ancho: int = 3,
    separador: str = "-",
) -> str:
    """
    Devuelve el siguiente ID libre con formato PREFIJO-NNN.

    Ejemplos:
        siguiente_id("clientes", "CLI")       -> "CLI-006"
        siguiente_id("proveedores", "PRV")    -> "PRV-004"
        siguiente_id("produccion", "PROD")    -> "PROD-004"

    Cómo funciona (en SQL):
        SELECT MAX(CAST(SUBSTRING(id, LEN(prefijo)+2) AS UNSIGNED)) AS n
        FROM tabla
        WHERE id REGEXP '^PREFIJO-[0-9]+$';
    """
    # Offset de SUBSTRING (1-indexed) = largo del prefijo + largo del separador + 1
    offset = len(prefijo) + len(separador) + 1
    patron = f"^{prefijo}{separador}[0-9]+$"

    sql = (
        f"SELECT MAX(CAST(SUBSTRING({campo_id}, {offset}) AS UNSIGNED)) AS n "
        f"FROM {tabla} WHERE {campo_id} REGEXP %s;"
    )
    row = Conexion.db.fetch_one(sql, (patron,))
    n = int((row or {}).get("n") or 0)
    return f"{prefijo}{separador}{n + 1:0{ancho}d}"
