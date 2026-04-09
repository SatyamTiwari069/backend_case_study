# Part 1 — Code Review & Debugging

## Summary

The original endpoint (`original_buggy.py`) compiles and runs but has eight issues
spanning correctness, security, and reliability. The fixed version (`fixed_endpoint.py`)
addresses all of them.

---

## Issues Found

### 1. No atomicity — two separate commits (Critical)

**Impact:** If the `Inventory` insert fails after the `Product` commit succeeds, the
database is left with a product that has no inventory record. There is no way to detect
or recover from this without manual intervention.

**Fix:** Use `db.session.flush()` to get the product ID, then issue a **single**
`db.session.commit()` at the end so both rows are written atomically.

---

### 2. No input validation or error handling (Critical)

**Impact:** Missing keys raise `KeyError` → unhandled 500. Malformed JSON returns
nothing. A caller can send `price="-50"` or `quantity="abc"` and the values silently
enter the database.

**Fix:** Use `request.get_json(silent=True)`, check for required fields, and validate
types and value ranges before touching the database.

---

### 3. No SKU uniqueness check at application layer (Critical)

**Impact:** If the DB has a `UNIQUE` constraint, an unhandled `IntegrityError` is
surfaced as a 500. If it doesn't, duplicate SKUs silently enter, breaking product
lookups across warehouses.

**Fix:** Query `Product.query.filter_by(sku=...)` before inserting and return a
`409 Conflict` immediately.

---

### 4. No warehouse existence / ownership check (High)

**Impact:** A caller can supply any `warehouse_id`—even one belonging to a different
company—causing data to be created under the wrong tenant.

**Fix:** Query `Warehouse` filtered by both `id` and `company_id` from the auth context.
Return `404` if not found.

---

### 5. No authentication or authorization (High)

**Impact:** Any unauthenticated caller can create products in any company's warehouse.

**Fix:** Add an `@login_required` guard. Scope all DB writes to `g.current_user.company_id`.

---

### 6. Wrong HTTP status codes (High)

**Impact:** Success returns `200 OK` instead of `201 Created`. Errors return no status
code, so clients cannot distinguish success from failure programmatically.

**Fix:** Return `201` on success, `400` for bad input, `404` for not found, `409` for
conflict, `500` for unexpected errors.

---

### 7. Optional fields not handled (Medium)

**Impact:** Fields like `description` and `category` that the schema likely supports are
silently ignored; clients have no way to set them.

**Fix:** Use `data.get("field_name")` for optional fields.

---

### 8. Response missing useful context (Medium)

**Impact:** The caller only receives `product_id`. For a multi-warehouse system the
client also needs the inventory record ID, warehouse ID, and initial quantity to do
anything meaningful with the new product.

**Fix:** Include `sku`, `warehouse_id`, and `initial_quantity` in the response body.

---

## Files

| File | Description |
|------|-------------|
| `original_buggy.py` | Unchanged original code for reference |
| `fixed_endpoint.py` | Corrected implementation with inline comments |
