# Part 3 — API Implementation: Low-Stock Alerts

## Endpoint

```
GET /api/companies/{company_id}/alerts/low-stock
```

## Files

| File | Description |
|------|-------------|
| `low_stock_alerts.py` | Flask endpoint implementation |
| `tests.py` | Unit / integration test stubs |

## Assumptions

| # | Assumption |
|---|-----------|
| 1 | "Recent sales activity" = at least one outbound transaction in the last **30 days** (configurable via `RECENT_DAYS`) |
| 2 | Low-stock threshold is the `low_stock_threshold` column on `products` |
| 3 | `days_until_stockout` = `current_quantity / avg_daily_sales`; returns `null` when avg is 0 (no recent sales) |
| 4 | Only the preferred supplier (or first linked supplier) is returned per alert |
| 5 | Bundle products (`is_bundle = TRUE`) are excluded — their alerts require component-level logic |
| 6 | Caller is authenticated; `company_id` from URL is verified against the session |

## Edge Cases Handled

| Scenario | Handling |
|----------|----------|
| `avg_daily_sales = 0` | `days_until_stockout` returns `null` — no division by zero |
| No supplier linked | `supplier` field is `null` — product still appears in alerts |
| Company does not exist | Returns `404` before executing the inventory query |
| Requester from another company | Returns `403` — no data leak across tenants |
| Bundle products | Excluded via `p.is_bundle = FALSE` in query |
| Inactive products | Excluded via `p.is_active = TRUE` in query |
| Product with `low_stock_threshold = 0` | Can never trigger an alert; should be validated on creation |
| Large result sets | Results ordered by severity; pagination (`?page`, `?limit`) should be added for scale |

## Example Response

```json
{
  "alerts": [
    {
      "product_id": 123,
      "product_name": "Widget A",
      "sku": "WID-001",
      "warehouse_id": 456,
      "warehouse_name": "Main Warehouse",
      "current_stock": 5,
      "threshold": 20,
      "days_until_stockout": 12,
      "supplier": {
        "id": 789,
        "name": "Supplier Corp",
        "contact_email": "orders@supplier.com"
      }
    }
  ],
  "total_alerts": 1
}
```
