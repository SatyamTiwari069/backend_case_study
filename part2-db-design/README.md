# Part 2 — Database Design

## Files

| File | Description |
|------|-------------|
| `schema.sql` | Full PostgreSQL DDL — tables, constraints, indexes |
| `erd.md` | Entity-relationship description, design decisions, open questions |

## Quick Start

```bash
# Apply to a local Postgres instance
psql postgresql://user:password@localhost:5432/stockflow < schema.sql
```

## Tables

| Table | Purpose |
|-------|---------|
| `companies` | Multi-tenant anchor |
| `users` | Company-scoped users |
| `warehouses` | Physical locations, scoped to a company |
| `products` | Product catalog with SKU, price, threshold |
| `bundle_items` | Self-referencing join table for kit/bundle products |
| `inventory` | Quantity per product per warehouse |
| `inventory_transactions` | Immutable audit log of every stock change |
| `suppliers` | Supplier directory, scoped to a company |
| `product_suppliers` | Many-to-many product ↔ supplier with preferred flag |

## Key Constraints

- `products.sku` — `UNIQUE` platform-wide
- `inventory(product_id, warehouse_id)` — `UNIQUE` (one row per product-warehouse pair)
- `bundle_items` — `CHECK (bundle_id <> component_id)` prevents self-referencing bundles
- `inventory.quantity` — `CHECK (quantity >= 0)` prevents negative stock (remove if backorders are required)
- All money columns use `NUMERIC(12,2)` — no floating-point drift
