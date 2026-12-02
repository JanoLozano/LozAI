from abc import ABC, abstractmethod


class Tool(ABC):

    RIESGO_BAJO = "bajo"
    RIESGO_MEDIO = "medio"
    RIESGO_ALTO = "alto"

    nombre = ""
    descripcion = ""
    nivel_riesgo = None

    @abstractmethod
    def ejecutar(self, maquina):
        pass