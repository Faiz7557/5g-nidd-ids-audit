"""Validasi upload (02 7): streaming ber-batas, nama UUID, baca CSV terkontrol."""
import hashlib
import uuid
from pathlib import Path

import pandas as pd
from fastapi import HTTPException, UploadFile

from pipeline.load import F46

CHUNK = 1 << 20


class CheckFailed(Exception):
    def __init__(self, check_id: str, message: dict[str, str]):
        super().__init__(message["en"])
        self.check_id, self.message = check_id, message


def _http(status: int, code: str, id_: str, en: str) -> HTTPException:
    return HTTPException(status, detail={"code": code, "message": {"id": id_, "en": en}})


def save_stream(upload: UploadFile, max_bytes: int, dest_dir: Path) -> tuple[Path, int, str]:
    """Simpan ke <dest_dir>/<uuid>.csv; nama dari pengguna tidak pernah dipakai sebagai path."""
    if not (upload.filename or "").lower().endswith(".csv"):
        raise _http(415, "not_csv", "Hanya file .csv yang diterima.", "Only .csv files are accepted.")
    dest_dir.mkdir(parents=True, exist_ok=True)
    path = dest_dir / f"{uuid.uuid4().hex}.csv"
    h, size = hashlib.sha256(), 0
    try:
        with open(path, "wb") as f:
            while chunk := upload.file.read(CHUNK):
                size += len(chunk)
                if size > max_bytes:
                    raise _http(413, "too_large", f"File melebihi {max_bytes // 2**20} MB.",
                                f"File is larger than {max_bytes // 2**20} MB.")
                h.update(chunk)
                f.write(chunk)
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return path, size, h.hexdigest()


def _fail(id_: str, en: str) -> CheckFailed:
    return CheckFailed("U1", {"id": id_, "en": en})


def read_frame(path: Path, max_rows: int) -> pd.DataFrame:
    """Semua sel dibaca sebagai teks; BOM dan CRLF aman. Pesan galat tidak memuat path server."""
    try:
        df = pd.read_csv(path, dtype=str, nrows=max_rows + 1, encoding="utf-8-sig", engine="c")
    except ValueError:  # ParserError, EmptyDataError, UnicodeDecodeError adalah subkelas ValueError
        raise _fail("File tidak bisa dibaca sebagai CSV UTF-8 dengan pemisah koma.",
                    "The file cannot be read as comma-separated UTF-8 CSV.") from None
    df.columns = [str(c).strip() for c in df.columns]
    if len(df.columns) == 1 and ";" in df.columns[0]:
        raise _fail("Pemisah kolom tampaknya titik koma (;). Simpan ulang dengan pemisah koma (,).",
                    "The column separator looks like a semicolon (;). Save the file again with a comma separator.")
    missing = [c for c in F46 if c not in df.columns]
    if missing:
        raise _fail(f"{len(missing)} dari 46 kolom fitur tidak ada, mis. {', '.join(missing[:3])}.",
                    f"{len(missing)} of the 46 feature columns are missing, e.g. {', '.join(missing[:3])}.")
    if len(df) > max_rows:
        raise _fail(f"File punya lebih dari {max_rows} baris.", f"The file has more than {max_rows} rows.")
    if df.empty:
        raise _fail("File tidak punya baris data.", "The file has no data rows.")
    return df
