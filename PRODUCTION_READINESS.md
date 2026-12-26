# Production audit va Go-Live checklist

**Joriy implementatsiya va deploy yo'riqnomasi:** [OPERATIONS.md](OPERATIONS.md).
Quyidagi ro'yxat dastlabki audit snapshotidir; keyingi bosqichdagi bajarilgan ishlar OPERATIONSda qayd qilingan.

Audit: 2026-10-10. Bu hujjat birinchi hardening bosqichi; platforma hali production uchun tasdiqlanmagan.

## Mavjud arxitektura

Django 5.2 modular monolith, server-side templates/Tailwind, DRF session authentication,
Channels WebSocket, Celery konfiguratsiyasi. Mahalliy baza SQLite; production PostGIS va Redis.
Accounts, organizations, marketplace, fleet, deals, messaging, verification, audit modullari bor.
Load marshrut/status B-tree indekslari bor; koordinatalar Decimal, spatial PointField/GiST hali yo'q.
Deal.load OneToOne cheklovi takroriy bitimni to'sadi. Atomic blokning o'zi parallel o'qishlarni qulflamaydi.
CSRF, CSP, Axes, HttpOnly cookies, private document download tekshiruvi allaqachon mavjud.
JWT/OTP, haqiqiy payment ledger/escrow, TTN, provider routing, push delivery hali tayyor emas.
Telegram webhook hozir secretni tekshirib javob qaytaradi, xabar processing yo'q.
Rollar customer/driver/dispatcher/admin; shipper/carrier/support modeli va tashkilot chegaralari qayta ko'rilishi kerak.
Dispatcher uchun barcha bitimlarni ko'rish mavjud: tenant RBAC tekshiruvi tugamaguncha tashqi dispatcher ochilmasin.

## Ushbu bosqichda bajarildi

- [x] ASGI app registry consumer importidan oldin initialize qilinadi.
- [x] Offer qabul qilish load -> offer tartibida row lock va yangi holat tekshiruvi bilan bajariladi.
- [x] Muddati o'tgan yukni booking qilish rad etiladi; deal transition va invite acceptance yangi row lock oladi.
- [x] Production explicit PostgreSQL/Redis, kuchli secret, HTTPS CSRF origins va SMTP talab qiladi.
- [x] Docker kontekstidan .env, SQLite, KYC media va TLS private keys chiqarildi.
- [x] Tailwind build template/config fayllarini oladi; npm lock va npm ci ishlatiladi; Pillow/GDAL dependencies qo'shildi.
- [x] Alohida liveness/readiness, JSON log format, nginx auth limit va forwarded-IP overwrite.
- [x] Health-gated compose, doimiy private media volume, migrationni web startupdan ajratish.
- [x] CI uchun ASGI, migration drift, Docker build va PostgreSQL test job qo'shildi.

## Go-live bloklovchi ishlar (P0)

- [ ] PostgreSQL bilan parallel booking/invite/transition testlari va failure injection stagingda o'tsin.
- [ ] Shipper/carrier/dispatcher/admin/support permission matrix: tenant, obyekt, amal darajasida tekshiruv;
  admin MFA; support uchun KYC va payment access alohida, auditlangan bo'lsin.
- [ ] OTP: Eskiz/Playmobile credentials va sandbox; hash, 2–5 min TTL, max attempts,
  bir martalik atomic consumption, telefon/IP bo'yicha Redis atomic limit, SMS budget cap.
- [ ] Browser session auth hozir saqlanadi. Mobile/API JWT kerak bo'lsa qisqa access TTL,
  hashed refresh family, rotation/replay revocation, logout-all; cookies uchun CSRF majburiy.
- [ ] Signup/email verification rate limit va replay testlari; SMTP real delivery, transactional outbox.
- [ ] Redis atomic throttling barcha sensitive endpoints va WebSocket user darajasida;
  DRF cache throttling va nginx limit DDoS kafolati emas. Edge WAF/CDN alohida.
- [ ] KYC: karantin, MIME+magic tekshirish, malware scan, size limit, encrypted private S3 bucket,
  qisqa signed URL, retention/deletion va moderator audit. S3 PublicAccessBlock yoqilsin.
