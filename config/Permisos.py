#Roles y permisos.

from __future__ import annotations

import hashlib
import hmac
import os
from typing import Literal

Rol = Literal["Administrador", "Modista"]

# Que muestra la vista segun el rol del usuario.
PERMISOS_POR_ROL: dict[str, dict[str, bool]] = {
    "Administrador": {
        "ver_dashboard":        True,
        "ver_clientes":         True,
        "editar_clientes":      True,
        "ver_proveedores":      True,
        "editar_proveedores":   True,
        "ver_insumos":          True,
        "editar_insumos":       True,
        "ver_pedidos":          True,
        "crear_pedidos":        True,
        "editar_pedidos":       True,
        "eliminar_registro":    True,
        "ver_toma_decisiones":  True,
        "ver_reportes":         True,
        "ver_configuracion":    True,
    },
    "Modista": {
        "ver_dashboard":        False,
        "ver_clientes":         True,
        "editar_clientes":      False,
        "ver_proveedores":      False,
        "editar_proveedores":   False,
        "ver_insumos":          True,   
        "editar_insumos":       False,
        "ver_pedidos":          True,
        "crear_pedidos":        True,
        "editar_pedidos":       False,
        "eliminar_registro":    False,
        "ver_toma_decisiones":  False,
        "ver_reportes":         True,
        "ver_configuracion":    False,
    },
}

def normaliza_rol(rol_raw: str | None) -> Rol:
    if not rol_raw:
        return "Modista"
    r = rol_raw.strip().lower()
    if "admin" in r:
        return "Administrador"
    return "Modista"

def get_permisos(rol: str) -> dict[str, bool]:
    rol_norm = normaliza_rol(rol)
    return PERMISOS_POR_ROL[rol_norm]


# Hash de contraseña
def hash_password(password: str) -> str:
    salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    )
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(plain: str, stored: str) -> bool:
    if not stored:
        return False
    if stored.startswith("pbkdf2_sha256$"):
        try:
            _, salt, expected = stored.split("$", 2)
            dk = hashlib.pbkdf2_hmac(
                "sha256", plain.encode("utf-8"), salt.encode("utf-8"), 100_000
            )
            return hmac.compare_digest(dk.hex(), expected)
        except ValueError:
            return False
    return hmac.compare_digest(plain, stored)
