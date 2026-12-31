# WP-P0-STO-01 Stage 3 evidence

**Package:** WP-P0-STO-01 — Local storage durability and restore verification; S3 read path completed  
**Branch:** `cursor/wp-p0-sto-01-9a0d`  
**Default backend:** `STORAGE_BACKEND=local`  
**Production:** NO_GO

## Tests run

```text
python3 -m pytest -q tests/test_storage_s3.py tests/test_backup_restore.py tests/test_storage_paths.py tests/test_resources.py
13 passed
```

```text
python3 -m pytest -q
171 passed
```

Local file restore drill: `test_local_file_backup_restore_drill` wrote `restore-me`, backed up uploads, deleted the file, restored, and read the original bytes. Restore now resets an existing schema, replaces the upload tree, and leaves files unchanged if the database restore fails. Host `pg_dump`/`psql` fall back to Compose when `DATABASE_URL` points at the `postgres` service hostname.

S3: stubbed boto3 client put/get/delete round trip, plus `GET /resources/{id}/content` for an `s3://` path returning object bytes. Live AWS S3 was not called.

## Not executed

- Production `pg_dump` / restore on `54.174.177.206`
- Live S3 bucket operations
- GitHub Actions before CI-01 is on `main`

## Release recommendation

Keep local storage as the default. Do not enable S3 in production from this package. Owner restore drill on a production-like copy remains an owner-runbook step.
