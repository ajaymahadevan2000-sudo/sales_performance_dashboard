"""Create the sample sales data in data/raw.

The company and every record are made up. A fixed seed gives the same files each
time, and some common data problems are added on purpose for the SQL to clean.
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
REGIONS = {"South": 34, "West": 28, "North": 24, "East": 14}
GROWTH_2025 = {"South": 1.22, "West": 1.08, "North": 0.93, "East": 1.15}
SEASON = [0.9, 0.85, 1.0, 0.95, 0.95, 0.9, 0.95, 1.05, 1.1, 1.45, 1.35, 1.1]
PRODUCTS = [  # name, category, cost, list price (INR), popularity
    ("Laptop 14 inch", "Electronics", 41000, 49900, 5),
    ("Monitor 24 inch", "Electronics", 8600, 10900, 8),
    ("Wireless Headset", "Electronics", 2100, 3200, 12),
    ("Laser Printer", "Electronics", 11800, 14500, 4),
    ("Ergonomic Chair", "Furniture", 6900, 10800, 8),
    ("Standing Desk", "Furniture", 15200, 22900, 4),
    ("Filing Cabinet", "Furniture", 4700, 6900, 5),
    ("Bookshelf", "Furniture", 3600, 5400, 5),
    ("Copier Paper Box", "Supplies", 1050, 1500, 18),
    ("Ink Cartridge", "Supplies", 900, 1650, 16),
    ("Notebook Pack", "Supplies", 210, 420, 14),
    ("Desk Organiser", "Supplies", 330, 690, 10),
]
TARGETS = [
    ["South", 2024, 24000000], ["West", 2024, 20000000], ["North", 2024, 16000000], ["East", 2024, 9000000],
    ["South", 2025, 29000000], ["West", 2025, 24000000], ["North", 2025, 16500000], ["East", 2025, 11000000],
]


def write(name, header, rows):
    with open(RAW / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def pick(rng, weights):
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def main():
    rng = random.Random(2025)
    RAW.mkdir(parents=True, exist_ok=True)

    customers, region_of = [], {}
    for n in range(1, 601):
        cid, region = f"C{n:04d}", pick(rng, REGIONS)
        region_of[cid] = region
        messy = rng.choices([region, f" {region.lower()}", region.upper()], weights=[90, 5, 5])[0]
        customers.append([cid, pick(rng, {"Consumer": 50, "Small Business": 32, "Corporate": 18}), messy])
    segment_of = {c[0]: c[1] for c in customers}

    orders, items, order_no = [], [], 0
    day = date(2024, 1, 1)
    while day <= date(2025, 12, 31):
        for cid in rng.sample(list(region_of), 14):
            rate = 0.36 * SEASON[day.month - 1]
            if day.year == 2025:
                rate *= GROWTH_2025[region_of[cid]]
            if rng.random() > rate:
                continue
            order_no += 1
            oid = f"SO{order_no:05d}"
            text = day.strftime("%d/%m/%Y") if rng.random() < 0.06 else day.isoformat()
            orders.append([oid, text, cid, pick(rng, {"Online": 55, "Store": 30, "Sales Rep": 15})])
            if rng.random() < 0.015:
                orders.append(list(orders[-1]))  # exported twice
            lines = set(rng.choices(range(len(PRODUCTS)), weights=[p[4] for p in PRODUCTS], k=rng.randint(1, 4)))
            for p in sorted(lines):
                top = {"Consumer": 2, "Small Business": 4, "Corporate": 8}[segment_of[cid]]
                quantity = 0 if rng.random() < 0.005 else rng.randint(1, top)
                discount = rng.choices(["", "0", "0.05", "0.1", "0.15", "0.2"], weights=[4, 52, 16, 14, 8, 6])[0]
                items.append([oid, f"P{p + 1:02d}", quantity, PRODUCTS[p][3], discount])
        day += timedelta(days=1)

    write("customers", ["customer_id", "segment", "region"], customers)
    write("products", ["product_id", "product_name", "category", "unit_cost"],
          [[f"P{n:02d}", p[0], p[1], p[2]] for n, p in enumerate(PRODUCTS, 1)])
    write("orders", ["order_id", "order_date", "customer_id", "channel"], orders)
    write("order_items", ["order_id", "product_id", "quantity", "unit_price", "discount"], items)
    write("targets", ["region", "year", "target_revenue"], TARGETS)


if __name__ == "__main__":
    main()
