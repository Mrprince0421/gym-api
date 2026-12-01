import os
import time
import logging
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from .routers import auth, users, workouts, checkins

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("gym-api")

app = FastAPI(title="Gym Management API", version="1.0.0")
INSTANCE_NAME = os.getenv("INSTANCE_NAME", "local")

# 1. Middleware de Logging + Identificação da Réplica (Load Balancing)
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = round((time.time() - start) * 1000, 2)
    response.headers["X-Served-By"] = INSTANCE_NAME
    response.headers["X-Content-Type-Options"] = "nosniff"
    logger.info(f"[{INSTANCE_NAME}] {request.method} {request.url.path} -> {response.status_code} ({duration}ms)")
    return response

# 2. Padronização de Erros (sem expor stack trace)
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": True, "code": exc.status_code, "message": exc.detail}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [f"{err['loc'][-1]}: {err['msg']}" for err in exc.errors()]
    return JSONResponse(
        status_code=422,
        content={"error": True, "code": 422, "message": "Erro de validação dos dados.", "details": details}
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Erro interno não tratado: {repr(exc)}")
    return JSONResponse(
        status_code=500,
        content={"error": True, "code": 500, "message": "Erro interno no servidor."}
    )

app.include_router(auth.router, prefix="/auth", tags=["Auth"])
app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(workouts.router, prefix="/workouts", tags=["Workouts"])
app.include_router(checkins.router, prefix="/checkins", tags=["Check-ins"])

@app.get("/health")
def health():
    return {"status": "ok", "instance": INSTANCE_NAME}