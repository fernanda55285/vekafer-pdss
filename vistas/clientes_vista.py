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
            "SELECT id, nombre, telefono, email, direccion, notas, estado "
            "FROM clientes "
            "WHERE nombre LIKE %s OR telefono LIKE %s "
            "   OR email LIKE %s OR id LIKE %s "
            "ORDER BY id LIMIT 500;"
        )
        return Conexion.db.fetch_all(sql, (like, like, like, like))
    return Conexion.db.fetch_all(
        "SELECT id, nombre, telefono, email, direccion, notas, estado "
        "FROM clientes ORDER BY id LIMIT 500;"
    )

def _insertar(datos: dict) -> None:
    datos["id"] = siguiente_id("clientes", "CLI")
    Conexion.db.execute_query(
        """INSERT INTO clientes
           (id, nombre, telefono, email, direccion, notas, estado)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (
            datos["id"], datos["nombre"], datos.get("telefono") or "",
            datos.get("email") or "", datos.get("direccion") or "",
            datos.get("notas") or "", datos.get("estado") or "Activo",
        ),
    )

def _actualizar(pk: str, datos: dict) -> None:
    Conexion.db.execute_query(
        """UPDATE clientes SET
             nombre=%s, telefono=%s, email=%s,
             direccion=%s, notas=%s, estado=%s
           WHERE id=%s""",
        (
            datos["nombre"], datos.get("telefono") or "",
            datos.get("email") or "", datos.get("direccion") or "",
            datos.get("notas") or "", datos.get("estado") or "Activo",
            pk,
        ),
    )

def _eliminar(pk: str) -> None:
    Conexion.db.execute_query("DELETE FROM clientes WHERE id = %s", (pk,))


#CRUD
_SPEC = CRUDSpec(
    titulo="Clientes",
    icono=ft.Icons.PEOPLE,
    pk="id",
    nombre_singular="cliente",
    campos=[
        Campo("id",        "ID",        tipo="text",     editable=False, ancho=90),
        Campo("nombre",    "Nombre",    tipo="text",     requerido=True, ancho=240),
        Campo("telefono",  "Teléfono",  tipo="text",     ancho=130),
        Campo("email",     "Email",     tipo="email",    ancho=220),
        Campo("direccion", "Dirección", tipo="text",     ancho=260),
        Campo("estado",    "Estado",    tipo="select",
              opciones=["Activo", "Inactivo"], ancho=100),
        Campo("notas",     "Notas",     tipo="textarea", visible_tabla=False),
    ],
    fetch_all=_fetch,
    insertar=_insertar,
    actualizar=_actualizar,
    eliminar=_eliminar,
)

def vista_clientes(page: ft.Page, usuario: dict) -> ft.Control:
    crud = CRUDBase(
        page=page, usuario=usuario, spec=_SPEC,
        permiso_editar="editar_clientes",
        permiso_eliminar="eliminar_registro",
    )
    return crud.build()