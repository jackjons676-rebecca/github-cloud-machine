# github-cloud-machine

ماشین‌های ابری موقت روی GitHub Actions (رایگان) — با Tailscale، SSH، PHP 8.5 + Composer، Node.js، Docker (PostgreSQL + pgAdmin + MySQL + Redis)، Hermes Agent، 9Router و بکاپ/بازیابی خودکار وضعیت در همین ریپو.

هر اجرا (هر ۶ ساعت یا دستی) `N` ماشین به نام‌های `<base>-1` تا `<base>-N` می‌سازد؛ هر ماشین به Tailscale وصل می‌شود، وضعیت Hermes، 9Router و پوشه `~/data` را از ریپو برمی‌گرداند، پروژه‌ی `PROJECT_REPO` را کلون می‌کند، حدود ۵ ساعت روشن می‌ماند و قبل از خاموش شدن همه‌چیز را در `machines/<name>/` ذخیره می‌کند.

## استفاده

1. این ریپو را **Fork** کن (تو هر اکانتی که می‌خواهی) — یا با دکمه فورک اپ دسکتاپ.
2. در ریپوی فورک‌شده، **Settings → Secrets and variables → Actions** را باز کن و سکرت‌های زیر را بساز:

### سکرت‌های لازم (Secrets)

| نام | اجباری؟ | توضیح |
|---|---|---|
| `TAILSCALE_AUTHKEY` | ✅ | Auth key از Tailscale → Settings → Keys. باید **Reusable** باشد. |
| `RUNNER_PASSWORD` | ✅ | رمز ورود SSH کاربر `runner` (و رمز کاربر `app` در PostgreSQL/MySQL و pgAdmin). |
| `HERMES_CUSTOM_API_KEY` | برای Hermes | کلید API محلی 9Router (همان `Default Key` در دیتابیس 9Router؛ با `seed/9router/data.sqlite` هماهنگ است). |
| `TELEGRAM_ALLOWED_USERS` | برای Hermes | **آی‌دی عددی تلگرام** شما (از `@userinfobot`). چند نفر: با کاما. |
| `TELEGRAM_BOT_TOKEN_1` … `TELEGRAM_BOT_TOKEN_N` | برای Hermes | توکن ربات تلگرام (از `@BotFather`) برای ماشین شماره ۱، ۲، … . هر ماشین ربات جدا لازم دارد (یک ربات نمی‌تواند هم‌زمان دو جا poll کند). برای تک‌ماشین `TELEGRAM_BOT_TOKEN` هم قبول است (فقط ماشین ۱). |
| `MY_PAT` | توصیه‌شده | Personal Access Token با `repo` + `workflow`. برای push بکاپ‌ها، خاموشی تمیز (خواندن `MACHINE_STOP`)، کلون پروژه خصوصی و GitHub MCP در Hermes. اگر نباشد از `GITHUB_TOKEN` استفاده می‌شود (push ساده کار می‌کند، خاموشی تمیز ممکن است به cancel تبدیل شود). |
| `TAILSCALE_API_KEY` | اختیاری | API key از Tailscale (Settings → API keys) برای پاک کردن نودهای جامانده با نام تکراری. |

### متغیرها (Variables) — اختیاری

| نام | پیش‌فرض | توضیح |
|---|---|---|
| `MACHINE_COUNT` | `1` | تعداد ماشین‌ها (۱ تا ۱۰) در اجراهای زمان‌بندی‌شده. |
| `MACHINE_NAME` | `box` | پیشوند نام ماشین‌ها؛ ماشین‌ها `<prefix>-1`، `<prefix>-2`، … می‌شوند. |
| `PROJECT_REPO` | خالی | ریپوی پروژه‌ای که همه ماشین‌ها باید کلون کنند (مثل `owner/academy1` یا `https://github.com/owner/academy1`). در بوت به `/home/runner/workspace` کلون می‌شود و Hermes همان‌جا کار می‌کند. |

3. اجرا:
   - صبر کن تا cron بعدی (هر ۶ ساعت: ۰۰:۰۰، ۰۶:۰۰، ۱۲:۰۰، ۱۸:۰۰ UTC) بیاید، یا
   - **Actions → machine → Run workflow** و در `machines` تعداد و در `base_name` پیشوند را بده.

## سرویس‌ها و دسترسی‌ها (روی هر ماشین)

