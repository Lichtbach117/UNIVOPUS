"""Pruebas del componente concurrente (MonitorTareas, Lock), exportadores y restauración JSON."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import io
import json
import time
import zipfile

import pytest

from app.Componentes.Materia import Materia
from app.errores import ValidacionError
from app.utilidades.exportador import obtener_exportador
from app.utilidades.importador import importar_respaldo_json
from app.utilidades.monitor_tareas import MonitorTareas


def test_monitor_tareas_ejecuta_en_hilo_segundo_plano(entorno_servicios):
    materias = entorno_servicios["materias"]
    tareas = entorno_servicios["tareas"]
    ruta_alertas = entorno_servicios["tmp_path"] / "alertas.json"

    m = materias.crear("Programación Avanzada", creditos=3)
    tareas.crear(m.id, "Entrega vencida", date.today() - timedelta(days=2))
    tareas.crear(m.id, "Entrega próxima", date.today() + timedelta(days=1))
    tareas.crear(m.id, "Entrega lejana", date.today() + timedelta(days=10))
    tareas.crear(m.id, "Entrega ya completada", date.today() - timedelta(days=3), estado="completada")

    monitor = MonitorTareas(materias, tareas, ruta_alertas=ruta_alertas, intervalo=0.1, dias_aviso=2)
    monitor.iniciar()
    try:
        time.sleep(0.35)
        estado = monitor.obtener_estado()
        assert estado["activo"] is True
        assert estado["hilo"] == "MonitorTareas-BG"
        assert estado["ciclos_ejecutados"] >= 2
        assert estado["total_vencidas"] == 1
        assert estado["total_proximas"] == 1
        assert len(estado["alertas"]) == 2
        assert estado["ultimo_error"] is None
    finally:
        monitor.detener()

    assert monitor.esta_activo is False
    assert ruta_alertas.exists()
    datos_archivo = json.loads(ruta_alertas.read_text(encoding="utf-8"))
    assert datos_archivo["total_vencidas"] == 1
    assert datos_archivo["total_proximas"] == 1


def test_escritura_concurrente_materias_protegida_con_lock(entorno_servicios):
    repo = entorno_servicios["repo_materias"]

    def crear_materia(indice: int):
        return repo.crear(Materia(nombre=f"Materia Concurrente {indice}", creditos=3))

    with ThreadPoolExecutor(max_workers=6) as pool:
        creadas = list(pool.map(crear_materia, range(12)))

    guardadas = repo.listar()
    ids = {m.id for m in guardadas}
    assert len(creadas) == 12
    assert len(guardadas) == 12
    assert ids == set(range(1, 13))


def test_estrategias_exportacion_json_y_csv(entorno_servicios):
    materias = entorno_servicios["materias"]
    tareas = entorno_servicios["tareas"]
    dir_salida = entorno_servicios["tmp_path"] / "output"

    m = materias.crear("Ingeniería Económica", creditos=3)
    tareas.crear(m.id, "Flujo de caja", date.today() + timedelta(days=2), dificultad="alta")

    exp_json = obtener_exportador("json")
    bytes_json, ruta_json = exp_json.generar_archivo(
        materias.listar(), tareas.listar(), materias.mapa(), directorio_salida=dir_salida
    )
    assert ruta_json.exists()
    data_json = json.loads(bytes_json.decode("utf-8"))
    assert data_json["aplicacion"] == "Univopus"
    assert data_json["total_materias"] == 1
    assert data_json["total_tareas"] == 1

    exp_csv = obtener_exportador("csv")
    bytes_csv, ruta_csv = exp_csv.generar_archivo(
        materias.listar(), tareas.listar(), materias.mapa(), directorio_salida=dir_salida
    )
    assert ruta_csv.exists()
    texto_csv = bytes_csv.decode("utf-8-sig")
    assert "id,materia,titulo" in texto_csv
    assert "Ingeniería Económica" in texto_csv
    assert "Flujo de caja" in texto_csv

    with pytest.raises(ValidacionError):
        obtener_exportador("xml")


def test_exportador_zip_empaqueta_json_csv_y_resumen(entorno_servicios):
    materias = entorno_servicios["materias"]
    tareas = entorno_servicios["tareas"]
    dir_salida = entorno_servicios["tmp_path"] / "output"

    m = materias.crear("Probabilidad y Estadística", creditos=3)
    tareas.crear(m.id, "Taller distribuciones", date.today() + timedelta(days=3))

    exp_zip = obtener_exportador("zip")
    bytes_zip, ruta_zip = exp_zip.generar_archivo(
        materias.listar(), tareas.listar(), materias.mapa(), directorio_salida=dir_salida
    )
    assert ruta_zip.exists()
    assert ruta_zip.name == "univopus_export.zip"

    with zipfile.ZipFile(io.BytesIO(bytes_zip), "r") as zf:
        nombres = set(zf.namelist())
        assert nombres == {"univopus_respaldo.json", "univopus_tareas.csv", "resumen.txt"}
        contenido_json = json.loads(zf.read("univopus_respaldo.json").decode("utf-8"))
        assert contenido_json["total_materias"] == 1
        assert contenido_json["total_tareas"] == 1
        assert "Taller distribuciones" in zf.read("univopus_tareas.csv").decode("utf-8-sig")


def test_importar_respaldo_json_restaura_y_evita_duplicados(entorno_servicios):
    materias = entorno_servicios["materias"]
    tareas = entorno_servicios["tareas"]

    m = materias.crear("Cálculo Multivariado", creditos=4, profesor_nombre="Carlos Ruiz")
    tareas.crear(m.id, "Integrales triples", date.today() + timedelta(days=4), dificultad="alta")

    bytes_respaldo = obtener_exportador("json").serializar(
        materias.listar(), tareas.listar(), materias.mapa()
    )

    # Borra todo y restaura desde el respaldo exportado
    materias.eliminar(m.id)
    assert materias.listar() == []
    assert tareas.listar() == []

    resumen_1 = importar_respaldo_json(bytes_respaldo, materias, tareas)
    assert resumen_1 == {
        "materias_creadas": 1,
        "materias_omitidas": 0,
        "tareas_creadas": 1,
        "tareas_omitidas": 0,
    }
    assert len(materias.listar()) == 1
    assert len(tareas.listar()) == 1

    # Reimportar el mismo archivo no debe duplicar registros
    resumen_2 = importar_respaldo_json(bytes_respaldo, materias, tareas)
    assert resumen_2 == {
        "materias_creadas": 0,
        "materias_omitidas": 1,
        "tareas_creadas": 0,
        "tareas_omitidas": 1,
    }

    with pytest.raises(ValidacionError):
        importar_respaldo_json(b"", materias, tareas)
    with pytest.raises(ValidacionError):
        importar_respaldo_json(b"{json roto", materias, tareas)
    with pytest.raises(ValidacionError):
        importar_respaldo_json(b'{"sin_claves": true}', materias, tareas)