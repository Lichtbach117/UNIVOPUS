"""Conexión a la base de datos SQLite mediante SQLAlchemy."""
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

RAIZ = Path(__file__).resolve().parents[2]
DIRECTORIO_DATOS = RAIZ / "data"


class Base(DeclarativeBase):
    """Clase base de la que heredan todos los modelos de SQLAlchemy (cada modelo es una tabla)."""


class BaseDatos:
    """Administra el motor de SQLite y entrega sesiones para consultar y guardar datos."""

    def __init__(self, url: str | None = None):
        """Crea el motor de SQLAlchemy y la fábrica de sesiones.

        Args:
            url (str | None): dirección de la base de datos (por ejemplo "sqlite:///archivo.db").
                Si es None se usa el archivo data/studytrack.db dentro del proyecto.
        """
        if url is None:
            DIRECTORIO_DATOS.mkdir(exist_ok=True)
            url = f"sqlite:///{DIRECTORIO_DATOS / 'studytrack.db'}"
        self.engine = create_engine(url)
        self._fabrica = sessionmaker(bind=self.engine, expire_on_commit=False)

    def crear_tablas(self) -> None:
        """Crea las tablas de todos los modelos registrados si todavía no existen.

        Importa el módulo de tareas aquí adentro para que el modelo quede registrado en
        Base antes de crear las tablas, sin generar imports circulares.
        """
        from app.componentes import tarea  # noqa: F401
        Base.metadata.create_all(self.engine)

    def sesion(self) -> Session:
        """Entrega una sesión nueva; se usa una por operación para que sea segura entre hilos.

        Returns:
            Session: sesión de SQLAlchemy lista para usarse con "with".
        """
        return self._fabrica()
