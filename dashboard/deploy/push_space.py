"""Susun konteks Space lalu unggah. Token dari env HF_TOKEN, tidak pernah dicetak.

  python -m deploy.push_space --space <owner>/nidd-gate-api [--dry-run]
"""
import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

DASH = Path(__file__).resolve().parents[1]
SKIP = shutil.ignore_patterns("Dockerfile", "__pycache__", "*.pyc", ".env", ".env.*", "tests", "*.db-*", "app.db", ".pytest_cache")


def build_context(dst: Path) -> None:
    shutil.copytree(DASH / "api", dst / "api", ignore=SKIP)
    (dst / "pipeline").mkdir()
    for f in ("__init__.py", "load.py"):
        shutil.copy2(DASH / "pipeline" / f, dst / "pipeline" / f)
    shutil.copytree(DASH / "artifacts", dst / "artifacts", ignore=SKIP)
    shutil.copy2(DASH / "requirements.txt", dst / "requirements.txt")
    shutil.copy2(DASH / "api" / "Dockerfile", dst / "Dockerfile")  # SKIP drops api/Dockerfile; the root copy is used
    shutil.copy2(Path(__file__).with_name("space_README.md"), dst / "README.md")


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--space", required=True, help="<owner>/<name>")
    p.add_argument("--dry-run", action="store_true", help="list files, do not upload")
    a = p.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        ctx = Path(tmp)
        build_context(ctx)
        files = sorted(f.relative_to(ctx).as_posix() for f in ctx.rglob("*") if f.is_file())
        if a.dry_run:
            print(f"[dry-run] {a.space}: {len(files)} files")
            print("\n".join(files))
            return 0
        token = os.environ.get("HF_TOKEN")
        if not token:
            print("HF_TOKEN is not set.", file=sys.stderr)
            return 1
        from huggingface_hub import HfApi

        api = HfApi(token=token)
        api.create_repo(a.space, repo_type="space", space_sdk="docker", exist_ok=True)
        api.upload_folder(folder_path=str(ctx), repo_id=a.space, repo_type="space")
        print(f"Uploaded {len(files)} files to https://huggingface.co/spaces/{a.space}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
