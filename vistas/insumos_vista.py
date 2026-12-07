from __future__ import annotations

import flet as ft

import Conexion
from components.base_crud import CRUDBase, CRUDSpec, Campo


#Acceso BD
_SELECT_BASE = (
    "SELECT clave, nombre, tipo, unidad, stock, stock_min, "
    "       precio_unitario, "
    "       CASE WHEN stock <= stock_min THEN 'BAJO' ELSE 'OK' END AS alerta "
    "FROM insumos "
)

def _fetch(filtro: str) -> list[dict]:
    if filtro:
        like = f"%{filtro}%"
        return Conexion.db.fetch_all(
            _SELECT_BASE
            + "WHERE clave LIKE %s OR nombre LIKE %s OR tipo LIKE %s "
              "ORDER BY clave LIMIT 500;",
            (like, like, like),
        )
    return Conexion.db.fetch_all(_SELECT_BASE + "ORDER BY clave LIMIT 500;")

def _insertar(datos: dict) -> None:
    clave = (datos.get("clave") or "").strip().upper()
    if not clave:
        raise ValueError("La clave es obligatoria.")

    existe = Conexion.db.fetch_one(
        "SELECT 1 FROM insumos WHERE clave = %s LIMIT 1;", (clave,)
    )
    if existe:
        raise ValueError(f"La clave '{clave}' ya existe.")

    Conexion.db.execute_query(
        """INSERT INTO insumos
           (clave, nombre, tipo, unidad, stock, stock_min, precio_unitario)
           VALUES (%s, %s, %s, %s, %s, %s, %s)""",
        (
            clave, datos["nombre"], datos.get("tipo") or "Otro",
            datos.get("unidad") or "pza",
            int(datos.get("stock") or 0),
            int(datos.get("stock_min") or 0),
            float(datos.get("precio_unitario") or 0),
        ),
    )

def _actualizar(pk: str, datos: dict) -> None:
    Conexion.db.execute_query(
        """UPDATE insumos SET
             nombre=%s, tipo=%s, unidad=%s,
             stock=%s, stock_min=%s, precio_unitario=%s
           WHERE clave=%s""",
        (
            datos["nombre"], datos.get("tipo") or "Otro",
            datos.get("unidad") or "pza",
            int(datos.get("stock") or 0),
            int(datos.get("stock_min") or 0),
            float(datos.get("precio_unitario") or 0),
            pk,
        ),
    )

def _eliminar(pk: str) -> None:
    Conexion.db.execute_query("DELETE FROM insumos WHERE clave = %s", (pk,))


#CRUD
_TIPOS = ["Tela", "Hilo", "Boton", "Cierre", "Entretela", "Otro"]
_UNIDADES = ["pza", "m", "cm", "kg", "g", "L", "ml"]

_SPEC = CRUDSpec(
    titulo="Insumos",
    icono=ft.Icons.INVENTORY,
    pk="clave",
    nombre_singular="insumo",
    campos=[
        Campo(
            "clave", "Clave (ej. TEL-003)",
            requerido=True,
            editable=False,          
            editable_nuevo=True,  
            ancho=120,
        ),
        Campo("nombre", "Nombre", requerido=True, ancho=240),
        Campo("tipo", "Tipo", tipo="select", opciones=_TIPOS, ancho=110),
        Campo("unidad", "Unidad", tipo="select", opciones=_UNIDADES, ancho=90),
        Campo("stock", "Stock", tipo="number", ancho=80),
        Campo("stock_min", "Mín.", tipo="number", ancho=70),
        Campo("precio_unitario", "Precio $", tipo="number", ancho=100),
        Campo("alerta", "Estado",
              editable=False, visible_tabla=True, visible_formulario=False,
              ancho=90),
    ],
    fetch_all=_fetch,
    insertar=_insertar,
    actualizar=_actualizar,
    eliminar=_eliminar,
)

def vista_insumos(page: ft.Page, usuario: dict) -> ft.Control:
    return CRUDBase(
        page=page, usuario=usuario, spec=_SPEC,
        permiso_editar="editar_insumos",
        permiso_eliminar="eliminar_registro",
    ).build()
