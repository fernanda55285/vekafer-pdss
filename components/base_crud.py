from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Union
import flet as ft


#Especificación declarativa
OpcionesDropdown = Union[list[str], list[tuple[str, str]]]


@dataclass
class Campo:
    """Un campo del formulario / columna de la tabla."""
    key: str                           # nombre de la columna en la BD
    label: str                         # etiqueta visible
    tipo: str = "text"                 # text | number | email | date | select | textarea
    requerido: bool = False
    opciones: OpcionesDropdown = field(default_factory=list)
    editable: bool = True              # editable en modo edición
    editable_nuevo: Optional[bool] = None  # si no es None, sobreescribe en modo "Nuevo"
    visible_tabla: bool = True
    visible_formulario: bool = True    # False = no aparece en el modal (p.ej. columnas derivadas)
    tabla_key: Optional[str] = None    # columna alternativa para la tabla
    ancho: int = 160


@dataclass
class CRUDSpec:
    titulo: str
    icono: str
    campos: list[Campo]
    pk: str
    fetch_all: Callable[[str], list[dict]]
    insertar: Callable[[dict], None]
    actualizar: Callable[[Any, dict], None]
    eliminar: Callable[[Any], None]
    nombre_singular: str = "registro"


#Helpers de opciones
def _es_opciones_tuplas(ops: OpcionesDropdown) -> bool:
    return bool(ops) and isinstance(ops[0], tuple)


def _opcion_valor_default(ops: OpcionesDropdown) -> Optional[str]:
    if not ops:
        return None
    return ops[0][0] if _es_opciones_tuplas(ops) else ops[0]


def _construir_options_flet(ops: OpcionesDropdown):
    if _es_opciones_tuplas(ops):
        return [ft.dropdown.Option(key=v, text=lbl) for v, lbl in ops]
    return [ft.dropdown.Option(o) for o in ops]


