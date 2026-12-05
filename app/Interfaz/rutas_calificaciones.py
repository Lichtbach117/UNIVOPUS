"""Rutas de calificaciones: porcentajes y notas de cada materia (función h).

Cada materia reparte el 70 % entre sus evaluaciones; el 30 % restante siempre es el parcial
final. La pantalla de una materia calcula cuánto se necesita en ese final para aprobar.
"""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.errores import ValidacionError
from app.logica_negocio.calculo_notas import texto_numero


def crear_blueprint(materias, evaluaciones):
    """Crea el conjunto de rutas de las calificaciones.

    Args:
        materias (MateriaServicio): servicio de materias (para validar que existan).
        evaluaciones (EvaluacionServicio): servicio con las reglas de las evaluaciones.

    Returns:
        Blueprint: las rutas listas para registrarse en la aplicación.
    """
    bp = Blueprint("calificaciones", __name__, url_prefix="/calificaciones")

    @bp.app_template_filter("num")
    def formatear_numero(valor):
        """Filtro de plantilla: 28.0 → «28», 28.40 → «28.4», None → «—»."""
        return texto_numero(valor)

    def campos(form):
        """Extrae del formulario HTML los datos de una evaluación."""
        return {
            "nombre": form.get("nombre", ""),
            "porcentaje": form.get("porcentaje", ""),
            "nota": form.get("nota", ""),
        }

    def pagina_materia(materia_id, datos=None):
        """Dibuja la calculadora de una materia (lanza MateriaNoEncontrada si no existe)."""
        informacion = evaluaciones.resumen_materia(materia_id)
        return render_template(
            "calificaciones_materia.html",
            datos=datos or {},
            disponible=evaluaciones.porcentaje_disponible(materia_id),
            **informacion,
        )

    @bp.route("/")
    def lista():
        """Muestra una tarjeta por materia con su situación y lo que necesita en el final."""
        return render_template("calificaciones.html", tarjetas=evaluaciones.resumen_general())

    @bp.route("/<int:materia_id>")
    def materia(materia_id):
        """Muestra la calculadora de notas de una materia."""
        return pagina_materia(materia_id)

    @bp.route("/<int:materia_id>/evaluaciones", methods=["POST"])
    def agregar(materia_id):
        """Registra una evaluación (nombre, porcentaje y nota opcional) en la materia."""
        try:
            evaluaciones.crear(materia_id, **campos(request.form))
        except ValidacionError as error:
            flash(str(error), "error")
            return pagina_materia(materia_id, datos=request.form)
        flash("Evaluación agregada.", "ok")
        return redirect(url_for("calificaciones.materia", materia_id=materia_id))

    @bp.route("/evaluaciones/<int:evaluacion_id>/editar", methods=["GET", "POST"])
    def editar(evaluacion_id):
        """Muestra el formulario de una evaluación y guarda sus cambios."""
        evaluacion = evaluaciones.obtener(evaluacion_id)
        datos = evaluacion.a_dict()
        if request.method == "POST":
            datos = request.form
            try:
                evaluaciones.actualizar(evaluacion_id, **campos(request.form))
                flash("Evaluación actualizada.", "ok")
                return redirect(url_for("calificaciones.materia", materia_id=evaluacion.materia_id))
            except ValidacionError as error:
                flash(str(error), "error")
        return render_template(
            "evaluacion_form.html",
            titulo="Editar evaluación",
            datos=datos,
            materia=materias.obtener(evaluacion.materia_id),
            disponible=evaluaciones.porcentaje_disponible(evaluacion.materia_id, ignorar_id=evaluacion_id),
        )

    @bp.route("/evaluaciones/<int:evaluacion_id>/nota", methods=["POST"])
    def nota(evaluacion_id):
        """Cambia solo la nota de una evaluación (campo vacío = todavía sin nota)."""
        evaluacion = evaluaciones.obtener(evaluacion_id)
        try:
            evaluaciones.cambiar_nota(evaluacion_id, request.form.get("nota", ""))
            flash("Nota guardada.", "ok")
        except ValidacionError as error:
            flash(str(error), "error")
        return redirect(url_for("calificaciones.materia", materia_id=evaluacion.materia_id))

    @bp.route("/evaluaciones/<int:evaluacion_id>/eliminar", methods=["POST"])
    def eliminar(evaluacion_id):
        """Elimina una evaluación y vuelve a la calculadora de su materia."""
        evaluacion = evaluaciones.obtener(evaluacion_id)
        evaluaciones.eliminar(evaluacion_id)
        flash("Evaluación eliminada.", "ok")
        return redirect(url_for("calificaciones.materia", materia_id=evaluacion.materia_id))

    return bp
