import logging
import httpx

from google.genai import errors

from sistema.src.tool_executor import (
    ToolExecutor,
    AutorizacionRequerida
)

from sistema.src.autorizacion_service import AutorizacionService
from sistema.src.providers.gemini_provider import GeminiProvider
from sistema.src.providers.ollama_provider import OllamaProvider

logger = logging.getLogger(__name__)

class LozAIService:

    def __init__(self):

        self.tool_executor = ToolExecutor()
        self.ollama_provider = OllamaProvider()

        self.ultimo_proveedor = None
        self.autorizacion_pendiente = None

    def responder(
        self,
        maquina,
        mensaje,
        historial=None,
        sesion_id=None,
        tecnico_id=None
    ):

        self.ultimo_proveedor = None
        self.autorizacion_pendiente = None

        self.tool_executor.ejecuciones_realizadas = 0
        self.tool_executor.solicitar_autorizacion = None

        if sesion_id is not None and tecnico_id is not None:

            servicio = AutorizacionService(
                executor=self.tool_executor
            )

            def solicitar(nombre_herramienta):

                return servicio.solicitar(
                    sesion_id=sesion_id,
                    maquina_id=maquina.id,
                    tecnico_id=tecnico_id,
                    nombre_herramienta=nombre_herramienta
                )

            self.tool_executor.solicitar_autorizacion = solicitar

        try:

            return self._responder(
                maquina,
                mensaje,
                historial
            )

        except AutorizacionRequerida as error:

            self.autorizacion_pendiente = error.autorizacion

            return (
                f"La operación '{error.autorizacion.herramienta}' "
                f"tiene un nivel de riesgo "
                f"{error.autorizacion.nivel_riesgo} y requiere "
                "tu autorización antes de ejecutarse."
            )

        finally:

            self.tool_executor.solicitar_autorizacion = None

    def _responder(self, maquina, mensaje, historial=None):

        try:

            gemini = GeminiProvider()

            self.ultimo_proveedor = "Gemini"

            respuesta = gemini.responder(
                maquina=maquina,
                mensaje=mensaje,
                tool_executor=self.tool_executor,
                historial=historial
            )

            logger.info(
                "LozAI respondió mediante Gemini."
            )

            return respuesta

        except (
            errors.APIError,
            httpx.RequestError,
            TimeoutError,
            ConnectionError,
            ValueError
        ) as error:

            if self.tool_executor.ejecuciones_realizadas > 0:

                logger.error(
                    "Gemini falló después de ejecutar una herramienta. "
                    "Se cancela el respaldo para evitar repetir operaciones."
                )

                raise RuntimeError(
                    "La consulta falló después de ejecutar una herramienta."
                ) from error

            logger.warning(
                "Gemini falló. Activando Qwen: %s",
                error
            )

            self.ultimo_proveedor = "Qwen3:14b"

            respuesta = self._responder_con_qwen(
                maquina,
                mensaje,
                historial
            )

            if not respuesta or not respuesta.strip():

                raise ValueError(
                    "Qwen devolvió una respuesta vacía."
                )

            logger.info(
                "LozAI respondió mediante Qwen3:14b."
            )

            return respuesta

    def _responder_con_qwen(
        self,
        maquina,
        mensaje,
        historial=None
    ):

        respuesta_modelo = self.ollama_provider.responder(
            maquina=maquina,
            mensaje=mensaje,
            tool_executor=self.tool_executor,
            historial=historial
        )

        message = respuesta_modelo["message"]
        messages = respuesta_modelo["messages"]
        tools = respuesta_modelo["tools"]

        herramientas_ejecutadas = set()

        for _ in range(2):

            tool_calls = message.get("tool_calls") or []

            if not tool_calls:

                return message.get("content", "").strip()

            resultados = []

            for tool_call in tool_calls:

                nombre_tool = tool_call["function"]["name"]

                if nombre_tool in herramientas_ejecutadas:

                    resultado = (
                        "La herramienta ya fue ejecutada."
                    )

                else:

                    resultado = self.tool_executor.ejecutar(
                        nombre_tool,
                        maquina
                    )

                    herramientas_ejecutadas.add(nombre_tool)

                resultados.append(
                    (nombre_tool, resultado)
                )

            message = self.ollama_provider.continuar_con_tool(
                messages=messages,
                tools=tools,
                resultados=resultados
            )

        if message.get("tool_calls"):

            raise ValueError(
                "Qwen superó el límite de llamadas a herramientas."
            )

        return message.get("content", "").strip()