# github-cloud-machine

ماشین‌های ابری موقت روی GitHub Actions (رایگان) — با Tailscale، SSH، Hermes Agent، 9Router و بکاپ/بازیابی خودکار وضعیت در همین ریپو.

هر اجرا (هر ۶ ساعت یا دستی) `N` ماشین به نام‌های `<base>-1` تا `<base>-N` می‌سازد؛ هر ماشین به Tailscale وصل می‌شود، وضعیت Hermes و 9Router (و در صورت تنظیم، سرویس Reserve) را از ریپو برمی‌گرداند، حدود ۵ ساعت روشن می‌ماند و قبل از خاموش شدن همه‌چیز را در `machines/<name>/` ذخیره می‌کند.

## استفاده

1. این ریپو را **Fork** کن (تو هر اکانتی که می‌خواهی).
2. در ریپوی فورک‌شده، **Settings → Secrets and variables → Actions** را باز کن و سکرت‌های زیر را بساز:

### سکرت‌های لازم (Secrets)

| نام | اجباری؟ | توضیح |
|---|---|---|
| `TAILSCALE_AUTHKEY` | ✅ | Auth key از Tailscale → Settings → Keys. باید **Reusable** باشد (چون هر بار و برای هر ماشین استفاده می‌شود). |
| `RUNNER_PASSWORD` | ✅ | رمز ورود SSH کاربر `runner`. |
| `HERMES_CUSTOM_API_KEY` | ✅ برای Hermes | کلید API محلی 9Router (همان مقداری که در 9Router تنظیم شده). در `~/.hermes/.env` با نام `HERMES_CUSTOM_127_0_0_1_20128_API_KEY` قرار می‌گیرد. |
| `TELEGRAM_ALLOWED_USERS` | ✅ برای Hermes | **آی‌دی عددی تلگرام** شما (از ربات `@userinfobot` بگیر). چند نفر: با کاما جدا کن. همین مقدار به‌عنوان `TELEGRAM_HOME_CHANNEL` هم استفاده می‌شود. |
| `TELEGRAM_BOT_TOKEN_1` … `TELEGRAM_BOT_TOKEN_N` | ✅ برای Hermes | توکن ربات تلگرام (از `@BotFather`) برای ماشین شماره ۱، ۲، … . **هر ماشین باید ربات جدا داشته باشد** چون یک ربات نمی‌تواند هم‌زمان دو جا poll کند. اگر فقط یک ماشین داری می‌توانی از `TELEGRAM_BOT_TOKEN` استفاده کنی. |
| `MY_PAT` | توصیه‌شده | Personal Access Token با دسترسی `repo` + `workflow`. برای push بکاپ‌ها، خاموشی تمیز (خواندن متغیر `MACHINE_STOP`)، و GitHub MCP در Hermes. اگر نباشد از `GITHUB_TOKEN` استفاده می‌شود (push کار می‌کند ولی خاموشی تمیز ممکن است به cancel تبدیل شود). |
| `TAILSCALE_API_KEY` | اختیاری | API key از Tailscale (Settings → API keys). برای پاک کردن نودهای جامانده با نام تکراری. |

### متغیرها (Variables) — اختیاری

| نام | پیش‌فرض | توضیح |
|---|---|---|
| `MACHINE_COUNT` | `1` | تعداد ماشین‌ها (۱ تا ۱۰) در اجراهای زمان‌بندی‌شده. |
| `MACHINE_NAME` | `box` | پیشوند نام ماشین‌ها؛ ماشین‌ها `<prefix>-1`، `<prefix>-2`، … می‌شوند. |
| `RESERVE_REPO` | خالی | اگر پر باشد (مثلاً `jackjons676-rebecca/reserve`)، سرویس Reserve روی پورت 8080 نصب و بکاپ/بازیابی می‌شود. |

3. اجرا:
   - صبر کن تا cron بعدی (هر ۶ ساعت) بیاید، یا
   - **Actions → machine → Run workflow** و در فیلد `machines` تعداد و در `base_name` پیشوند را بده.

## اتصال

بعد از بالا آمدن، در Tailscale نودی با نام `<base>-<n>` ظاهر می‌شود:

```bash
ssh runner@<tailscale-ip>
# 9Router: http://<tailscale-ip>:20128
# Reserve (اختیاری): http://<tailscale-ip>:8080
```

## بکاپ و بازیابی

```
seed/                        # داده اولیه (از my-red منتقل شده) برای اولین بوت هر نام جدید
machines/<name>/hermes/      # وضعیت Hermes همان ماشین (memories, skills, cron, sessions, ...)
machines/<name>/9router/data.sqlite
machines/<name>/reserve/data.sqlite
```

- هنگام بوت: اگر `machines/<name>/...` باشد از همان، وگرنه از `seed/...` بازیابی می‌شود.
- هنگام خاموشی (مرحله ۱۲): وضعیت به `machines/<name>/...` کپی، توکن‌ها redact (با `scrub-secrets.mjs`)، commit و push می‌شود (با retry برای چند ماشین هم‌زمان).
- توقف تمیز: اگر متغیر ریپو `MACHINE_STOP=1` شود، همه ماشین‌ها از حلقه Keep-Alive خارج می‌شوند تا بکاپ و خروج از Tailscale اجرا شود. (اپ دسکتاپ این متغیر را ست می‌کند؛ قبل از اجرای بعدی هم آن را صفر می‌کند.)

## ساختار اجرا

- `prepare`: تعداد ماشین‌ها و نام پایه را حساب می‌کند و ماتریس می‌سازد.
- `machine` (برای هر ماشین، موازی):
  1. SSH + کاربر `runner`
  2. نصب Node/npm و ذخیره env
  3. پاک‌سازی نود قدیمی Tailscale
  4. اتصال Tailscale به‌عنوان Exit Node با نام `<name>`
  5. ورود `gh` CLI
  6. نصب 9Router + بازیابی دیتابیس
  7. نصب Hermes + بازیابی وضعیت + MCPها + گیت‌وی تلگرام
  8. (اختیاری) نصب و بازیابی Reserve
  9. Keep-Alive 300 دقیقه (با چک `MACHINE_STOP`)
  10. بکاپ و push
  11. خروج از Tailscale
- `timeout-minutes: 330` و cron هر ۶ ساعت → هر ماشین ~۵ ساعت روشن است و بعد ماشین تازه با همان داده‌ها بالا می‌آید.
- `concurrency: machine-fleet` → در هر لحظه فقط یک فلیت (یک اجرا) فعال است؛ درخواست جدید در صف می‌ماند تا اجرای قبلی بکاپ بگیرد و خارج شود.
