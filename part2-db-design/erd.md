# Entity-Relationship Description

## Entities and Relationships

```
companies
  │
  ├──< warehouses          (one company → many warehouses)
  ├──< users               (one company → many users)
  ├──< products            (one company → many products)
  └──< suppliers           (one company → many suppliers)

products
  │
  ├──< inventory           (one product → many inventory rows, one per warehouse)
  ├──< bundle_items        (one bundle product → many component products)
  └──< product_suppliers   (one product → many suppliers, via junction table)

warehouses
  └──< inventory           (one warehouse → many inventory rows)

inventory
  └──< inventory_transactions  (one inventory row → many transaction log entries)

suppliers
  └──< product_suppliers   (one supplier → many products, via junction table)

users
  └──< inventory_transactions  (one user → many transactions they created)
```

## Key Design Decisions

| Decision | Rationale |
|---|---|
| `sku` UNIQUE platform-wide | Prevents confusion in cross-company transfers; can be relaxed to company-scoped with a composite unique if needed |
| `NUMERIC(12,2)` for money | Avoids IEEE 754 floating-point drift on currency values |
| Separate `inventory_transactions` table | Immutable log enables audit trail, sales velocity calculation, COGS reporting without destructive updates to `inventory.quantity` |
| `bundle_items` self-referencing | Keeps `products` flat; kits can nest arbitrarily; circular reference guard via `CHECK (bundle_id <> component_id)` |
| `low_stock_threshold` on `products` | Threshold varies per product type (per spec); most flexible placement |
| Partial index on outbound transactions | `WHERE change_qty < 0` — sales velocity queries only scan sold records, not restocks |
| `is_preferred` on `product_suppliers` | Single-query lookup for the preferred supplier during alert generation |

## Open Questions for Product Team

1. Is SKU uniqueness platform-wide or per-company?
2. Can inventory go negative (are backorders supported)?
3. What is the exact definition of "recent sales activity" — last 30 days? configurable?
4. How are bundle stock levels reported — component-level or bundle-level inventory?
5. Do suppliers belong to the platform globally or per company?
6. Is there a concept of reserved / in-transit inventory?
7. What are the expected data volumes? (affects partitioning strategy for `inventory_transactions`)
8. Should `low_stock_threshold` also vary by warehouse, or only by product?
