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
