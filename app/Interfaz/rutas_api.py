"""API JSON: la misma lógica que usa el HTML, pero devolviendo datos en vez de páginas.

La consumen clientes que no son el navegador, por ejemplo la ventana de Tkinter.
Igual que las rutas HTML, estas rutas solo llaman a los servicios.
La ruta GET /api/alertas ya existe en rutas_inicio.py, por eso no se repite aquí.
"""
from flask import Blueprint, jsonify, request

from app.errores import ErrorNegocio, NoEncontrado


def tarea_a_diccionario(tarea) -> dict:
    """Convierte una Tarea en un diccionario que se pueda enviar como JSON.

    Args:
        tarea (Tarea): la tarea a convertir.

    Returns:
        dict: los campos de la tarea; las fechas van como texto AAAA-MM-DD y se agregan
            "vencida" y "plazo" (texto como "Vence mañana") ya calculados.
    """
    return {
        "id": tarea.id,
        "materia_id": tarea.materia_id,
        "titulo": tarea.titulo,
        "descripcion": tarea.descripcion,
        "fecha_limite": tarea.fecha_limite.isoformat(),
        "estado": tarea.estado,
        "dificultad": tarea.dificultad,
        "vencida": tarea.esta_vencida(),
        "plazo": tarea.descripcion_plazo(),
    }


