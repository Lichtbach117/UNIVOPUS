"""Rutas de las tareas: registrar tarea (función b) y administrar estado (función c)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.Componentes.Tarea import DIFICULTADES, ESTADOS
from app.errores import ErrorNegocio
from app.errores import ErrorNegocio, ValidacionError
from app.logica_negocio.estrategias_orden import ESTRATEGIAS_ORDEN

ETIQUETAS_ESTADO = {
    "pendiente": "Pendientes",
    "en_progreso": "En progreso",
    "completada": "Completadas",
}


def crear_blueprint(materias, tareas, monitor = None):
    """Crea el conjunto de rutas de las tareas.

    Args:
        materias (MateriaServicio): servicio de materias, para elegir la materia de cada tarea.
        tareas (TareaServicio): servicio con las reglas de negocio de las tareas.
        monitor (MonitorTareas | None): monitor concurrente a refrescar tras mutaciones.

    Returns:
        Blueprint: las rutas listas para registrarse en la aplicación.
    """
    bp = Blueprint("tareas", __name__, url_prefix="/tareas")

    def refrescar_monitor():
        if monitor is not None:
            monitor.ejecutar_ciclo()

    def campos(form):
        """Extrae del formulario HTML los datos de una tarea.

        Args:
            form (ImmutableMultiDict): datos enviados en la petición POST.

        Returns:
            dict: argumentos listos para TareaServicio.crear o actualizar.
        """
        return {
            "materia_id": form.get("materia_id"),
            "titulo": form.get("titulo", ""),
            "descripcion": form.get("descripcion", ""),
            "fecha_limite": form.get("fecha_limite", ""),
            "estado": form.get("estado", "pendiente"),
            "dificultad": form.get("dificultad", "media"),
        }

    def formulario(titulo, datos):
        """Dibuja el formulario de tarea (el mismo para registrar y para editar).

        Args:
            titulo (str): título de la página ("Registrar tarea" o "Editar tarea").
            datos (dict | ImmutableMultiDict): valores con los que se rellenan los campos.

        Returns:
            str: la página renderizada.
        """
        return render_template("tarea_form.html", titulo=titulo, datos=datos,
                               materias=materias.listar(), estados=ESTADOS,
                               dificultades=DIFICULTADES, etiquetas=ETIQUETAS_ESTADO)

    @bp.route("/nueva", methods=["GET", "POST"])
    def nueva():
        """Muestra el formulario para registrar una tarea y, al enviarlo, la guarda.

        Acepta ?materia=ID en la dirección para dejar la materia ya seleccionada.

        Returns:
            str | Response: el formulario, o una redirección al tablero si se guardó.
        """
        datos = {
            "materia_id": request.args.get("materia", ""),
            "fecha_limite": request.args.get("fecha", ""),
            "estado": "pendiente",
            "dificultad": "media",
        }
        if request.method == "POST":
            datos = request.form
            try:
                tareas.crear(**campos(request.form))
                refrescar_monitor()
                flash("Tarea registrada.", "ok")
                return redirect(url_for("tareas.estado"))
            except ErrorNegocio as error:
                flash(str(error), "error")
        return formulario("Registrar tarea", datos)

    @bp.route("/<int:tarea_id>/editar", methods=["GET", "POST"])
    def editar(tarea_id):
        """Muestra el formulario con los datos actuales de la tarea y guarda los cambios.

        Args:
            tarea_id (int): id de la tarea que se edita.

        Returns:
            str | Response: el formulario, o una redirección al tablero si se guardó.

        Raises:
            TareaNoEncontrada: si no existe (la aplicación la convierte en un aviso).
        """
        tarea = tareas.obtener(tarea_id)
        datos = {
            "materia_id": str(tarea.materia_id),
            "titulo": tarea.titulo,
            "descripcion": tarea.descripcion,
            "fecha_limite": tarea.fecha_limite.isoformat(),
            "estado": tarea.estado,
            "dificultad": tarea.dificultad,
        }
        if request.method == "POST":
            datos = request.form
            try:
                tareas.actualizar(tarea_id, **campos(request.form))
                refrescar_monitor()
                flash("Tarea actualizada.", "ok")
                return redirect(url_for("tareas.estado"))
            except ErrorNegocio as error:
                flash(str(error), "error")
        return formulario("Editar tarea", datos)

    @bp.route("/estado")
    def estado():
        """Muestra el tablero con las tareas agrupadas en pendientes, en progreso y completadas.

        Acepta ?materia=ID para ver solo las tareas de una materia.

        Returns:
            str: la página renderizada.
        """
        materia_id = request.args.get("materia", type=int)
        orden = request.args.get("orden", "fecha")
        try:
            tablero = tareas.tablero(materia_id, orden=orden)
        except ValidacionError as error:
            flash(str(error), "error")
            orden = "fecha"
            tablero = tareas.tablero(materia_id, orden=orden)
        return render_template(
            "estado.html",
            tablero=tablero,
            etiquetas=ETIQUETAS_ESTADO,
            mapa=materias.mapa(),
            materias=materias.listar(),
            filtro=materia_id,
            orden=orden,
            opciones_orden=ESTRATEGIAS_ORDEN.values(),
        )

    @bp.route("/<int:tarea_id>/estado", methods=["POST"])
    def cambiar_estado(tarea_id):
        """Mueve una tarea al estado que llega en el formulario (campo "estado").

        Args:
            tarea_id (int): id de la tarea que cambia de estado.

        Returns:
            Response: redirección a la página desde la que se hizo el cambio.

        Raises:
            TareaNoEncontrada: si no existe (la aplicación la convierte en un aviso).
        """
        try:
            tareas.cambiar_estado(tarea_id, request.form.get("estado", ""))
            refrescar_monitor()
        except ErrorNegocio as error:
            flash(str(error), "error")
        return redirect(request.referrer or url_for("tareas.estado"))

    @bp.route("/<int:tarea_id>/eliminar", methods=["POST"])
    def eliminar(tarea_id):
        """Elimina una tarea.

        Args:
            tarea_id (int): id de la tarea a eliminar.

        Returns:
            Response: redirección a la página desde la que se eliminó.

        Raises:
            TareaNoEncontrada: si no existe (la aplicación la convierte en un aviso).
        """
        tareas.eliminar(tarea_id)
        refrescar_monitor()
        flash("Tarea eliminada.", "ok")
        return redirect(request.referrer or url_for("tareas.estado"))

    return bp
