---
name: academy1-project
description: Use when working in the academy1 Laravel project.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [laravel, php, livewire, jalali, academy1]
    related_skills: [laravel-patterns, github]
---

# academy1 (Laravel academy management) project conventions

## When to Use
Load when implementing, testing, seeding, or committing anything in the `sadeghbiglar/academy1` Laravel repo (`/home/runner/workspace`). Covers branch/CI workflow, Persian/Jalali conventions, and pitfalls that already cost time.

Repo: `sadeghbiglar/academy1`, local at `/home/runner/workspace`.

## Branch & workflow
- Work only on `academy` (default branch `main` is stale; CI runs on push to `academy` and PR to `main`).
- Never leave a finished section uncommitted: this workspace is periodically reset externally to `main`, which destroys uncommitted files. Commit and push after every completed issue/part.
- One issue → one commit on `academy`, then push, then close the issue with a comment citing the commit and test counts. Immediately pull the next item from the queue; do not wait for the user.
- Issue queue order: `.academy/queue.json` (`next`, `done`). Update it with the commit. When the user raises a broad new requirement, split it into GitHub issues (`gh issue create`) and append them to `next` before implementing.
- Other actors also push closes to `academy`, so the queue can lag behind GitHub: before implementing the next queued item, run `gh issue view <n>` and `git log --oneline -3`, and skip straight past already-closed issues instead of reimplementing them.
- When the user asks for periodic progress reports during autonomous work, create a recurring `cronjob_manage` job (`schedule='every 2h'`, `deliver='origin'`, `workdir` set to the project) and keep working; see the cron section of the `hermes-agent` skill for prompt hygiene.
- `REQUIREMENTS.md` holds an implementation-status table — update the row for the section you changed.
- Each area has its own `docs/sections/NN-*.md`; add a new section doc plus a row in `docs/README.md` when documenting a new area, and update the section's doc (including its «باقی‌مانده» list) with every change.

## Quality gates (must be green before push)
- `php artisan test` (full suite; keep it green, incl. new feature tests) — run it BEFORE committing and before quoting a test count in the issue-close comment; filter runs hide cross-test regressions like `NavigationTest` menu checks that only fire on the full suite.
- `php vendor/laravel/pint/builds/pint --test`
- Do NOT pass a single `⚡*.blade.php` path to pint — it fails to parse it as PHP; run pint project-wide or on the directory instead.

## Persian conventions
- Persian UI text, Persian comments, Persian commit messages; English code identifiers.
- Display digits must be Persian: wrap numbers/dates in `to_persian_digits(...)`.
- Jalali dates: `jalali_date($gregorian)` for display, `miladi_date($jalaliString)` for storage; accept Persian-digit input with `to_english_digits()` before validation.
- `jalali_date()` returns LATIN digits — for display use `jalali_date_fa()` (returns Persian digits and `—` for null) instead of wrapping manually; keep raw `jalali_date()` for keys/comparisons/tests.
- Date inputs in forms: `<livewire:jalali-date-picker wire:model.live="prop" />` (ISO `Y-m-d` in the property), or Jalali text with `miladi_date()` as students page does.

