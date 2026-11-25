"""Monitor concurrente en segundo plano para detectar tareas vencidas o próximas a vencer."""
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
import threading

from app.persistencia.base_datos import DIRECTORIO_DATOS


class MonitorTareas:
    """Revisa periódicamente las tareas en un hilo demonio y genera alertas en JSON.

    Controla condiciones de carrera con un threading.Lock() para el estado compartido y la
    escritura atómica del archivo de alertas, y usa threading.Event() para detenerse sin
    esperar a que termine el intervalo completo.
    """

    def __init__(
        self,
        materias_servicio,
        tareas_servicio,
        ruta_alertas: str | Path | None = None,
        intervalo: float = 15.0,
        dias_aviso: int = 2,
    ):
        """Configura el monitor de alertas en segundo plano.

        Args:
            materias_servicio (MateriaServicio): servicio de materias para resolver nombres.
            tareas_servicio (TareaServicio): servicio de tareas para consultar entregas activas.
            ruta_alertas (str | Path | None): ruta del archivo JSON de alertas. Si es None se usa data/alertas.json.
            intervalo (float): segundos entre cada revisión automatica en segundo plano.
            dias_aviso (int): cantidad de días antes del vencimiento para marcar una tarea como próxima.
        """
        self._materias = materias_servicio
        self._tareas = tareas_servicio
        self._ruta_alertas = Path(ruta_alertas) if ruta_alertas else DIRECTORIO_DATOS / "alertas.json"
        self._ruta_alertas.parent.mkdir(parents=True, exist_ok=True)
        self._intervalo = intervalo
        self._dias_aviso = dias_aviso

        self._candado = threading.Lock()
        self._detener = threading.Event()
        self._hilo: threading.Thread | None = None
        self._ciclos = 0
        self._estado: dict = {
            "ultima_revision": None,
            "ciclos_ejecutados": 0,
            "hilo": None,
            "total_vencidas": 0,
            "total_proximas": 0,
            "alertas": [],
            "ultimo_error": None,
        }

    @property
    def esta_activo(self) -> bool:
        """Indica si el hilo de monitoreo en segundo plano está corriendo.

        Returns:
            bool: True si el hilo existe y sigue vivo.
        """
        return self._hilo is not None and self._hilo.is_alive()

    def iniciar(self) -> None:
        """Arranca el hilo demonio en segundo plano si aun no está en ejecución."""
        if self.esta_activo:
            return
        self._detener.clear()
        self._hilo = threading.Thread(
            target=self._bucle,
            name="MonitorTareas-BG",
            daemon=True,
        )
        self._hilo.start()

    def detener(self, timeout: float = 2.0) -> None:
        """Solicita el cierre limpio del hilo en segundo plano y espera su finalización.

        Args:
            timeout (float): tiempo maximo en segundos para esperar al hilo.
        """
        self._detener.set()
        if self._hilo is not None and self._hilo.is_alive():
            self._hilo.join(timeout=timeout)

    def _bucle(self) -> None:
        """Ciclo ejecutado por el hilo demonio hasta que se active el evento de detención."""
        while not self._detener.is_set():
            self.ejecutar_ciclo()
            # usamos wait() dado que se despierta de inmediato si se llama a detener(), a diferencia de time.sleep()
            self._detener.wait(self._intervalo)

    def ejecutar_ciclo(self) -> dict:
        """Analiza las tareas activas, actualiza el resumen en memoria y guarda alertas.json.

        Es seguro llamarlo tanto desde el hilo en segundo plano como manualmente desde una
        petición HTTP, ya que la sección crítica está protegida por self._candado.

        Returns:
            dict: copia del estado actualizado del monitor.
        """
        try:
            mapa_materias = self._materias.mapa()
            tareas = self._tareas.listar()
            alertas = []
            vencidas = 0
            proximas = 0

            for tarea in tareas:
                if tarea.esta_completada:
                    continue
                dias = tarea.dias_restantes()
                if dias < 0:
                    nivel = "vencida"
                    vencidas += 1
                elif dias <= self._dias_aviso:
                    nivel = "proxima"
                    proximas += 1
                else:
                    continue

                materia = mapa_materias.get(tarea.materia_id)
                alertas.append({
                    "tarea_id": tarea.id,
                    "titulo": tarea.titulo,
                    "materia": materia.nombre if materia else "(materia no encontrada)",
                    "fecha_limite": tarea.fecha_limite.isoformat(),
                    "dificultad": tarea.dificultad,
                    "nivel": nivel,
                    "plazo": tarea.descripcion_plazo(),
                })

            with self._candado:
                self._ciclos += 1
                self._estado = {
                    "ultima_revision": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "ciclos_ejecutados": self._ciclos,
                    "hilo": threading.current_thread().name,
                    "total_vencidas": vencidas,
                    "total_proximas": proximas,
                    "alertas": alertas,
                    "ultimo_error": None,
                }
                self._escribir_alertas(self._estado)
        except Exception as error:
            with self._candado:
                self._estado["ultimo_error"] = str(error)

        return self.obtener_estado()

    def obtener_estado(self) -> dict:
        """Entrega una copia segura del ultimo estado calculado por el monitor.

        Returns:
            dict: estado actual del monitor, incluyendo si el hilo está activo y su intervalo.
        """
        with self._candado:
            copia = deepcopy(self._estado)
        copia["activo"] = self.esta_activo
        copia["intervalo_segundos"] = self._intervalo
        return copia

    def _escribir_alertas(self, datos: dict) -> None:
        """Guarda el estado de alertas en JSON de forma archivo temporal + reemplazo.

        Args:
            datos (dict): resumen de alertas listo para serializar.
        """
        temporal = self._ruta_alertas.with_suffix(".tmp")
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=4)
        temporal.replace(self._ruta_alertas)