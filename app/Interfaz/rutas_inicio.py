"""Ruta de la pantalla de inicio y endpoints del monitor de alertas función a."""
from flask import Blueprint, flash, jsonify, redirect, render_template, url_for


def crear_blueprint(materias, tareas, monitor):
    """Crea el conjunto de rutas de la pantalla de inicio y el monitor de alertas.

    Args:
        materias (MateriaServicio): servicio de materias, para mostrar el nombre de cada tarea.
        tareas (TareaServicio): servicio de tareas, para calcular el resumen.
        monitor (MonitorTareas): monitor concurrente de tareas vencidas y próximas.

    Returns:
        Blueprint: las rutas listas para registrarse en la aplicación.
    """
    bp = Blueprint("inicio", __name__)

    @bp.route("/")
    def index():
        """Muestra los contadores, las tareas próximas a vencer y el estado del monitor.

        Returns:
            str: la página de inicio ya renderizada.
        """
        return render_template(
            "index.html",
            resumen=tareas.resumen(),
            mapa=materias.mapa(),
            monitor=monitor.obtener_estado(),
        )

    @bp.route("/api/alertas")
    def api_alertas():
        """Devuelve en formato JSON el ultimo reporte generado por el hilo de monitoreo.

        Returns:
            Response: respuesta HTTP 200 con contenido application/json.
        """
        return jsonify(monitor.obtener_estado())

    @bp.route("/monitor/actualizar", methods=["POST"])
    def actualizar_monitor():
        """Ejecuta un ciclo de revisión bajo demanda y regresa a la pantalla de inicio.

        Returns:
            Response: redirección a la pantalla de inicio.
        """
        monitor.ejecutar_ciclo()
        flash("Monitor de alertas actualizado.", "ok")
        return redirect(url_for("inicio.index"))

    return bp
