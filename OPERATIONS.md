# Operations va joriy holat

2026-10-10. [Dastlabki audit](PRODUCTION_READINESS.md) dan keyingi implementatsiya.
Platforma hali public productionga chiqarilmagan. Quyidagi kod yozilgan va mahalliy testlar bilan
tekshirilgan; real provayder ishlashi va HA kafolati bundan kelib chiqmaydi.

## Bajarilgan ishlar

- Tenant boshqaruv ruxsati organization owner yoki owner/dispatcher membership orqali.
  Global dispatcher avtomatik barcha tenantlarga kira olmaydi. Platform admin global rol.
  KYC download: faqat document owner/platform admin, audit va no-store.
- Shipper/carrier/support rollari qo'shildi; legacy customer/driver saqlandi. Supportga
  avtomatik KYC yoki payment huquqi berilmaydi. Dispatcher invite membership yaratadi.
- JWT cookies: 5 min access, 7 kun absolute refresh session; PostgreSQL lock bilan rotation;
  replay session family revocation; logout va password change revocation. Rol token ichida emas,
  bazadan o'qiladi. Cookie authda CSRF, same-origin siyosati; CORS ochilmagan.
- Email verification GET faqat forma ko'rsatadi, CSRF himoyali POST bir marta tasdiqlaydi.
- Redis Lua atomik authentication limiti; Redis ishlamasa auth 503. Proxy forwarding faqat
  private web port va headerni almashtiradigan Caddy/Nginx bilan ishonchli.
- Phone OTP: authenticated verified account uchun telefon tasdiqlash; bu SMS passwordless login emas.
  6 raqam, 5 min, 5 urinish, yangi kod eskisini bekor qiladi, unique verified phone.
  5 SMS/user/hour, 5 SMS/phone/hour, global daily budget. Eskiz adapteri timeout bilan.
  Token va provider tasdiqlagan SMS template kerak. Kalitsiz endpoint 503.
- Transactional encrypted email outbox: Celery beat + worker, bounded retry/backoff;
  yuborilgan payload o'chadi. SMTP at-least-once: SMTP qabul qilib, DB commitdan oldin process
  o'lsa email takrorlanishi mumkin. OTP yuborishdagi noaniq timeout avtomatik retry qilinmaydi;
  worker crash holatida SMS takrorlanishi baribir mumkin. Exactly-once deb hisoblanmasin.
- WebSocket limit per-user Redis orqali; membership bekor qilinsa keyingi send/receive yopiladi.
- Private S3 storage optional; public ACL qo'yilmaydi, signed URL TTL 60 sec, download backend orqali.
- Caddy avtomatik TLS/renewal, doimiy certificate volumes; Nginx manual-tls alternativasi.
- Prometheus endpoint, HTTP duration/error/process metrics, boshlang'ich alert rules;
  tashqi /metrics bloklangan. Grafana/Alertmanager paging hali sozlanmagan.
- Backup va isolated restore scripts, PostgreSQL race va Redis integration CI testlari.

## Production konfiguratsiya va ishga tushirish

`.env.production.example` dan `.env` yarating. Secret/parol va haqiqiy domain/DNS, SMTP, SMS/S3
qiymatlarini joylashtiring. Har env misolidagi domen/parol placeholder. Credential fayllarini
Gitga qo'shmang. Web, DB va Redis portlarini publish qilmang.

```sh
docker compose -f docker-compose.prod.yml config --quiet
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d db redis
docker compose -f docker-compose.prod.yml run --rm web python manage.py migrate --noinput
docker compose -f docker-compose.prod.yml run --rm web python manage.py collectstatic --noinput
docker compose -f docker-compose.prod.yml run --rm web python manage.py check --deploy --fail-level WARNING
docker compose -f docker-compose.prod.yml up -d web worker beat caddy
docker compose -f docker-compose.prod.yml --profile observability up -d prometheus
```

Caddy uchun PUBLIC_DOMAIN DNS hostga yo'nalsin va 80/443 ochiq bo'lsin. Nginx alternativasi
uchun Caddy to'xtatiladi, sertifikatlar provision qilinadi va `--profile manual-tls up -d nginx`
ishlatiladi; ikkalasini bir vaqtda yoqmang. Beat bitta replica; workerlarni ko'paytirish mumkin.
Prometheus hostda faqat 127.0.0.1:9090, SSH tunnel orqali ko'riladi. Default Gunicorn bitta worker;
bir konteynerda worker sonini oshirishdan oldin Prometheus multiprocess aggregation kerak.
Ko'p hostli replica uchun har instance alohida scrape qilinsin.

S3 uchun PRIVATE_S3_ENABLED=True, bucket, region, endpoint va IAM credentials sozlang.
Bucket PublicAccessBlock, encryption, versioning va retention infra darajasida majburiy.
Mavjud local media avtomatik S3ga ko'chmaydi: object key saqlanadigan migration/copy va tekshiruv kerak.
Secret rotation oldidan pending outboxni drain qiling: encryption key Django secretdan hosil qilinadi.

