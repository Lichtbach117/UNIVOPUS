"""Pruebas unitarias de servicios, validaciones y persistencia hibrida (JSON + SQLite)."""
from datetime import date, timedelta

import pytest

from app.errores import (ErrorPersistencia, MateriaNoEncontrada, NotaNoEncontrada, TareaNoEncontrada, ValidacionError)


def test_crud_completo_materias(entorno_servicios):
    materias = entorno_servicios["materias"]

    creada = materias.crear(
        nombre="Programación Avanzada",
        creditos="3",
        info_tecnica="Python, Flask, SQLAlchemy y Concurrencia",
        profesor_nombre="Jonathan Torres",
        profesor_correo="jrtorresc@udistrital.edu.co",
    )
    assert creada.id == 1
    assert creada.creditos == 3

    obtenida = materias.obtener(creada.id)
    assert obtenida.nombre == "Programación Avanzada"

    actualizada = materias.actualizar(
        creada.id,
        nombre="Programación Avanzada II",
        creditos=4,
        profesor_correo="docente@udistrital.edu.co",
    )
    assert actualizada.nombre == "Programación Avanzada II"
    assert actualizada.creditos == 4

    borradas = materias.eliminar(creada.id)
    assert borradas == 0
    assert materias.listar() == []


def test_validaciones_materia_rechazan_datos_invalidos(entorno_servicios):
    materias = entorno_servicios["materias"]
    materias.crear("Cálculo", creditos=4)

    with pytest.raises(ValidacionError):
        materias.crear("   ")

    with pytest.raises(ValidacionError):
        materias.crear("cálculo")  # duplicado sin distinguir mayúsculas

    with pytest.raises(ValidacionError):
        materias.crear("Física", creditos=25)

    with pytest.raises(ValidacionError):
        materias.crear("Física", profesor_correo="correo-sin-arroba")


def test_error_persistencia_si_json_esta_danado(entorno_servicios):
    ruta_json = entorno_servicios["ruta_json"]
    ruta_json.write_text("{json invalido", encoding="utf-8")

    with pytest.raises(ErrorPersistencia):
        entorno_servicios["repo_materias"].listar()


def test_crud_tareas_estados_y_plazos(entorno_servicios):
    materias = entorno_servicios["materias"]
    tareas = entorno_servicios["tareas"]

    materia = materias.crear("Bases de Datos", creditos=3)
    ayer = date.today() - timedelta(days=1)
    manana = date.today() + timedelta(days=1)

    t1 = tareas.crear(materia.id, "Normalizar esquema", ayer, dificultad="alta")
    t2 = tareas.crear(materia.id, "Crear índices", manana, estado="en_progreso")

    assert t1.esta_vencida() is True
    assert "Vencida hace 1 día" == t1.descripcion_plazo()
    assert t2.descripcion_plazo() == "Vence mañana"

    # Cambiar a completada asigna fecha_completada y deja de estar vencida
    t1_comp = tareas.cambiar_estado(t1.id, "completada")
    assert t1_comp.esta_completada is True
    assert t1_comp.fecha_completada is not None
    assert t1_comp.esta_vencida() is False

    # Volver a pendiente limpia fecha_completada
    t1_pend = tareas.cambiar_estado(t1.id, "pendiente")
    assert t1_pend.fecha_completada is None

    resumen = tareas.resumen()
    assert resumen["pendientes"] == 1
    assert resumen["en_progreso"] == 1
    assert resumen["vencidas"] == 1

    tablero = tareas.tablero(materia_id=materia.id)
    assert len(tablero["pendiente"]) == 1
    assert len(tablero["en_progreso"]) == 1
    assert len(tablero["completada"]) == 0


