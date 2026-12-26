# Karvonboshi — Django logistika platformasi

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
