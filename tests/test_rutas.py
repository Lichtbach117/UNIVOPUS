"""Pruebas integradas cliente-servidor sobre las rutas HTTP de Flask."""
from datetime import date, timedelta
import io
import zipfile


def test_inicio_y_api_alertas_responden_correctamente(cliente_web):
    resp_inicio = cliente_web.get("/")
    assert resp_inicio.status_code == 200
    html = resp_inicio.get_data(as_text=True)
    assert "Univopus" in html
    assert "Monitor de alertas en segundo plano" in html

    resp_api = cliente_web.get("/api/alertas")
    assert resp_api.status_code == 200
    data = resp_api.get_json()
    assert data["ciclos_ejecutados"] >= 1
    assert "alertas" in data


def test_flujo_completo_web_materias_tareas_y_descargas(cliente_web):
    # Crear materia por POST
    resp_crear_mat = cliente_web.post(
        "/materias/nueva",
        data={
            "nombre": "Sistemas Operativos",
            "creditos": "4",
            "profesor_nombre": "Ana Ruiz",
            "profesor_correo": "aruiz@udistrital.edu.co",
        },
        follow_redirects=True,
    )
    assert resp_crear_mat.status_code == 200
    assert "Materia creada." in resp_crear_mat.get_data(as_text=True)

    # Registrar tarea por POST
    fecha = (date.today() + timedelta(days=1)).isoformat()
    resp_crear_tarea = cliente_web.post(
        "/tareas/nueva",
        data={
            "materia_id": "1",
            "titulo": "Simulador de hilos",
            "descripcion": "Implementar planificación",
            "fecha_limite": fecha,
            "estado": "pendiente",
            "dificultad": "alta",
        },
        follow_redirects=True,
    )
    assert resp_crear_tarea.status_code == 200
    cuerpo = resp_crear_tarea.get_data(as_text=True)
    assert "Tarea registrada." in cuerpo
    assert "Simulador de hilos" in cuerpo

    # Cambiar estado de la tarea a completada
    resp_estado = cliente_web.post("/tareas/1/estado", data={"estado": "completada"}, follow_redirects=True)
    assert resp_estado.status_code == 200

    # Probar descargas en JSON y CSV
    resp_json = cliente_web.get("/descargas/json")
    assert resp_json.status_code == 200
    assert resp_json.mimetype == "application/json"
    assert resp_json.get_json()["total_tareas"] == 1

    resp_csv = cliente_web.get("/descargas/csv")
    assert resp_csv.status_code == 200
    assert resp_csv.mimetype == "text/csv"
    assert "Simulador de hilos" in resp_csv.get_data(as_text=True)


def test_casos_de_error_controlado_en_web(cliente_web):
    # Materia con datos invalidos (nombre vacío)
    resp_invalida = cliente_web.post("/materias/nueva", data={"nombre": "   ", "creditos": "3"})
    assert resp_invalida.status_code == 200
    assert "El nombre de la materia no puede estar vacío." in resp_invalida.get_data(as_text=True)

    # Recurso inexistente atrapado por @app.errorhandler(NoEncontrado)
    resp_404_negocio = cliente_web.get("/materias/999", follow_redirects=True)
    assert resp_404_negocio.status_code == 200
    assert "No existe la materia 999." in resp_404_negocio.get_data(as_text=True)

    # Formato de descarga no soportado
    resp_formato = cliente_web.get("/descargas/xml", follow_redirects=True)
    assert resp_formato.status_code == 200
    assert "Formato no soportado" in resp_formato.get_data(as_text=True)


def test_eliminar_materia_actualiza_monitor_y_alertas_al_instante(cliente_web):
    cliente_web.post("/materias/nueva", data={"nombre": "Redes", "creditos": "3"})
    manana = (date.today() + timedelta(days=1)).isoformat()
    cliente_web.post(
        "/tareas/nueva",
        data={
            "materia_id": "1",
            "titulo": "Entrega urgente TCP",
            "fecha_limite": manana,
            "estado": "pendiente",
            "dificultad": "alta",
        },
    )

    alertas_antes = cliente_web.get("/api/alertas").get_json()
    assert alertas_antes["total_proximas"] == 1
    assert alertas_antes["alertas"][0]["titulo"] == "Entrega urgente TCP"

    resp_del = cliente_web.post("/materias/1/eliminar", follow_redirects=True)
    assert resp_del.status_code == 200
    assert "1 tareas eliminadas" in resp_del.get_data(as_text=True)

    alertas_despues = cliente_web.get("/api/alertas").get_json()
    assert alertas_despues["total_proximas"] == 0
    assert alertas_despues["alertas"] == []

    html_inicio = cliente_web.get("/").get_data(as_text=True)
    assert "Entrega urgente TCP" not in html_inicio


