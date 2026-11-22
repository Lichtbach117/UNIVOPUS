from app.Componentes.Materia import leer_materia

class Tarea:
    def __init__(self, materia:str, contenido:str):
       self.materia = materia
       self.contenido = contenido

    def añadir_tarea():
        materia = str(input("ingrese la materia que quiere agregar la materia: "))
        materias = []
        materias.append(materia)
        if materias not in leer_materia():
            print("no existe es materia")
        elif materias in leer_materia():
            print ("tarea agregada")