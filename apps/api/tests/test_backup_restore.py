from __future__ import annotations

import os
import subprocess
from pathlib import Path


def _repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "scripts" / "backup-local.sh").is_file():
            return parent
    raise AssertionError("repository root not found")


def test_local_file_backup_restore_drill(tmp_path):
    root = _repo_root()
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    sample = uploads / "course" / "notes.txt"
    sample.parent.mkdir()
    sample.write_bytes(b"restore-me")
    backup_dir = tmp_path / "backup"
    env = os.environ.copy()
    env["STORAGE_ROOT_HOST"] = str(uploads)
    env["BACKUP_FILES_ONLY"] = "1"
    env.pop("DATABASE_URL", None)

    backup = subprocess.run(
        ["bash", str(root / "scripts" / "backup-local.sh"), str(backup_dir)],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    assert "BACKUP_OK" in backup.stdout
    sample.unlink()
    assert not sample.exists()

    restore = subprocess.run(
        ["bash", str(root / "scripts" / "restore-local.sh"), str(backup_dir)],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    assert "RESTORE_OK" in restore.stdout
    assert sample.read_bytes() == b"restore-me"


def test_default_storage_backend_remains_local():
    env_example = (_repo_root() / "env.example").read_text(encoding="utf-8")
    assert "STORAGE_BACKEND=local" in env_example