def test_descarga_zip_e_importacion_json_por_web(cliente_web):
    cliente_web.post("/materias/nueva", data={"nombre": "Bases de Datos", "creditos": "3"})
    cliente_web.post(
        "/tareas/nueva",
        data={
            "materia_id": "1",
            "titulo": "Modelo relacional",
            "fecha_limite": (date.today() + timedelta(days=2)).isoformat(),
            "estado": "pendiente",
            "dificultad": "media",
        },
    )

    resp_zip = cliente_web.get("/descargas/zip")
    assert resp_zip.status_code == 200
    assert resp_zip.mimetype == "application/zip"
    with zipfile.ZipFile(io.BytesIO(resp_zip.data), "r") as zf:
        assert "univopus_respaldo.json" in zf.namelist()

    respaldo_bytes = cliente_web.get("/descargas/json").data
    cliente_web.post("/materias/1/eliminar")

    resp_imp = cliente_web.post(
        "/descargas/importar",
        data={"archivo": (io.BytesIO(respaldo_bytes), "univopus_export.json")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp_imp.status_code == 200
    assert "1 materia(s) y 1 tarea(s) agregadas" in resp_imp.get_data(as_text=True)

    resp_imp_invalido = cliente_web.post(
        "/descargas/importar",
        data={"archivo": (io.BytesIO(b"no-es-json"), "malo.json")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "no es un JSON válido" in resp_imp_invalido.get_data(as_text=True)


def test_tablero_estrategias_calendario_y_notas_en_web(cliente_web):
    cliente_web.post("/materias/nueva", data={"nombre": "Programación Avanzada", "creditos": "3"})
    hoy = date.today().isoformat()
    cliente_web.post(
        "/tareas/nueva",
        data={
            "materia_id": "1",
            "titulo": "Defensa final v1.0",
            "fecha_limite": hoy,
            "estado": "pendiente",
            "dificultad": "alta",
        },
    )

    # Estrategias de ordenamiento en tablero
    assert cliente_web.get("/tareas/estado?orden=urgencia").status_code == 200
    assert cliente_web.get("/tareas/estado?orden=dificultad").status_code == 200
    resp_orden_malo = cliente_web.get("/tareas/estado?orden=invalido")
    assert resp_orden_malo.status_code == 200
    assert "Criterio de orden no válido" in resp_orden_malo.get_data(as_text=True)

    # Calendario mensual
    resp_cal = cliente_web.get("/calendario/")
    assert resp_cal.status_code == 200
    assert "Defensa final v1.0" in resp_cal.get_data(as_text=True)

    # CRUD de notas vía web
    resp_nota = cliente_web.post(
        "/notas/nueva",
        data={"titulo": "Guion de 4 minutos", "contenido": "Ensayar demo", "materia_id": "1"},
        follow_redirects=True,
    )
    assert resp_nota.status_code == 200
    assert "Nota guardada." in resp_nota.get_data(as_text=True)
    assert "Guion de 4 minutos" in resp_nota.get_data(as_text=True)

    resp_edit = cliente_web.post(
        "/notas/1/editar",
        data={"titulo": "Guion definitivo", "contenido": "Listo", "materia_id": ""},
        follow_redirects=True,
    )
    assert "Nota actualizada." in resp_edit.get_data(as_text=True)

    resp_del = cliente_web.post("/notas/1/eliminar", follow_redirects=True)
    assert "Nota eliminada." in resp_del.get_data(as_text=True)


def test_error_persistencia_json_danado_responde_controlado(cliente_web, tmp_path):
    (tmp_path / "materias.json").write_text("{archivo corrupto", encoding="utf-8")
    resp = cliente_web.get("/materias/")
    assert resp.status_code == 500
    html = resp.get_data(as_text=True)
    assert "Error de persistencia de datos" in html
    assert "está dañado" in html