## Auth API

1. GET /api/auth/csrf/ -> csrfToken; unsafe so'rovlarda X-CSRFToken header yuboring.
2. POST /api/auth/login/ JSON {email,password}; tokenlar faqat HttpOnly cookiesda.
3. Login CSRF tokenni yangilaydi: /api/auth/csrf/ ni yana oling.
4. POST /api/auth/refresh/ cookie + CSRF. Parallel refreshni frontendda bitta so'rovga birlashtiring;
   bir xil refreshni qayta ishlatish sessiyani bekor qiladi.
5. POST /api/auth/logout/ sessiyani bekor qiladi. Django HTML session logout alohida.
6. POST /api/auth/phone/request/ {phone}; POST /api/auth/phone/verify/ {challenge_id,code}.
   Bu telefon tasdiqlash flowidir, OTP login yoki KYC approval o'rnini bosmaydi.

Mahalliy email taskni Redis ishlatmasdan sinash:
`python manage.py shell -c "from apps.notifications.tasks import deliver_email_outbox; deliver_email_outbox()"`.
Productionda hech qachon console email backend ishlatilmaydi.

## Backup va restore

Linux hostda Docker Compose, AWS CLI va private encrypted backup bucket kerak.
Environment BACKUP_BUCKET va AWS credentialsni protected host konfiguratsiyasidan oling.
`bash docker/backup.sh` custom pg_dumpni S3ga yuboradi. Masalan host cron:

```cron
0 * * * * cd /srv/karvonboshi && /usr/bin/flock -n /var/lock/karvonboshi-backup.lock /bin/bash docker/backup.sh >> /var/log/karvonboshi-backup.log 2>&1
```

Cron env uchun protected wrapper/service EnvironmentFile sozlang; credentialsni cron satriga qo'ymang.
BACKUP_KEY bilan `bash docker/restore-check.sh` alohida portsiz konteynerga restore qiladi.
Script production bazaga yozmaydi. Backup failure uchun host alert kerak. S3 lifecycle/object lock
va KMS/retention siyosati alohida; private media ham alohida backup qilinadi.
Soatlik dump RPO ~1 soat; 15 daqiqalik RPO uchun WAL/PITR hali joriy etilishi kerak.

## Hali yopilmagan go-live bloklari

- Hosting/DNS/production credentials, Docker/WSL muhiti yoki Linux server mavjud emas.
  Git remote ham yo'q; remote CI va deploy hali bajarilmagan.
- Eskiz token/template, SMTP va S3 real sandbox sinovi kerak. Payment provayder shartnomasi
  va hujjatlari yo'q: Payme/Click/Uzum hold/capture imkoniyati taxmin qilinmagan.
  Payment ledger/reconciliation/refund/callbacklar hali implementatsiya qilinmagan.
- KYC antivirus karantini, vakolatli moderator UI, retention va hujjat haqiqiyligini tekshirish;
  mavjud MIME/signature validation to'liq antivirus o'rnini bosmaydi.
- Admin MFA, support workflow, to'liq rol-matritsa/UI, SSO/policy review.
- TTN/Didox/Soliq, real truck routing, Telegram processing/Web Push hali tugallanmagan.
- HA PostgreSQL/Redis, secrets manager, immutable dependency/image digest lock, WAF,
  load/failover tests, zero-downtime rollout, backup restore real drill va alert paging.
- Mahalliy testlar SQLite; PostgreSQL lock va Redis Lua CI testlari alohida infra talab qiladi.

## Mahalliy yakuniy tekshiruv

45 test: 42 o'tdi, 3 ta PostgreSQL/Redis integration testi mahalliy servislar yo'qligi sababli
skip qilindi. Ruff, Django check, ASGI import, migration drift va Bash sintaksisi o'tdi.
Mahalliy SQLite bazasi avval loyiha tashqarisidagi `../backups/` ga backup qilindi,
so'ng 5 ta yangi migration bajarildi. Docker build, Caddy validation, PostgreSQL/Redis
integration va production deploy hali bajarilmadi; ular uchun CI konfiguratsiyasi bor.

UI va avtotransport katalogi yangilanishi: [UI_EXPERIENCE.md](UI_EXPERIENCE.md).
`fleet.0002` va `marketplace.0002` migratsiyalari oldidan mahalliy SQLite backup
olindi va ikkala migration qo‘llandi. 12 kuzov turi, HTML/API filtrlari va
6 yangi test qo‘shildi. Production uchun odatdagi `migrate` va `collectstatic`
bosqichlari kerak.

## Manbalar

- [Simple JWT](https://django-rest-framework-simplejwt.readthedocs.io/en/stable/)
- [Eskiz SMS API](https://documenter.getpostman.com/view/663428/RzfmES4z)
- [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https)
- [Caddy reverse proxy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy)
