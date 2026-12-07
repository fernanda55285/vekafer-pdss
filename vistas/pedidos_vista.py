from __future__ import annotations

import flet as ft
import Conexion
from components.base_crud import CRUDBase, CRUDSpec, Campo
from vistas._id_utils import siguiente_id

# Ayudas
def _opciones_clientes() -> list[tuple[str, str]]:
    """Devuelve [(id, 'ID — Nombre'), ...] activos primero."""
    rows = Conexion.db.fetch_all(
        "SELECT id, nombre FROM clientes "
        "ORDER BY (estado = 'Activo') DESC, nombre LIMIT 500;"
    )
    return [(r["id"], f"{r['id']} — {r['nombre']}") for r in rows]

#Acceso BD
_SELECT_BASE = (
    "SELECT p.id, p.cliente_id, c.nombre AS cliente_nombre, "
    "       p.estado, p.prioridad, p.fecha_entrega, "
    "       p.metodo_pago, p.anticipo, p.notas "
    "FROM pedidos p "
    "LEFT JOIN clientes c ON c.id = p.cliente_id "
)

def _fetch(filtro: str) -> list[dict]:
    if filtro:
        like = f"%{filtro}%"
        return Conexion.db.fetch_all(
            _SELECT_BASE
            + "WHERE p.id LIKE %s OR c.nombre LIKE %s OR p.estado LIKE %s "
              "ORDER BY p.creado_en DESC LIMIT 500;",
            (like, like, like),
        )
    return Conexion.db.fetch_all(
        _SELECT_BASE + "ORDER BY p.creado_en DESC LIMIT 500;"
    )

def _insertar(datos: dict) -> None:
    datos["id"] = siguiente_id("pedidos", "PED")
    Conexion.db.execute_query(
        """INSERT INTO pedidos
           (id, cliente_id, estado, prioridad, fecha_entrega,
            notas, metodo_pago, anticipo)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
        (
            datos["id"], datos["cliente_id"],
            datos.get("estado") or "Pendiente",
            datos.get("prioridad") or "Normal",
            datos.get("fecha_entrega") or None,
            datos.get("notas") or "",
            datos.get("metodo_pago") or "Efectivo",
            float(datos.get("anticipo") or 0),
        ),
    )

def _actualizar(pk: str, datos: dict) -> None:
    Conexion.db.execute_query(
        """UPDATE pedidos SET
             cliente_id=%s, estado=%s, prioridad=%s,
             fecha_entrega=%s, notas=%s, metodo_pago=%s, anticipo=%s
           WHERE id=%s""",
        (
            datos["cliente_id"],
            datos.get("estado") or "Pendiente",
            datos.get("prioridad") or "Normal",
            datos.get("fecha_entrega") or None,
            datos.get("notas") or "",
            datos.get("metodo_pago") or "Efectivo",
            float(datos.get("anticipo") or 0),
            pk,
        ),
    )

def _eliminar(pk: str) -> None:
    Conexion.db.execute_query("DELETE FROM pedidos WHERE id = %s", (pk,))

#CRUD
_ESTADOS = ["Pendiente", "En Producción", "Pagado", "Entregado", "Cancelado"]
_PRIORIDADES = ["Baja", "Normal", "Alta"]
_METODOS = ["Efectivo", "Tarjeta", "Transferencia", "Otro"]


def vista_pedidos(page: ft.Page, usuario: dict) -> ft.Control:
    # Se consultan los clientes al montar la vista, así el dropdown
    # muestra los que existen en ese momento.
    clientes_opts = _opciones_clientes()

    spec = CRUDSpec(
        titulo="Pedidos",
        icono=ft.Icons.RECEIPT_LONG,
        pk="id",
        nombre_singular="pedido",
        campos=[
            Campo("id", "ID", editable=False, ancho=100),
            # En la tabla se ve el nombre; en el formulario se edita el id:
            Campo(
                "cliente_id", "Cliente",
                tipo="select",
                opciones=clientes_opts,
                requerido=True,
                tabla_key="cliente_nombre",
                ancho=240,
            ),
            Campo("estado", "Estado", tipo="select",
                  opciones=_ESTADOS, ancho=140),
            Campo("prioridad", "Prioridad", tipo="select",
                  opciones=_PRIORIDADES, ancho=100),
            Campo("fecha_entrega", "Entrega", tipo="date", ancho=120),
            Campo("metodo_pago", "Método pago", tipo="select",
                  opciones=_METODOS, ancho=130),
            Campo("anticipo", "Anticipo $", tipo="number", ancho=110),
            Campo("notas", "Notas", tipo="textarea", visible_tabla=False),
        ],
        fetch_all=_fetch,
        insertar=_insertar,
        actualizar=_actualizar,
        eliminar=_eliminar,
    )

    return CRUDBase(
        page=page, usuario=usuario, spec=spec,
        permiso_crear="crear_pedidos",      # modista SÍ puede crear
        permiso_editar="editar_pedidos",    # modista NO puede editar existentes
        permiso_eliminar="eliminar_registro",
    ).build()
