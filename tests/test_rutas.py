"""Pruebas integradas cliente-servidor sobre las rutas HTTP de Flask."""
from datetime import date, timedelta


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