def crear_blueprint(materias, tareas, monitor):
    """Crea el conjunto de rutas de la API, todas bajo el prefijo /api.

    Args:
        materias (MateriaServicio): servicio con las reglas de negocio de las materias.
        tareas (TareaServicio): servicio con las reglas de negocio de las tareas.
        monitor (MonitorTareas): monitor concurrente de alertas, para forzar una revisión.

    Returns:
        Blueprint: las rutas listas para registrarse en la aplicación.
    """
    blueprint_api = Blueprint("api_rest", __name__, url_prefix="/api")

    def leer_cuerpo_json() -> dict:
        """Lee el JSON de la petición.

        Returns:
            dict: el cuerpo JSON, o un diccionario vacío si no llegó o es inválido.
        """
        return request.get_json(silent=True) or {}

    @blueprint_api.errorhandler(NoEncontrado)
    def responder_no_encontrado(error):
        """Responde 404 en JSON cuando no existe la materia o tarea pedida.

        Args:
            error (NoEncontrado): la excepción lanzada por los servicios.

        Returns:
            tuple: (JSON con el mensaje, código 404).
        """
        return jsonify({"error": str(error)}), 404

    @blueprint_api.errorhandler(ErrorNegocio)
    def responder_error_de_negocio(error):
        """Responde 400 en JSON cuando un dato no cumple las reglas de negocio.

        Args:
            error (ErrorNegocio): la excepción lanzada por los servicios.

        Returns:
            tuple: (JSON con el mensaje, código 400).
        """
        return jsonify({"error": str(error)}), 400

    @blueprint_api.route("/salud")
    def comprobar_salud():
        """Permite a un cliente comprobar que el servidor está encendido.

        Returns:
            Response: JSON {"estado": "ok"}.
        """
        return jsonify({"estado": "ok"})

    @blueprint_api.route("/monitor/actualizar", methods=["POST"])
    def actualizar_monitor():
        """Fuerza un ciclo inmediato de revisión del monitor de alertas.

        Es la versión JSON de POST /monitor/actualizar (que responde con una redirección HTML).

        Returns:
            Response: JSON con el estado actualizado del monitor.
        """
        return jsonify(monitor.ejecutar_ciclo())

    @blueprint_api.route("/resumen")
    def obtener_resumen():
        """Entrega los contadores y las tareas próximas a vencer (pantalla de inicio).

        Returns:
            Response: JSON con pendientes, en_progreso, completadas, vencidas y proximas.
        """
        resumen = tareas.resumen()
        resumen["proximas"] = [tarea_a_diccionario(tarea) for tarea in resumen["proximas"]]
        return jsonify(resumen)

    # ---------- materias ----------
    @blueprint_api.route("/materias", methods=["GET"])
    def listar_materias():
        """Entrega todas las materias.

        Returns:
            Response: JSON con la lista de materias.
        """
        return jsonify([materia.a_dict() for materia in materias.listar()])

    @blueprint_api.route("/materias", methods=["POST"])
    def crear_materia():
        """Crea una materia con los campos del JSON recibido.

        Returns:
            tuple: (JSON de la materia creada, código 201).

        Raises:
            ValidacionError: si algún dato no es válido (se responde 400).
        """
        datos_recibidos = leer_cuerpo_json()
        materia = materias.crear(
            datos_recibidos.get("nombre", ""),
            datos_recibidos.get("creditos", 0),
            datos_recibidos.get("info_tecnica", ""),
            datos_recibidos.get("profesor_nombre", ""),
            datos_recibidos.get("profesor_correo", ""),
        )
        return jsonify(materia.a_dict()), 201

    @blueprint_api.route("/materias/<int:materia_id>", methods=["PUT"])
    def actualizar_materia(materia_id):
        """Modifica una materia existente con los campos del JSON recibido.

        Args:
            materia_id (int): id de la materia, tomado de la dirección.

        Returns:
            Response: JSON de la materia ya modificada.
        """
        datos_recibidos = leer_cuerpo_json()
        materia = materias.actualizar(
            materia_id,
            datos_recibidos.get("nombre", ""),
            datos_recibidos.get("creditos", 0),
            datos_recibidos.get("info_tecnica", ""),
            datos_recibidos.get("profesor_nombre", ""),
            datos_recibidos.get("profesor_correo", ""),
        )
        return jsonify(materia.a_dict())

    @blueprint_api.route("/materias/<int:materia_id>", methods=["DELETE"])
    def eliminar_materia(materia_id):
        """Elimina una materia y todas sus tareas.

        Args:
            materia_id (int): id de la materia a eliminar.

        Returns:
            Response: JSON con la cantidad de tareas eliminadas.
        """
        return jsonify({"tareas_eliminadas": materias.eliminar(materia_id)})

    # ---------- tareas ----------
    @blueprint_api.route("/tareas", methods=["GET"])
    def listar_tareas():
        """Entrega las tareas, con filtros opcionales ?materia=ID y ?estado=ESTADO.

        Returns:
            Response: JSON con la lista de tareas, de la fecha límite más cercana a la más lejana.
        """
        tareas_encontradas = tareas.listar(
            materia_id=request.args.get("materia", type=int),
            estado=request.args.get("estado") or None,
        )
        return jsonify([tarea_a_diccionario(tarea) for tarea in tareas_encontradas])

    @blueprint_api.route("/tareas", methods=["POST"])
    def crear_tarea():
        """Crea una tarea con los campos del JSON recibido.

        Returns:
            tuple: (JSON de la tarea creada, código 201).

        Raises:
            ValidacionError: si algún dato no es válido (se responde 400).
            MateriaNoEncontrada: si la materia no existe (se responde 404).
        """
        datos_recibidos = leer_cuerpo_json()
        tarea = tareas.crear(
            datos_recibidos.get("materia_id"),
            datos_recibidos.get("titulo", ""),
            datos_recibidos.get("fecha_limite", ""),
            datos_recibidos.get("descripcion", ""),
            datos_recibidos.get("estado", "pendiente"),
            datos_recibidos.get("dificultad", "media"),
        )
        return jsonify(tarea_a_diccionario(tarea)), 201

    @blueprint_api.route("/tareas/<int:tarea_id>", methods=["PUT"])
    def actualizar_tarea(tarea_id):
        """Modifica una tarea existente con los campos del JSON recibido.

        Args:
            tarea_id (int): id de la tarea, tomado de la dirección.

        Returns:
            Response: JSON de la tarea ya modificada.
        """
        datos_recibidos = leer_cuerpo_json()
        tarea = tareas.actualizar(
            tarea_id,
            datos_recibidos.get("materia_id"),
            datos_recibidos.get("titulo", ""),
            datos_recibidos.get("fecha_limite", ""),
            datos_recibidos.get("descripcion", ""),
            datos_recibidos.get("estado", "pendiente"),
            datos_recibidos.get("dificultad", "media"),
        )
        return jsonify(tarea_a_diccionario(tarea))

    @blueprint_api.route("/tareas/<int:tarea_id>/estado", methods=["POST"])
    def cambiar_estado_de_tarea(tarea_id):
        """Mueve una tarea al estado indicado en el JSON ({"estado": "..."}).

        Args:
            tarea_id (int): id de la tarea.

        Returns:
            Response: JSON de la tarea con su nuevo estado.
        """
        nuevo_estado = leer_cuerpo_json().get("estado", "")
        return jsonify(tarea_a_diccionario(tareas.cambiar_estado(tarea_id, nuevo_estado)))

    @blueprint_api.route("/tareas/<int:tarea_id>", methods=["DELETE"])
    def eliminar_tarea(tarea_id):
        """Elimina una tarea.

        Args:
            tarea_id (int): id de la tarea a eliminar.

        Returns:
            Response: JSON {"eliminada": true}.
        """
        tareas.eliminar(tarea_id)
        return jsonify({"eliminada": True})

    return blueprint_api