| سرویس | آدرس | اطلاعات ورود |
|---|---|---|
| SSH | `ssh runner@<tailscale-ip>` | کاربر `runner` / رمز `RUNNER_PASSWORD` |
| 9Router | `http://<ip>:20128` | داشبورد 9Router |
| pgAdmin | `http://<ip>:5050` | `admin@example.com` / رمز `RUNNER_PASSWORD` |
| PostgreSQL 16 | `<ip>:5432` | کاربر `app` / رمز `RUNNER_PASSWORD` / دیتابیس `app` |
| MySQL 8 | `<ip>:3306` | کاربر `app` / رمز `RUNNER_PASSWORD` / دیتابیس `app` (root: همان رمز) |
| Redis 7 | `<ip>:6379` | بدون رمز |

سرویس‌ها با `infra/compose.yml` بالا می‌آیند (`docker compose -f infra/compose.yml ps`).
دیتابیس‌ها روی دیسک موقت رانر هستند؛ برای نگه‌داشتن داده، dump را داخل `~/data` بگذار.

## پوشه `~/data`

هر فایلی که در `/home/runner/data` بگذاری (پروژه‌ی نصب‌شده، عکس، فایل‌ها) در بکاپ داخل `machines/<name>/data/` ریپو کپی و در بوت بعدی همان‌جا restore می‌شود.

- حذف‌شده‌ها از بکاپ: `node_modules`, `vendor`, `.cache`, `__pycache__`, `.npm`, `.composer`
- هر فایل بزرگ‌تر از ۵۰MB و کل پوشه بالای ۲۰۰MB بکاپ نمی‌شود (تا push گیت‌هاب شکست نخورد)
- توکن‌ها پیش از commit redact می‌شوند (`scrub-secrets.mjs`)
- ⚠️ این ریپو عمومی است؛ فایل حساس در `~/data` نگذار.

## بکاپ و بازیابی

```
seed/                        # داده اولیه برای اولین بوت هر نام جدید
  hermes/                    # وضعیت Hermes (memories, skills, cron, sessions, ...)
  9router/data.sqlite        # تنظیمات 9Router (کلیدها، کمبوها، مدل‌ها، providerها)
  data/                      # پوشه داده اولیه (خالی)
machines/<name>/             # بکاپ هر ماشین (بعد از اولین خاموشی)
  hermes/  9router/data.sqlite  data/
```

- هنگام بوت: اگر `machines/<name>/...` باشد از همان، وگرنه از `seed/...` بازیابی می‌شود.
- هنگام خاموشی (مرحله ۱۳): کپی → redact توکن‌ها → commit و push (با retry برای چند ماشین هم‌زمان).
- هر ماشین در ریپوی پروژه‌ی خودش (`/home/runner/workspace`) یک کلون جدا دارد؛ push کردن تغییرات پروژه با `gh auth setup-git` آماده است.

## ساختار اجرا

- `prepare`: تعداد ماشین‌ها و نام پایه را حساب می‌کند و ماتریس می‌سازد.
- `machine` (برای هر ماشین، موازی):
  1. Checkout ریپو
  2. SSH + کاربر `runner`
  3. Node/npm + env
  4. پاک‌سازی نود قدیمی Tailscale
  5. اتصال Tailscale (Exit Node) با نام `<name>`
  6. ورود `gh` CLI
  7. کلون `PROJECT_REPO` → `/home/runner/workspace`
  8. بازیابی `~/data`
  9. PHP 8.5 + Composer
  10. سرویس‌های Docker (PostgreSQL, pgAdmin, MySQL, Redis)
  11. نصب 9Router + بازیابی دیتابیس
  12. نصب Hermes + بازیابی وضعیت + MCPها + گیت‌وی تلگرام (اگر توکن دارد)
  13. Keep-Alive 300 دقیقه (چک `MACHINE_STOP`)
  14. بکاپ و push
  15. خروج از Tailscale
- `timeout-minutes: 330` و cron هر ۶ ساعت → هر ماشین ~۵ ساعت روشن است و بعد ماشین تازه با همان داده‌ها بالا می‌آید.
- `concurrency: machine-fleet` → در هر لحظه فقط یک فلیت فعال است؛ درخواست جدید در صف می‌ماند تا اجرای قبلی بکاپ بگیرد و خارج شود.
