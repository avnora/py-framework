<div align="center" style="margin: 24px 0 72px; padding: 0 0 40px;">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/logo-dark.svg">
    <img alt="Avnora" src=".github/assets/logo-light.svg" height="56">
  </picture>
</div>

<h2>About AvnoraPy</h2>

> **Note:** This repository contains the core code of the AvnoraPy framework. If you want to build an application using AvnoraPy, start with the [Quick Start](#quick-start).

**AvnoraPy is a full-stack Python framework for building ambitious web applications.**

Zero-dependency Python 3.14+ framework following the **AvnoraPHP** architecture pattern: core capabilities live in `core/`, controllers in `app/controllers/`, models in `app/models/`, and routes in `routes/`.

---

## Quick Start

```sh
python avnora.py test
python avnora.py serve
```

## Core Capabilities

- **Router & Middleware:** Named and dynamic routes, global and route middleware, groups, and a clean request/response lifecycle.
- **Database & Models:** SQLite QueryBuilder, base `Model`, `User`, `EmailLog`, and `SystemSetting` models.
- **Migrations:** Versioned SQLite migrations with `migrate()` and `rollback()`.
- **Auth & Security:** Bearer tokens, validation, HMAC signing, security helpers, and standard auth, CORS, CSRF, idempotency, rate-limit, and role middleware.
- **Application Tooling:** Built-in HTTP server, CLI, health checks, scheduler, queue, cache, events, and OpenAPI helpers.

## Project Structure

```text
app/
  controllers/       Application controllers
  middlewares/       Application middleware aliases
  models/            User, EmailLog, SystemSetting
core/                Framework kernel and services
migrations/          Versioned database migrations
routes/              HTTP routes
tests/               Framework and parity tests
```

## Models & Migrations

The initial migration creates the standard `users`, `email_logs`, and `system_settings` tables.

```python
from core.database import Database
from core.migrator import Migrator
from app.models import User

db = Database("storage/db/database.sqlite")
Migrator(db, "migrations").migrate()
users = User.all(db)
```

## License

MIT ? see [LICENSE](LICENSE).
