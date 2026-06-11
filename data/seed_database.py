"""
Seed script — creates and populates the e-commerce SQLite database.
Run once: python data/seed_database.py
"""

import sqlite3
import random
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "ecommerce.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id   INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT UNIQUE NOT NULL,
    city          TEXT NOT NULL,
    country       TEXT NOT NULL,
    signup_date   DATE NOT NULL,
    segment       TEXT NOT NULL   -- 'Enterprise', 'SMB', 'Consumer'
);

CREATE TABLE IF NOT EXISTS categories (
    category_id   INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    department    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    product_id    INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    category_id   INTEGER REFERENCES categories(category_id),
    unit_price    REAL NOT NULL,
    stock_qty     INTEGER NOT NULL,
    supplier      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sales_reps (
    rep_id        INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    region        TEXT NOT NULL,
    hire_date     DATE NOT NULL,
    quota         REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id      INTEGER PRIMARY KEY,
    customer_id   INTEGER REFERENCES customers(customer_id),
    rep_id        INTEGER REFERENCES sales_reps(rep_id),
    order_date    DATE NOT NULL,
    status        TEXT NOT NULL,  -- 'completed', 'pending', 'cancelled', 'refunded'
    shipping_city TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    item_id       INTEGER PRIMARY KEY,
    order_id      INTEGER REFERENCES orders(order_id),
    product_id    INTEGER REFERENCES products(product_id),
    quantity      INTEGER NOT NULL,
    unit_price    REAL NOT NULL,  -- price at time of purchase
    discount_pct  REAL DEFAULT 0
);
"""

# ── seed data ──────────────────────────────────────────────────────────────────

CATEGORIES = [
    (1, "Laptops",        "Electronics"),
    (2, "Monitors",       "Electronics"),
    (3, "Keyboards",      "Accessories"),
    (4, "Mice",           "Accessories"),
    (5, "Headphones",     "Audio"),
    (6, "Webcams",        "Video"),
    (7, "Desk Chairs",    "Furniture"),
    (8, "Standing Desks", "Furniture"),
    (9, "Notebooks",      "Stationery"),
    (10,"Pens",           "Stationery"),
]

PRODUCTS = [
    (1,  "ProBook 14 Laptop",       1, 1199.99, 45,  "HP"),
    (2,  "UltraBook 15 Laptop",     1, 1499.99, 30,  "Dell"),
    (3,  "WorkStation Pro Laptop",  1, 1899.99, 20,  "Lenovo"),
    (4,  "27\" 4K Monitor",         2,  599.99, 80,  "LG"),
    (5,  "32\" Curved Monitor",     2,  799.99, 50,  "Samsung"),
    (6,  "Mechanical Keyboard Pro", 3,  149.99, 200, "Keychron"),
    (7,  "Compact Wireless KB",     3,   79.99, 300, "Logitech"),
    (8,  "Ergonomic Mouse",         4,   59.99, 400, "Logitech"),
    (9,  "Gaming Mouse",            4,   89.99, 150, "Razer"),
    (10, "Noise Cancelling ANC",    5,  349.99, 90,  "Sony"),
    (11, "Studio Headphones",       5,  199.99, 120, "Audio-Technica"),
    (12, "4K Webcam Pro",           6,  179.99, 75,  "Logitech"),
    (13, "HD Webcam Basic",         6,   69.99, 200, "Microsoft"),
    (14, "ErgoChair Pro",           7,  699.99, 40,  "Autonomous"),
    (15, "Classic Office Chair",    7,  299.99, 60,  "IKEA"),
    (16, "Adjustable Standing Desk",8,  899.99, 25,  "Uplift"),
    (17, "Bamboo Standing Desk",    8,  499.99, 35,  "FlexiSpot"),
    (18, "A5 Notebook Set (5pk)",   9,   24.99, 500, "Moleskine"),
    (19, "Premium Pen Set",        10,   34.99, 600, "Parker"),
    (20, "Ballpoint Bulk Pack",    10,   12.99, 800, "Bic"),
]

CUSTOMERS_SEED = [
    ("Alice Nguyen",    "alice@techcorp.com",     "New York",     "USA",   "Enterprise"),
    ("Bob Martinez",    "bob@startup.io",         "Austin",       "USA",   "SMB"),
    ("Carol Smith",     "carol@designco.com",     "London",       "UK",    "SMB"),
    ("David Lee",       "david@bigfirm.com",      "Toronto",      "Canada","Enterprise"),
    ("Eva Brown",       "eva@freelance.com",      "Berlin",       "Germany","Consumer"),
    ("Frank Wilson",    "frank@agency.net",       "Sydney",       "Australia","SMB"),
    ("Grace Kim",       "grace@mediahouse.com",   "Seoul",        "South Korea","Enterprise"),
    ("Henry Davis",     "henry@retail.com",       "Chicago",      "USA",   "SMB"),
    ("Isabel Garcia",   "isabel@consulting.mx",   "Mexico City",  "Mexico","SMB"),
    ("James Johnson",   "james@enterprise.uk",    "Manchester",   "UK",    "Enterprise"),
    ("Karen White",     "karen@studio.ca",        "Vancouver",    "Canada","Consumer"),
    ("Liam Taylor",     "liam@shop.au",           "Melbourne",    "Australia","Consumer"),
    ("Mia Anderson",    "mia@fintech.sg",         "Singapore",    "Singapore","Enterprise"),
    ("Noah Thomas",     "noah@ecom.fr",           "Paris",        "France","SMB"),
    ("Olivia Jackson",  "olivia@health.de",       "Munich",       "Germany","Enterprise"),
    ("Paul Harris",     "paul@media.us",          "Los Angeles",  "USA",   "Consumer"),
    ("Quinn Martin",    "quinn@saas.io",          "San Francisco","USA",   "Enterprise"),
    ("Rachel Lewis",    "rachel@law.uk",          "Birmingham",   "UK",    "SMB"),
    ("Sam Walker",      "sam@retail.ca",          "Montreal",     "Canada","SMB"),
    ("Tina Hall",       "tina@design.au",         "Brisbane",     "Australia","Consumer"),
    ("Uma Young",       "uma@tech.in",            "Bangalore",    "India", "Enterprise"),
    ("Victor Allen",    "victor@corp.jp",         "Tokyo",        "Japan", "Enterprise"),
    ("Wendy King",      "wendy@shop.nl",          "Amsterdam",    "Netherlands","SMB"),
    ("Xander Scott",    "xander@startup.br",      "São Paulo",    "Brazil","SMB"),
    ("Yara Green",      "yara@media.za",          "Cape Town",    "South Africa","Consumer"),
]

SALES_REPS = [
    (1, "Jordan Blake",   "North America", "2021-03-15", 250000),
    (2, "Morgan Chen",    "APAC",          "2020-07-01", 300000),
    (3, "Taylor Reed",    "Europe",        "2022-01-10", 200000),
    (4, "Riley Patel",    "North America", "2021-11-20", 275000),
    (5, "Cameron Diaz",   "LATAM",         "2023-02-28", 150000),
]

def random_date(start_days_ago: int, end_days_ago: int = 0) -> str:
    delta = random.randint(end_days_ago, start_days_ago)
    return (datetime.today() - timedelta(days=delta)).strftime("%Y-%m-%d")

def seed(conn: sqlite3.Connection):
    cur = conn.cursor()
    cur.executescript(SCHEMA)

    cur.executemany("INSERT OR IGNORE INTO categories VALUES (?,?,?)", CATEGORIES)
    cur.executemany("INSERT OR IGNORE INTO products VALUES (?,?,?,?,?,?)", PRODUCTS)
    cur.executemany("INSERT OR IGNORE INTO sales_reps VALUES (?,?,?,?,?)", SALES_REPS)

    # customers with random signup dates
    customer_rows = []
    for i, (name, email, city, country, segment) in enumerate(CUSTOMERS_SEED, start=1):
        customer_rows.append((i, name, email, city, country, random_date(730, 180), segment))
    cur.executemany("INSERT OR IGNORE INTO customers VALUES (?,?,?,?,?,?,?)", customer_rows)

    # orders + order_items
    statuses = ["completed"] * 7 + ["pending"] * 1 + ["cancelled"] * 1 + ["refunded"] * 1
    order_id = 1
    item_id  = 1
    for customer_id in range(1, 26):
        n_orders = random.randint(3, 12)
        for _ in range(n_orders):
            rep_id  = random.randint(1, 5)
            status  = random.choice(statuses)
            o_date  = random_date(365)
            city    = customer_rows[customer_id - 1][4]  # customer's country as proxy
            cur.execute(
                "INSERT OR IGNORE INTO orders VALUES (?,?,?,?,?,?)",
                (order_id, customer_id, rep_id, o_date, status, city)
            )
            # 1–5 line items per order
            n_items   = random.randint(1, 5)
            chosen    = random.sample(range(1, 21), k=n_items)
            for pid in chosen:
                price    = PRODUCTS[pid - 1][3]
                qty      = random.randint(1, 4)
                discount = random.choice([0, 0, 0, 5, 10, 15])
                cur.execute(
                    "INSERT OR IGNORE INTO order_items VALUES (?,?,?,?,?,?)",
                    (item_id, order_id, pid, qty, price, discount)
                )
                item_id += 1
            order_id += 1

    conn.commit()
    print(f"✓ Database seeded at {DB_PATH}")
    print(f"  customers : {cur.execute('SELECT COUNT(*) FROM customers').fetchone()[0]}")
    print(f"  products  : {cur.execute('SELECT COUNT(*) FROM products').fetchone()[0]}")
    print(f"  orders    : {cur.execute('SELECT COUNT(*) FROM orders').fetchone()[0]}")
    print(f"  order_items: {cur.execute('SELECT COUNT(*) FROM order_items').fetchone()[0]}")


if __name__ == "__main__":
    conn = sqlite3.connect(DB_PATH)
    seed(conn)
    conn.close()
