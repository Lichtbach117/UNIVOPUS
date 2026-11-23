"""Entidad Tarea, modelo de SQLAlchemy que se guarda en SQLite."""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.persistencia.base_datos import Base

ESTADOS = ("pendiente", "en_progreso", "completada")
DIFICULTADES = ("baja", "media", "alta")


class Tarea(Base):
    """Una tarea pendiente de una materia.

    La materia vive en el JSON, por eso materia_id es solo un número sin ForeignKey; la
    capa de servicios es la que verifica que esa materia exista.

    Attributes:
        id (int): identificador único, lo asigna SQLite.
        materia_id (int): id de la materia a la que pertenece la tarea.
        titulo (str): nombre corto de la tarea (máximo 120 caracteres).
        descripcion (str): detalle de lo que hay que hacer.
        fecha_limite (date): día máximo de entrega.
        estado (str): uno de ESTADOS (pendiente, en_progreso o completada).
        dificultad (str): una de DIFICULTADES (baja, media o alta).
        fecha_creacion (datetime): momento en que se registró la tarea.
        fecha_completada (datetime | None): momento en que se completó, o None si no está completada.
    """

    __tablename__ = "tareas"

    id: Mapped[int] = mapped_column(primary_key=True)
    materia_id: Mapped[int] = mapped_column(Integer, index=True)
    titulo: Mapped[str] = mapped_column(String(120))
    descripcion: Mapped[str] = mapped_column(Text, default="")
    fecha_limite: Mapped[date] = mapped_column(Date)
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")
    dificultad: Mapped[str] = mapped_column(String(10), default="media")
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    fecha_completada: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    @property
    def esta_completada(self) -> bool:
        """Indica si la tarea ya fue completada.

        Returns:
            bool: True si el estado es "completada".
        """
        return self.estado == "completada"

    def dias_restantes(self) -> int:
        """Calcula cuántos días faltan para la fecha límite.

        Returns:
            int: días que faltan (0 si vence hoy, negativo si ya pasó la fecha).
        """
        return (self.fecha_limite - date.today()).days

    def esta_vencida(self) -> bool:
        """Indica si la tarea se pasó de la fecha límite sin completarse.

        Returns:
            bool: True si no está completada y la fecha límite ya pasó.
        """
        return not self.esta_completada and self.dias_restantes() < 0

    def descripcion_plazo(self) -> str:
        """Describe en palabras cuánto falta (o cuánto se pasó) de la fecha límite.

        Returns:
            str: un texto como "Vence hoy", "Vence en 3 días" o "Vencida hace 2 días".
        """
        if self.esta_completada:
            return "Completada"
        dias = self.dias_restantes()
        if dias < 0:
            atras = -dias
            return f"Vencida hace {atras} día{'s' if atras != 1 else ''}"
        if dias == 0:
            return "Vence hoy"
        if dias == 1:
            return "Vence mañana"
        return f"Vence en {dias} días"

    def cambiar_estado(self, nuevo_estado: str) -> None:
        """Cambia el estado de la tarea y mantiene coherente la fecha de completado.

        Al pasar a "completada" guarda el momento actual; al salir de ese estado borra la fecha.

        Args:
            nuevo_estado (str): el estado al que pasa la tarea; debe estar en ESTADOS.

        Raises:
            ValueError: si nuevo_estado no es uno de los estados permitidos.
        """
        if nuevo_estado not in ESTADOS:
            raise ValueError(f"Estado no válido: {nuevo_estado}")
        if nuevo_estado == "completada" and not self.esta_completada:
            self.fecha_completada = datetime.now()
        elif nuevo_estado != "completada":
            self.fecha_completada = None
        self.estado = nuevo_estado
