"""Creates a FICTIONAL warehouse (harbor_pine.db) for the Harbor & Pine case study."""
import sqlite3
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)

products = pd.DataFrame(
    [(1, "Furniture", 420, 0.52), (2, "Bedding", 130, 0.45),
     (3, "Kitchen", 95, 0.50), (4, "Decor", 65, 0.40)],
    columns=["product_id", "category", "list_price", "cost_ratio"])
products["unit_cost"] = (products.list_price * products.cost_ratio).round(2)

regions = ["Northeast", "Midwest", "South", "West"]
region_p = [0.25, 0.25, 0.27, 0.23]
bulky_freight = {"Northeast": 62, "Midwest": 48, "South": 70, "West": 118}
parcel = {"Northeast": 10, "Midwest": 8, "South": 11, "West": 15}

orders, returns, oid = [], [], 0
for month in pd.date_range("2024-01-01", "2026-08-01", freq="MS"):
    free_ship = pd.Timestamp("2025-03-01") <= month < pd.Timestamp("2026-03-01")
    fixed = month >= pd.Timestamp("2026-03-01")
    season = 1.25 if month.month in (11, 12) else 1.0
    base = {1: 420, 2: 650, 3: 700, 4: 750}
    if month.year >= 2025:
        base = {k: v * 1.05 for k, v in base.items()}
    for pid, n in base.items():
        if pid == 1 and free_ship: n *= 1.38
        if pid == 1 and fixed: n *= 1.10
        for _ in range(int(rng.poisson(n * season))):
            oid += 1
            p = products.iloc[pid - 1]
            p_reg = region_p
            if pid == 1 and free_ship:
                p_reg = [0.22, 0.20, 0.25, 0.33]
            region = str(rng.choice(regions, p=p_reg))
            qty = 1 if pid == 1 else int(rng.integers(1, 4))
            gross = round(float(p.list_price) * qty, 2)
            rate = rng.choice([0, .10, .20], p=[.62, .26, .12] if free_ship else [.68, .24, .08])
            discount = round(gross * float(rate), 2)
            freight = bulky_freight[region] if pid == 1 else parcel[region]
            freight = round(float(freight * rng.normal(1, .08)), 2)
            if pid == 1:
                fee = 0 if free_ship else (49 if fixed else 59)
            else:
                fee = 0 if (free_ship or gross >= 75) else 7
            date = month + pd.Timedelta(days=int(rng.integers(0, month.days_in_month)))
            orders.append((oid, date.strftime("%Y-%m-%d"), pid, region, qty,
                           gross, discount, fee, freight))
            rr = 0.07 if pid != 1 else (0.12 if free_ship else 0.08)
            if rng.random() < rr:
                # refund, plus freight back, minus the value of goods we can resell
                loss = (gross - discount) + freight - 0.6 * float(p.unit_cost) * qty
                returns.append((oid, round(float(loss), 2)))

orders = pd.DataFrame(orders, columns=[
    "order_id", "order_date", "product_id", "region", "quantity",
    "gross_sales", "discount", "shipping_fee", "shipping_cost"])
returns = pd.DataFrame(returns, columns=["order_id", "return_loss"])

# Realistic mess: inconsistent labels, missing carrier invoices, double-loaded rows
bad = rng.choice(len(orders), 900, replace=False)
orders.loc[bad[:400], "region"] = orders.loc[bad[:400], "region"].str.upper() + " "
orders.loc[bad[400:], "shipping_cost"] = np.nan
orders = pd.concat([orders, orders.sample(350, random_state=1)])

with sqlite3.connect("harbor_pine.db") as con:
    orders.to_sql("fact_orders", con, index=False, if_exists="replace")
    returns.to_sql("fact_returns", con, index=False, if_exists="replace")
    products[["product_id", "category", "unit_cost"]].to_sql(
        "dim_product", con, index=False, if_exists="replace")
print(len(orders), "order rows,", len(returns), "returns")
