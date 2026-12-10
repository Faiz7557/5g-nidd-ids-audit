from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.exceptions import HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import appdb, settings
from .routers import actions, ai, audit, check, evidence, meta, models, readiness, replay

_GENERIC = {
    404: ("not_found", "Tidak ditemukan.", "Not found."),
    405: ("method_not_allowed", "Metode tidak diizinkan.", "Method not allowed."),
    422: ("invalid_request", "Permintaan tidak valid.", "Invalid request."),
}


def _err(status: int, code: str, id_: str, en: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": {"id": id_, "en": en}}}, status_code=status)


@asynccontextmanager
async def lifespan(_):
    appdb.init()
    yield


app = FastAPI(title="NIDD Gate API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=list(settings.get().cors_origins),
                   allow_methods=["*"], allow_headers=["*"])
for r in (meta, readiness, evidence, audit, models, ai, replay, actions, check):
    app.include_router(r.router)


@app.middleware("http")
async def _upload_size(request, call_next):
    """Tolak upload besar sebelum Starlette men-spool multipart (02 7). Tanpa Content-Length: save_stream tetap membatasi."""
    if request.method == "POST" and request.url.path == "/check":
        n = request.headers.get("content-length", "")
        mb = app.dependency_overrides.get(settings.get, settings.get)().max_upload_mb
        if n.isdigit() and int(n) > mb * 2**20 + 2**16:  # + ruang header multipart
            return _err(413, "too_large", f"File melebihi {mb} MB.", f"File is larger than {mb} MB.")
    return await call_next(request)


@app.exception_handler(HTTPException)
async def _http(_, exc: HTTPException):
    d = exc.detail
    if isinstance(d, dict) and "code" in d and "message" in d:
        return JSONResponse({"error": d}, status_code=exc.status_code)
    code, id_, en = _GENERIC.get(exc.status_code, ("error", "Terjadi kesalahan.", "Something went wrong."))
    return _err(exc.status_code, code, id_, en)


@app.exception_handler(RequestValidationError)
async def _val(_, exc):
    return _err(422, *_GENERIC[422])
