# StockFlow — B2B Inventory Management Assessment

**Role:** Backend / Full-Stack Intern Assessment  
**System:** StockFlow — multi-warehouse inventory management for B2B SaaS  
**Stack:** Python 3.11 · Flask · SQLAlchemy · PostgreSQL

---

## Repository Structure

```
stockflow-assessment/
├── part1-code-review/
│   ├── README.md              # Issues identified + explanations
│   ├── original_buggy.py      # Original code (unchanged, for reference)
│   └── fixed_endpoint.py      # Corrected implementation
│
├── part2-db-design/
│   ├── README.md              # Design decisions + open questions
│   ├── schema.sql             # Full DDL (PostgreSQL)
│   └── erd.md                 # Entity-relationship description (text ERD)
│
├── part3-api-implementation/
│   ├── README.md              # Approach, assumptions, edge cases
│   ├── low_stock_alerts.py    # Endpoint implementation
│   └── tests.py               # Unit / integration test stubs
│
└── README.md                  # This file
```

---

## How to Run Locally

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/stockflow-assessment.git
cd stockflow-assessment

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install flask flask-sqlalchemy psycopg2-binary

# 4. Set up Postgres and configure DATABASE_URL
export DATABASE_URL="postgresql://user:password@localhost:5432/stockflow"

# 5. Apply schema
psql $DATABASE_URL < part2-db-design/schema.sql
```

---

## Assessment Parts

| Part | Topic | File(s) |
|------|-------|---------|
| 1 | Code Review & Debugging | `part1-code-review/` |
| 2 | Database Design | `part2-db-design/` |
| 3 | API Implementation | `part3-api-implementation/` |
