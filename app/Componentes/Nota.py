"""Entidad Nota académica, que se guarda en un archivo JSON."""
from dataclasses import asdict, dataclass, fields


@dataclass
class Nota:
    """Un apunte o recordatorio académico opcionalmente asociado a una materia.

    Attributes:
        titulo (str): título breve de la nota (máximo 120 caracteres).
        contenido (str): cuerpo o desarrollo del apunte.
        materia_id (int | None): id de la materia asociada, o None si es una nota general.
        fecha_actualizacion (str): fecha y hora de la última modificación (AAAA-MM-DD HH:MM).
        id (int | None): identificador único asignado por el repositorio.
    """

    titulo: str
    contenido: str = ""
    materia_id: int | None = None
    fecha_actualizacion: str = ""
    id: int | None = None

    def a_dict(self) -> dict:
        """Convierte la nota a un diccionario serializable en JSON."""
        return asdict(self)

    @classmethod
    def desde_dict(cls, datos: dict) -> "Nota":
        """Reconstruye una nota desde un diccionario, ignorando llaves desconocidas."""
        campos = {campo.name for campo in fields(cls)}
        return cls(**{clave: valor for clave, valor in datos.items() if clave in campos})