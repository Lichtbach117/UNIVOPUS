"""Fixtures compartidos para la suite de pruebas de Univopus."""
from pathlib import Path
import sys

import pytest

# Garantiza que el paquete `app` sea importable sin depender de PYTHONPATH
RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from app import create_app
from app.logica_negocio.materia_servicio import MateriaServicio
from app.logica_negocio.tarea_servicio import TareaServicio
from app.persistencia.base_datos import BaseDatos
from app.persistencia.materia_repositorio import MateriaRepositorio
from app.persistencia.tarea_repositorio import TareaRepositorio


@pytest.fixture
def entorno_servicios(tmp_path):
    """Construye repositorios y servicios aislados en un directorio temporal."""
    ruta_json = tmp_path / "materias.json"
    bd = BaseDatos(f"sqlite:///{tmp_path / 'tareas.db'}")
    bd.crear_tablas()

    repo_materias = MateriaRepositorio(ruta_json)
    repo_tareas = TareaRepositorio(bd)

    materias = MateriaServicio(repo_materias, repo_tareas)
    tareas = TareaServicio(repo_tareas, repo_materias)

    yield {
        "bd": bd,
        "ruta_json": ruta_json,
        "repo_materias": repo_materias,
        "repo_tareas": repo_tareas,
        "materias": materias,
        "tareas": tareas,
        "tmp_path": tmp_path,
    }

    bd.engine.dispose()


@pytest.fixture
def cliente_web(tmp_path):
    """Crea una aplicación Flask aislada y entrega su cliente de pruebas HTTP."""
    app = create_app(
        ruta_json=tmp_path / "materias.json",
        url_bd=f"sqlite:///{tmp_path / 'tareas.db'}",
        ruta_alertas=tmp_path / "alertas.json",
        dir_salida=tmp_path / "output",
        iniciar_monitor=False,
    )
    app.config["TESTING"] = True
    with app.test_client() as cliente:
        yield cliente