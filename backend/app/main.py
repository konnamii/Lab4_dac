import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .logging_config import setup_logging
from .routers import auth, resources

setup_logging()
logger = logging.getLogger("app")

app = FastAPI(title="Лаб. 4: регистрация и дискреционная модель доступа", version="1.0.0")
app.include_router(auth.router)
app.include_router(resources.router)


@app.get("/api/health", tags=["service"])
def health():
    return {"status": "ok"}


def _field(loc) -> str:
    parts = [str(p) for p in loc if p not in ("body", "query", "path")]
    return ".".join(parts) or "body"


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    # Входные данные (в т.ч. пароль) не логируем и не возвращаем: только поле и текст ошибки.
    errors = []
    for err in exc.errors():
        msg = err.get("msg", "некорректное значение")
        if err.get("type") == "missing":
            msg = "поле обязательно"
        elif msg.startswith("Value error, "):
            msg = msg[len("Value error, "):]
        errors.append({"field": _field(err.get("loc", ())), "message": msg})
    logger.error("validation_failed", extra={"path": request.url.path, "errors": errors})
    message = "; ".join(f"{e['field']}: {e['message']}" for e in errors)
    return JSONResponse(status_code=422, content={"message": message, "errors": errors})


@app.exception_handler(StarletteHTTPException)
async def http_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"message": exc.detail}, headers=exc.headers)


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    logger.error("unhandled_exception", extra={"path": request.url.path}, exc_info=exc)
    return JSONResponse(status_code=500, content={"message": "Внутренняя ошибка сервера"})
