# github-cloud-machine

ماشین‌های ابری موقت روی GitHub Actions — با Tailscale، SSH، PHP 8.5 + Composer، Node.js، Docker (PostgreSQL + pgAdmin + MySQL + Redis)، Hermes Agent، 9Router، و بکاپ/بازیابی خودکار وضعیت در همین ریپو.

هر اجرا (هر ۶ ساعت یا دستی) `N` ماشین به نام‌های `<base>-1` تا `<base>-N` می‌سازد. هر ماشین به Tailscale وصل می‌شود، وضعیت Hermes، 9Router و پوشه `~/data` را از ریپو برمی‌گرداند، پروژه‌ی `PROJECT_REPO` را کلون می‌کند، حدود ۵ ساعت روشن می‌ماند، و قبل از خاموش شدن همه‌چیز را در `machines/<name>/` ذخیره می‌کند تا اجرای بعدی همان وضعیت را تحویل بگیرد.

---

## فهرست

- [نمای کلی](#نمای-کلی)
- [شروع سریع](#شروع-سریع)
- [سکرت‌ها](#سکرتها-secrets)
- [متغیرها](#متغیرها-variables)
- [اجرای دستی](#اجرای-دستی)
- [سرویس‌ها و دسترسی‌ها](#سرویسها-و-دسترسیها)
- [پوشه `~/data` و پروژه](#پوشه-data-و-پروژه)
- [چرخه حیات یک ماشین](#چرخه-حیات-یک-ماشین)
- [مراحل ورک‌فلو](#مراحل-ورکفلو)
- [بکاپ و بازیابی](#بکاپ-و-بازیابی)
- [چند ماشین](#چند-ماشین)
- [خاموشی تمیز و ری‌استارت](#خاموشی-تمیز-و-ریاستارت)
- [تنظیمات 9Router و Hermes](#تنظیمات-9router-و-hermes)
- [محدودیت‌ها و نکات امنیتی](#محدودیتها-و-نکات-امنیتی)
- [ساختار ریپو](#ساختار-ریپو)
- [سفارشی‌سازی](#سفارشیسازی)
- [عیب‌یابی](#عیبیابی)
- [سوالات متداول](#سوالات-متداول)

---

## نمای کلی

```
Fork این ریپو  ──►  Actions → machine (cron هر ۶ ساعت / دستی)
                         │
                   job: prepare  (تعداد و نام ماشین‌ها → matrix)
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   machine (1)      machine (2)      machine (N)     ← هر کدام یک GitHub runner جدا
   box-1            box-2            box-N
   • SSH + Tailscale (Exit Node)
   • PHP 8.5 + Composer + Node + Docker
   • PostgreSQL، pgAdmin، MySQL، Redis
   • 9Router (:20128) با دیتابیس restore شده
   • Hermes Agent (+ گیت‌وی تلگرام اگر توکن دارد)
   • کلون PROJECT_REPO در /home/runner/workspace
   • Keep-Alive ۳۰۰ دقیقه
   • بکاپ → machines/<name>/ در ریپو
   • Tailscale logout
```

- **زمان‌بندی:** cron `0 */6 * * *` (UTC) یعنی ۰۰:۰۰، ۰۶:۰۰، ۱۲:۰۰، ۱۸:۰۰.
- **مدت هر ماشین:** ~۳۰۰ دقیقه Keep-Alive + چند دقیقه بوت و بکاپ؛ سقف ایمنی `timeout-minutes: 330`.
- **تعداد ماشین:** ۱ تا ۱۰ (پیش‌فرض ۱).
- **هم‌زمانی:** `concurrency: machine-fleet` → در هر لحظه فقط یک فلیت (یک اجرا) فعال است؛ درخواست جدید در صف می‌ماند تا اجرای قبلی بکاپ بگیرد و خارج شود.

---

## شروع سریع

1. **Fork** کن (تو هر اکانتی) — یا از دکمه «🍴 فورک قالب به حساب من» در اپ دسکتاپ استفاده کن.
   > ⚠️ گیت‌هاب ورک‌فلوهای فورک را به‌صورت پیش‌فرض غیرفعال می‌کند (وضعیت disabled_fork). اپ دسکتاپ بعد از فورک خودکار فعالش می‌کند؛ اگر دستی فورک کردی، در ریپوی فورک به تب **Actions** برو و دکمه **I understand my workflows, go ahead and enable them** را بزن (یا اپ: دکمه «🔓 فعال‌سازی اکشن‌های گیت‌هاب»).
2. در ریپوی فورک‌شده: **Settings → Secrets and variables → Actions**.
3. سکرت‌ها و متغیرها را طبق جدول‌های پایین بساز.
4. **Actions → machine → Run workflow** (یا صبر کن تا cron بعدی) — و در صورت استفاده از اپ، فقط دکمه «روشن کردن سرور» را بزن.

> اپ دسکتاپ (`github_server`) همین کارها را با یک دکمه انجام می‌دهد: فورک می‌سازد، سکرت‌ها را ثبت می‌کند، متغیرها را هم‌راستا می‌کند، dispatch می‌کند، مراحل بوت را زنده نشان می‌دهد و IP/لینک ماشین‌ها را می‌دهد.

---

## سکرت‌ها (Secrets)

| نام | اجباری؟ | توضیح |
|---|---|---|
| `TAILSCALE_AUTHKEY` | ✅ | Auth key از **Tailscale → Settings → Keys**. باید **Reusable** باشد (چون هر بار و برای هر ماشین استفاده می‌شود). |
| `RUNNER_PASSWORD` | ✅ | رمز ورود SSH کاربر `runner`. همین مقدار رمز کاربر `app` در PostgreSQL/MySQL، رمز root در MySQL، و رمز `admin@example.com` در pgAdmin هم هست. |
| `HERMES_CUSTOM_API_KEY` | برای Hermes | کلید API محلی 9Router — همان `Default Key` در دیتابیس 9Router (`seed/9router/data.sqlite` → جدول `apiKeys` → ستون `key`، یا داشبورد 9Router → API Keys). **از قبل ثبت نشده؛ خودت باید واردش کنی.** در `~/.hermes/.env` با نام `HERMES_CUSTOM_127_0_0_1_20128_API_KEY` قرار می‌گیرد و Hermes با `http://127.0.0.1:20128/v1` به 9Router وصل می‌شود. |
| `TELEGRAM_ALLOWED_USERS` | برای Hermes | **آی‌دی عددی تلگرام** شما (از ربات `@userinfobot`). چند نفر: با کاما جدا کن. همین مقدار `TELEGRAM_HOME_CHANNEL` هم می‌شود. |
| `TELEGRAM_BOT_TOKEN_1` … `TELEGRAM_BOT_TOKEN_N` | برای Hermes | توکن ربات تلگرام از `@BotFather` برای ماشین شماره ۱، ۲، … . **هر ماشین ربات جدا لازم دارد** (یک توکن نمی‌تواند هم‌زمان توسط دو ماشین poll شود → تلگرام 409 Conflict می‌دهد). |
| `TELEGRAM_BOT_TOKEN` | تک‌ماشینی | جایگزین `TELEGRAM_BOT_TOKEN_1`؛ **فقط برای ماشین ۱** استفاده می‌شود تا ماشین‌های دیگر با آن تداخل نکنند. |
| `MY_PAT` | توصیه‌شده | Personal Access Token با دسترسی `repo` + `workflow` (classic) **از حسابی که مالک همین ریپوی فورک‌شده است** (یا دسترسی write دارد). برای push بکاپ‌ها، خواندن متغیر `MACHINE_STOP` (خاموشی تمیز)، کلون پروژه خصوصی و GitHub MCP در Hermes. اگر نباشد — یا متعلق به حساب دیگری باشد که فقط `pull` دارد — workflow برای push/خواندن پرچم‌ها خودکار به `GITHUB_TOKEN` برمی‌گردد (push کار می‌کند ولی خاموشی تمیز ممکن است به cancel تبدیل شود). |
| `TAILSCALE_API_KEY` | اختیاری | API key از **Tailscale → Settings → API keys**. برای پاک کردن نودهای جامانده با نام تکراری (`<name>` یا `<name>-<عدد>`). |
| `ROUTER_SECRETS_JSON` | اختیاری | نگاشت JSON از placeholder به کلید واقعی برای providerهای 9Router، مثل `{"__TOKENHARBOR_API_KEY__":"sk-..."}`. در داشبورد 9Router (فیلد API Key) به‌جای کلید واقعی همان placeholder را بگذار؛ هر بوت بعد از restore، مقدار واقعی توی `~/.9router/db/data.sqlite` جایگزین placeholder می‌شود. این‌طور کلید نه در بکاپ عمومی ذخیره می‌شود و نه توسط `scrub-secrets` ماسک می‌شود. |

نکته‌ها:
- سکرت‌ها هیچ‌وقت در ریپو commit نمی‌شوند؛ در بوت به `~/.hermes/.env` و env وار می‌شوند.
- اگر `TELEGRAM_BOT_TOKEN_<n>` خالی باشد، آن ماشین بدون گیت‌وی تلگرام بالا می‌آید (SSH، 9Router، Hermes CLI و بقیه کار می‌کنند).
- برای ساخت `MY_PAT`: GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token → تیک `repo` و `workflow`.

---

## متغیرها (Variables)

در **Settings → Secrets and variables → Actions → Variables**.

| نام | پیش‌فرض | توضیح |
|---|---|---|
| `MACHINE_COUNT` | `1` | تعداد ماشین‌ها (۱ تا ۱۰) در اجراهای زمان‌بندی‌شده و دستی (اگر در dispatch ورودی ندهی). |
| `MACHINE_NAME` | `box` | پیشوند نام ماشین‌ها؛ ماشین‌ها `<prefix>-1`، `<prefix>-2`، … می‌شوند. |
| `PROJECT_REPO` | خالی | ریپوی پروژه‌ای که همه ماشین‌ها باید کلون کنند. فرمت `owner/repo` یا `https://github.com/owner/repo(.git)`. در بوت به `/home/runner/workspace` کلون می‌شود و Hermes همان‌جا کار می‌کند. |
| `MANUAL_STOP` | خالی | اگر `1` باشد، اجراهای **زمان‌بندی‌شده (schedule)** ماشین نمی‌سازند تا وقتی کاربر دستی Start کند (اجرای دستی/workflow_dispatch همیشه کار می‌کند و پرچم را صفر می‌کند). اپ هنگام «خاموش کردن» این را `1` و هنگام «روشن کردن» `0` می‌کند. |
| `MACHINE_STOP` | — | پرچم خاموشی کل فلیت: مقدارش **id اجرای هدف** است (`${{ github.run_id }}`). وقتی با اجرای فعلی برابر باشد همه ماشین‌ها از Keep-Alive خارج می‌شوند. مقدار قدیمیِ جامانده روی اجرای بعدی اثری ندارد. برای اینکه ماشین‌ها بتوانند این متغیر را بخوانند، `MY_PAT` باید متعلق به حساب مالک ریپو باشد (`GITHUB_TOKEN` اجازه خواندن variables را ندارد). |
| `MACHINE_STOP_<n>` | — | پرچم خاموشی فقط ماشین شماره n (مثلاً `MACHINE_STOP_2`) با همان منطق id اجرا. |

---

## اجرای دستی

**Actions → machine → Run workflow**:

| ورودی | توضیح |
|---|---|
| `machines` | تعداد ماشین‌ها (۱ تا ۱۰). خالی = متغیر `MACHINE_COUNT` یا ۱. |
| `base_name` | پیشوند نام (مثلاً `box` → `box-1`, `box-2`). خالی = متغیر `MACHINE_NAME` یا `box`. |

---

## سرویس‌ها و دسترسی‌ها

روی هر ماشین (روی IP تیل‌اسکیل):

| سرویس | آدرس | اطلاعات ورود |
|---|---|---|
| SSH | `ssh runner@<ip>` | کاربر `runner` / رمز `RUNNER_PASSWORD` |
| 9Router | `http://<ip>:20128` | داشبورد 9Router (کلیدها/کمبوها/مدل‌ها) |
| pgAdmin | `http://<ip>:5050` | ایمیل `admin@example.com` / رمز `RUNNER_PASSWORD` |
| PostgreSQL 16 | `<ip>:5432` | کاربر `app` / رمز `RUNNER_PASSWORD` / دیتابیس `app` |
| MySQL 8 | `<ip>:3306` | کاربر `app` / رمز `RUNNER_PASSWORD` / دیتابیس `app` (root همان رمز) |
| Redis 7 | `<ip>:6379` | بدون رمز |
| API سرور Hermes | `http://<ip>:8642` | کلید `HERMES_CUSTOM_API_KEY` (طبق `config.yaml`) |

- سرویس‌های Docker با `infra/compose.yml` بالا می‌آیند: `docker compose -f infra/compose.yml ps`
- دیتابیس‌ها روی دیسک موقت رانر هستند و با خاموش شدن از بین می‌روند؛ برای نگه‌داشتن داده، dump را داخل `~/data` بگذار (بکاپ می‌شود).
- ابزارهای نصب‌شده در هر بوت: PHP 8.5 (+ افزونه‌های mysql/pgsql/sqlite3/redis/gd/intl/zip/…)، Composer، Node.js + npm، Docker + compose، git، gh، rsync، Hermes، 9Router.

---

## پوشه `~/data` و پروژه

### `~/data` (`/home/runner/data`)
هر چیزی که اینجا بگذاری (پروژه‌ی نصب‌شده، عکس، فایل، dump دیتابیس) در بکاپ داخل `machines/<name>/data/` ریپو کپی و در بوت بعدی همان‌جا restore می‌شود.

- **حذف‌شده‌ها از بکاپ:** `node_modules`, `vendor`, `.cache`, `__pycache__`, `.npm`, `.composer`
- **سقف‌ها:** هر فایل بزرگ‌تر از ۵۰MB نادیده گرفته می‌شود؛ اگر کل پوشه بعد از حذف‌ها بالای ۲۰۰MB شود، بکاپ `~/data` برای آن دور **کامل skipped** می‌شود (با پیام هشدار در لاگ) تا push شکست نخورد.
- **redact:** توکن‌ها پیش از commit پاک/ستاره‌دار می‌شوند (`scrub-secrets.mjs`).
- ⚠️ ریپو عمومی است؛ فایل حساس/شخصی در `~/data` نگذار.

### `PROJECT_REPO`
- در بوت به `/home/runner/workspace` کلون می‌شود (با توکن `MY_PAT` یا `GITHUB_TOKEN`).
- `origin` بعد از کلون به URL تمیز `https://github.com/<owner>/<repo>.git` تغییر می‌کند و با `gh auth setup-git` می‌توانی push کنی.
- Git identity داخل workspace: `runner <runner@users.noreply.github.com>`.
- Hermes از همین پوشه اجرا می‌شود (cwd گیت‌وی و seed chat).
- خود کد پروژه در ریپوی خودش version-control می‌شود؛ در بکاپ ماشین کپی نمی‌شود.

---

## چرخه حیات یک ماشین

```
t=0        dispatch اجرا
t≈10s      prepare → matrix ساخته شد
t≈0.5–2m   runner allocate؛ مرحله ۱–۵ (SSH، Tailscale، gh)
t≈2–4m     کلون پروژه، restore ~/data، PHP+Composer
t≈4–7m     docker pull و بالا آمدن Postgres/MySQL/pgAdmin/Redis
t≈7–9m     9Router + Hermes + گیت‌وی تلگرام
t≈9–14m    سرویس‌ها آماده → 5 ساعت Keep-Alive
t≈+300m    خروج از حلقه → بکاپ (۱–۳ دقیقه) → Tailscale logout → پایان job
```

- بین پایان یک اجرا و cron بعدی حدود ۴۵–۵۵ دقیقه ماشین خاموش است.
- با «ری‌استارت (با بکاپ)» می‌توان بدون وقفه ماشین جدید را جایگزین کرد.
- **تحمل خطا:** مراحل ۷ (کلون پروژه)، ۸ (PHP)، ۹ (Docker)، ۱۰ (9Router) و ۱۱ (Hermes) `continue-on-error` هستند؛ اگر یکی شکست بخورد ماشین باز هم بالا می‌آید و SSH/Tailscale کار می‌کند (خطا در لاگ همان step دیده می‌شود). مراحل حیاتی (SSH، Tailscale، Keep-Alive، بکاپ، Logout) سخت‌گیرانه‌اند و بکاپ/خروج با `if: always()` اجرا می‌شوند. چک `MACHINE_STOP` هم با `timeout 20` محدود شده تا قطعی شبکه حلقه را نخواباند.
- `timeout-minutes: 330` سقف ایمنی است (باید بالاتر از Keep-Alive باشد تا مراحل `if: always()` بکاپ/خروج اجرا شوند).

---

## مراحل ورک‌فلو

فایل: `.github/workflows/machine.yml`

### job `prepare`
ورودی‌های dispatch و متغیرهای `MACHINE_COUNT`/`MACHINE_NAME` را می‌خواند؛ تعداد را به بازه ۱–۱۰ محدود و نام پایه را پاک‌سازی (حروف کوچک، `a-z0-9-`) می‌کند؛ خروجی: `matrix = {index: [1..N]}`, `base`, `count`, `skip`. اگر رویداد `schedule` باشد و `MANUAL_STOP=1`، `skip=1` می‌شود و job ماشین‌ها اجرا نمی‌شود (ماشینی ساخته نمی‌شود).

### job `machine` (matrix، حداکثر ۱۰ موازی)
متغیرهای محیطی: `MACHINE_NAME = <base>-<index>`, `MACHINE_INDEX`, `STOP_VARIABLE=MACHINE_STOP`, `PROJECT_REPO=vars.PROJECT_REPO`.

0. **Manual start clears the MANUAL_STOP flag** — فقط برای اجراهای غیر schedule: `MANUAL_STOP` را صفر می‌کند تا cron بعدی دوباره فعال شود.
1. **Checkout repository** — ریپوی ماشین (همین ریپو).
2. **Setup OpenSSH Server & set runner password** — نصب `openssh-server` و `rsync`؛ ست کردن رمز `runner` از `RUNNER_PASSWORD`؛ فعال کردن `PasswordAuthentication`؛ ری‌استارت ssh. اگر `RUNNER_PASSWORD` نباشد، fail فوری.
3. **Setup npm, PATH and environment variables persistently** — npm prefix `~/.npm-global`، اضافه به `PATH`، نوشتن `GH_TOKEN` (از `MY_PAT` یا `GITHUB_TOKEN`)، `INITIAL_PASSWORD` و `DB_PASSWORD` در `.bashrc`/`.profile`/`/etc/environment`.
4. **Purge stale Tailscale nodes** — اگر `TAILSCALE_API_KEY` باشد، نودهای Tailscale با نام `MACHINE_NAME` یا `MACHINE_NAME-<عدد>` را حذف می‌کند تا نام تازه برای ماشین جدید آزاد باشد.
5. **Connect Tailscale as exit node** — نصب Tailscale و `tailscale up --authkey=... --hostname=$MACHINE_NAME --advertise-exit-node --accept-routes --accept-dns`؛ بررسی اینکه دقیقاً با همان نام join شده؛ فعال کردن IP forwarding؛ چاپ IP و اطلاعات دسترسی.
6. **Authenticate gh CLI** — `gh auth login --with-token` با `MY_PAT` (یا `GITHUB_TOKEN`) و `gh auth setup-git`.
7. **Clone project repository** — اگر `PROJECT_REPO` خالی نباشد، به `/home/runner/workspace` کلون می‌شود.
7b. **Restore `~/data`** — از `machines/<name>/data` وگرنه `seed/data`.
8. **Install PHP 8.5 & Composer** — از PPA `ondrej/php` با افزونه‌های `cli fpm common mbstring xml mysql pgsql sqlite3 curl zip bcmath intl gd redis tokenizer fileinfo ctype` + Composer در `/usr/local/bin/composer`.
9. **Start Docker services** — `docker compose -f infra/compose.yml up -d` و انتظار برای ready شدن PostgreSQL (`pg_isready`) و MySQL (`mysqladmin ping`) تا ۱۲۰ ثانیه؛ سپس `ps`.
10. **Install 9router** — `npm i -g wreq-js 9router`، symlink در `/usr/local/bin`، بازیابی `~/.9router/db/data.sqlite` از `machines/<name>/9router/data.sqlite` وگرنه `seed/9router/data.sqlite`، اجرای `9router --tray --skip-update -p 20128` در پس‌زمینه و بررسی جواب HTTP.
11. **Install Hermes Agent** — نصب از `hermes-agent.nousresearch.com/install.sh`؛ بازیابی وضعیت از `machines/<name>/hermes` وگرنه `seed/hermes` (پوشه‌های `memories skills cron hooks platforms sessions kanban` + فایل‌های `SOUL.md config.yaml kanban.db state.db channel_directory.json gateway_state.json .skills_prompt_snapshot.json`)؛ ساخت `~/.hermes/.env` از سکرت‌ها؛ نصب MCPهای `context7` و `github`؛ اگر توکن تلگرام آن ماشین موجود بود، `hermes gateway run --replace` در پس‌زمینه و ارسال پیام seed (`seed/hermes/seed-message.txt`) با `hermes chat -q` و `hermes send --to telegram`.
    - انتخاب توکن: برای `MACHINE_INDEX=1` → `TELEGRAM_BOT_TOKEN_1` یا `TELEGRAM_BOT_TOKEN`؛ برای بقیه → فقط `TELEGRAM_BOT_TOKEN_<index>`.
11b. **Run the project (Laravel)** — اگر در `/home/runner/workspace` فایل `artisan` باشد: `.env` از `.env.example.mysql`/`.env.example` با override دیتابیس/ردیس به سرویس‌های داخلی، `composer install`، `npm install && npm run build`، `APP_KEY` پایدار در `~/data/.laravel_app_key`، بازیابی `machines/<name>/db/mysql-app.sql.gz` (یا seed) و `migrate --force` یا در نبود dump `migrate --seed --force`، سپس `php artisan serve --host=0.0.0.0 --port=8000` در پس‌زمینه.
12. **Server Keep-Alive (300m)** — ۳۰۰ بار `sleep 60`؛ هر دقیقه لیست متغیرها را می‌خواند و اگر `MACHINE_STOP` یا `MACHINE_STOP_<index>` برابر `github.run_id` همین اجرا بود حلقه را می‌شکند (مقدارهای اجرای قبلی نادیده گرفته می‌شوند؛ نیازی به پاک‌سازی نیست).
13. **Sync back to repo** (`if: always()`) — بکاپ Hermes (کپی تمیز)، دیتابیس 9Router به‌صورت **WAL-safe** (`sqlite3`: `PRAGMA wal_checkpoint(TRUNCATE); VACUUM INTO ...`؛ با fallback به کپی ساده)، پوشه `~/data` (با exclude/سقف)، **dump دیتابیس MySQL پروژه** (`machines/<name>/db/mysql-app.sql.gz`)، redact توکن‌ها، commit و push با retry (۶ بار، backoff + jitter برای چند ماشین هم‌زمان)؛ اگر push با `MY_PAT` رد شد (مثلاً `MY_PAT` مال حساب دیگری است که فقط pull دارد)، خودکار روی `GITHUB_TOKEN` (که `contents: write` دارد) سوییچ می‌کند و دوباره تلاش می‌کند؛ اگر باز هم نشد، fail با پیام و hint واضح. در مرحله ۱۲ چک `MACHINE_STOP` هم اول با `MY_PAT` و در صورت نبود دسترسی با `GITHUB_TOKEN` انجام می‌شود.
14. **Tailscale Logout** (`if: always()`) — آزاد کردن نام ماشین برای اجرای بعدی.

---

### کلید API پروایدرهای 9Router بدون ذخیره در بکاپ (ROUTER_SECRETS_JSON)

چون ریپو عمومی است و `scrub-secrets` هم رشته‌های شبیه توکن (مثل `sk-...`) را در بکاپ ماسک می‌کند، کلید API پروایدرها را مستقیم در دیتابیس 9Router ذخیره نکن. روش:

1. در سکرت‌های ریپو (`Settings → Secrets`) یک سکرت به نام `ROUTER_SECRETS_JSON` بساز؛ مقدارش یک شیء JSON است: `{"__TOKENHARBOR_API_KEY__":"<کلید واقعی>"}` (برای هر provider یک جفت placeholder/کلید).
2. در داشبورد 9Router (صفحه ساخت/ویرایش آن provider) در فیلد API Key، همان **placeholder** را بنویس (مثلاً `__TOKENHARBOR_API_KEY__`) و ذخیره کن.
3. از این به بعد هر بوت، بعد از restore دیتابیس (مرحله ۱۰)، اسکریپت `inject_router_secrets.py` همه‌جا در جدول‌های متنی دیتابیس (از جمله `providerConnections.data`) placeholder را با مقدار واقعی جایگزین می‌کند و بعد 9Router اجرا می‌شود.
4. در بکاپ بعدی هم فقط همان placeholder در دیتابیس می‌ماند (نه کلید واقعی و نه نسخه ماسک‌شده) → هم امن است هم در بوت بعدی درست کار می‌کند.

### پروژه Laravel (اجرای خودکار روی پورت ۸۰۰۰)

اگر `PROJECT_REPO` یک پروژه Laravel باشد (فایل `artisan` در ریشه داشته باشد)، ورک‌فلو در هر بوت (مرحله 11b) به‌صورت خودکار این کارها را انجام می‌دهد — نیاز به تنظیم دستی در Laravel نیست:

1. `.env` را از `.env.example.mysql` (یا `.env.example`) می‌سازد و مقادیر دیتابیس/ردیس را به سرویس‌های داخلی ماشین override می‌کند: `DB_HOST=127.0.0.1`، `DB_PORT=3306`، `DB_DATABASE=app`، `DB_USERNAME=app`، `DB_PASSWORD=RUNNER_PASSWORD`، `REDIS_HOST=127.0.0.1`، `REDIS_PASSWORD=` (خالی).
2. `composer install`، سپس اگر `package.json` بود `npm install` و `npm run build`.
3. `APP_KEY` را از `~/data/.laravel_app_key` برمی‌دارد (بار اول می‌سازد) تا بین بوت‌ها ثابت بماند.
4. دیتابیس: اگر `machines/<name>/db/mysql-app.sql.gz` (یا `seed/db/mysql-app.sql.gz`) موجود و سالم باشد restore می‌کند و `migrate --force` می‌زند؛ وگرنه `migrate --seed --force` (اولین بوت).
5. `php artisan serve --host=0.0.0.0 --port=8000` را در پس‌زمینه اجرا می‌کند.

دسترسی: `http://<tailscale-ip>:8000` یا با MagicDNS (`http://<name>:8000` مثل `http://box-1:8000`). لاگ: `/tmp/laravel.log`.
داده‌های دیتابیس در خاموشی با `mysqldump` در `machines/<name>/db/mysql-app.sql.gz` ذخیره و بوت بعدی restore می‌شود. ⚠️ این فایل هم مثل بقیه بکاپ‌ها در ریپوی (عمومی) فورک ذخیره می‌شود.

## بکاپ و بازیابی

```
seed/                        # داده اولیه برای اولین بوت هر نام جدید
  hermes/                    # SOUL.md, config.yaml, memories/, skills/, cron/, sessions/, kanban.db, state.db, ...
  hermes/seed-message.txt    # پیام اولیه‌ای که در بوت اول به Hermes/تلگرام فرستاده می‌شود
  9router/data.sqlite        # کلیدها (apiKeys)، کمبوها (combos)، مدل‌ها (kv/customModels)، تنظیمات (settings)
  data/                      # پوشه داده اولیه (خالی)
machines/<name>/             # بکاپ هر ماشین (پس از اولین خاموشی)
  hermes/
  9router/data.sqlite
  data/
  db/mysql-app.sql.gz        # dump دیتابیس MySQL (اگر پروژه Laravel باشد)
```

- **بوت:** `machines/<name>/...` اگر موجود باشد → وگرنه `seed/...`.
- **خاموشی:** کپی → scrub → commit `Sync <name> state` → push به شاخه اجرا (`GITHUB_REF_NAME`).
- هر ماشین فقط پوشه‌ی خودش (`machines/<name>/`) را می‌نویسد؛ push با retry برای هم‌زمانی چند ماشین.
- فایل `9router/data.sqlite` تمام تنظیمات 9Router را دارد؛ جدول‌های مهم: `apiKeys`, `combos`, `kv` (customModels, disabledModels), `settings`, `providerConnections`, `usageHistory`.
- **هر ماشین دیتابیس 9Router خودش را دارد:** `machines/<name>/9router/data.sqlite`. کمبویی که روی `box-1` عوض می‌کنی فقط در بکاپ همان `box-1` ذخیره می‌شود؛ `box-2` یا نام‌های جدید (`sandbox-*`) از بکاپ/seed خودشان می‌خوانند. `seed/9router/data.sqlite` هم کمبوی پیش‌فرض ماشین‌های جدید است (از نسخه فعلی: `code` با ۱۳ مدل رایگان `oc`).
- **بکاپ WAL-safe:** 9Router با SQLite در حالت WAL اجرا می‌شود؛ اگر فقط `data.sqlite` کپی شود، تغییرات آخر (مثلاً کمبویی که چند لحظه قبل عوض شده) ممکن است هنوز در `data.sqlite-wal` باشند و از دست بروند. الان قبل از کپی `PRAGMA wal_checkpoint(TRUNCATE)` و `VACUUM INTO` گرفته می‌شود و هنگام restore هم فایل‌های `-wal`/`-shm` قدیمی پاک می‌شوند.
- `scrub-secrets.mjs` الگوهای توکن‌مانند (`ghp_/gho_/github_pat_/sk-/AKIA/xox*/AIza`) را byte-safe خنثی می‌کند تا GitHub Push Protection جلوی push بکاپ را نگیرد.

---

## چند ماشین

- نام‌ها: `<base>-1` … `<base>-N` (مثلاً `box-1`, `box-2`, `box-3`).
- هر ماشین یک runner جدا، IP تیل‌اسکیل جدا، بکاپ جدا (`machines/box-1/…`) و در صورت تنظیم، ربات تلگرام جدا (`TELEGRAM_BOT_TOKEN_1..N`) دارد.
- همه از همان `PROJECT_REPO` کلون می‌گیرند و همان `TAILSCALE_AUTHKEY` و `MY_PAT` و `HERMES_CUSTOM_API_KEY` را استفاده می‌کنند.
- **هشدار git:** اگر چند ماشین روی یک شاخه از `PROJECT_REPO` commit/push کنند، ممکن است conflict بخورند؛ یا کارها را بین ماشین‌ها تقسیم کن، یا از شاخه‌های جدا استفاده کن.
- تست/آزمایش: با `machines=2` در Run workflow یا `MACHINE_COUNT=2`.

---

## خاموشی تمیز و ری‌استارت

- **خاموشی تمیز (کل فلیت):** متغیر `MACHINE_STOP` = **id اجرای فعلی** ست می‌شود (اپ این کار را با دکمه «خاموش کردن» انجام می‌دهد) → حداکثر تا ۱ دقیقه بعد همه ماشین‌های همان فلیت از Keep-Alive خارج می‌شوند → مرحله ۱۳ بکاپ → مرحله ۱۴ logout → job تمام. پرچم‌های قدیمی (id اجرای قبلی) روی اجرای جدید بی‌اثرند.
- **خاموشی تمیز (تک ماشین):** متغیر `MACHINE_STOP_<n>` = id اجرای فعلی → فقط ماشین شماره n خارج می‌شود؛ بقیه روشن می‌مانند. اپ روی هر کارت ماشین دکمه «خاموش کردن» دارد.
  - اپ هنگام «خاموش کردن» `MANUAL_STOP=1` هم ست می‌کند تا اجرای زمان‌بندی‌شده بعدی ماشین نسازد؛ «روشن کردن» (یا هر اجرای دستی) آن را صفر می‌کند.
  - اگر `MY_PAT` نباشد و `GITHUB_TOKEN` اجازه خواندن متغیرها را نداشته باشد، ماشین‌ها پرچم را نمی‌بینند؛ در آن حالت اپ اجرا را cancel می‌کند (بکاپ آن دور از دست می‌رود).
- **خاموشی فوری:** `gh run cancel <run-id>` یا دکمه خاموش کردن اپ در حالت fallback.
- **ری‌استارت با بکاپ:** `MACHINE_STOP=<run-id>` → انتظار تا پایان اجرای قبلی (بکاپ و logout) → `MANUAL_STOP=0` → dispatch جدید.

---

## تنظیمات 9Router و Hermes

- **9Router:** همه‌چیز در `9router/data.sqlite` است و بکاپ/restore می‌شود. کمبوها (مثلاً `code` با مدل‌های رایگان `oc/...`)، مدل‌های سفارشی (`kv` → `customModels`)، کلید API (`apiKeys` → `Default Key`)، providerها. هر تغییری در داشبورد `http://<ip>:20128` بدهی، در خاموشی بعدی در بکاپ ذخیره و در ماشین بعدی برمی‌گردد.
- **Hermes:** وضعیت در `~/.hermes` (memories, skills, cron, sessions, config.yaml, …) ذخیره و بکاپ می‌شود. `config.yaml` مدل را روی provider محلی `http://127.0.0.1:20128/v1` (مدل `code`) تنظیم کرده و کلید را از env می‌خواند (`HERMES_CUSTOM_127_0_0_1_20128_API_KEY`).
- **پروژه:** Hermes در `/home/runner/workspace` (کلون `PROJECT_REPO`) اجرا می‌شود؛ دستور `hermes chat -q "..."` برای استفاده از CLI.

---

## محدودیت‌ها و نکات امنیتی

- ریپوی فورک‌شده **عمومی** است ⇒ بکاپ‌ها (`machines/`, `seed/`، `~/data`) عمومی‌اند. فایل/دیتای حساس در `~/data` یا skill/حافظه‌ی Hermes نگذار. (اگر ریپوی خصوصی لازم داری باید جداگانه بسازی و محتویات را push کنی؛ دکمه فورک اپ عمومی می‌سازد.)
- GitHub Actions برای ریپوی عمومی رایگان است؛ سقف ۶ ساعت برای هر job (اینجا ۳۳۰ دقیقه) و ۲۰ job هم‌زمان در حساب.
- محدودیت ریپو: فایل >۱۰۰MB رد می‌شود؛ حجم ریپو بهتره <۱GB بماند (بکاپ `~/data` با سقف ۲۰۰MB و excludeها کنترل شده).
- سکرت‌ها هرگز در ریپو نیستند؛ فقط در زمان اجرا در env و `~/.hermes/.env` رانر قرار می‌گیرند و رانر بعد از job نابود می‌شود.
- `scrub-secrets.mjs` قبل از commit توکن‌ها را خنثی می‌کند.
- Tailscale auth key و `MY_PAT` را محدود/کوتاه‌عمر بگیر و در صورت لو رفتن باطل کن.

---

## ساختار ریپو

```
.github/
  scripts/scrub-secrets.mjs     # redact توکن‌ها قبل از commit
  workflows/machine.yml         # ورک‌فلوی اصلی
infra/
  compose.yml                   # PostgreSQL, pgAdmin, MySQL, Redis
seed/
  hermes/                       # وضعیت اولیه Hermes
  9router/data.sqlite           # تنظیمات اولیه 9Router
  data/.gitkeep
machines/                       # بکاپ هر ماشین (خودکار)
  .gitkeep
README.md
```

---

## سفارشی‌سازی

- **تعداد ماشین‌ها:** ورودی `machines` یا متغیر `MACHINE_COUNT` یا فیلد «تعداد ماشین‌ها» در اپ.
- **نام ماشین‌ها:** ورودی `base_name` یا `MACHINE_NAME` یا فیلد «پیشوند نام ماشین‌ها».
- **پروژه:** متغیر `PROJECT_REPO` (اپ: فیلد «ریپوی پروژه»).
- **سرویس‌های Docker:** `infra/compose.yml` را ویرایش کن (پورت/ایمیدج/سرویس جدید). رمز از `DB_PASSWORD` (= `RUNNER_PASSWORD`) خوانده می‌شود.
- **نرم‌افزار اضافه:** یک step در `machine.yml` اضافه کن (بعد از مرحله ۸/۹).
- **مدت روشن بودن:** `for i in {1..300}; do sleep 60; ...` (مرحله ۱۲) و `timeout-minutes` را متناسب نگه دار (Keep-Alive باید حداقل ۵–۱۰ دقیقه کمتر از timeout باشد).
- **زمان cron:** خط `cron: '0 */6 * * *'` (UTC).
- **بکاپ `~/data`:** الگوهای `--exclude` و سقف `--max-size` و `204800` (KB) در مرحله ۱۳.
- **seed:** محتوای `seed/hermes`، `seed/9router/data.sqlite`، `seed/data` را ویرایش کن تا ماشین‌های جدید از آن شروع کنند.

---

## عیب‌یابی

| نشانه | علت / راه‌حل |
|---|---|
| اجرا در مرحله ۲ fail می‌شود: `RUNNER_PASSWORD secret is not set` | سکرت `RUNNER_PASSWORD` را بساز. |
| `❌ TAILSCALE_AUTHKEY secret is not set` | سکرت `TAILSCALE_AUTHKEY` را بساز (Reusable). |
| `Joined as 'box-1-1' instead of 'box-1'` | نود جامانده در Tailscale همان نام را گرفته؛ `TAILSCALE_API_KEY` را ست کن تا purge خودکار انجام شود، یا نود را از پنل Tailscale حذف کن. |
| ماشین آنلاین است ولی 9Router/صفحه‌ها جواب نمی‌دهند | مراحل ۸–۱۱ (PHP، docker pull، نصب 9Router و Hermes) چند دقیقه طول می‌کشند؛ لاگ اجرا را ببین. برای دیدن سریع: `docker compose -f infra/compose.yml ps` یا `/tmp/9router.log` در SSH. |
| 9router روی 20128 بالا نیامد | `tail -50 /tmp/9router.log` در SSH؛ معمولاً مشکل نصب npm یا پورت. |
| گیت‌وی تلگرام نیست | `TELEGRAM_BOT_TOKEN_<index>` آن ماشین را بساز؛ در لاگ مرحله ۱۱ می‌نویسد «No Telegram bot token…». |
| خطای `409 Conflict` تلگرام | دو ماشین با یک توکن؛ برای هر ماشین توکن جدا (`TELEGRAM_BOT_TOKEN_2`, …) و `TELEGRAM_BOT_TOKEN` بدون شماره را فقط برای ماشین ۱ نگه دار. |
| کمبویی که در 9Router تنظیم کردم بعد از بوت بعدی به دیفالت برگشت | (۱) هر ماشین دیتابیس 9Router خودش را دارد: تغییر روی `box-1` روی `box-2`/`sandbox-*` اثری ندارد. (۲) اگر تغییر کمبو چند لحظه قبل از خاموشی داده شده باشد، قبلاً کپی ساده `data.sqlite` نوشته‌های WAL را از دست می‌داد — از نسخه فعلی بکاپ WAL-safe است (`VACUUM INTO`). برای ماشین‌های دیگر، همان کمبو را روی خودشان تنظیم کن یا `seed/9router/data.sqlite` را عوض کن. |
| خطا در مرحله «Sync hermes state…» / `permission denied` / `❌ PUSH FAILED` | ریپوی فورک مال حساب دیگری است ولی `MY_PAT` متعلق به حسابی است که فقط `pull` دارد (مثلاً فورک مال account B و MY_PAT مال account A). از نسخه `a0c310d` به بعد workflow خودکار روی `GITHUB_TOKEN` سوییچ می‌کند و push باید موفق شود. برای اینکه خاموشی تمیز/GitHub MCP هم درست کار کند، `MY_PAT` را از حساب **مالک فورک** بساز (`repo`+`workflow`) یا `MY_PAT` را حذف کن. همچنین محافظت شاخه (branch protection) نباید push ربات را ببندد. |
| `~/data backup is XMB (>200MB cap) — SKIPPED` | پوشه را سبک‌تر کن (فایل‌های بزرگ را بیرون بگذار یا در ریپوی پروژه/خارج از `data` نگه دار). |
| `⚠️ One of the databases did not report ready in time` | docker pull کند بوده؛ در SSH: `docker compose -f infra/compose.yml logs postgres` / `mysql`. |
| بکاپ `~/data` برنمی‌گردد | باید از قبل `machines/<name>/data` وجود داشته باشد (خاموشی موفق قبلی) یا فایل‌ها در `seed/data` باشد. |
| `MACHINE_STOP` اثر ندارد | `MY_PAT` نباشد؛ یا مقدارش را دستی `0` کن و دوباره امتحان کن. |

---

## تغییرات اخیر (Changelog)

- **`MANUAL_STOP`:** خاموشی دستی از اپ این پرچم را `1` می‌کند؛ اجراهای `schedule` تا Start دستی ماشین نمی‌سازند (اجرای دستی/workflow_dispatch پرچم را صفر می‌کند).
- **پرچم‌های خاموشی run-id محور:** `MACHINE_STOP` (کل فلیت) و `MACHINE_STOP_<n>` (تک‌ماشین) مقدارشان id اجرای هدف است (`github.run_id`)؛ مقدار قدیمی روی اجرای بعدی بی‌اثر است. اپ دکمه «خاموش کردن» تکی روی هر کارت ماشین دارد.
- **اجرای خودکار Laravel (مرحله 11b):** اگر پروژه `artisan` داشته باشد: `.env` از مثال + override دیتابیس/ردیس، `composer install`، `npm install && npm run build`، `APP_KEY` پایدار در `~/data/.laravel_app_key`، restore dump یا `migrate --seed`، `php artisan serve` روی `:8000`. بکاپ `mysqldump` در `machines/<name>/db/mysql-app.sql.gz`.
- **تزریق کلیدهای 9Router از سکرت (`ROUTER_SECRETS_JSON`):** مرحله ۱۰ بعد از restore و قبل از استارت 9Router، placeholderها را در دیتابیس با مقادیر واقعی از سکرت جایگزین می‌کند (اسکریپت پایتون، روی همه جدول‌ها/ستون‌های متنی)؛ بکاپ فقط placeholder را نگه می‌دارد (نه لو می‌رود، نه ماسک می‌شود).
- **بکاپ WAL-safe برای 9Router:** نصب `sqlite3` در مرحله ۲؛ در مرحله ۱۳ به‌جای `cp` ساده: `PRAGMA wal_checkpoint(TRUNCATE); VACUUM INTO ...` (با fallback)؛ در مرحله ۱۰ هنگام restore پاک‌کردن `-wal`/`-shm` قدیمی. اینطور تغییرات کمبو/تنظیمات 9Router که چند لحظه قبل از خاموشی انجام شده از دست نمی‌رود.
- **seed کمبو:** کمبوی `code` در `seed/9router/data.sqlite` به ۱۳ مدل رایگان `oc` به‌روز شد (همان لیست سفارشی box-1؛ بدون دو مدل disabled).
- **Fallback توکن بکاپ:** اگر push با `MY_PAT` رد شود (مثلاً `MY_PAT` مال حساب دیگری است)، خودکار به `GITHUB_TOKEN` (`contents: write`) سوییچ می‌شود.
- **رفع خاموشی فوری بعد از بوت:** در چک `MACHINE_STOP` (مرحله ۱۲) خروجی فقط اگر دقیقاً نام متغیر باشد قبول می‌شود؛ قبلاً متن خطای 403 گیت‌هاب (`Resource not accessible by integration` وقتی `GITHUB_TOKEN` یا `MY_PAT` غیرمالک نمی‌تواند variables را بخواند) به‌عنوان «توقف» تفسیر می‌شد و ماشین بلافاصله خاموش می‌شد.
- **نکته دسترسی:** `GITHUB_TOKEN` نمی‌تواند متغیرهای ریپو را بخواند؛ پس برای خاموشی تمیز (پرچم `MACHINE_STOP`) `MY_PAT` باید متعلق به حساب مالک ریپو باشد. بدون آن، اپ بعد از ۳ دقیقه اجرا را cancel می‌کند.
- **مقاوم‌سازی:** مراحل اختیاری (7, 8, 9, 10, 11) `continue-on-error`؛ چک `MACHINE_STOP` با `timeout 20`؛ مراحل بکاپ/خروج `if: always()`؛ push با retry + `pull --rebase`.
- **مستندات:** بخش‌های سکرت‌ها/متغیرها/پروژه Laravel/عیب‌یابی/Changelog به‌روز شد.

---

## سوالات متداول

**ماشین بعد از ۵ ساعت خاموش شد، چه می‌شود؟**
خروج از حلقه Keep-Alive ← بکاپ (`machines/<name>/`) ← Tailscale logout ← نابودی رانر. حدود ۴۵–۵۵ دقیقه بعد، cron بعدی ماشینی با همان نام و **IP جدید** با همان داده‌ها بالا می‌آورد. برای روشن شدن فوری، دستی اجرا کن (یا دکمه اپ).

**چرا IP هر بار عوض می‌شود؟**
رانر گیت‌هاب هر بار جدید است و IP تیل‌اسکیل هم جدید می‌گیرد؛ نام ماشین ثابت است و اپ IP جدید را از Tailscale پیدا می‌کند.

**داده‌های Hermes و 9Router کجا نگه‌داری می‌شوند؟**
در `machines/<name>/hermes/` و `machines/<name>/9router/data.sqlite` در همین ریپو، و برای ماشین‌های جدید از `seed/` شروع می‌شود.

**آیا نرم‌افزارهای نصب‌شده دستی بکاپ می‌شوند؟**
نه؛ هر بوت پکیج‌ها را از نو نصب می‌کند (PHP/Node/9Router/Hermes/دیتابیس‌ها). برای نگه‌داشتن فایل/برنامه‌ی خودت، آن را در `~/data` بگذار یا در ریپوی پروژه commit/push کن.

**آیا دیتابیس‌های Postgres/MySQL بکاپ می‌شوند؟**
خود دیتابیس‌ها روی دیسک موقت هستند؛ اگر می‌خواهی داده بماند، `pg_dump`/`mysqldump` را داخل `~/data` بنویس.

**چطور ببینم داخل ماشین چه خبر است؟**
`ssh runner@<ip>` (رمز `RUNNER_PASSWORD`)، یا لاگ اجرا در تب Actions گیت‌هاب.

---

*این README بخشی از ریپوی قالب است؛ اپ کنترل محلی در پوشه `github_server` است و README جداگانه دارد.*
