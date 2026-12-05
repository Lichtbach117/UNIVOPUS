"""Excepciones propias de Univopus (gestor de tareas académicas).

Las capas de negocio lanzan estas excepciones y la interfaz las atrapa para mostrarle
al usuario un mensaje claro, en vez de dejar que la aplicación se caiga.
"""


class ErrorNegocio(Exception):
    """Error base de las reglas de negocio; su mensaje se le puede mostrar al usuario."""


class ValidacionError(ErrorNegocio):
    """Se lanza cuando un dato ingresado no cumple las reglas (vacío, formato o rango)."""


class NoEncontrado(ErrorNegocio):
    """Clase base para cuando se busca un elemento por id y no existe."""


class MateriaNoEncontrada(NoEncontrado):
    """Se lanza cuando se busca una materia que no existe en el JSON de materias."""


class TareaNoEncontrada(NoEncontrado):
    """Se lanza cuando se busca una tarea que no existe en la base de datos."""


class ErrorPersistencia(Exception):
    """Se lanza cuando no se puede leer un archivo de datos (por ejemplo, un JSON dañado)."""


class NotaNoEncontrada(NoEncontrado):
    """Se lanza cuando se busca una nota que no existe en el JSON de notas."""


class EvaluacionNoEncontrada(NoEncontrado):
    """Se lanza cuando se busca una evaluación (porcentaje y nota) que no existe en el JSON."""
