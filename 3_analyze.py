import sqlite3
from pathlib import Path
import pandas as pd

with sqlite3.connect("harbor_pine.db") as con:
    df = pd.read_sql(Path("2_extract.sql").read_text(), con, parse_dates=["order_date"])

# 1. Clean
assert df.order_id.is_unique, "duplicate orders survived the extract"
df["region"] = df.region.str.strip().str.title()
missing = df.shipping_cost.isna()
typical = df.groupby(["category", "region"]).shipping_cost.transform("median")
df["shipping_cost"] = df.shipping_cost.fillna(typical)
df["shipping_estimated"] = missing

# 2. Define profit once, so every chart uses the same number
df["net_sales"] = df.gross_sales - df.discount
df["margin"] = (df.net_sales + df.shipping_fee - df.product_cost
                - df.shipping_cost - df.return_loss)
df["year"] = df.order_date.dt.year

# 3. What changed between 2024 and 2025?
t = df[df.year.isin([2024, 2025])].groupby("year")[
    ["gross_sales", "discount", "product_cost", "shipping_fee",
     "shipping_cost", "return_loss", "net_sales", "margin"]].sum()
d = t.loc[2025] - t.loc[2024]
bridge = pd.Series({
    "2024 margin": t.loc[2024, "margin"],
    "More sales after product cost": d.gross_sales - d.product_cost,
    "Bigger discounts": -d.discount,
    "Lost shipping fees": d.shipping_fee,
    "Higher shipping cost": -d.shipping_cost,
    "More returns": -d.return_loss,
    "2025 margin": t.loc[2025, "margin"]})
assert abs(bridge.iloc[:-1].sum() - bridge.iloc[-1]) < 0.01, "bridge does not tie"

print("rows", len(df), "estimated shipping", int(missing.sum()))
print(t[["net_sales", "margin"]].round(0))
print((t.margin / t.net_sales * 100).round(1))
print(bridge.round(0))
g = df[df.year.isin([2024, 2025])].groupby(["category", "region", "year"]).margin.sum().unstack()
g["change"] = g[2025] - g[2024]
print(g.round(0))
# Same months before and after the fix
w = df[df.order_date.dt.month.between(3, 8) & df.year.isin([2025, 2026])]
s = w.groupby("year").agg(orders=("order_id", "size"), net_sales=("net_sales", "sum"), margin=("margin", "sum"))
s["margin_pct"] = s.margin / s.net_sales * 100
print(s.round(1))
print(w[w.category == "Furniture"].groupby("year").agg(orders=("order_id", "size"), margin=("margin", "sum")).round(0))
m = df.groupby(df.order_date.dt.strftime("%Y-%m"))[["net_sales", "margin"]].sum()
print((m / 1000).round(0).to_string())

bridge.iloc[:-1].rename_axis("step").reset_index(name="amount").to_csv(
    "tableau_bridge.csv", index=False)
df.to_csv("tableau_orders.csv", index=False, float_format="%.2f")
