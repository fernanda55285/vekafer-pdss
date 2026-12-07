from __future__ import annotations

import flet as ft
import Conexion
from components.base_crud import CRUDBase, CRUDSpec, Campo
from vistas._id_utils import siguiente_id

#Acceso BD
def _fetch(filtro: str) -> list[dict]:
    if filtro:
        like = f"%{filtro}%"
        sql = (
            "SELECT id, nombre, contacto, telefono, email, notas, estado "
            "FROM proveedores "
            "WHERE nombre LIKE %s OR contacto LIKE %s "
            "   OR email LIKE %s OR id LIKE %s "
            "ORDER BY id LIMIT 500;"
        )
        return Conexion.db.fetch_all(sql, (like, like, like, like))
    return Conexion.db.fetch_all(
        "SELECT id, nombre, contacto, telefono, email, notas, estado "
        "FROM proveedores ORDER BY id LIMIT 500;"
    )

def _insertar(datos: dict) -> None:
    datos["id"] = siguiente_id("proveedores", "PRV")
    Conexion.db.execute_query(
        """INSERT INTO proveedores
           (id, nombre, contacto, telefono, email, notas, estado)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (
            datos["id"], datos["nombre"], datos.get("contacto") or "",
            datos.get("telefono") or "", datos.get("email") or "",
            datos.get("notas") or "", datos.get("estado") or "Activo",
        ),
    )

def _actualizar(pk: str, datos: dict) -> None:
    Conexion.db.execute_query(
        """UPDATE proveedores SET
             nombre=%s, contacto=%s, telefono=%s,
             email=%s, notas=%s, estado=%s
           WHERE id=%s""",
        (
            datos["nombre"], datos.get("contacto") or "",
            datos.get("telefono") or "", datos.get("email") or "",
            datos.get("notas") or "", datos.get("estado") or "Activo", pk,
        ),
    )

def _eliminar(pk: str) -> None:
    Conexion.db.execute_query("DELETE FROM proveedores WHERE id = %s", (pk,))


#CRUD
_SPEC = CRUDSpec(
    titulo="Proveedores",
    icono=ft.Icons.LOCAL_SHIPPING,
    pk="id",
    nombre_singular="proveedor",
    campos=[
        Campo("id",       "ID",       editable=False, ancho=90),
        Campo("nombre",   "Nombre",   requerido=True, ancho=240),
        Campo("contacto", "Contacto", ancho=180),
        Campo("telefono", "Teléfono", ancho=130),
        Campo("email",    "Email",    tipo="email",   ancho=220),
        Campo("estado",   "Estado",   tipo="select",
              opciones=["Activo", "Inactivo"], ancho=100),
        Campo("notas",    "Notas",    tipo="textarea", visible_tabla=False),
    ],
    fetch_all=_fetch,
    insertar=_insertar,
    actualizar=_actualizar,
    eliminar=_eliminar,
)

def vista_proveedores(page: ft.Page, usuario: dict) -> ft.Control:
    return CRUDBase(
        page=page, usuario=usuario, spec=_SPEC,
        permiso_editar="editar_proveedores",
        permiso_eliminar="eliminar_registro",
    ).build()
