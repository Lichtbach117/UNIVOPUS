"""Entidad Evaluacion: una nota parcial con su porcentaje dentro de una materia (JSON)."""
from dataclasses import asdict, dataclass, fields


@dataclass
class Evaluacion:
    """Una evaluación de una materia (quiz, taller, parcial, proyecto...) con su peso y su nota.

    No confundir con la entidad Nota, que es un apunte de texto: aquí «nota» es la
    calificación numérica obtenida.

    Attributes:
        materia_id (int): id de la materia a la que pertenece.
        nombre (str): nombre de la evaluación (máximo 80 caracteres).
        porcentaje (float): peso de la evaluación dentro de la nota definitiva (0 a 70).
            El 30 % restante siempre es el parcial final, que no se guarda como evaluación.
        nota (float | None): calificación obtenida de 0 a 50, o None si todavía no se conoce.
        id (int | None): identificador único asignado por el repositorio.
    """

    materia_id: int
    nombre: str
    porcentaje: float
    nota: float | None = None
    id: int | None = None

    def a_dict(self) -> dict:
        """Convierte la evaluación a un diccionario serializable en JSON."""
        return asdict(self)

    @classmethod
    def desde_dict(cls, datos: dict) -> "Evaluacion":
        """Reconstruye una evaluación desde un diccionario, ignorando llaves desconocidas."""
        campos = {campo.name for campo in fields(cls)}
        return cls(**{clave: valor for clave, valor in datos.items() if clave in campos})
