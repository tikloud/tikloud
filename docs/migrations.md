# Migration safety

Database migrations run as a release step against a live PostgreSQL database:

```bash
python manage.py migrate --noinput
```

Long locks on large tables can take the application down. Follow these rules.

## Lock timeout

Set a lock timeout so a migration that cannot acquire its lock fails fast
instead of queueing every subsequent query behind it. Add it to the migration
itself:

```python
from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("accounts", "0001_initial")]

    operations = [
        migrations.RunSQL(
            "SET lock_timeout = '5s'",
            reverse_sql=migrations.RunSQL.noop,
        ),
        # ... the actual operation ...
    ]
```

Or set it once at the start of the release job:

```bash
psql "$DATABASE_URL" -c "SET lock_timeout = '5s'"
```

A failed migration leaves the schema untouched; fix the cause and retry rather
than raising the timeout indefinitely.

## Concurrent indexes

`CREATE INDEX` (which `AddIndex` emits) takes a lock that blocks writes. For
existing tables, use `AddIndexConcurrently` from `django.contrib.postgres.operations`:

```python
from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("accounts", "0001_initial")]

    operations = [
        AddIndexConcurrently(
            model_name="user",
            index=models.Index(fields=["email"], name="accounts_user_email_idx"),
        ),
    ]
```

`AddIndexConcurrently` requires `atomic = False`. The same applies to dropping
or renaming indexes concurrently.

## Separate schema and data migrations

Do not combine schema changes with `RunPython` data backfills in one migration.
Split them:

1. Schema migration: add the nullable column/table (fast metadata change).
2. Data migration: backfill in bounded batches with `RunPython`.
3. Schema migration: add `NOT NULL`/constraints once the data is complete.

This keeps each migration short and lets you deploy code that tolerates both
the old and new shape.

## No long transactions in RunPython

`RunPython` runs inside a transaction by default. A backfill over millions of
rows holds locks and bloats the transaction log. Keep transactions short:

- Process in batches (for example 1,000 rows per `bulk_update`).
- Avoid calling external services from migrations.
- Use `atomic = False` only when necessary, and make each batch idempotent.
- Never read/write the whole table in memory at once.

For large backfills, consider a management command run separately from
`migrate`, with the migration only adding the schema.

## Adding non-null columns

Adding a `NOT NULL` column without a default rewrites the table. On PostgreSQL
11+ a constant `db_default` is stored in the catalog and is cheap:

```python
models.BooleanField(default=False, db_default=False)
```

For values that must be computed per row, add the column nullable, backfill,
then add the constraint in a separate migration.

## Verify before production

```bash
python manage.py makemigrations --check --dry-run
python manage.py sqlmigrate accounts 0002
python manage.py migrate --plan
```

Test the migration on a copy of production data, and schedule destructive
changes for a maintenance window.
