# UI / UX — 2026-10-10

Tanlangan yo‘nalish: to‘q fon, yorqin lime aksentlar va CSS 3D logistika sahnasi.

## Implementatsiya

- `static/css/experience.css`: umumiy ranglar, navigatsiya, formalar, kartalar,
  marketplace, kabinet, auth sahifalari va responsiv 3D sahna. Mavjud `app.css`
  layout asosini saqlaydi; yangi stylesheet undan keyin yuklanadi.
- `templates/partials/logistics_scene.html`: CSS yuzalaridan qurilgan ombor,
  yuk mashinasi, quti va yo‘l. Bu namuna; real GPS yoki yetkazish holati emas.
- `static/js/experience.js`: kursor bilan yengil tilt, kartalar paydo bo‘lishi,
  mobil menyuni Escape/tashqi bosish bilan yopish va animatsiya boshqaruvi.
- Animatsiya tanlovi localStorage orqali saqlanadi. Tizimda
  `prefers-reduced-motion: reduce` yoqilgan bo‘lsa harakat avtomatik o‘chadi.
  IntersectionObserver sahna ekranda bo‘lganda animatsiyani yoqadi;
  yashirin tabda animatsiya pauza qilinadi. Touch qurilmalarda tilt ishlatilmaydi.
- JavaScript ishlamasa mazmun, qidiruv, formalar va native details menyusi ochiq
  ishlaydi. Sahna statik ko‘rinadi. Tashqi font, CDN va 3D kutubxona qo‘shilmadi;
  mavjud `script-src 'self'` va `style-src 'self'` siyosati saqlandi.
- Account/yuk formalarida o‘zbekcha yorliqlar, autocomplete va native sana/vaqt
  tanlash maydonlari qo‘shildi. Auth, rollar va ruxsat chegaralari saqlandi.

## Mahalliy ko‘rish

```powershell
python manage.py runserver 127.0.0.1:8010
```

`http://127.0.0.1:8010/`. Auth/tenant kabinetlari mavjud foydalanuvchi ruxsatini
talab qiladi. Productionda assetlar yangilanishi uchun odatdagi
`python manage.py collectstatic --noinput` deploy bosqichi kerak.

## Tekshiruv

- Chrome: desktop, 1024 px, 390 px va 320 px. Bosh sahifada gorizontal overflow
  aniqlanmadi; 3D sahna va mobil auth maketi vizual ko‘rildi.
- Qidiruv GET oqimi, natija yo‘qligi holati, mobil menyu va Escape tekshirildi.
- Animatsiyani o‘chirish/yoqish va reload orqali tanlov saqlanishi tekshirildi.
- Brauzer konsolida tekshiruv paytida JS/CSP xatolari aniqlanmadi.
- Django check va JavaScript sintaksisi o‘tdi. Barcha HTML template kompilyatsiya,
  kabinet/yuk formasi renderi va native date/datetime qiymatlari parse tekshirildi.
- Mavjud va yangi 45 test: 42 o‘tdi, 3 PostgreSQL/Redis integration testi skip qilindi.
  Forma o‘zgarishlaridan keyin tegishli 15 auth/security testi qayta o‘tdi.
  O‘zgargan Python fayllari Ruff tekshiruvidan o‘tdi.

## Avtotransport turlari

12 ta kuzov turi `apps/common/transport.py` dagi umumiy katalogda saqlanadi.
Yuk, transport e‘loni va avtopark modellari shu katalogdan foydalanadi.
Bosh sahifada dastlabki 6 tur ko‘rinadi; transportlar sahifasida barcha turlar,
SVG rasmlar, tanlangan tur holati, yo‘nalish qidiruvi va pagination bor.
Yuk formasida va yuklar qidiruvida kuzov matn sifatida yozish o‘rniga tanlanadi.

| API qiymati | Saytdagi nomi |
| --- | --- |
| `tent` | Tent |
| `ref` | Refrijerator |
| `isotherm` | Izotermik |
| `bortli` | Bortli |
| `van` | Furgon |
| `dump` | Samosval |
| `tank` | Sisterna |
| `container` | Konteyner tashuvchi |
| `platform` | Platforma |
| `lowbed` | Tral |
| `car_carrier` | Avtovoz |
| `other` | Boshqa |

`GET /api/transport-types/` public, faqat o‘qish uchun: `value`, `label`,
`description`. `/api/loads/` va `/api/trucks/` javobida `body_type_display`
qo‘shildi; `body_type` avvalgidek kod qaytaradi. Yangi yuklar uchun API va HTML
forma faqat katalogdagi qiymatlarni qabul qiladi. Tur bo‘yicha API filtri
`?body_type=ref`, shahar bo‘yicha API qidiruvi `?search=Toshkent` ishlaydi.
HTML transport qidiruvida shahar `q` parametri bilan beriladi.

`fleet.0002` va `marketplace.0002` migratsiyalari mahalliy bazaga qo‘llandi;
oldin SQLite backup olindi. Bu migratsiyalar mavjud kuzov qiymatlarini
qayta yozmaydi. Oldingi ixtiyoriy kodlarni katalogga moslashtirish kerak bo‘lsa,
ular alohida tekshirilishi kerak. Production deployda odatdagi `migrate`
va `collectstatic` bosqichlari bajariladi.

6 yangi test katalog, tur validatsiyasi, HTML/API filtrlari, ko‘rinadigan nomlar
va paginationda filtr saqlanishini tekshiradi. Chrome desktop va 390 px mobil
ekranda turlar paneli, tanlash va qidiruv tekshirildi; overflow va konsol
xatolari aniqlanmadi.

Bu UI tekshiruvi production deploy, real qurilmalardagi GPU/performance benchmark
yoki barcha brauzerlarda sinov o‘rnini bosmaydi. Mavjud go-live vazifalari
[OPERATIONS.md](OPERATIONS.md#hali-yopilmagan-go-live-bloklari) da qoladi.
