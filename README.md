<div dir="rtl">

# SignalDesk

سامانه مدیریت رویداد، فروش بلیت و کنترل ورود با QR. نسخه MVP.

## وضعیت تست (مهم)
- **بک‌اند هنوز اجرا نشده است.** در محیط ساخت، Django نصب نبود. فقط نحو فایل‌ها، importهای داخلی و ۷ تست منطق خالص بررسی شده‌اند. تست‌های API در `tests/test_flow.py` را خودت اجرا کن.
- فرانت با esbuild بیلد و با داده ساختگی در مرورگر دیده شده است. Vite، اسکن دوربین (jsQR) و اتصال به بک‌اند واقعی هنوز امتحان نشده‌اند.

## اجرا
پیش‌نیاز: Python 3.10 تا 3.13 و Node 20 به بالا.

ترمینال اول (بک‌اند):

<div dir="ltr">

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
python manage.py makemigrations
python manage.py migrate
python manage.py test tests
python manage.py seed_demo
python manage.py runserver
```

</div>

ترمینال دوم (فرانت):

<div dir="ltr">

```bash
cd frontend
npm install
npm run dev
```

</div>

- سایت: http://localhost:5173
- Swagger: http://127.0.0.1:8000/api/docs/
- پنل مدیر کل (ادمین جنگو): http://127.0.0.1:8000/admin/

## حساب‌های دمو (رمز همه: `Demo-pass-1405`)
| نقش | ایمیل |
|---|---|
| مدیر کل | admin@demo.test |
| برگزارکننده | organizer@demo.test |
| پذیرش | staff@demo.test |
| شرکت‌کننده | attendee@demo.test |

کد تخفیف: `WELCOME20`

## سناریوی ارائه
1. با برگزارکننده وارد شو و داشبورد را نشان بده.
2. رویداد بساز، دو نوع بلیت تعریف کن و منتشرش کن.
3. در پنجره ناشناس با شرکت‌کننده بلیت بخر و «پرداخت موفق» را بزن.
4. QR را در «بلیت‌های من» باز کن (روی گوشی یا با عکس گرفتن از آن).
5. در «کنترل ورود» اسکن کن، سپس دوباره: «قبلاً استفاده شده».
6. مانیتور زنده و Swagger را نشان بده.

دوربین فقط روی `localhost` یا HTTPS کار می‌کند. راه جایگزین، وارد کردن کد `TK-…` است.

## معماری
- اپ‌ها: accounts, organizations, events, tickets, orders, payments, checkin, notifications, analytics, integrations, favorites, common
- **جداسازی سازمان‌ها:** `organizations/access.py` و `roles.py`
- **جلوگیری از بیش‌فروشی:** قفل ردیف رویداد در `orders/services.py` و قید دیتابیس. رزرو ۱۵ دقیقه‌ای.
- **پرداخت تکراری:** `payments/services.py` فقط یک بار پردازش می‌کند. Webhook امضای HMAC دارد.
- **ورود اتمیک:** UPDATE شرطی در `checkin/services.py`
- **محبوبیت:** `0.4S + 0.3V + 0.2R + 0.1F` در `analytics/scoring.py`
- **API خارجی:** Open-Meteo (بدون کلید) و Resend (بدون کلید، ایمیل در ترمینال چاپ می‌شود)

دستورهای دوره‌ای (با cron): `refresh_popularity` و `send_reminders`

## تفاوت با سند
| مورد سند | در این نسخه |
|---|---|
| مقالات، داوری، سخنرانان، برنامه نشست‌ها | ساخته نشده (سطح Future) |
| WebSocket / Channels / Redis / Celery | ساخته نشده؛ آمار زنده هر ۴ ثانیه تازه می‌شود |
| Tailwind و Recharts | CSS ساده و نمودار SVG |
| مدل‌های Role و UserRole | حذف شد؛ نقش در `OrganizationMember` و مدیر کل با `is_superuser` |
| UserProfile | داخل مدل User |
| Mapbox / Stripe / Cloudinary / Calendar / Gemini | ساخته نشده؛ نقشه لینک OpenStreetMap است و پرداخت آزمایشی داخلی |
| Docker | ساخته نشده |
| PostgreSQL | با پر کردن `POSTGRES_DB` در `.env`؛ پیش‌فرض SQLite |
| CheckInGate، مدل Integration، DailyEventMetric | ساخته نشده |

برای نشان دادن کنترل هم‌زمانی واقعی از PostgreSQL استفاده کن.

## قبل از استقرار واقعی
`DEBUG=0` و `PAYMENT_MOCK_ENABLED=0`، کلیدهای تصادفی، HTTPS، سرو فایل‌های media با وب‌سرور، و cache مشترک برای محدودیت درخواست. توکن‌ها در localStorage نگه داشته می‌شوند؛ برای محیط واقعی کوکی HttpOnly بهتر است.

</div>
