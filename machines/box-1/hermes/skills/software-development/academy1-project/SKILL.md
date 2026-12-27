---
name: academy1-project
description: Use when working in the academy1 Laravel project.
version: 1.0.0
author: hermes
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
- One issue → one commit on `academy`, then push, then close the issue with a comment citing the commit and test counts.
- Issue queue order: `.academy/queue.json` (`next`, `done`). Update it with the commit.
- `REQUIREMENTS.md` holds an implementation-status table — update the row for the section you changed.

## Quality gates (must be green before push)
- `php artisan test` (full suite; was 831 tests at last check)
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
- The workspace may be reset to old `main` externally: if files seem missing, `git switch -c academy --track origin/academy` (stash unrelated `package-lock.json` change first).
