p = 'README.md'
s = open(p, encoding='utf-8').read()


def rep(old, new):
    global s
    assert old in s, 'NOT FOUND:\n' + old[:160]
    s = s.replace(old, new, 1)


# 1. variables table: MANUAL_STOP + stop flags
rep(
    "| `MACHINE_STOP` | `0` | پرچم داخلی خاموشی تمیز. توسط اپ/شما روی `1` ست می‌شود → ماشین‌ها از Keep-Alive خارج می‌شوند تا بکاپ و logout اجرا شود. قبل از dispatch بعدی باید `0` شود (اپ خودش انجام می‌دهد). |",
    "| `MANUAL_STOP` | خالی | اگر `1` باشد، اجراهای **زمان‌بندی‌شده (schedule)** ماشین نمی‌سازند تا وقتی کاربر دستی Start کند (اجرای دستی/workflow_dispatch همیشه کار می‌کند و پرچم را صفر می‌کند). اپ هنگام «خاموش کردن» این را `1` و هنگام «روشن کردن» `0` می‌کند. |\n"
    "| `MACHINE_STOP` | — | پرچم خاموشی کل فلیت: مقدارش **id اجرای هدف** است (`${{ github.run_id }}`). وقتی با اجرای فعلی برابر باشد همه ماشین‌ها از Keep-Alive خارج می‌شوند. مقدار قدیمیِ جامانده روی اجرای بعدی اثری ندارد. |\n"
    "| `MACHINE_STOP_<n>` | — | پرچم خاموشی فقط ماشین شماره n (مثلاً `MACHINE_STOP_2`) با همان منطق id اجرا. |",
)

# 2. steps list
rep(
    "- `machine` (برای هر ماشین، موازی):\n  1. Checkout ریپو\n",
    "- `machine` (برای هر ماشین، موازی):\n"
    "  0. اگر اجرا دستی باشد `MANUAL_STOP` را صفر می‌کند\n"
    "  1. Checkout ریپو\n",
)
rep(
    "  12. نصب Hermes + بازیابی وضعیت + MCPها + گیت‌وی تلگرام (اگر توکن دارد)\n"
    "  13. Keep-Alive 300 دقیقه (چک `MACHINE_STOP`)\n"
    "  14. بکاپ و push\n"
    "  15. خروج از Tailscale\n",
    "  12. نصب Hermes + بازیابی وضعیت + MCPها + گیت‌وی تلگرام (اگر توکن دارد)\n"
    "  12b. اجرای پروژه Laravel: `.env`، `composer install`، `npm install && npm run build`، بازیابی dump یا `migrate --seed`، `php artisan serve` روی `:8000`\n"
    "  13. Keep-Alive 300 دقیقه (چک `MACHINE_STOP` / `MACHINE_STOP_<n>` برابر با `github.run_id`)\n"
    "  14. بکاپ و push (Hermes + 9Router + `~/data` + dump دیتابیس MySQL پروژه)\n"
    "  15. خروج از Tailscale\n",
)

# 3. add Laravel section before 'بکاپ و بازیابی'
rep(
    "## بکاپ و بازیابی\n",
    "### پروژه Laravel (اجرای خودکار روی پورت ۸۰۰۰)\n\n"
    "اگر `PROJECT_REPO` یک پروژه Laravel باشد (فایل `artisan` در ریشه داشته باشد)، ورک‌فلو در هر بوت (مرحله 11b) به‌صورت خودکار این کارها را انجام می‌دهد — نیاز به تنظیم دستی در Laravel نیست:\n\n"
    "1. `.env` را از `.env.example.mysql` (یا `.env.example`) می‌سازد و مقادیر دیتابیس/ردیس را به سرویس‌های داخلی ماشین override می‌کند: `DB_HOST=127.0.0.1`، `DB_PORT=3306`، `DB_DATABASE=app`، `DB_USERNAME=app`، `DB_PASSWORD=RUNNER_PASSWORD`، `REDIS_HOST=127.0.0.1`، `REDIS_PASSWORD=` (خالی).\n"
    "2. `composer install`، سپس اگر `package.json` بود `npm install` و `npm run build`.\n"
    "3. `APP_KEY` را از `~/data/.laravel_app_key` برمی‌دارد (بار اول می‌سازد) تا بین بوت‌ها ثابت بماند.\n"
    "4. دیتابیس: اگر `machines/<name>/db/mysql-app.sql.gz` (یا `seed/db/mysql-app.sql.gz`) موجود و سالم باشد restore می‌کند و `migrate --force` می‌زند؛ وگرنه `migrate --seed --force` (اولین بوت).\n"
    "5. `php artisan serve --host=0.0.0.0 --port=8000` را در پس‌زمینه اجرا می‌کند.\n\n"
    "دسترسی: `http://<tailscale-ip>:8000` یا با MagicDNS (`http://<name>:8000` مثل `http://box-1:8000`). لاگ: `/tmp/laravel.log`.\n"
    "داده‌های دیتابیس در خاموشی با `mysqldump` در `machines/<name>/db/mysql-app.sql.gz` ذخیره و بوت بعدی restore می‌شود. ⚠️ این فایل هم مثل بقیه بکاپ‌ها در ریپوی (عمومی) فورک ذخیره می‌شود.\n\n"
    "## بکاپ و بازیابی\n",
)

# 4. backup layout add db/
rep(
    "machines/<name>/             # بکاپ هر ماشین (پس از اولین خاموشی)\n  hermes/  9router/data.sqlite  data/\n",
    "machines/<name>/             # بکاپ هر ماشین (پس از اولین خاموشی)\n  hermes/  9router/data.sqlite  data/  db/mysql-app.sql.gz (اگر پروژه Laravel باشد)\n",
)

# 5. stop semantics section
rep(
    "- **خاموشی تمیز:** کسی (اپ یا دستی) متغیر `MACHINE_STOP=1` را ست می‌کند → حداکثر تا ۱ دقیقه بعد همه ماشین‌های همان فلیت از Keep-Alive خارج می‌شوند → مرحله ۱۳ بکاپ → مرحله ۱۴ logout → job تمام.\n",
    "- **خاموشی تمیز (کل فلیت):** متغیر `MACHINE_STOP` = **id اجرای فعلی** ست می‌شود (اپ این کار را با دکمه «خاموش کردن» انجام می‌دهد) → حداکثر تا ۱ دقیقه بعد همه ماشین‌های همان فلیت از Keep-Alive خارج می‌شوند → مرحله ۱۳ بکاپ → مرحله ۱۴ logout → job تمام. پرچم‌های قدیمی (id اجرای قبلی) روی اجرای جدید بی‌اثرند.\n"
    "- **خاموشی تمیز (تک ماشین):** متغیر `MACHINE_STOP_<n>` = id اجرای فعلی → فقط ماشین شماره n خارج می‌شود؛ بقیه روشن می‌مانند. اپ روی هر کارت ماشین دکمه «خاموش کردن» دارد.\n",
)
rep(
    "  - بعد از پایان، قبل از هر dispatch جدید `MACHINE_STOP` باید `0` شود (اپ این کار را انجام می‌دهد).\n",
    "  - اپ هنگام «خاموش کردن» `MANUAL_STOP=1` هم ست می‌کند تا اجرای زمان‌بندی‌شده بعدی ماشین نسازد؛ «روشن کردن» (یا هر اجرای دستی) آن را صفر می‌کند.\n",
)

open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('repo README patched OK')
