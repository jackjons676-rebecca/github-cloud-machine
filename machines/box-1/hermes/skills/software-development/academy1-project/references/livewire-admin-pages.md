# Livewire admin CRUD page recipe (academy1)

Conventions that make new management pages match the existing project and pass the full suite on the first run.

## File and route
- One file per page: `resources/views/pages/<area>/⚡index.blade.php`, with
  `<?php ... new #[Layout('layouts::academy')] class extends Component { ... }
  ?>` followed by Blade markup. Route with
  `Route::livewire('/...', 'pages::<area>.index')->middleware('role:...')->name('...')`.
- Use `use Toast; use WithPagination;` and `Mary\Traits\Toast` for
  `$this->success(...)` / `$this->warning(...)`.
- Compute filtered rows and summary stats via `#[Computed]` methods
  (`$this->rows`, `$this->totals`); call `unset($this->rows, $this->totals)`
  after create/update/delete so the rendered page refreshes.
- Guard page-level preconditions in `mount()` with `abort_if(...)` when a user
  property must exist; avoid `render()` returning `view(...)` in single-file
  components.
- Manual delete-confirm modals are plain fixed overlays (`@if ($showDeleteModal)`
  + `wire:click="delete..."`), not only `<x-modal>`: match the expenses page
  pattern when you need confirmation text derived from the target row.

## Form, validation, dates
- Modal state: `$showFormModal`, `$editingId`, `$showDeleteModal`, `$deletingId`;
  `openCreate()`, `openEdit($id)`, `confirmDelete($id)`, `delete...()`.
- Call `resetForm()` (including `resetValidation()`) before filling edit fields
  or after saving, so stale errors/values do not leak into the next modal.
- Jalali date fields: string property, `App\Rules\ValidJalaliDate` rule; store
  `miladi_date(normalize_jalali_input($value))`; display
  `to_persian_digits(jalali_date($model->date, 'Y/m/d'))`. Reject Gregorian
  input: `normalize_jalali_input` turns `-` into `/` and plain validity checks
  accept year 2026 as a Jalali date.
- Numeric fields: `parse_integer()` / `parse_number()` after validation so
  Persian digits and `۱٬۲۵۰٬۰۰۰` become integers. Never pass raw strings to
  integer model columns.
- Call the model's own constructor/state-change methods (`Expense::record()`,
  `CourseEnrollment::confirm()`, `Discount::create()`), catch
  `Illuminate\Validation\ValidationException` and loop `errors()` into
  `$this->addError($field, $message)`.

## Per-action authorization (shared routes)
When one route lists several roles but only some may edit (e.g. curriculum
page: admin/deputy all courses, teacher only their own, staff/reception read),
put the check in the component, not just in the markup:
- `#[Computed] public function canManage(): bool` — `isPrivileged()`, explicit
  role comparisons, and ownership via the user's foreign key
  (`$user->teacher_id === $course->teacher_id`).
- Every mutating action starts with `abort_unless($this->canManage, 403, '...')`
  via a private `ensureCanManage()`; views hide buttons with `@if ($this->canManage)`
  and show a «فقط مشاهده» badge (R7: permission in code, not link hiding).
- Tests: `Livewire::actingAs($user)->test(...)->call('openCreate...')->assertForbidden()`
  for non-managers and delete/update actions too; ownership tested by giving the
  teacher one own course and one other-teacher course.

## Ordered child rows (chapters, items)
- `position` column with `creating` hook: `max(position)+1` when unset;
  model-level blank-title validation via `ValidationException`.
- Reorder action: find index, swap positions with the neighbour inside
  `DB::transaction`, then renumber all rows `1..n` so deletes/moves don't leave
  gaps; `unset($this->rows)` afterwards.
- Delete: FK `cascadeOnDelete` on children (chapter resources), renumber the
  rest, and test cascade + renumbering; disable up/down at `$loop->first/last`.
- `Rule::exists('table', 'id')->where('course_id', $this->course->id)` for
  pickers plus the same check in the model's `saving` hook so non-form writes
  cannot cross course boundaries.

## Scored criteria forms and deep-linked history
- For fixed criteria, back the form with an enum exposing `options()` and
  `scoreOptions()`. Initialize form arrays with
  `array_fill_keys(array_map(fn ($case) => $case->value, Enum::cases()), '')`;
  `array_column()` on enum case objects is not the way to extract values.
- Store criterion scores in a child table with a unique `(parent_id, criterion)`
  index, and recompute any cached aggregate (average/total) on the parent inside
  `DB::transaction` using `updateOrCreate` for the children. Enforce score
  bounds in the form *and* the child model `saving` hook so direct writes obey
  the same rule.
- For parent-page deep links into a filtered history, read `request('key')` in
  `mount()` only after confirming that key exists; invalid keys leave the filter
  empty rather than producing broken states.

## Tests
- Feature test with `Livewire::actingAs($user)->test('pages::<area>.index')`:
  cover role matrix via HTTP `get(route(...))` (403 for disallowed roles),
  create/edit/delete with confirmation, validation failures, and Jalali date
  round-trip (assert the Persian date is shown and the ISO date is absent from
  HTML).
- `assertDontSee()` sees `<x-select>` option labels too; pick row-unique text
  for negative assertions when the same names appear in filter dropdowns.
- Run the full `php artisan test` and `pint --test` before committing; filters
  can miss sidebar/menu regressions (`NavigationTest`).
- `expectsOutputToContain('فاکتورهای تازه: ۱')` needs the command to print
  Persian digits via `to_persian_digits()` — otherwise the assertion never matches.
