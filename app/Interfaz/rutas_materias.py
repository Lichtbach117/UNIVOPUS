"""Rutas de las materias: información de cada materia y su CRUD (función d)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.errores import ErrorNegocio


def crear_blueprint(materias, tareas, monitor = None, evaluaciones = None):
    """Crea el conjunto de rutas de las materias.

    Args:
        materias (MateriaServicio): servicio con las reglas de negocio de las materias.
        tareas (TareaServicio): servicio de tareas, para listar las tareas de cada materia.
        monitor (MonitorTareas | None): monitor concurrente a refrescar tras mutaciones.
        evaluaciones (EvaluacionServicio | None): servicio de calificaciones, para mostrar en el
            detalle de la materia cuánto necesita en el parcial final.

    Returns:
        Blueprint: las rutas listas para registrarse en la aplicación.
    """
    bp = Blueprint("materias", __name__, url_prefix="/materias")

    def refrescar_monitor():
        if monitor is not None:
            monitor.ejecutar_ciclo()

    def campos(form):
        """Extrae del formulario HTML los datos de una materia.

        Args:
            form (ImmutableMultiDict): datos enviados en la petición POST.

        Returns:
            dict: argumentos listos para MateriaServicio.crear o actualizar.
        """
        return {
            "nombre": form.get("nombre", ""),
            "creditos": form.get("creditos", ""),
            "info_tecnica": form.get("info_tecnica", ""),
            "profesor_nombre": form.get("profesor_nombre", ""),
            "profesor_correo": form.get("profesor_correo", ""),
        }

    @bp.route("/")
    def lista():
        """Muestra la lista de todas las materias con sus créditos y profesor.

        Returns:
            str: la página renderizada.
        """
        return render_template("materias.html", materias=materias.listar())

    @bp.route("/nueva", methods=["GET", "POST"])
    def nueva():
        """Muestra el formulario de una materia nueva y, al enviarlo, la registra.

        Si algún dato no es válido, vuelve a mostrar el formulario con el mensaje de error
        y los datos que el usuario ya había escrito.

        Returns:
            str | Response: el formulario, o una redirección al detalle de la materia creada.
        """
        if request.method == "POST":
            try:
                materia = materias.crear(**campos(request.form))
                refrescar_monitor()
                flash("Materia creada.", "ok")
                return redirect(url_for("materias.detalle", materia_id=materia.id))
            except ErrorNegocio as error:
                flash(str(error), "error")
        return render_template("materia_form.html", titulo="Nueva materia", datos=request.form)

    @bp.route("/<int:materia_id>")
    def detalle(materia_id):
        """Muestra la información clave de una materia y sus tareas.

        Args:
            materia_id (int): id de la materia, tomado de la dirección.

        Returns:
            str: la página renderizada.

        Raises:
            MateriaNoEncontrada: si no existe (la aplicación la convierte en un aviso).
        """
        materia = materias.obtener(materia_id)
        calificacion = None
        if evaluaciones is not None:
            calificacion = evaluaciones.resumen_materia(materia_id)["resumen"]
        return render_template("materia_detalle.html", materia=materia,
                               tareas=tareas.listar(materia_id=materia_id),
                               calificacion=calificacion)

    @bp.route("/<int:materia_id>/editar", methods=["GET", "POST"])
    def editar(materia_id):
        """Muestra el formulario con los datos actuales de la materia y guarda los cambios.

        Args:
            materia_id (int): id de la materia que se edita.

        Returns:
            str | Response: el formulario, o una redirección al detalle si se guardó.

        Raises:
            MateriaNoEncontrada: si no existe (la aplicación la convierte en un aviso).
        """
        materia = materias.obtener(materia_id)
        datos = materia.a_dict()
        if request.method == "POST":
            datos = request.form
            try:
                materias.actualizar(materia_id, **campos(request.form))
                refrescar_monitor()
                flash("Materia actualizada.", "ok")
                return redirect(url_for("materias.detalle", materia_id=materia_id))
            except ErrorNegocio as error:
                flash(str(error), "error")
        return render_template("materia_form.html", titulo="Editar materia", datos=datos)

    @bp.route("/<int:materia_id>/eliminar", methods=["POST"])
    def eliminar(materia_id):
        """Elimina la materia y todas sus tareas.

        Args:
            materia_id (int): id de la materia a eliminar.

        Returns:
            Response: redirección a la lista de materias.

        Raises:
            MateriaNoEncontrada: si no existe (la aplicación la convierte en un aviso).
        """
        borradas = materias.eliminar(materia_id)
        refrescar_monitor()
        flash(f"Materia eliminada ({borradas} tareas eliminadas).", "ok")
        return redirect(url_for("materias.lista"))

    return bp
