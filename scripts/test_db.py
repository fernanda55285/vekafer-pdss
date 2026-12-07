"""
Script independiente para verificar la conexión a MySQL.

Uso:
  python scripts/test_db.py

Debe imprimir algo como:
  ✓ BD='vekafer_bd'  MySQL=8.0.x  host=127.0.0.1:3306  now=...
  tablas (11): [usuarios, clientes, proveedores, insumos, ...]
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import Conexion

ok, detalle = Conexion.db.test_connection()
print(("✓ " if ok else "✗ ") + detalle)

if ok:
    rows = Conexion.db.fetch_all("SHOW TABLES;")
    nombres = [list(r.values())[0] for r in rows]
    print(f"tablas ({len(nombres)}): {nombres}")

    # Cuenta de usuarios (si existe la tabla)
    if "usuarios" in nombres:
        r = Conexion.db.fetch_one("SELECT COUNT(*) AS n FROM usuarios;")
        print(f"usuarios registrados: {r['n']}")
