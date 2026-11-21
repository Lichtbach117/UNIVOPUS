
class Validacion:
    def __init__(self, contenido):
        self.contenido = contenido

    def validar_texto(self):
        pass

    def validar_entero(self):
        while True:
            try:
                valor = tipo(input(mensaje).strip())
            except ValueError:
                print("Debe ingresar un número válido.")
                continue
            if valor <= 0:
                print("El valor debe ser mayor que cero.")
                continue
            return valor