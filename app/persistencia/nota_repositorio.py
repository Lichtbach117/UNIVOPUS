"""Repositorio de notas: guarda y lee las notas académicas en un archivo JSON."""
import json
from pathlib import Path
import threading

from app.Componentes.Nota import Nota
from app.errores import ErrorPersistencia
from app.persistencia.base_datos import DIRECTORIO_DATOS


class NotaRepositorio:
    """Acceso a datos CRUD de notas en JSON con Lock y escritura atómica."""

    def __init__(self, ruta: str | Path | None = None):
        self._ruta = Path(ruta) if ruta else DIRECTORIO_DATOS / "notas.json"
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        self._candado = threading.Lock()

    def _leer(self) -> list[dict]:
        if not self._ruta.exists():
            return []
        try:
            with open(self._ruta, "r", encoding="utf-8") as archivo:
                return json.load(archivo)
        except json.JSONDecodeError as error:
            raise ErrorPersistencia(f"El archivo {self._ruta.name} está dañado.") from error

    def _escribir(self, datos: list[dict]) -> None:
        temporal = self._ruta.with_suffix(".tmp")
        with open(temporal, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False, indent=4)
        temporal.replace(self._ruta)

    def listar(self) -> list[Nota]:
        with self._candado:
            return [Nota.desde_dict(item) for item in self._leer()]

    def obtener(self, nota_id: int) -> Nota | None:
        for nota in self.listar():
            if nota.id == nota_id:
                return nota
        return None

    def crear(self, nota: Nota) -> Nota:
        with self._candado:
            datos = self._leer()
            nota.id = max((item["id"] for item in datos), default=0) + 1
            datos.append(nota.a_dict())
            self._escribir(datos)
        return nota

    def actualizar(self, nota: Nota) -> Nota:
        with self._candado:
            datos = self._leer()
            for indice, existente in enumerate(datos):
                if existente["id"] == nota.id:
                    datos[indice] = nota.a_dict()
                    break
            self._escribir(datos)
        return nota

    def eliminar(self, nota_id: int) -> bool:
        with self._candado:
            datos = self._leer()
            restantes = [item for item in datos if item["id"] != nota_id]
            if len(restantes) == len(datos):
                return False
            self._escribir(restantes)
            return True

    def desvincular_materias_invalidas(self, ids_validos: set[int]) -> int:
        """Deja como generales (materia_id=None) las notas cuya materia ya no existe."""
        with self._candado:
            datos = self._leer()
            cambios = 0
            for item in datos:
                if item.get("materia_id") is not None and item["materia_id"] not in ids_validos:
                    item["materia_id"] = None
                    cambios += 1
            if cambios:
                self._escribir(datos)
            return cambios