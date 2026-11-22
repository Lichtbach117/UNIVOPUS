"""Entidad Materia, que se guarda en un archivo JSON."""
from dataclasses import asdict, dataclass, fields


@dataclass
class Materia:
    """Una materia del semestre con su información clave.

    Attributes:
        nombre (str): nombre de la materia.
        creditos (int): número de créditos académicos.
        info_tecnica (str): información técnica (temas, herramientas, metodología de evaluación).
        profesor_nombre (str): nombre del profesor.
        profesor_correo (str): correo de contacto del profesor.
        id (int | None): identificador único; lo asigna el repositorio al guardar.
    """

    nombre: str
    creditos: int = 0
    info_tecnica: str = ""
    profesor_nombre: str = ""
    profesor_correo: str = ""
    id: int | None = None

    def a_dict(self) -> dict:
        """Convierte la materia en un diccionario listo para guardarse como JSON.

        Returns:
            dict: los campos de la materia con sus valores.
        """
        return asdict(self)

    @classmethod
    def desde_dict(cls, datos: dict) -> "Materia":
        """Construye una materia a partir de un diccionario leído del JSON.

        Ignora las llaves desconocidas, así un archivo con campos de más no rompe la lectura.

        Args:
            datos (dict): diccionario con los campos de la materia.

        Returns:
            Materia: la materia reconstruida.
        """
        campos = {campo.name for campo in fields(cls)}
        return cls(**{clave: valor for clave, valor in datos.items() if clave in campos})
