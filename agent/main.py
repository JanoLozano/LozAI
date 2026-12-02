import secrets

from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from diagnostico import obtener_diagnostico


def crear_app(token):

    if len(token) < 32:
        raise RuntimeError("El token del agente no es válido.")

    app = FastAPI(
        title="LozAI Agent",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None
    )

    seguridad = HTTPBearer(auto_error=False)

    def validar_token(
        credenciales: HTTPAuthorizationCredentials = Depends(seguridad)
    ):

        if credenciales is None or not secrets.compare_digest(
            credenciales.credentials.encode("utf-8"),
            token.encode("utf-8")
        ):
            raise HTTPException(
                status_code=401,
                detail="Acceso no autorizado.",
                headers={"WWW-Authenticate": "Bearer"}
            )

    @app.get("/estado", dependencies=[Depends(validar_token)])
    def estado():

        return {
            "servicio": "LozAI Agent",
            "version": "1.0.0",
            "estado": "activo"
        }

    @app.get("/diagnostico", dependencies=[Depends(validar_token)])
    def diagnostico():

        return obtener_diagnostico()

    return app