def test_validaciones_tarea_y_eliminacion_en_cascada(entorno_servicios):
    materias = entorno_servicios["materias"]
    tareas = entorno_servicios["tareas"]

    with pytest.raises(MateriaNoEncontrada):
        tareas.crear(999, "Tarea huérfana", date.today())

    materia = materias.crear("Ecuaciones Diferenciales", creditos=3)
    with pytest.raises(ValidacionError):
        tareas.crear(materia.id, "", date.today())
    with pytest.raises(ValidacionError):
        tareas.crear(materia.id, "Taller", "fecha-mala")
    with pytest.raises(ValidacionError):
        tareas.crear(materia.id, "Taller", date.today(), estado="inexistente")
    with pytest.raises(ValidacionError):
        tareas.crear(materia.id, "Taller", date.today(), dificultad="extrema")

    t = tareas.crear(materia.id, "Taller Laplace", date.today())
    borradas = materias.eliminar(materia.id)
    assert borradas == 1

    with pytest.raises(TareaNoEncontrada):
        tareas.obtener(t.id)


def test_purga_automatica_tareas_huerfanas_y_no_reutilizacion_id(entorno_servicios):
    materias = entorno_servicios["materias"]
    tareas = entorno_servicios["tareas"]
    ruta_json = entorno_servicios["ruta_json"]

    m1 = materias.crear("Arquitectura", creditos=3)
    t1 = tareas.crear(m1.id, "Laboratorio memoria", date.today() + timedelta(days=2))

    # Simula eliminación manual en materias.json dejando la tarea huérfana en SQLite
    ruta_json.write_text("[]", encoding="utf-8")

    # Al consultar o resumir, la tarea huérfana se purga automáticamente
    assert tareas.listar() == []
    assert tareas.resumen()["pendientes"] == 0
    with pytest.raises(TareaNoEncontrada):
        tareas.obtener(t1.id)

    # Crear una nueva materia (reutiliza id=1) no debe heredar ninguna tarea vieja
    m2 = materias.crear("Compiladores", creditos=3)
    assert m2.id == 1
    assert tareas.listar(materia_id=m2.id) == []


def test_estrategias_ordenamiento_tablero(entorno_servicios):
    materias = entorno_servicios["materias"]
    tareas = entorno_servicios["tareas"]

    m = materias.crear("Ingeniería de Software", creditos=3)
    t_vencida = tareas.crear(m.id, "Entrega vencida", date.today() - timedelta(days=1), dificultad="media")
    t_baja = tareas.crear(m.id, "Lectura breve", date.today() + timedelta(days=1), dificultad="baja")
    t_alta = tareas.crear(m.id, "Proyecto crítico", date.today() + timedelta(days=2), dificultad="alta")

    por_fecha = [t.id for t in tareas.tablero(orden="fecha")["pendiente"]]
    assert por_fecha == [t_vencida.id, t_baja.id, t_alta.id]

    por_dificultad = [t.id for t in tareas.tablero(orden="dificultad")["pendiente"]]
    assert por_dificultad == [t_alta.id, t_vencida.id, t_baja.id]

    por_urgencia = [t.id for t in tareas.tablero(orden="urgencia")["pendiente"]]
    assert por_urgencia == [t_vencida.id, t_alta.id, t_baja.id]

    with pytest.raises(ValidacionError):
        tareas.tablero(orden="aleatorio")


def test_crud_notas_y_desvinculacion_al_eliminar_materia(entorno_servicios):
    materias = entorno_servicios["materias"]
    notas = entorno_servicios["notas"]

    m = materias.crear("Redes de Computadores", creditos=3)
    n_general = notas.crear("Checklist final", "Revisar documentación y pruebas")
    n_materia = notas.crear("Resumen TCP/IP", "Handshakes y puertos", materia_id=m.id)

    assert len(notas.listar()) == 2
    assert len(notas.listar(materia_id=m.id)) == 1

    with pytest.raises(ValidacionError):
        notas.crear("   ")
    with pytest.raises(MateriaNoEncontrada):
        notas.crear("Nota inválida", materia_id=999)

    actualizada = notas.actualizar(n_general.id, "Checklist v1.0", "Todo validado")
    assert actualizada.titulo == "Checklist v1.0"

    # Al eliminar la materia, la nota vinculada pasa a General (materia_id=None)
    materias.eliminar(m.id)
    desvinculada = notas.obtener(n_materia.id)
    assert desvinculada.materia_id is None

    notas.eliminar(n_materia.id)
    with pytest.raises(NotaNoEncontrada):
        notas.obtener(n_materia.id)