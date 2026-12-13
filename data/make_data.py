"""Makes a fake shop's sales file, with some deliberately dirty rows."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

PRODUCTS = [("Red Car", "Vehicles", 499), ("Robot", "Electronics", 1999), ("Puzzle", "Games", 299),
            ("Doll", "Dolls", 599), ("Chess Set", "Games", 899), ("Drone", "Electronics", 4999)]
CITIES = ["Chennai", "Bengaluru", "Mumbai", "Delhi", "Hyderabad"]
FIELDS = ["order_id", "order_date", "customer_id", "city", "product", "category", "unit_price", "quantity"]


def make(path, rows=2000, seed=7):
    rng = random.Random(seed)
    city_of = {c: rng.choice(CITIES) for c in range(1, 201)}
    data = []
    for i in range(1, rows + 1):
        name, category, price = rng.choice(PRODUCTS)
        customer = rng.randint(1, 200)
        day = date(2025, 1, 1) + timedelta(days=rng.randrange(365))
        data.append(dict(zip(FIELDS, [i, day.isoformat(), customer, city_of[customer], name, category,
                                      price, rng.randint(1, 5)])))
    bad = [dict(data[0]),                                  # duplicate
           {**data[1], "order_id": rows + 1, "quantity": -2},
           {**data[2], "order_id": rows + 2, "order_date": "not-a-date"},
           {**data[3], "order_id": rows + 3, "customer_id": ""},
           {**data[4], "order_id": rows + 4, "unit_price": "abc"}]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        out = csv.DictWriter(f, FIELDS)
        out.writeheader()
        out.writerows(data + bad)


if __name__ == "__main__":
    make("data/sales_raw.csv")
    print("Wrote data/sales_raw.csv")
