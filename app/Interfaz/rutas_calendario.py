"""Rutas del calendario mensual de entregas (función e)."""
import calendar
from collections import defaultdict
from datetime import date

from flask import Blueprint, render_template, request

MESES = (
    "",
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)


def crear_blueprint(materias, tareas):
    """Crea el conjunto de rutas del calendario mensual de tareas."""
    bp = Blueprint("calendario", __name__, url_prefix="/calendario")

    @bp.route("/")
    def vista():
        """Muestra las tareas organizadas en una cuadrícula mensual."""
        hoy = date.today()
        anio = request.args.get("anio", type=int) or hoy.year
        mes = request.args.get("mes", type=int) or hoy.month
        if not (1 <= mes <= 12 and 1970 <= anio <= 2100):
            anio, mes = hoy.year, hoy.month

        cal = calendar.Calendar(firstweekday=0)
        semanas = cal.monthdatescalendar(anio, mes)

        tareas_por_dia = defaultdict(list)
        for tarea in tareas.listar():
            tareas_por_dia[tarea.fecha_limite].append(tarea)

        anio_ant, mes_ant = (anio - 1, 12) if mes == 1 else (anio, mes - 1)
        anio_sig, mes_sig = (anio + 1, 1) if mes == 12 else (anio, mes + 1)

        return render_template(
            "calendario.html",
            anio=anio,
            mes=mes,
            nombre_mes=MESES[mes],
            hoy=hoy,
            semanas=semanas,
            tareas_por_dia=tareas_por_dia,
            mapa=materias.mapa(),
            anio_ant=anio_ant,
            mes_ant=mes_ant,
            anio_sig=anio_sig,
            mes_sig=mes_sig,
        )

    return bp