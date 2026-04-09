-- ============================================================
-- StockFlow — PostgreSQL Schema
-- Part 2: Database Design
-- ============================================================


-- ------------------------------------------------------------
-- Multi-tenant anchor
-- ------------------------------------------------------------
CREATE TABLE companies (
    id         SERIAL       PRIMARY KEY,
    name       VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);


-- ------------------------------------------------------------
-- Users (abbreviated — auth system is typically separate)
-- ------------------------------------------------------------
CREATE TABLE users (
    id         SERIAL       PRIMARY KEY,
    company_id INT          NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    email      VARCHAR(255) NOT NULL UNIQUE,
    role       VARCHAR(50)  NOT NULL DEFAULT 'staff',  -- staff | manager | admin
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_users_company ON users(company_id);


-- ------------------------------------------------------------
-- Warehouses — scoped to a company
-- ------------------------------------------------------------
CREATE TABLE warehouses (
    id         SERIAL       PRIMARY KEY,
    company_id INT          NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name       VARCHAR(255) NOT NULL,
    address    TEXT,
    is_active  BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_warehouses_company ON warehouses(company_id);


-- ------------------------------------------------------------
-- Products — company-scoped; SKU unique across the platform
-- ------------------------------------------------------------
CREATE TABLE products (
    id                   SERIAL         PRIMARY KEY,
    company_id           INT            NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name                 VARCHAR(255)   NOT NULL,
    sku                  VARCHAR(100)   NOT NULL UNIQUE,       -- platform-wide uniqueness
    price                NUMERIC(12, 2) NOT NULL CHECK (price >= 0),
    description          TEXT,
    category             VARCHAR(100),
    is_bundle            BOOLEAN        NOT NULL DEFAULT FALSE,
    low_stock_threshold  INT            NOT NULL DEFAULT 10 CHECK (low_stock_threshold >= 0),
    is_active            BOOLEAN        NOT NULL DEFAULT TRUE,
    created_at           TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    updated_at           TIMESTAMPTZ    NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_products_company ON products(company_id);
CREATE INDEX idx_products_sku     ON products(sku);


-- ------------------------------------------------------------
-- Bundle contents — self-referencing many-to-many
-- Allows kits/assortments composed of other products.
-- ------------------------------------------------------------
CREATE TABLE bundle_items (
    bundle_id    INT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    component_id INT NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity     INT NOT NULL DEFAULT 1 CHECK (quantity > 0),
    PRIMARY KEY (bundle_id, component_id),
    CHECK (bundle_id <> component_id)  -- no self-reference
);


-- ------------------------------------------------------------
-- Inventory — quantity per product per warehouse
-- ------------------------------------------------------------
CREATE TABLE inventory (
    id           SERIAL PRIMARY KEY,
    product_id   INT    NOT NULL REFERENCES products(id)   ON DELETE CASCADE,
    warehouse_id INT    NOT NULL REFERENCES warehouses(id) ON DELETE CASCADE,
    quantity     INT    NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (product_id, warehouse_id)   -- one row per product-warehouse pair
);
CREATE INDEX idx_inventory_product   ON inventory(product_id);
CREATE INDEX idx_inventory_warehouse ON inventory(warehouse_id);


-- ------------------------------------------------------------
-- Inventory transactions — immutable audit log of every change
-- Enables: audit trail, sales velocity, COGS, reorder history.
-- ------------------------------------------------------------
CREATE TABLE inventory_transactions (
    id           SERIAL      PRIMARY KEY,
    inventory_id INT         NOT NULL REFERENCES inventory(id) ON DELETE RESTRICT,
    change_qty   INT         NOT NULL,             -- positive = stock IN, negative = stock OUT
    reason       VARCHAR(50) NOT NULL,             -- 'sale' | 'purchase' | 'adjustment' | 'transfer'
    reference_id INT,                              -- nullable FK to orders / purchase_orders
    created_by   INT         REFERENCES users(id),
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_inv_txn_inventory   ON inventory_transactions(inventory_id);
CREATE INDEX idx_inv_txn_created_at  ON inventory_transactions(created_at);
-- Partial index for outbound transactions (used in sales velocity queries)
CREATE INDEX idx_inv_txn_sales ON inventory_transactions(inventory_id, created_at)
    WHERE change_qty < 0;


-- ------------------------------------------------------------
-- Suppliers — linked at company level
-- ------------------------------------------------------------
CREATE TABLE suppliers (
    id             SERIAL       PRIMARY KEY,
    company_id     INT          NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name           VARCHAR(255) NOT NULL,
    contact_email  VARCHAR(255),
    contact_phone  VARCHAR(50),
    lead_time_days INT          CHECK (lead_time_days >= 0),
    is_active      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_suppliers_company ON suppliers(company_id);


-- ------------------------------------------------------------
-- Product–Supplier relationship (many-to-many)
-- A product can have multiple suppliers; one can be preferred.
-- ------------------------------------------------------------
CREATE TABLE product_suppliers (
    product_id   INT            NOT NULL REFERENCES products(id)  ON DELETE CASCADE,
    supplier_id  INT            NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    unit_cost    NUMERIC(12, 2) CHECK (unit_cost >= 0),
    is_preferred BOOLEAN        NOT NULL DEFAULT FALSE,
    PRIMARY KEY (product_id, supplier_id)
);
CREATE INDEX idx_product_suppliers_product  ON product_suppliers(product_id);
CREATE INDEX idx_product_suppliers_supplier ON product_suppliers(supplier_id);
