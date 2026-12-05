"""Cálculo de la situación académica de una materia (escala 0 a 50, parcial final del 30 %).

Reglas:
    * Todas las notas van de 0 a 50 y la materia se aprueba con 30 (NOTA_APROBATORIA). Como la
      definitiva se redondea, desde 29.5 ya cuenta como 30 (NOTA_MINIMA_REDONDEADA).
    * El parcial final vale SIEMPRE el 30 % (PORCENTAJE_FINAL); el 70 % restante se reparte
      entre las evaluaciones que registre el estudiante.
    * Nota definitiva = suma de (nota × porcentaje / 100) de todas las evaluaciones
      + 0.30 × nota del parcial final.

Las funciones son puras (no leen archivos), así se pueden probar sin servidor ni base de datos.
Se usa Decimal para que casos como 29.999999 por errores de coma flotante no aparezcan.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP, InvalidOperation

NOTA_MINIMA = Decimal("0")
NOTA_MAXIMA = Decimal("50")
NOTA_APROBATORIA = Decimal("30")
NOTA_MINIMA_REDONDEADA = Decimal("29.5")  # desde aquí la definitiva se redondea a 30
PORCENTAJE_FINAL = Decimal("30")
PORCENTAJE_EVALUACIONES = Decimal("100") - PORCENTAJE_FINAL  # 70


def a_decimal(valor) -> Decimal:
    """Convierte un número, o un texto como «35,5», a Decimal.

    Args:
        valor (int | float | str | Decimal): el valor a convertir.

    Returns:
        Decimal: el valor ya convertido.

    Raises:
        ValueError: si no es un número finito.
    """
    if isinstance(valor, Decimal):
        numero = valor
    else:
        texto = str(valor).strip().replace(",", ".")
        try:
            numero = Decimal(texto)
        except InvalidOperation as error:
            raise ValueError(f"«{valor}» no es un número.") from error
    if not numero.is_finite():
        raise ValueError(f"«{valor}» no es un número finito.")
    return numero


def _a_float(valor: Decimal, decimales: int = 2) -> float:
    """Redondea a `decimales` (mitad hacia arriba) y entrega un float listo para JSON."""
    paso = Decimal(1).scaleb(-decimales)
    return float(valor.quantize(paso, rounding=ROUND_HALF_UP))


def _hacia_arriba(valor: Decimal) -> float:
    """Redondea HACIA ARRIBA a un decimal: si se necesita 28.34, se pide 28.4 (nunca menos)."""
    return float((valor / Decimal("0.1")).to_integral_value(ROUND_CEILING) * Decimal("0.1"))


def texto_numero(valor: float | None) -> str:
    """Formatea un número sin ceros sobrantes (28.0 → «28», 28.40 → «28.4»)."""
    if valor is None:
        return "—"
    return f"{valor:.2f}".rstrip("0").rstrip(".")


def definitiva_con_final(acumulado: float, nota_final: float) -> float:
    """Calcula la nota definitiva si en el parcial final se obtiene `nota_final`.

    Args:
        acumulado (float): puntos acumulados por las evaluaciones (campo «acumulado» o
            «acumulado_proyectado» del resumen).
        nota_final (float): nota hipotética del parcial final, de 0 a 50.

    Returns:
        float: la definitiva con 2 decimales.
    """
    total = a_decimal(acumulado) + a_decimal(nota_final) * PORCENTAJE_FINAL / 100
    return _a_float(total)


def calcular_resumen(evaluaciones) -> dict:
    """Calcula cómo va una materia y cuánto se necesita en el parcial final para aprobar.

    Una evaluación «sin nota» (nota None) cuenta como pendiente. Los porcentajes que aún no se
    han registrado (hasta completar el 70 %) también se consideran pendientes.

    Args:
        evaluaciones (list[Evaluacion]): las evaluaciones de UNA materia.

    Returns:
        dict: resumen con porcentajes, puntos acumulados, estado, mensaje y escenarios.
            «estado» es uno de: aprobada, imposible, necesita, en_curso, sin_notas.
    """
    registrado = sum((a_decimal(e.porcentaje) for e in evaluaciones), Decimal(0))
    calificadas = [e for e in evaluaciones if e.nota is not None]
    calificado = sum((a_decimal(e.porcentaje) for e in calificadas), Decimal(0))
    acumulado = sum(
        (a_decimal(e.nota) * a_decimal(e.porcentaje) / 100 for e in calificadas), Decimal(0)
    )
    pendiente = PORCENTAJE_EVALUACIONES - calificado
    sin_registrar = PORCENTAJE_EVALUACIONES - registrado
    completo = pendiente <= 0
    promedio = acumulado / calificado * 100 if calificado > 0 else None
    peso_final = PORCENTAJE_FINAL / 100

    def necesaria(nota_en_lo_pendiente: Decimal) -> Decimal:
        """Nota exacta del final si en lo pendiente se saca `nota_en_lo_pendiente`."""
        puntos = acumulado + nota_en_lo_pendiente * pendiente / 100
        return (NOTA_MINIMA_REDONDEADA - puntos) / peso_final

    en_el_peor_caso = necesaria(NOTA_MINIMA)
    en_el_mejor_caso = necesaria(NOTA_MAXIMA)
    maximo_posible = acumulado + NOTA_MAXIMA * pendiente / 100 + NOTA_MAXIMA * peso_final

    def escenario(clave: str, etiqueta: str, nota_en_lo_pendiente: Decimal | None) -> dict:
        exacta = necesaria(nota_en_lo_pendiente or Decimal(0))
        return {
            "clave": clave,
            "etiqueta": etiqueta,
            "nota_en_lo_pendiente": None
            if nota_en_lo_pendiente is None
            else _a_float(nota_en_lo_pendiente, 1),
            "necesaria_en_final": _hacia_arriba(max(exacta, Decimal(0))),
            "ya_aprobada": exacta <= 0,
            "alcanzable": exacta <= NOTA_MAXIMA,
        }

    if completo:
        escenarios = [escenario("exacto", "Con tus notas actuales", None)]
    else:
        escenarios = [escenario("minimo", "Si sacas 0 en lo que falta", NOTA_MINIMA)]
        if promedio is not None:
            escenarios.append(
                escenario("promedio", f"Si mantienes tu promedio ({texto_numero(_a_float(promedio, 1))})", promedio)
            )
        escenarios.append(escenario("maximo", "Si sacas 50 en lo que falta", NOTA_MAXIMA))

    if en_el_peor_caso <= 0:
        estado, necesaria_final = "aprobada", Decimal(0)
    elif en_el_mejor_caso > NOTA_MAXIMA:
        estado, necesaria_final = "imposible", en_el_mejor_caso
    elif completo:
        estado, necesaria_final = "necesita", en_el_peor_caso
    elif promedio is None:
        estado, necesaria_final = "sin_notas", None
    else:
        estado, necesaria_final = "en_curso", necesaria(promedio)

    necesaria_redondeada = None if necesaria_final is None else _hacia_arriba(max(necesaria_final, Decimal(0)))
    acumulado_f = _a_float(acumulado)
    aprobatoria = texto_numero(float(NOTA_APROBATORIA))
    minima_redondeada = texto_numero(float(NOTA_MINIMA_REDONDEADA))

    if estado == "aprobada":
        donde = "el parcial final" if completo else "todo lo que falta"
        mensaje = (
            f"Ya tienes la nota mínima asegurada: llevas {texto_numero(acumulado_f)} puntos "
            f"(desde {minima_redondeada} se redondea a {aprobatoria}), así que apruebas incluso con 0 en {donde}."
        )
    elif estado == "imposible":
        mensaje = (
            f"Con lo que llevas no alcanzas la nota mínima de {aprobatoria}: aun sacando 50 en "
            f"todo lo que falta, tu definitiva máxima sería {texto_numero(_a_float(maximo_posible))}."
        )
    elif estado == "necesita":
        mensaje = (
            f"Necesitas {texto_numero(necesaria_redondeada)} sobre 50 en el parcial final "
            f"({texto_numero(float(PORCENTAJE_FINAL))} %) para llegar a {aprobatoria} "
            f"(desde {minima_redondeada} se redondea a {aprobatoria})."
        )
    elif estado == "en_curso":
        mensaje = (
            f"Si en lo que falta ({texto_numero(_a_float(pendiente))} %) mantienes tu promedio de "
            f"{texto_numero(_a_float(promedio, 1))}, necesitarías {texto_numero(necesaria_redondeada)} "
            f"sobre 50 en el parcial final para llegar a {aprobatoria}."
        )
    else:
        mensaje = "Registra tus evaluaciones y sus notas para calcular cuánto necesitas en el parcial final."

    avisos = []
    if sin_registrar > 0:
        avisos.append(
            f"Solo has registrado el {texto_numero(_a_float(registrado))} % de "
            f"{texto_numero(float(PORCENTAJE_EVALUACIONES))} %; faltan "
            f"{texto_numero(_a_float(sin_registrar))} % por registrar (se asume que aún no tienen nota)."
        )
    sin_nota = len(evaluaciones) - len(calificadas)
    if sin_nota:
        avisos.append(f"Hay {sin_nota} evaluación(es) registrada(s) sin nota todavía.")

    if completo:
        proyectado = acumulado
    elif promedio is not None:
        proyectado = acumulado + promedio * pendiente / 100
    else:
        proyectado = None

    return {
        "nota_maxima": float(NOTA_MAXIMA),
        "nota_aprobatoria": float(NOTA_APROBATORIA),
        "nota_minima_redondeada": float(NOTA_MINIMA_REDONDEADA),
        "porcentaje_final": float(PORCENTAJE_FINAL),
        "porcentaje_evaluaciones": float(PORCENTAJE_EVALUACIONES),
        "porcentaje_registrado": _a_float(registrado),
        "porcentaje_calificado": _a_float(calificado),
        "porcentaje_pendiente": _a_float(max(pendiente, Decimal(0))),
        "porcentaje_sin_registrar": _a_float(max(sin_registrar, Decimal(0))),
        "total_evaluaciones": len(evaluaciones),
        "evaluaciones_calificadas": len(calificadas),
        "acumulado": acumulado_f,
        "promedio_actual": None if promedio is None else _a_float(promedio, 1),
        "minimo_posible": acumulado_f,
        "maximo_posible": _a_float(maximo_posible),
        "acumulado_proyectado": None if proyectado is None else _a_float(proyectado),
        "completo": completo,
        "estado": estado,
        "necesaria_en_final": necesaria_redondeada,
        "mensaje": mensaje,
        "avisos": avisos,
        "escenarios": escenarios,
    }
