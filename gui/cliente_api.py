"""Cliente HTTP: es la única parte de la ventana de Tkinter que habla con el servidor."""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from gui.constantes import DIRECCION_POR_DEFECTO


class ErrorAPI(Exception):
    """Se lanza cuando el servidor no responde o responde con un error; el mensaje se puede mostrar."""


class ClienteAPI:
    """Hace las peticiones a la API JSON de Univopus (rutas /api/...) y descarga las exportaciones.

    Solo usa la biblioteca estándar de Python, así que no agrega dependencias.
    """

    def __init__(self, direccion_base: str = DIRECCION_POR_DEFECTO, segundos_de_espera: float = 3):
        """Guarda la dirección del servidor.

        Args:
            direccion_base (str): dirección donde corre el servidor Flask.
            segundos_de_espera (float): segundos que se espera una respuesta antes de rendirse.
        """
        self._direccion_base = direccion_base.rstrip("/")
        self._segundos_de_espera = segundos_de_espera

    def _abrir(self, metodo: str, ruta: str, datos_a_enviar: dict | None = None):
        """Envía una petición HTTP y devuelve el cuerpo y las cabeceras de la respuesta.

        Args:
            metodo (str): GET, POST, PUT o DELETE.
            ruta (str): ruta del servidor, por ejemplo "/api/tareas".
            datos_a_enviar (dict | None): cuerpo JSON a enviar (para POST y PUT).

        Returns:
            tuple: (bytes del cuerpo, cabeceras de la respuesta).

        Raises:
            ErrorAPI: si no se puede conectar o el servidor responde con un código de error;
                en ese caso el mensaje es el que envió el servidor (por ejemplo, la validación).
        """
        cuerpo_de_la_peticion = None
        if datos_a_enviar is not None:
            cuerpo_de_la_peticion = json.dumps(datos_a_enviar).encode("utf-8")
        peticion = urllib.request.Request(
            self._direccion_base + ruta,
            data=cuerpo_de_la_peticion,
            method=metodo,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(peticion, timeout=self._segundos_de_espera) as respuesta:
                return respuesta.read(), respuesta.headers
        except urllib.error.HTTPError as error:
            try:
                mensaje_del_servidor = json.loads(error.read().decode("utf-8")).get("error")
            except (ValueError, AttributeError):
                mensaje_del_servidor = None
            raise ErrorAPI(
                mensaje_del_servidor or f"El backend respondió con el error {error.code}."            ) from error
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            raise ErrorAPI("No se pudo conectar con el backend. ¿Está corriendo?") from error

    def _pedir(self, metodo: str, ruta: str, datos_a_enviar: dict | None = None):
        """Envía una petición y devuelve el JSON de la respuesta ya convertido a Python.

        Args:
            metodo (str): GET, POST, PUT o DELETE.
            ruta (str): ruta de la API, por ejemplo "/api/tareas".
            datos_a_enviar (dict | None): cuerpo JSON a enviar (para POST y PUT).

        Returns:
            list | dict: el contenido JSON que respondió el servidor.

        Raises:
            ErrorAPI: si no se puede conectar, el servidor responde con error o la respuesta
                no es un JSON válido.
        """
        cuerpo_de_la_respuesta, _cabeceras = self._abrir(metodo, ruta, datos_a_enviar)
        try:
            return json.loads(cuerpo_de_la_respuesta.decode("utf-8") or "null")
        except ValueError as error:
            raise ErrorAPI("El backend respondió algo que no es JSON.") from error

    def comprobar_salud(self) -> bool:
        """Comprueba que el servidor responde.

        Returns:
            bool: True si respondió bien.

        Raises:
            ErrorAPI: si no se puede conectar.
        """
        return self._pedir("GET", "/api/salud").get("estado") == "ok"

    def obtener_resumen(self) -> dict:
        """Pide los contadores y las tareas próximas a vencer.

        Returns:
            dict: pendientes, en_progreso, completadas, vencidas y proximas.
        """
        return self._pedir("GET", "/api/resumen")

    def obtener_alertas(self) -> dict:
        """Pide el último reporte del monitor concurrente (GET /api/alertas).

        Returns:
            dict: estado del monitor (activo, ciclos_ejecutados, ultima_revision, alertas...).
        """
        return self._pedir("GET", "/api/alertas")

    def revisar_monitor(self) -> dict:
        """Fuerza un ciclo inmediato de revisión del monitor.

        Returns:
            dict: el estado del monitor ya actualizado.
        """
        return self._pedir("POST", "/api/monitor/actualizar", {})

    def listar_materias(self) -> list[dict]:
        """Pide todas las materias.

        Returns:
            list[dict]: las materias ordenadas por nombre.
        """
        return self._pedir("GET", "/api/materias")

    def crear_materia(self, **campos_de_la_materia) -> dict:
        """Crea una materia.

        Args:
            **campos_de_la_materia: nombre, creditos, info_tecnica, profesor_nombre y profesor_correo.

        Returns:
            dict: la materia creada.

        Raises:
            ErrorAPI: si algún dato no es válido o el nombre ya existe.
        """
        return self._pedir("POST", "/api/materias", campos_de_la_materia)

    def editar_materia(self, materia_id: int, **campos_de_la_materia) -> dict:
        """Modifica una materia existente.

        Args:
            materia_id (int): id de la materia que se modifica.
            **campos_de_la_materia: nombre, creditos, info_tecnica, profesor_nombre y profesor_correo.

        Returns:
            dict: la materia ya modificada.

        Raises:
            ErrorAPI: si algún dato no es válido o el nombre ya lo usa otra materia.
        """
        return self._pedir("PUT", f"/api/materias/{materia_id}", campos_de_la_materia)

    def eliminar_materia(self, materia_id: int) -> dict:
        """Elimina una materia junto con sus tareas.

        Args:
            materia_id (int): id de la materia.

        Returns:
            dict: {"tareas_eliminadas": cantidad}.
        """
        return self._pedir("DELETE", f"/api/materias/{materia_id}")

    def listar_tareas(self, materia_id: int | None = None, estado: str | None = None) -> list[dict]:
        """Pide las tareas, opcionalmente filtradas.

        Args:
            materia_id (int | None): si se indica, solo las de esa materia.
            estado (str | None): si se indica, solo las de ese estado.

        Returns:
            list[dict]: las tareas, de la fecha límite más cercana a la más lejana.
        """
        filtros = {}
        if materia_id is not None:
            filtros["materia"] = materia_id
        if estado:
            filtros["estado"] = estado
        consulta = "?" + urllib.parse.urlencode(filtros) if filtros else ""
        return self._pedir("GET", "/api/tareas" + consulta)

    def crear_tarea(self, **campos_de_la_tarea) -> dict:
        """Crea una tarea.

        Args:
            **campos_de_la_tarea: materia_id, titulo, fecha_limite (AAAA-MM-DD), descripcion,
                estado y dificultad.

        Returns:
            dict: la tarea creada.

        Raises:
            ErrorAPI: si algún dato no es válido o la materia no existe.
        """
        return self._pedir("POST", "/api/tareas", campos_de_la_tarea)

    def editar_tarea(self, tarea_id: int, **campos_de_la_tarea) -> dict:
        """Modifica una tarea existente.

        Args:
            tarea_id (int): id de la tarea que se modifica.
            **campos_de_la_tarea: materia_id, titulo, fecha_limite, descripcion, estado y dificultad.

        Returns:
            dict: la tarea ya modificada.

        Raises:
            ErrorAPI: si algún dato no es válido o la tarea no existe.
        """
        return self._pedir("PUT", f"/api/tareas/{tarea_id}", campos_de_la_tarea)

    def cambiar_estado_de_tarea(self, tarea_id: int, nuevo_estado: str) -> dict:
        """Mueve una tarea a otro estado.

        Args:
            tarea_id (int): id de la tarea.
            nuevo_estado (str): pendiente, en_progreso o completada.

        Returns:
            dict: la tarea con su nuevo estado.
        """
        return self._pedir("POST", f"/api/tareas/{tarea_id}/estado", {"estado": nuevo_estado})

    def eliminar_tarea(self, tarea_id: int) -> dict:
        """Elimina una tarea.

        Args:
            tarea_id (int): id de la tarea.

        Returns:
            dict: {"eliminada": True}.
        """
        return self._pedir("DELETE", f"/api/tareas/{tarea_id}")

    def listar_notas(self, materia_id: int | None = None) -> list[dict]:
        """Pide los apuntes (notas de texto), opcionalmente solo los de una materia.

        Args:
            materia_id (int | None): si se indica, solo los apuntes de esa materia.

        Returns:
            list[dict]: los apuntes.
        """
        ruta = "/api/notas"
        if materia_id is not None:
            ruta += f"?materia={materia_id}"
        return self._pedir("GET", ruta)

    def crear_nota(self, **campos_de_la_nota) -> dict:
        """Crea un apunte.

        Args:
            **campos_de_la_nota: titulo, contenido y materia_id (puede ser None).

        Returns:
            dict: el apunte creado.

        Raises:
            ErrorAPI: si algún dato no es válido.
        """
        return self._pedir("POST", "/api/notas", campos_de_la_nota)

    def editar_nota(self, nota_id: int, **campos_de_la_nota) -> dict:
        """Modifica un apunte existente.

        Args:
            nota_id (int): id del apunte.
            **campos_de_la_nota: titulo, contenido y materia_id (puede ser None).

        Returns:
            dict: el apunte ya modificado.
        """
        return self._pedir("PUT", f"/api/notas/{nota_id}", campos_de_la_nota)

    def eliminar_nota(self, nota_id: int) -> dict:
        """Elimina un apunte.

        Args:
            nota_id (int): id del apunte.

        Returns:
            dict: {"eliminada": True}.
        """
        return self._pedir("DELETE", f"/api/notas/{nota_id}")

    def listar_calificaciones(self) -> list[dict]:
        """Pide, por materia, el resumen de notas y lo que necesita en el parcial final.

        Returns:
            list[dict]: una lista de {"materia": ..., "resumen": ...}.
        """
        return self._pedir("GET", "/api/calificaciones")

    def obtener_calificaciones_de_materia(self, materia_id: int) -> dict:
        """Pide las evaluaciones de una materia y el cálculo del parcial final.

        Args:
            materia_id (int): id de la materia.

        Returns:
            dict: {"materia": ..., "evaluaciones": [...], "resumen": {...}}.
        """
        return self._pedir("GET", f"/api/materias/{materia_id}/calificaciones")

    def crear_evaluacion(self, materia_id: int, **campos_de_la_evaluacion) -> dict:
        """Agrega una evaluación (porcentaje y nota) a una materia.

        Args:
            materia_id (int): id de la materia.
            **campos_de_la_evaluacion: nombre, porcentaje y nota (vacía si aún no se conoce).

        Returns:
            dict: la evaluación creada.

        Raises:
            ErrorAPI: si algún dato no es válido o los porcentajes pasan de 70 %.
        """
        return self._pedir("POST", f"/api/materias/{materia_id}/evaluaciones", campos_de_la_evaluacion)

    def editar_evaluacion(self, evaluacion_id: int, **campos_de_la_evaluacion) -> dict:
        """Modifica el nombre, porcentaje y nota de una evaluación.

        Args:
            evaluacion_id (int): id de la evaluación.
            **campos_de_la_evaluacion: nombre, porcentaje y nota.

        Returns:
            dict: la evaluación ya modificada.
        """
        return self._pedir("PUT", f"/api/evaluaciones/{evaluacion_id}", campos_de_la_evaluacion)

    def eliminar_evaluacion(self, evaluacion_id: int) -> dict:
        """Elimina una evaluación.

        Args:
            evaluacion_id (int): id de la evaluación.

        Returns:
            dict: {"eliminada": True}.
        """
        return self._pedir("DELETE", f"/api/evaluaciones/{evaluacion_id}")

    def descargar_exportacion(self, formato: str) -> tuple[str, bytes]:
        """Descarga una exportación del servidor (GET /descargas/<formato>).

        Args:
            formato (str): "json" para el respaldo completo o "csv" para el reporte de tareas.

        Returns:
            tuple: (nombre de archivo sugerido por el servidor, contenido en bytes).

        Raises:
            ErrorAPI: si no se puede conectar o el servidor no entregó un archivo.
        """
        contenido_del_archivo, cabeceras = self._abrir("GET", f"/descargas/{formato}")
        if "text/html" in cabeceras.get("Content-Type", ""):
            raise ErrorAPI(f"El servidor no pudo generar la exportación en {formato}.")
        coincidencia_del_nombre = re.search(
            r'filename="?([^";]+)"?', cabeceras.get("Content-Disposition", "")
        )
        if coincidencia_del_nombre:
            nombre_del_archivo = coincidencia_del_nombre.group(1)
        else:
            nombre_del_archivo = f"univopus.{formato}"
        return nombre_del_archivo, contenido_del_archivo
