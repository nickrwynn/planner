from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest


def _repo_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "scripts" / "backup-local.sh").is_file():
            return parent
    pytest.skip(
        "repository files are not mounted in the API container",
        allow_module_level=True,
    )


_repo_root()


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


def test_restore_replaces_upload_tree_and_keeps_files_until_success(tmp_path):
    root = _repo_root()
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    kept = uploads / "course" / "notes.txt"
    kept.parent.mkdir()
    kept.write_bytes(b"restore-me")
    backup_dir = tmp_path / "backup"
    env = os.environ.copy()
    env["STORAGE_ROOT_HOST"] = str(uploads)
    env["BACKUP_FILES_ONLY"] = "1"
    env.pop("DATABASE_URL", None)

    subprocess.run(
        ["bash", str(root / "scripts" / "backup-local.sh"), str(backup_dir)],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    extra = uploads / "course" / "later.txt"
    extra.write_bytes(b"should-disappear")
    kept.write_bytes(b"changed")

    restore = subprocess.run(
        ["bash", str(root / "scripts" / "restore-local.sh"), str(backup_dir)],
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )
    assert "RESTORE_OK" in restore.stdout
    assert kept.read_bytes() == b"restore-me"
    assert not extra.exists()


def test_backup_restore_scripts_reset_schema_and_avoid_compose_hostname():
    root = _repo_root()
    backup = (root / "scripts" / "backup-local.sh").read_text(encoding="utf-8")
    restore = (root / "scripts" / "restore-local.sh").read_text(encoding="utf-8")
    assert "compose_db_host" in backup
    assert "compose_db_host" in restore
    assert "DROP SCHEMA IF EXISTS public CASCADE" in restore
    assert restore.index("database restore failed") < restore.index('replace_uploads "$STAGING"')
    assert "tar -C \"$UPLOADS\"" not in restore
    assert "PGPASSWORD=" in backup
    assert "PGPASSWORD=" in restore
    assert "restore-prev" in restore
    assert "host backups" in backup
    assert "host restores" in restore
    assert "db_role_from_url" in restore


def test_default_storage_backend_remains_local():
    env_example = (_repo_root() / "env.example").read_text(encoding="utf-8")
    assert "STORAGE_BACKEND=local" in env_example
