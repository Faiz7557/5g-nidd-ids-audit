"""Upload dan cek data (05 4.6)."""
import hashlib
import json
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi import Path as PathParam
from fastapi.responses import FileResponse

from .. import appdb, db, ratelimit, settings
from ..schemas import CheckCreated, CheckStatus
from ..upload import jobs, validate

router = APIRouter()
SAMPLES = settings.DASH / "artifacts" / "samples"


def _err(status: int, code: str, id_: str, en: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": {"id": id_, "en": en}})


def _guard(request: Request, model_id: str, s: settings.Settings) -> str:
    """Rate limit per IP, validasi model_id terhadap registri; kembalikan ip_hash (IP mentah tidak disimpan)."""
    ip = request.client.host if request.client else "-"
    ratelimit.hit("upload", ip, s.rate_upload)
    if db.ro().execute("select 1 from model_registry where id=?", (model_id,)).fetchone() is None:
        raise _err(422, "bad_model", "Model tidak dikenal.", "Unknown model.")
    return hashlib.sha256(f"{ip}{time.strftime('%Y-%m-%d', time.gmtime())}".encode()).hexdigest()


def _create(filename: str, size: int, sha: str | None, model_id: str, is_sample: bool, ip_hash: str) -> str:
    uid = str(uuid.uuid4())
    c = appdb.conn()
    try:
        c.execute("insert into uploads(id,filename,size_bytes,sha256,model_id,is_sample,status,step,ip_hash,created_at) "
                  "values (?,?,?,?,?,?,'queued','received',?,strftime('%Y-%m-%dT%H:%M:%SZ','now'))",
                  (uid, filename[:120], size, sha, model_id, int(is_sample), ip_hash))
        c.commit()
    finally:
        c.close()
    return uid


@router.post("/check", status_code=202, response_model=CheckCreated)
def check(request: Request, file: UploadFile = File(...), model_id: str = Form(...),
          s: settings.Settings = Depends(settings.get)):
    ip_hash = _guard(request, model_id, s)
    path, size, sha = validate.save_stream(file, s.max_upload_mb * 2**20, Path(s.upload_dir))
    name = (file.filename or "upload.csv").replace("\\", "/").rsplit("/", 1)[-1]  # hanya untuk tampilan
    uid = _create(name, size, sha, model_id, False, ip_hash)
    jobs.submit(uid, path, model_id, False)
    return CheckCreated(id=uid)


@router.post("/check/sample/{bs}", status_code=202, response_model=CheckCreated)
def check_sample(request: Request, bs: int = PathParam(ge=1, le=2), model_id: str = "",
                 s: settings.Settings = Depends(settings.get)):
    ip_hash = _guard(request, model_id, s)
    path = SAMPLES / f"sample_bs{bs}.csv"
    uid = _create(path.name, path.stat().st_size, None, model_id, True, ip_hash)
    jobs.submit(uid, path, model_id, True)
    return CheckCreated(id=uid)


@router.get("/check/{id}", response_model=CheckStatus)
def check_status(id: str):
    c = appdb.conn()
    try:
        r = c.execute("select * from uploads where id=?", (id,)).fetchone()
    finally:
        c.close()
    if r is None:
        raise _err(404, "check_not_found", "Cek tidak ditemukan.", "Check not found.")
    return CheckStatus(id=r["id"], status=r["status"], step=r["step"], filename=r["filename"], rows=r["rows"],
                       model_id=r["model_id"], error=r["error"] and json.loads(r["error"]),
                       report=r["report"] and json.loads(r["report"]))


@router.get("/samples/{bs}.csv")
def sample_csv(bs: int = PathParam(ge=1, le=2)):
    return FileResponse(SAMPLES / f"sample_bs{bs}.csv", media_type="text/csv", filename=f"sample_bs{bs}.csv")
