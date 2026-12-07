from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Optional

import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

load_dotenv()


class DatabaseError(Exception):
    """Errores de MySQL envueltos para manejo uniforme en la UI."""


def _clean(value: str, default: str = "") -> str:
    """Quita espacios y comillas accidentales del .env."""
    if value is None:
        return default
    return value.strip().strip('"').strip("'")


class DatabaseManager:
    """Gestor de conexiones a MySQL (local o nube)."""

    def __init__(self) -> None:
        self.host = _clean(os.getenv("DB_HOST", "127.0.0.1"))
        self.port = int(_clean(os.getenv("DB_PORT", "3306")) or "3306")
        self.user = _clean(os.getenv("DB_USER", "root"))
        self.password = _clean(os.getenv("DB_PASSWORD", ""))
        self.database = _clean(os.getenv("DB_NAME", "vekafer_bd"))
        self.use_ssl = _clean(os.getenv("DB_SSL", "false")).lower() in (
            "1", "true", "yes", "on",
        )

    @contextmanager
    def get_connection(self):
        """Context manager: abre, hace ping y cierra siempre la conexión."""
        kwargs: dict[str, Any] = {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "database": self.database,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "autocommit": False,
            "connect_timeout": 10,
            "read_timeout": 20,
            "write_timeout": 20,
        }
        if self.use_ssl:
    # Proveedores como Aiven/PlanetScale exigen TLS
            kwargs["ssl"] = {"ssl": {}}

        connection = None
        try:
            connection = pymysql.connect(**kwargs)
            connection.ping(reconnect=True)
            yield connection
        except pymysql.MySQLError as err:
            if connection is not None:
                try:
                    connection.rollback()
                except Exception:
                    pass
            raise DatabaseError(f"Error de MySQL: {err}") from err
        finally:
            if connection is not None and connection.open:
                connection.close()

    #Lecturas
    def fetch_one(
        self, query: str, params: Optional[tuple[Any, ...]] = None
    ) -> Optional[dict[str, Any]]:
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                return cur.fetchone()

    def fetch_all(
        self, query: str, params: Optional[tuple[Any, ...]] = None
    ) -> list[dict[str, Any]]:
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                return list(cur.fetchall())

    #Escrituras
    def execute_query(
        self, query: str, params: Optional[tuple[Any, ...]] = None
    ) -> int:
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                affected = cur.rowcount
            conn.commit()
            return affected

    def execute_insert(
        self, query: str, params: Optional[tuple[Any, ...]] = None
    ) -> int:
        """Devuelve el last_insert_id (útil para tablas con AUTO_INCREMENT)."""
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                new_id = cur.lastrowid
            conn.commit()
            return int(new_id or 0)

    #Diagnóstico
    def test_connection(self) -> tuple[bool, str]:
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT DATABASE() AS db, VERSION() AS v, NOW() AS n;"
                    )
                    row = cur.fetchone() or {}
                    return True, (
                        f"BD='{row.get('db')}'  MySQL={row.get('v')}  "
                        f"host={self.host}:{self.port}  now={row.get('n')}"
                    )
        except DatabaseError as err:
            return False, str(err)


db = DatabaseManager()
