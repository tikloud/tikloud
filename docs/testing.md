# Testing

The suite runs on pytest with pytest-django, pytest-xdist, pytest-cov, `responses`,
and factory_boy. Tests never contact a real Keystone or OpenStack service.

## Layout

- `accounts/tests/` — authentication backend, Keystone client, login views,
  session middleware, admin access, factories, and the seed command.
- `ops/tests.py` — health and readiness probes.
- `pages/tests.py` — public pages.
- `accounts/tests/support.py` — shared Keystone token bodies and `responses`
  helpers.
- `accounts/tests/factories.py` — test-only factory_boy factories. They are not
  imported by the application and are not part of a deployment.

## Factories

`UserFactory` creates a Keystone-shaped local user:

- always sets an unusable password, even if `password=` is passed;
- defaults `domain_id="default"` and `domain_name=settings.KEYSTONE_USER_DOMAIN`;
- supports `is_staff`, `is_superuser`, `is_active`, `id`, and any other model
  field override.

```python
from accounts.tests.factories import GroupFactory, UserFactory

user = UserFactory(is_staff=True)
group = GroupFactory(name="operators")
```

Use factories for new tests when the exact identity shape is incidental. Keep
hand-built records where a test intentionally exercises raw manager behaviour.

## Demo seed data

```bash
make seed-demo
```

`python manage.py seed_demo` is a development convenience only. It is
idempotent and creates:

- the local groups implied by `KEYSTONE_ROLE_MAP`, `KEYSTONE_STAFF_ROLES`, and
  `KEYSTONE_SUPERUSER_ROLES`, plus the default `admin` and `member` roles;
- the `admin` and `member` demo users with the same deterministic UUIDs as
  `scripts/fake_keystone.py`
  (`uuid.uuid5(uuid.NAMESPACE_DNS, f"tikloud-fake-user:{username}")`).

A fake-Keystone login therefore updates the seeded rows instead of creating
duplicates. Staff and superuser flags follow the same role configuration as the
authentication backend. The command refuses to run when
`DJANGO_SETTINGS_MODULE` points at production, and it is never invoked
automatically by a migration, startup hook, or deployment step.

## Serial and parallel runs

```bash
make test       # pytest, serial: the authoritative local result
make test-fast  # pytest -n auto: fast local loop
make coverage   # pytest plus JSON report and per-app floor checks
```

CI runs the parallel suite (`pytest -n auto`) with JUnit, XML, JSON, and HTML
reports, then runs `scripts/check_coverage.py`. The serial target remains
available for debugging ordering-sensitive behaviour and for exact parity with
a single-worker run.

pytest-xdist starts one worker per CPU and each worker creates its own
PostgreSQL test database. The databases are dropped afterwards, but parallel
runs need more connections and disk than serial ones; use `pytest -n 2` to bound
the worker count.

## Coverage

`pyproject.toml` enforces a global floor of 92% and omits migrations, tests, and
configuration. `scripts/check_coverage.py` reads the coverage.py JSON report and
enforces stronger per-package line floors so a well-covered small app cannot
mask a poorly covered one:

| Package | Floor |
| --- | --- |
| `accounts` | 90% |
| `ops` | 95% |
| `pages` | 95% |

`make coverage` writes `reports/coverage.json`, prints the per-package summary,
and exits non-zero with the offending package, actual percentage, and floor when
a check fails. CI uploads `reports/junit.xml`, `reports/coverage.xml`,
`reports/coverage.json`, and `reports/htmlcov/` as the `test-reports` artifact.
