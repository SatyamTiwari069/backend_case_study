"""
Part 1 — Fixed implementation of the create_product endpoint.

Issues resolved:
  1. Single atomic transaction (flush + one commit)
  2. Input validation for required fields, types, and value ranges
  3. SKU uniqueness check at application layer
  4. Warehouse existence and company-ownership check
  5. Authentication guard (@login_required)
  6. Correct HTTP status codes (201, 400, 404, 409, 500)
  7. Optional fields (description, category) handled with .get()
  8. Richer response body including sku, warehouse_id, initial_quantity
"""

from flask import request, jsonify, g
from decimal import Decimal, InvalidOperation
from sqlalchemy.exc import IntegrityError


# ---------------------------------------------------------------------------
# Helper — replace with real JWT / session auth in production
# ---------------------------------------------------------------------------
def get_current_company_id() -> int:
    return g.current_user.company_id


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------
@app.route('/api/products', methods=['POST'])
@login_required                          # Issue 5: authentication guard
def create_product():

    # Issue 2a: parse JSON safely — returns None on malformed body
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    company_id = get_current_company_id()

    # Issue 2b: required field presence check
    required_fields = ["name", "sku", "price", "warehouse_id", "initial_quantity"]
    missing = [f for f in required_fields if f not in data]
    if missing:
        return jsonify({"error": f"Missing required fields: {missing}"}), 400

    # Issue 2c: price must be a positive decimal (NUMERIC-safe)
    try:
        price = Decimal(str(data["price"]))
        if price <= 0:
            raise ValueError("price must be positive")
    except (InvalidOperation, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    # Issue 2d: initial_quantity must be a non-negative integer
    try:
        qty = int(data["initial_quantity"])
        if qty < 0:
            raise ValueError("initial_quantity cannot be negative")
    except (TypeError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    # Issue 3: check SKU uniqueness before inserting
    if Product.query.filter_by(sku=data["sku"]).first():
        return jsonify({"error": f"SKU '{data['sku']}' already exists"}), 409

    # Issue 4: verify warehouse exists and belongs to this company
    warehouse = Warehouse.query.filter_by(
        id=data["warehouse_id"],
        company_id=company_id,
    ).first()
    if not warehouse:
        return jsonify({"error": "Warehouse not found or access denied"}), 404

    # Issue 1: single atomic transaction — flush to get product.id,
    #           then one commit that writes both rows or neither.
    try:
        product = Product(
            name=data["name"],
            sku=data["sku"],
            price=price,
            company_id=company_id,
            description=data.get("description"),   # Issue 7: optional
            category=data.get("category"),          # Issue 7: optional
        )
        db.session.add(product)
        db.session.flush()          # assigns product.id without committing

        inventory = Inventory(
            product_id=product.id,
            warehouse_id=warehouse.id,
            quantity=qty,
        )
        db.session.add(inventory)
        db.session.commit()         # single commit — atomic

    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Database integrity error — possible duplicate"}), 409
    except Exception:
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500

    # Issue 6 + 8: 201 Created with useful context in body
    return jsonify({
        "message": "Product created successfully",
        "product_id": product.id,
        "sku": product.sku,
        "warehouse_id": warehouse.id,
        "initial_quantity": qty,
    }), 201
