"""Pruebas de las calificaciones: porcentajes, notas de 0 a 50 y cálculo del parcial final (30 %)."""
import pytest

from app.Componentes.Evaluacion import Evaluacion
from app.errores import EvaluacionNoEncontrada, MateriaNoEncontrada, ValidacionError
from app.logica_negocio.calculo_notas import calcular_resumen, definitiva_con_final


def ev(porcentaje, nota=None):
    return Evaluacion(materia_id=1, nombre="x", porcentaje=porcentaje, nota=nota)


# ---------------------------------------------------------------- cálculo puro
def test_con_el_70_calificado_calcula_el_final_exacto():
    # 0.2*35 + 0.2*40 + 0.3*28 = 23.4  ->  (29.5 - 23.4) / 0.3 = 20.33 -> se pide 20.4
    resumen = calcular_resumen([ev(20, 35), ev(20, 40), ev(30, 28)])
    assert resumen["estado"] == "necesita"
    assert resumen["acumulado"] == 23.4
    assert resumen["necesaria_en_final"] == 20.4
    assert resumen["completo"] is True
    # con lo que se pide, la definitiva llega a 29.5 o más (se redondea a 30)
    assert definitiva_con_final(resumen["acumulado"], resumen["necesaria_en_final"]) >= 29.5


def test_desde_29_5_la_definitiva_cuenta_como_30():
    # acumulado 21 -> (29.5 - 21) / 0.3 = 28.33 -> 28.4 (con 28.4: 29.52, apruebas; con 28.3: 29.49, no)
    resumen = calcular_resumen([ev(70, 30)])
    assert resumen["nota_minima_redondeada"] == 29.5
    assert resumen["necesaria_en_final"] == 28.4
    assert definitiva_con_final(21, 28.4) >= 29.5 > definitiva_con_final(21, 28.3)
    # acumulado exactamente 29.5 (20 + 9.5): ya está aprobada
    assert calcular_resumen([ev(50, 40), ev(20, 47.5)])["estado"] == "aprobada"


def test_el_final_pedido_se_redondea_hacia_arriba():
    # acumulado 28.35 -> (29.5 - 28.35) / 0.3 = 3.833... -> se pide 3.9, nunca 3.8
    resumen = calcular_resumen([ev(70, 40.5)])
    assert resumen["necesaria_en_final"] == 3.9


def test_ya_aprobada_aunque_saque_cero_en_el_final():
    resumen = calcular_resumen([ev(70, 45)])  # 31.5 puntos
    assert resumen["estado"] == "aprobada"
    assert resumen["necesaria_en_final"] == 0.0


def test_imposible_aprobar_si_ni_con_50_alcanza():
    resumen = calcular_resumen([ev(70, 10)])  # 7 puntos + 15 del final = 22 < 30
    assert resumen["estado"] == "imposible"
    assert resumen["maximo_posible"] == 22.0


def test_necesitar_exactamente_50_sigue_siendo_posible():
    # acumulado 2.5 + 12 = 14.5 -> (29.5 - 14.5) / 0.3 = 50
    resumen = calcular_resumen([ev(10, 25), ev(60, 20)])
    assert resumen["estado"] == "necesita"
    assert resumen["necesaria_en_final"] == 50.0


def test_con_evaluaciones_pendientes_se_estima_con_el_promedio():
    resumen = calcular_resumen([ev(20, 38)])  # acumulado 7.6, promedio 38, faltan 50 %
    assert resumen["estado"] == "en_curso"
    assert resumen["completo"] is False
    assert resumen["porcentaje_pendiente"] == 50.0
    # 7.6 + 38*0.5 = 26.6 -> (29.5 - 26.6) / 0.3 = 9.67 -> 9.7
    assert resumen["necesaria_en_final"] == 9.7
    claves = [e["clave"] for e in resumen["escenarios"]]
    assert claves == ["minimo", "promedio", "maximo"]


def test_sin_notas_no_inventa_un_resultado():
    for evaluaciones in ([], [ev(30)]):
        resumen = calcular_resumen(evaluaciones)
        assert resumen["estado"] == "sin_notas"
        assert resumen["necesaria_en_final"] is None
        assert resumen["acumulado_proyectado"] is None


def test_evaluacion_sin_nota_cuenta_como_pendiente():
    resumen = calcular_resumen([ev(35, 30), ev(35)])
    assert resumen["porcentaje_calificado"] == 35.0
    assert resumen["porcentaje_pendiente"] == 35.0
    assert any("sin nota" in aviso for aviso in resumen["avisos"])


# ---------------------------------------------------------------- servicio
@pytest.fixture
def materia(entorno_servicios):
    return entorno_servicios["materias"].crear("Cálculo", 3)


def test_crear_acepta_coma_decimal_y_nota_vacia(entorno_servicios, materia):
    servicio = entorno_servicios["evaluaciones"]
    evaluacion = servicio.crear(materia.id, "Quiz", "12,5", "")
    assert evaluacion.porcentaje == 12.5
    assert evaluacion.nota is None


