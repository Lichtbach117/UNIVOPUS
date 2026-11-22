import json
import os


class Materia:
    RUTA_MATERIA = os.path.join("app", "Base_datos")
    RUTA_COMPLETA = os.path.join(RUTA_MATERIA, "materia.json")

    def __init__(self, nombre):
        self.nombre = nombre

    @staticmethod
    def añadir_materia(nombre: str):
        """Añade una materia guardándola en un archivo JSON."""
        if not nombre or not nombre.strip():
            raise ValueError("El nombre de la materia no puede estar vacío.")

        os.makedirs(Materia.RUTA_MATERIA, exist_ok=True)

        nueva_materia = {"nombre": nombre.strip()}

        materias = []
        if os.path.exists(Materia.RUTA_COMPLETA):
            try:
                with open(Materia.RUTA_COMPLETA, "r", encoding="utf-8") as f:
                    materias = json.load(f)
            except json.JSONDecodeError:
                materias = []

        materias.append(nueva_materia)

        with open(Materia.RUTA_COMPLETA, "w", encoding="utf-8") as f:
            json.dump(materias, f, ensure_ascii=False, indent=4)

        return nueva_materia

    @staticmethod
    def leer_materia():
        """Retorna la lista de materias almacenadas en el archivo JSON."""
        if os.path.exists(Materia.RUTA_COMPLETA):
            try:
                with open(Materia.RUTA_COMPLETA, "r", encoding="utf-8") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return []
        return []