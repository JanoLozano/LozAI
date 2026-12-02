import threading
import uvicorn
from main import crear_app

class ServidorAgent:

    def __init__(self):

        self.servidor = None
        self.hilo = None
        self.error = None

    def iniciar(self, configuracion):

        if self.hilo and self.hilo.is_alive():
            return

        self.error = None

        app = crear_app(configuracion["token"])

        config = uvicorn.Config(
            app=app,
            host=configuracion["ip"],
            port=configuracion["puerto"],
            ssl_certfile=str(configuracion["certificado"]),
            ssl_keyfile=str(configuracion["clave"]),
            log_config=None,
            access_log=False,
            timeout_graceful_shutdown=5
        )

        self.servidor = uvicorn.Server(config)

        self.hilo = threading.Thread(
            target=self.ejecutar,
            daemon=True
        )

        self.hilo.start()

    def ejecutar(self):

        try:
            self.servidor.run()

        except SystemExit:
            self.error = "No se pudo iniciar el servidor."

        except Exception as error:
            self.error = str(error)

    def detener(self):

        if self.servidor:
            self.servidor.should_exit = True

    def obtener_estado(self):

        if self.error:
            return "Error"

        if self.hilo and self.hilo.is_alive():

            if self.servidor.should_exit:
                return "Deteniendo"

            if self.servidor.started:
                return "Activo"

            return "Iniciando"

        return "Detenido"