@pytest.mark.parametrize(
    "nombre, porcentaje, nota",
    [("", 10, 30), ("Quiz", "abc", 30), ("Quiz", 0, 30), ("Quiz", 71, 30), ("Quiz", 10, 51), ("Quiz", 10, -1), ("Quiz", 10, "x")],
)
def test_datos_invalidos_se_rechazan(entorno_servicios, materia, nombre, porcentaje, nota):
    with pytest.raises(ValidacionError):
        entorno_servicios["evaluaciones"].crear(materia.id, nombre, porcentaje, nota)


def test_los_porcentajes_no_pueden_pasar_de_70(entorno_servicios, materia):
    servicio = entorno_servicios["evaluaciones"]
    servicio.crear(materia.id, "P1", 40, 30)
    servicio.crear(materia.id, "P2", 30, 30)
    with pytest.raises(ValidacionError, match="70"):
        servicio.crear(materia.id, "P3", 1, 30)
    assert servicio.porcentaje_disponible(materia.id) == 0


def test_editar_no_cuenta_el_porcentaje_propio(entorno_servicios, materia):
    servicio = entorno_servicios["evaluaciones"]
    p1 = servicio.crear(materia.id, "P1", 40, 30)
    servicio.crear(materia.id, "P2", 30, 30)
    servicio.actualizar(p1.id, "P1 bis", 40, 35)  # sigue sumando 70, es válido
    with pytest.raises(ValidacionError):
        servicio.actualizar(p1.id, "P1", 41, 35)


def test_cambiar_nota_y_dejarla_vacia(entorno_servicios, materia):
    servicio = entorno_servicios["evaluaciones"]
    e = servicio.crear(materia.id, "P1", 20)
    assert servicio.cambiar_nota(e.id, "33,5").nota == 33.5
    assert servicio.cambiar_nota(e.id, "").nota is None
    with pytest.raises(ValidacionError):
        servicio.cambiar_nota(e.id, 60)


def test_errores_de_no_encontrado(entorno_servicios):
    servicio = entorno_servicios["evaluaciones"]
    with pytest.raises(MateriaNoEncontrada):
        servicio.crear(99, "P1", 10)
    with pytest.raises(EvaluacionNoEncontrada):
        servicio.eliminar(99)


def test_borrar_la_materia_borra_sus_evaluaciones(entorno_servicios, materia):
    servicio = entorno_servicios["evaluaciones"]
    servicio.crear(materia.id, "P1", 20, 30)
    entorno_servicios["materias"].eliminar(materia.id)
    assert entorno_servicios["repo_evaluaciones"].listar() == []


# ---------------------------------------------------------------- web y API
def test_pantallas_web_y_flujo_completo(cliente_web):
    cliente_web.post("/materias/nueva", data={"nombre": "Física", "creditos": "3"})
    assert cliente_web.get("/calificaciones/").status_code == 200
    r = cliente_web.post("/calificaciones/1/evaluaciones",
                         data={"nombre": "P1", "porcentaje": "70", "nota": "30"}, follow_redirects=True)
    assert r.status_code == 200 and "Evaluación agregada".encode() in r.data
    pagina = cliente_web.get("/calificaciones/1")
    assert "Necesitas 28.4".encode() in pagina.data  # 0.7*30 = 21 -> (29.5-21)/0.3 = 28.33
    r = cliente_web.post("/calificaciones/1/evaluaciones", data={"nombre": "P2", "porcentaje": "5"})
    assert "Solo quedan".encode() in r.data
    assert "Calificaciones".encode() in cliente_web.get("/materias/1").data


def test_api_de_calificaciones(cliente_web):
    cliente_web.post("/api/materias", json={"nombre": "Física", "creditos": 3})
    r = cliente_web.post("/api/materias/1/evaluaciones", json={"nombre": "P1", "porcentaje": 70, "nota": 30})
    assert r.status_code == 201
    datos = cliente_web.get("/api/materias/1/calificaciones").get_json()
    assert datos["resumen"]["necesaria_en_final"] == 28.4
    assert cliente_web.post("/api/materias/1/evaluaciones", json={"nombre": "x", "porcentaje": 1}).status_code == 400
    assert cliente_web.post("/api/materias/9/evaluaciones", json={"nombre": "x", "porcentaje": 1}).status_code == 404
    assert cliente_web.post("/api/evaluaciones/1/nota", json={"nota": 45}).get_json()["nota"] == 45.0
    assert cliente_web.get("/api/calificaciones").get_json()[0]["resumen"]["estado"] == "aprobada"
    assert cliente_web.delete("/api/evaluaciones/1").status_code == 200


def test_api_de_notas_apuntes(cliente_web):
    r = cliente_web.post("/api/notas", json={"titulo": "Idea", "contenido": "texto"})
    assert r.status_code == 201
    assert cliente_web.get("/api/notas").get_json()[0]["titulo"] == "Idea"
    assert cliente_web.put("/api/notas/1", json={"titulo": "Otra", "contenido": ""}).get_json()["titulo"] == "Otra"
    assert cliente_web.delete("/api/notas/1").get_json() == {"eliminada": True}