#Componente principal
class CRUDBase:
    def __init__(
        self,
        page: ft.Page,
        usuario: dict,
        spec: CRUDSpec,
        permiso_editar: str,
        permiso_eliminar: str = "eliminar_registro",
        permiso_crear: Optional[str] = None,
    ):
        self.page = page
        self.usuario = usuario
        self.spec = spec
        self.permisos: dict[str, bool] = usuario.get("permisos", {})
        self.puede_editar = bool(self.permisos.get(permiso_editar, False))
        # Si no se pasa permiso_crear, se asume igual que editar.
        self.puede_crear = bool(self.permisos.get(
            permiso_crear or permiso_editar, False
        ))
        self.puede_eliminar = bool(self.permisos.get(permiso_eliminar, False))

        self._rows_cache: list[dict] = []
        self._filtro = ""
        self._seleccionado: Optional[dict] = None

        self.txt_buscar = ft.TextField(
            hint_text=f"Buscar {spec.nombre_singular}…",
            prefix_icon=ft.Icons.SEARCH,
            width=320,
            on_change=self._on_buscar,
            border_radius=10,
            dense=True,
        )
        self.tabla = ft.DataTable(
            columns=self._build_columns(),
            rows=[],
            border=ft.Border.all(1, ft.Colors.BLACK_12),
            border_radius=10,
            vertical_lines=ft.border.BorderSide(1, ft.Colors.BLACK_12),
            horizontal_lines=ft.border.BorderSide(1, ft.Colors.BLACK_12),
            heading_row_color=ft.Colors.INDIGO_50,
            data_row_max_height=48,
        )
        self.lbl_total = ft.Text("0 registros", size=12, color=ft.Colors.BLACK_54)

    #API pública
    def build(self) -> ft.Control:
        barra = ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row(spacing=8, controls=[
                    ft.Icon(self.spec.icono, color=ft.Colors.INDIGO_700),
                    ft.Text(self.spec.titulo, size=20,
                            weight=ft.FontWeight.BOLD),
                ]),
                ft.Row(spacing=8, controls=[
                    self.txt_buscar,
                    ft.IconButton(
                        icon=ft.Icons.REFRESH, tooltip="Recargar",
                        on_click=lambda _e: self.recargar(),
                    ),
                ]),
            ],
        )
        botonera = ft.Row(
            spacing=8,
            controls=[
                ft.FilledButton(
                    "Nuevo", icon=ft.Icons.ADD,
                    on_click=lambda _e: self._abrir_form(nuevo=True),
                    disabled=not self.puede_crear,
                ),
                ft.OutlinedButton(
                    "Editar", icon=ft.Icons.EDIT,
                    on_click=lambda _e: self._abrir_form(nuevo=False),
                    disabled=not self.puede_editar,
                ),
                ft.OutlinedButton(
                    "Eliminar", icon=ft.Icons.DELETE,
                    on_click=lambda _e: self._confirmar_eliminar(),
                    disabled=not self.puede_eliminar,
                ),
                ft.Container(expand=True),
                ft.OutlinedButton(
                    "PDF", icon=ft.Icons.PICTURE_AS_PDF,
                    on_click=lambda _e: self._exportar(),
                ),
            ],
        )

        contenedor_tabla = ft.Container(
            expand=True,
            content=ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                controls=[ft.Row(scroll=ft.ScrollMode.AUTO, controls=[self.tabla])],
            ),
        )

        self.recargar()

        return ft.Container(
            expand=True,
            padding=16,
            content=ft.Column(
                expand=True, spacing=12,
                controls=[barra, botonera, contenedor_tabla, self.lbl_total],
            ),
        )

    def recargar(self) -> None:
        try:
            self._rows_cache = self.spec.fetch_all(self._filtro)
        except Exception as err:
            self._snack(f"Error al consultar: {err}", ok=False)
            self._rows_cache = []
        self._pintar_tabla()

    #tabla
    def _build_columns(self) -> list[ft.DataColumn]:
        return [
            ft.DataColumn(ft.Text(c.label, weight=ft.FontWeight.W_600))
            for c in self.spec.campos if c.visible_tabla
        ]

    def _pintar_tabla(self) -> None:
        campos_tabla = [c for c in self.spec.campos if c.visible_tabla]
        filas: list[ft.DataRow] = []
        for row in self._rows_cache:
            def on_select(_e, r=row):
                self._seleccionado = r
                self._pintar_tabla()

            es_sel = (
                self._seleccionado is not None
                and row.get(self.spec.pk) == self._seleccionado.get(self.spec.pk)
            )
            filas.append(ft.DataRow(
                selected=es_sel,
                color=ft.Colors.INDIGO_50 if es_sel else None,
                on_select_change=on_select,
                cells=[
                    ft.DataCell(ft.Text(
                        self._fmt(row.get(c.tabla_key or c.key)), size=13,
                        color=self._color_celda(c, row),
                        weight=self._peso_celda(c, row),
                    ))
                    for c in campos_tabla
                ],
            ))
        self.tabla.rows = filas
        self.lbl_total.value = f"{len(filas)} registro(s)"
        self.page.update()

    @staticmethod
    def _fmt(v) -> str:
        if v is None:
            return ""
        return str(v)

    @staticmethod
    def _color_celda(campo: Campo, row: dict):
        """Colorea en rojo celdas de 'alerta' si el valor contiene 'BAJO'."""
        val = row.get(campo.tabla_key or campo.key)
        if val is not None and "BAJO" in str(val).upper():
            return ft.Colors.RED_700
        return None

    @staticmethod
    def _peso_celda(campo: Campo, row: dict):
        val = row.get(campo.tabla_key or campo.key)
        if val is not None and "BAJO" in str(val).upper():
            return ft.FontWeight.BOLD
        return None

    def _on_buscar(self, _e):
        self._filtro = (self.txt_buscar.value or "").strip()
        self.recargar()

    #Internos: formulario modal
    def _abrir_form(self, nuevo: bool):
        if not nuevo and not self._seleccionado:
            self._snack("Selecciona primero una fila.", ok=False)
            return

        datos_iniciales = {} if nuevo else dict(self._seleccionado or {})
        controles_form: dict[str, ft.Control] = {}

        def build_control(campo: Campo) -> ft.Control:
            val = datos_iniciales.get(campo.key, "")
            val = "" if val is None else str(val)

            # ¿editable en este modo?
            es_editable = campo.editable
            if nuevo and campo.editable_nuevo is not None:
                es_editable = campo.editable_nuevo

            if campo.tipo == "select":
                c = ft.Dropdown(
                    label=campo.label + (" *" if campo.requerido else ""),
                    value=val or _opcion_valor_default(campo.opciones),
                    options=_construir_options_flet(campo.opciones),
                    disabled=not es_editable,
                )
            elif campo.tipo == "textarea":
                c = ft.TextField(
                    label=campo.label + (" *" if campo.requerido else ""),
                    value=val, multiline=True, min_lines=2, max_lines=4,
                    disabled=not es_editable,
                )
            else:
                c = ft.TextField(
                    label=campo.label + (" *" if campo.requerido else ""),
                    value=val,
                    keyboard_type=(
                        ft.KeyboardType.NUMBER if campo.tipo == "number"
                        else ft.KeyboardType.EMAIL if campo.tipo == "email"
                        else ft.KeyboardType.TEXT
                    ),
                    disabled=not es_editable,
                    hint_text="AAAA-MM-DD" if campo.tipo == "date" else None,
                )
            controles_form[campo.key] = c
            return c

        campos_form = [c for c in self.spec.campos if c.visible_formulario]
        form_controls = [build_control(c) for c in campos_form]

        def recolectar() -> Optional[dict]:
            datos: dict[str, Any] = {}
            for campo in campos_form:
                raw = controles_form[campo.key].value
                raw = "" if raw is None else str(raw).strip()
                if campo.requerido and not raw:
                    self._snack(f"'{campo.label}' es obligatorio.", ok=False)
                    return None
                if campo.tipo == "number" and raw:
                    try:
                        datos[campo.key] = (
                            float(raw) if "." in raw else int(raw)
                        )
                    except ValueError:
                        self._snack(f"'{campo.label}' debe ser numérico.", ok=False)
                        return None
                else:
                    datos[campo.key] = raw or None
            return datos

        def guardar(_e):
            datos = recolectar()
            if datos is None:
                return
            try:
                if nuevo:
                    self.spec.insertar(datos)
                    self._snack(f"{self.spec.nombre_singular.capitalize()} creado.")
                else:
                    pk_val = self._seleccionado[self.spec.pk]
                    self.spec.actualizar(pk_val, datos)
                    self._snack(f"{self.spec.nombre_singular.capitalize()} actualizado.")
                cerrar(None)
                self.recargar()
            except Exception as err:
                self._snack(f"Error: {err}", ok=False)

        def cerrar(_e):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(
                ("Nuevo " if nuevo else "Editar ") + self.spec.nombre_singular
            ),
            content=ft.Container(
                width=480,
                content=ft.Column(
                    tight=True, spacing=10, scroll=ft.ScrollMode.AUTO,
                    controls=form_controls,
                ),
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=cerrar),
                ft.FilledButton("Guardar", icon=ft.Icons.SAVE, on_click=guardar),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    #eliminar
    def _confirmar_eliminar(self):
        if not self._seleccionado:
            self._snack("Selecciona una fila para eliminar.", ok=False)
            return

        pk_val = self._seleccionado[self.spec.pk]

        def eliminar(_e):
            try:
                self.spec.eliminar(pk_val)
                self._snack(f"{self.spec.nombre_singular.capitalize()} eliminado.")
                self._seleccionado = None
                self.recargar()
            except Exception as err:
                self._snack(f"No se pudo eliminar: {err}", ok=False)
            finally:
                dlg.open = False
                self.page.update()

        def cerrar(_e):
            dlg.open = False
            self.page.update()

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Confirmar eliminación"),
            content=ft.Text(
                f"¿Eliminar {self.spec.nombre_singular} '{pk_val}'? "
                "Esta acción no se puede deshacer."
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=cerrar),
                ft.FilledButton(
                    "Eliminar", icon=ft.Icons.DELETE,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.RED_600),
                    on_click=eliminar,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    #exportar
    def _exportar(self):
        from vistas.reportes import (
            exportar_pdf, abrir_carpeta_reportes,
        )
        try:
            columnas = [
                (c.label, c.tabla_key or c.key)
                for c in self.spec.campos if c.visible_tabla
            ]
            ruta = exportar_pdf(self.spec.titulo, columnas, self._rows_cache)
            self._snack(f"Reporte generado: {ruta}")
            abrir_carpeta_reportes()
        except Exception as err:
            self._snack(f"No se pudo exportar: {err}", ok=False)

    # snackbar
    def _snack(self, msg: str, ok: bool = True):
        self.page.show_dialog(ft.SnackBar(
            content=ft.Text(msg),
            bgcolor=ft.Colors.GREEN_700 if ok else ft.Colors.RED_700,
        ))
