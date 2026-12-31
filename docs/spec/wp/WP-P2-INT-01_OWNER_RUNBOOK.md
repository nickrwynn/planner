# WP-P2-INT-01 owner runbook

No production deploy is performed here.

When releasing: back up the DB, deploy, `alembic upgrade head` through `0027`. Rollback: previous image + `alembic downgrade 0026` if graph data need not be kept.
