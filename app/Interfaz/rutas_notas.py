"""Rutas del módulo de notas académicas (función f)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from app.errores import ErrorNegocio


def crear_blueprint(materias, notas):
    """Crea el conjunto de rutas CRUD para las notas académicas."""
    bp = Blueprint("notas", __name__, url_prefix="/notas")

    def campos(form):
        return {
            "titulo": form.get("titulo", ""),
            "contenido": form.get("contenido", ""),
            "materia_id": form.get("materia_id", ""),
        }

    @bp.route("/")
    def lista():
        materia_id = request.args.get("materia", type=int)
        return render_template(
            "notas.html",
            notas=notas.listar(materia_id=materia_id),
            materias=materias.listar(),
            mapa=materias.mapa(),
            filtro=materia_id,
        )

    @bp.route("/nueva", methods=["GET", "POST"])
    def nueva():
        datos = {"materia_id": request.args.get("materia", "")}
        if request.method == "POST":
            datos = request.form
            try:
                notas.crear(**campos(request.form))
                flash("Nota guardada.", "ok")
                return redirect(url_for("notas.lista"))
            except ErrorNegocio as error:
                flash(str(error), "error")
        return render_template(
            "nota_form.html",
            titulo="Nueva nota",
            datos=datos,
            materias=materias.listar(),
        )

    @bp.route("/<int:nota_id>/editar", methods=["GET", "POST"])
    def editar(nota_id):
        nota = notas.obtener(nota_id)
        datos = {
            "titulo": nota.titulo,
            "contenido": nota.contenido,
            "materia_id": "" if nota.materia_id is None else str(nota.materia_id),
        }
        if request.method == "POST":
            datos = request.form
            try:
                notas.actualizar(nota_id, **campos(request.form))
                flash("Nota actualizada.", "ok")
                return redirect(url_for("notas.lista"))
            except ErrorNegocio as error:
                flash(str(error), "error")
        return render_template(
            "nota_form.html",
            titulo="Editar nota",
            datos=datos,
            materias=materias.listar(),
        )

    @bp.route("/<int:nota_id>/eliminar", methods=["POST"])
    def eliminar(nota_id):
        notas.eliminar(nota_id)
        flash("Nota eliminada.", "ok")
        return redirect(url_for("notas.lista"))

    return bp