## Pitfalls discovered
- sqlite `date` casts store `YYYY-MM-DD 00:00:00`: string `whereBetween`/`firstOrCreate(['date' => ...])` miss rows. Use `whereDate()` for comparisons and existence checks (bit us with holidays on the last day of a month).
- `DatabaseSeeder` uses `WithoutModelEvents` → model `saving` hooks are OFF during seeding (e.g. `Payroll::net` was not computed; set it manually on the model instance before `save()`).
- Livewire page components in this project are single-file: `resources/views/pages/<section>/⚡index.blade.php` with `new #[Layout('layouts::academy')] class extends Component {...}` then markup; maryUI components (`<x-modal wire:model=...>`, `<x-table>` with `@scope('actions', $row)`), `Mary\Traits\Toast` for `$this->success(...)`.
- Permission gate per section: `auth()->user()->canSee(Section::X)`; routes also use `role:` middleware.
- Factories exist for many but not all models (no Grade/Invoice/Payment/Expense/Discount factories) — create rows directly for those.
- Seeder convention: count-based top-up with a guard so second `db:seed` adds nothing; factory `unique()` national codes via `GeneratesNationalCode`.
- When tests need a valid Iranian national code, compute one or reuse a known valid one (e.g. `0440256054`); hard-coded guesses fail `IranianNationalCode`.
- The workspace may be reset to old `main` externally (even mid-session): if files or test classes seem missing, check `git branch --show-current` first, then `git fetch origin && git checkout -f -B academy origin/academy` — this discards an unrelated modified `package-lock.json` from the reset and restores all pushed work.
- Single-file Livewire pages (`⚡index.blade.php`) need the class block, `?>`, and then the Blade markup in that order; do not replace `?>` + markup with a `render()` heredoc, or Livewire's compiler fails to split the file (`Class contents not found`). For pages with computed data, declare `#[Computed]` methods (with a `mount()` guard when needed) and read `$this->prop` in the markup; defining `render()` that returns `view('pages.x.y', ...)` bypasses the compiled inline view and throws `View [...] not found` because the single-file virtual view is only registered by Livewire's compiler. See `references/livewire-admin-pages.md`.
- In Livewire tests, `TemporaryUploadedFile::move()` on `UploadedFile::fake()` throws `Could not move the file`; write bytes with `file_put_contents($destination, $this->upload->get())`, which works for both real and fake uploads. Store public uploads under `public/...` (the logo/avatar convention) to avoid needing `storage:link`; delete the old file on replace/remove.
- `User::getDisplayNameAttribute()` prefers `first_name.' '.last_name` over `name`; `User::factory()->create(['name' => 'فارسی'])` still shows the factory's random English first/last name. Set `first_name`/`last_name` explicitly in display-name tests.
- Jalali month keys must be enumerated by stepping integer `YYYY/MM` directly (shared helper `ProfitAndLoss::monthKeys`); iterating Gregorian months loses Jalali months that start mid-Gregorian-month (Dey begins 22 December) and leaks the previous Jalali month when a range starts mid-Gregorian-month.
- Before `gh issue create` for a gap, list open issues (`gh issue list --state open --limit 50`) and grep `REQUIREMENTS.md`/`docs/` for the same wording — earlier sessions already planned many gaps (teacher attendance, course topics, makeup sessions, CSV export), and creating a near-duplicate costs a close-as-duplicate cycle. Likewise check the code before planning a feature: `ExportService::csv` and CSV buttons already existed even though `REQUIREMENTS.md` marked CSV as missing.
- Admin-tier roles (`Role::SuperAdmin`, `Role::Admin`) are `isPrivileged()`: only `SuperAdmin` may create/edit/deactivate/delete privileged accounts, and `EnsureUserHasRole` lets `SuperAdmin` through every `role:` gate. Guard both the last privileged account and the last super admin; allow a user to edit their own account so self-deactivation/demotion errors stay meaningful.
- A section that belongs to one role only (e.g. the student portal's `Section::MyPortal`, gated by `role:student`) must be excluded from the Admin/SuperAdmin section list, and `User::canSee()` must not short-circuit on `is_admin ||` — otherwise the admin sidebar renders a link whose own route gate returns 403 and `NavigationTest` (menu links must open) goes red. Keep `Role::sections()` the single source for both menu visibility and gates.
- Some `Section` cases have no route yet (`Section::routeName()` is `null`): `route('<name>')` then throws `RouteNotFoundException` in tests. Check `routeName()`/`Route::has()` before asserting a URL in a test; a missing routeName is a candidate issue, and wiring it (`=> 'enrollments.index'`) is what makes the section appear in the sidebar for roles that see it.
- The seeded `admin@academy.test` account is a SuperAdmin; code that looks up "the admin" must use `whereIn('role', [Role::Admin->value, Role::SuperAdmin->value])`, not `where('role', Role::Admin)`.
- Password reset uses Laravel's stock broker: the `password_reset_tokens` table is already created by the initial `0001_01_01_000000_create_users_table` migration (grep migrations before adding another — duplicate create fails on migrate), `User` uses the `CanResetPassword` trait and overrides `sendPasswordResetNotification($token)` (untyped `$token`; a narrower `string` parameter is an incompatible override and kills PHPUnit with `Premature end of PHP process` without a stack trace), and `App\Rules\StrongPassword` (8+ chars, letter+digit) is applied in the users form, the change-password page and the reset controller — never to generated temp passwords.
- `normalize_jalali_input()` converts `-` to `/`, so `is_valid_jalali_date('2026-10-04')` returns true as Jalali year 2026. Validate Jalali form input with `App\Rules\ValidJalaliDate` (year 1300–1499 regex + `is_valid_jalali_date`; has static `passes()` for commands too) before calling `miladi_date()`, which throws `InvalidArgumentException` on bad input.
- `Morilog\Jalali\Jalalian` API traps: `addMonths(0)` throws `InvalidArgumentException` (`Provided "0" is not greater or equal than "1"`) — branch `$i === 0 ? $start : $start->addMonths($i)`; `Jalalian::fromFormat('Y/m/d', ...)` needs zero-padded month/day (`1405/7/01` throws `Undefined array key "year"` inside `CalendarUtils`), so build dates with `sprintf('%04d/%02d/01', $y, $m)`; use `->format('Y/m')` (zero-padded) for month keys instead of concatenating `getMonth()`.
- Some `pages/` components are split: the class lives in `⚡index.blade.php` but `render()` returns a separate view `resources/views/pages/<area>/index.blade.php` (courses does this). When adding form fields, patch the class (properties/validation/`resetCreateForm`/`openEdit`/save) AND the markup in `index.blade.php`, passing any new options array from `render()`.
- Adding a column to an existing model touches three places, not one: `$fillable`, `casts()` (plus a `use App\Enums\X;` import when casting to an enum — without it Laravel resolves `App\Models\X` and throws `Call to undefined cast [App\Models\X]`), and any form/validation that writes it. A column missing from `$fillable` is silently dropped by `create()` (stays `null`, test fails late), so check `$fillable` before debugging casts.
- When applying multi-part edits via `execute_code`, write each mutated string to disk in the same cell (`p.write_text(s)`); an inspection cell that mutates `s` but only prints a slice silently drops the import/fillable change and surfaces later as an undefined cast or null column.
- Don't assume a named factory state per role: `UserFactory` has `admin()` but no `deputy()`/`finance()`; other roles use `User::factory()->role(Role::Deputy)->create()` (`BadMethodCallException` otherwise). Grep the factory before using a state.
- Livewire action names are not uniform across pages: before writing tests, grep `public function` in the component. Courses uses `createCourse`, `editCourse($id)` and opens the create modal via `set('showCreateModal', true)`; other pages use `openCreate`/`openEdit`. Calling a guessed name fails with `BadMethodCallException` or `Method not found`.
- Reuse model entry points (`Expense::record()`, `CourseEnrollment::confirm()/cancel()`, `Discount` saving hooks) instead of rewriting their business rules in Livewire; catch `ValidationException` from the model and map `errors()` into `$this->addError($field, $message)` so the form shows the Persian reason. Parse user-entered amounts with `parse_integer()`/`parse_number()` (accepts Persian digits and thousand separators) before saving.
- `php artisan test` output can contain bytes that break Python `subprocess.run(..., text=True)` (`UnicodeDecodeError`); from `execute_code`, capture bytes (`capture_output=True`) and print `r.stdout.decode('utf-8', 'replace')`.
- Never hand-compute a weekday for a Jalali date in a test: off-by-one day shifts between Jalali and Gregorian dates make "obviously Saturday" fixtures land on Friday and fail room/attendance rules for the wrong reason. Derive it in code (`WeekDay::fromDate(new \DateTimeImmutable(miladi_date('1405/07/11')))`) or assert against the derived value instead of a literal; only then does a conflict test prove the rule under test.
- `ClassSession` already has a legacy string column `room`; the normalized `Room` relation is `roomRecord()` (not `room()`) because the column shadows a same-named relation. Read the display name with `roomName()` (relation first, legacy text fallback) and eager-load `roomRecord` in calendar/scheduler code.
- Recurring auto-generated rows (e.g. tuition invoices) need idempotency in two layers: a deterministic period key column checked before `create()`, plus a DB unique index on `(owner_id, source_id, period)` catching concurrent runs (`UniqueConstraintViolationException` → count as skipped). SQLite unique indexes allow multiple NULLs, so legacy manual rows with `period = null` stay unconstrained.
- In Livewire tests of pages with `<x-select>` filter options, `assertDontSee('...')` inspects the whole HTML including option labels; assert absence using text unique to the excluded table row, not a course/student name that also appears in a dropdown.