- [ ] Payment: provayder shartnomasi va hold/capture mavjudligini tasdiqlash. Payme/Click/Uzumda
  bir xil escrow API bor deb taxmin qilinmasin. Ledger, idempotency unique keys, signature verification,
  callback replay guard, reconciliation, refund/dispute va outbox implementatsiyasi.
- [ ] Secrets manager, DB least-privilege runtime user, Redis network isolation/ACL, dependency/image scans,
  Python dependency lock va image digest pinning.
- [ ] TLS certificate berish/avtomatik yangilash + nginx reload; stagingda real domain bilan tekshiruv.
- [ ] Backup: pgBackRest/WAL archive encrypted S3, kunlik full + continuous WAL;
  maqsad RPO <=15 min, RTO <=60 min. Alohida muhitga restore mashqi va o'lchov dalili.
- [ ] Redis queue persistence va outbox replay; backup media va DB mosligini tekshirish.

## Keyingi bosqichlar (P1)

- [ ] PostGIS PointField(geography=True), GiST va ST_DWithin; EXPLAIN ANALYZE asosida indekslar.
- [ ] Celery retry/backoff, idempotent tasks, dead-letter/operator retry, SMS/PDF/notification outbox.
- [ ] TTN/shartnoma PDF versiyalash, imzo va Didox/Soliq adapterlari sandbox bilan.
- [ ] Mapbox/Yandex server adapteri: timeout, circuit breaker, cache; truck restrictions providerda tasdiqlansin.
- [ ] Telegram idempotent update processing, Web Push consent/unsubscribe.
- [ ] Sentry release/env va PII scrub; frontend integration. Prometheus latency/error/queue/DB metrics,
  Grafana, external uptime va pager alerts. Audit append-only retention.
- [ ] Kutiladigan RPS/concurrency bilan load test, p95 latency va resource budget.
- [ ] 99.9% oylik SLO (~43.2 min/30 kun): ko'p hostli replica, HA PostgreSQL/Redis,
  load balancer, rollout/readiness, graceful WebSocket reconnect va failover drills.
- [ ] Zero-downtime CI/CD: immutable image, expand-contract migrations bir martalik job,
  blue/green health smoke tests, trafik switch va oldingi imagega rollback.
  Bitta hostdagi Compose HA yoki zero-downtime kafolati bermaydi.

## Birinchi staging ishga tushirish

Production env: DJANGO_SECRET_KEY (random >=50 chars), DJANGO_ALLOWED_HOSTS (aniq domain),
CSRF_TRUSTED_ORIGINS (https://domain), DATABASE_URL (postgres://...@db:5432/...),
REDIS_URL (redis://redis:6379/0), POSTGRES_DB/USER/PASSWORD, EMAIL_HOST,
EMAIL_HOST_USER/PASSWORD, DEFAULT_FROM_EMAIL; SENTRY_DSN optional. URL parollarini encode qiling.
TLS fullchain.pem va privkey.pem fayllarini docker/certs ga xavfsiz provision qiling.

```sh
docker compose -f docker-compose.prod.yml config --quiet
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d db redis
docker compose -f docker-compose.prod.yml run --rm web python manage.py migrate --noinput
docker compose -f docker-compose.prod.yml run --rm web python manage.py collectstatic --noinput
docker compose -f docker-compose.prod.yml run --rm web python manage.py check --deploy --fail-level WARNING
docker compose -f docker-compose.prod.yml up -d
```

Runtime konteynerlarida migration avtomatik bajarilmaydi. Static volume har release collectstatic
bilan yangilanadi; zero-downtime uchun keyin versionlangan immutable static storage ishlatiladi.
Private media volume initial provisioningda appuser yozishi mumkinligini tekshiring.
Docker socket, DB va Redis portlarini internetga chiqarmang; proxy yagona ingress bo'lsin.
Health endpoints tashqi nginxda yopilgan, ichki probe Host header bilan chaqiriladi.

## Mahalliy tekshiruv chegaralari

Windows muhitida Docker mavjud emas; image build, nginx TLS, real PostgreSQL/Redis,
provider integratsiyalari va CI remote run bu auditda bajarilmagan. SQLite testlari
row-lock parallel ishlashini isbotlamaydi. Repositoryda Git metadata yo'q: commit/deploy qilinmadi.
