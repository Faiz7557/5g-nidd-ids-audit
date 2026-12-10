"""POST /ai/ask (05 4.7). Fakta dibangun server; klien hanya memilih halaman dan id."""
import hashlib
import json
import threading
import time

from fastapi import APIRouter, Depends, HTTPException, Request

from .. import appdb, ratelimit, settings
from ..ai import client, facts, guard, templates
from ..schemas import AskRequest, AskResponse

router = APIRouter()

_cache: dict[str, tuple[float, str]] = {}  # ponytail: in-memory per proses; tanpa batas ukuran selain TTL 1 jam
_lock = threading.Lock()


def _log(page: str, source: str, reason: str | None, question: str | None, t0: float, info: dict) -> None:
    c = appdb.conn()
    try:
        c.execute("insert into ai_log(page, source, reason, q_hash, q_len, latency_ms, tokens_in, tokens_out, created_at) "
                  "values (?,?,?,?,?,?,?,?,datetime('now'))",
                  (page, source, reason, question and hashlib.sha256(question.encode()).hexdigest()[:16],
                   len(question) if question else None, int((time.monotonic() - t0) * 1000),
                   info.get("tokens_in"), info.get("tokens_out")))
        c.commit()
    finally:
        c.close()


@router.post("/ai/ask", response_model=AskResponse)
def ask(req: AskRequest, request: Request, s: settings.Settings = Depends(settings.get)):
    t0 = time.monotonic()
    ratelimit.hit("ai", request.client.host if request.client else "-", s.rate_ai)
    f = facts.build(req)
    names = facts.keys(f)
    tpl = templates.answer(req.page, f, req.lang)

    def out(answer: str, source: str, reason: str | None, info: dict | None = None):
        _log(req.page, source, reason, req.question, t0, info or {})
        return AskResponse(answer=answer, source=source, reason=reason, facts=names)

    if not s.openai_api_key:
        return out(tpl, "template", "no_key")
    ck = hashlib.sha256(json.dumps(req.model_dump(), sort_keys=True).encode()).hexdigest()
    with _lock:
        hit = _cache.get(ck)
    if hit and time.monotonic() - hit[0] < 3600:
        return out(hit[1], "openai", None)
    try:
        ratelimit.hit("ai_cap", "global", s.openai_hourly_cap)
    except HTTPException:
        return out(tpl, "template", "cap")
    user = f"LANG: {req.lang}\nFACTS: {json.dumps(f, ensure_ascii=False)}\nQUESTION: {req.question or 'Explain this page.'}"
    text, info = client.ask(client.SYSTEM, user)
    if text is None:
        return out(tpl, "template", info.get("reason") or "error", info)
    if not guard.numbers_ok(text, f):
        return out(tpl, "template", "guard", info)
    with _lock:
        _cache[ck] = (time.monotonic(), text)
    return out(text, "openai", None, info)
