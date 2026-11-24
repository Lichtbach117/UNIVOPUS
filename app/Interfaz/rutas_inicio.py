"""Ruta de la pantalla de inicio: las tareas que más cerca están de vencer (función a)."""
from flask import Blueprint, render_template


def crear_blueprint(materias, tareas):
    """Crea el conjunto de rutas de la pantalla de inicio.

    Args:
        materias (MateriaServicio): servicio de materias, para mostrar el nombre de cada tarea.
        tareas (TareaServicio): servicio de tareas, para calcular el resumen.

    Returns:
        Blueprint: las rutas listas para registrarse en la aplicación.
    """
    bp = Blueprint("inicio", __name__)

    @bp.route("/")
    def index():
        """Muestra los contadores (pendientes, en progreso, vencidas, completadas) y las tareas próximas a vencer.

        Returns:
            str: la página de inicio ya renderizada.
        """
        return render_template("index.html", resumen=tareas.resumen(), mapa=materias.mapa())

    return bp
