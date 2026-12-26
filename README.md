# Karvonboshi — Django logistika platformasi

**Status: In Development — logistics MVP; not a verified production service.**

A Django application for freight and vehicle listings, company membership, deterministic matching, deal-state transitions, private verification documents, and audit records. The repository includes authentication and permission checks, API endpoints, background-task configuration, and test code.

**Stack:** Python, Django, Django REST Framework, SQLite for local development, PostgreSQL/PostGIS configuration, Django Channels, Celery, Redis, and Tailwind CSS.

**Local prerequisites:** Python compatible with `requirements/development.txt`. Create and activate a virtual environment before the existing setup commands below: `python -m venv .venv`, then `.venv\Scripts\Activate.ps1` on PowerShell or `source .venv/bin/activate` on Linux/macOS. Local settings default to SQLite and an in-memory cache/channel layer. Email is printed to the console. Background delivery and production services need the separate setup in [OPERATIONS.md](OPERATIONS.md); starting `runserver` alone does not start Celery or provide the production WebSocket stack.

**Checks available to contributors:**

```sh
python manage.py check
python manage.py test tests
python manage.py makemigrations --check --dry-run
python -m ruff check .
```

Some integration tests require PostgreSQL or Redis. A local SQLite run does not establish production concurrency, provider delivery, or deployment readiness. See [PRODUCTION_READINESS.md](PRODUCTION_READINESS.md) and [OPERATIONS.md](OPERATIONS.md) for the existing limitations.

**Contributing:** Describe the affected tenant, permission, or deal workflow in an issue. Keep changes focused and add tests for modified access rules and state transitions. Use synthetic data, and never commit `.env`, local databases, uploaded verification documents, or credentials.

## O‘zbekcha loyiha qo‘llanmasi

Django source of truth bilan qurilgan Uzbek-first logistika MVP: customer-only ro'yxatdan o'tish, tenant kompaniyalar, yuk/transport marketplace, deterministic matching, deal lifecycle, haydovchi kabineti, private verifikatsiya hujjatlari va audit izi.

## Ishga tushirish

Production konfiguratsiya, yangi auth API va joriy tekshiruvlar: [OPERATIONS.md](OPERATIONS.md).
Yangi to‘q UI, 3D sahna va dizayn tekshiruvlari: [UI_EXPERIENCE.md](UI_EXPERIENCE.md).

```powershell
Copy-Item .env.example .env
python -m pip install -r requirements/development.txt
python manage.py migrate
python manage.py runserver
```

Production uchun `.env.production.example` va `docker-compose.prod.yml` ishlatiladi. Caddy avtomatik TLS oladi; ishga tushirish tartibi va migration buyruqlari [OPERATIONS.md](OPERATIONS.md) da. Eski `docker-compose.yml` production uchun tavsiya etilmaydi.

## Xavfsizlik chegaralari

- Public signup faqat `customer`; `driver` moderation/verification orqali, staff esa invite orqali yaratiladi.
- Deal va avtopark statuslari service layer transitionlari orqali cheklanadi va `AuditLog`ga yoziladi.
- Public signup faqat email tasdiqlangandan keyin marketplace, deal, chat va hujjat amallarini bajaradi. Email va staff-invite tokenlari bazada faqat SHA-256 digest ko'rinishida turadi.
- DRF throttling, validation, object-level permissions, CSRF, CSP, HSTS/HTTPS (production), login rate-limit, secure cookie settings bor.
- Private hujjatlar public media orqali hech qachon berilmaydi; ular ownership/moderator tekshiruvli download endpoint orqali beriladi. WebSocket faqat autentifikatsiyalangan, tasdiqlangan suhbat ishtirokchilarini ulaydi. `.env` gitignore qilingan.

`REFERENCE_AUDIT.md` reference koddan olingan reusable product yo'nalishlar va ataylab chiqarib tashlangan xavfli oqimlarni qayd qiladi.
