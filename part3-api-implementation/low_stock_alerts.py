"""
Part 3 — Low-Stock Alerts endpoint.

GET /api/companies/<company_id>/alerts/low-stock

Assumptions:
  - "Recent sales activity" = outbound transactions in the last RECENT_DAYS days.
  - Low-stock threshold is stored as `products.low_stock_threshold` (per-product).
  - days_until_stockout = current_quantity / avg_daily_sales; null when avg = 0.
  - Only the preferred supplier is returned per alert (or null if none linked).
  - Bundle products are excluded (is_bundle = FALSE).
  - Caller is authenticated; company_id from URL is authorised against the session.
"""

import math
from datetime import datetime, timedelta

from flask import jsonify, g
from sqlalchemy import text

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RECENT_DAYS = 30   # Definition of "recent sales activity" — adjust as needed


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------
@app.route('/api/companies/<int:company_id>/alerts/low-stock', methods=['GET'])
@login_required
def low_stock_alerts(company_id: int):

    # 1. Authorization — requester must belong to the requested company
    if g.current_user.company_id != company_id:
        return jsonify({"error": "Forbidden"}), 403

    # 2. Verify the company exists
    company = Company.query.get(company_id)
    if not company:
        return jsonify({"error": "Company not found"}), 404

    cutoff = datetime.utcnow() - timedelta(days=RECENT_DAYS)

    # 3. Single SQL round-trip:
    #    - CTE aggregates outbound transaction totals per inventory row
    #      for the recent window (change_qty < 0 = stock leaving the warehouse).
    #    - Main query joins products, warehouses, and the preferred supplier,
    #      then filters to rows where quantity < threshold AND recent sales > 0.
    #    - Ordered by severity: lowest (quantity / threshold) ratio first.
    sql = text("""
        WITH recent_sales AS (
            SELECT
                inv.id AS inventory_id,
                COALESCE(
                    SUM(ABS(t.change_qty))
                        FILTER (WHERE t.change_qty < 0 AND t.created_at >= :cutoff),
                    0
                ) AS units_sold
            FROM inventory inv
            -- Only consider warehouses belonging to this company
            JOIN warehouses w ON w.id = inv.warehouse_id AND w.company_id = :company_id
            LEFT JOIN inventory_transactions t ON t.inventory_id = inv.id
            GROUP BY inv.id
        )
        SELECT
            p.id                  AS product_id,
            p.name                AS product_name,
            p.sku,
            w.id                  AS warehouse_id,
            w.name                AS warehouse_name,
            inv.quantity          AS current_stock,
            p.low_stock_threshold AS threshold,
            rs.units_sold,
            s.id                  AS supplier_id,
            s.name                AS supplier_name,
            s.contact_email       AS supplier_email
        FROM inventory inv
        JOIN recent_sales  rs  ON rs.inventory_id  = inv.id
        JOIN products      p   ON p.id             = inv.product_id
        JOIN warehouses    w   ON w.id             = inv.warehouse_id
        -- Preferred supplier only; LEFT JOIN so products without suppliers still appear
        LEFT JOIN product_suppliers ps ON ps.product_id   = p.id
                                      AND ps.is_preferred = TRUE
        LEFT JOIN suppliers         s  ON s.id            = ps.supplier_id
        WHERE
            w.company_id           = :company_id
            AND p.is_active        = TRUE
            AND p.is_bundle        = FALSE          -- exclude bundles (see README)
            AND w.is_active        = TRUE
            AND inv.quantity       < p.low_stock_threshold
            AND rs.units_sold      > 0              -- must have recent sales activity
        ORDER BY
            (inv.quantity::float / NULLIF(p.low_stock_threshold, 0)) ASC NULLS LAST
    """)

    rows = db.session.execute(sql, {
        "company_id": company_id,
        "cutoff": cutoff,
    }).fetchall()

    # 4. Build response, computing days_until_stockout per row
    alerts = []
    for row in rows:
        avg_daily_sales = row.units_sold / RECENT_DAYS

        # Guard against division by zero — returns null in JSON
        if avg_daily_sales > 0:
            days_until_stockout = math.ceil(row.current_stock / avg_daily_sales)
        else:
            days_until_stockout = None

        alerts.append({
            "product_id":          row.product_id,
            "product_name":        row.product_name,
            "sku":                 row.sku,
            "warehouse_id":        row.warehouse_id,
            "warehouse_name":      row.warehouse_name,
            "current_stock":       row.current_stock,
            "threshold":           row.threshold,
            "days_until_stockout": days_until_stockout,
            "supplier": {
                "id":            row.supplier_id,
                "name":          row.supplier_name,
                "contact_email": row.supplier_email,
            } if row.supplier_id else None,
        })

    return jsonify({
        "alerts":       alerts,
        "total_alerts": len(alerts),
    }), 200
