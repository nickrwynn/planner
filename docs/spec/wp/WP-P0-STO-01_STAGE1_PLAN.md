# WP-P0-STO-01 Stage 1 plan

**Status:** Stage 2 implementation in this PR, stacked on `WP-P0-OPS-02`.  
**Depends:** `WP-P0-CI-01`  
**Requirements:** SF-OPS-001  
**Owner decision:** OD-09 — local storage for private beta after a DB+file restore drill. Do not enable incomplete S3.

Default `STORAGE_BACKEND` remains `local`. S3 is completed so enabling it later is not a 501 trap, and production still defaults to local disk.

## 1. Scope

- Add `boto3` to API requirements.
- Implement S3 `get_bytes` and stream `GET /resources/{id}/content` for `s3://` paths.
- Let indexing materialize S3 objects to a temp file.
- Add local backup and restore scripts for database dump + upload files.
- Run a local restore drill against synthetic files and record evidence.
- Keep S3 disabled by default.

## 2. File allowlist

- `docs/spec/wp/WP-P0-STO-01_STAGE1_PLAN.md`
- `docs/spec/wp/WP-P0-STO-01_STAGE3_EVIDENCE.md`
- `docs/spec/wp/WP-P0-STO-01_OWNER_RUNBOOK.md`
- `apps/api/requirements.txt`
- `apps/api/app/services/storage/base.py`
- `apps/api/app/services/storage/local_fs.py`
- `apps/api/app/services/storage/s3.py`
- `apps/api/app/services/storage/__init__.py`
- `apps/api/app/api/routes/resources.py`
- `apps/api/app/indexing/pipeline.py`
- `apps/api/tests/test_storage_paths.py`
- `apps/api/tests/test_storage_s3.py`
- `apps/api/tests/test_backup_restore.py`
- `scripts/backup-local.sh`
- `scripts/restore-local.sh`
- `env.example`

## 3. Tests

| ID | Case | Expected |
| --- | --- | --- |
| T-STO-010 | local get_bytes | returns stored bytes |
| T-STO-011 | S3 put/get/delete with stub client | round trip |
| T-STO-012 | content route no longer 501s solely because path is s3 | uses storage get |
| T-STO-013 | backup then restore files | restored bytes match |
| T-STO-014 | default backend remains local | env.example |

## 4. Rollback

Revert this package. Local files and DB are unchanged. S3 remains unused.
