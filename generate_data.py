"""Generate reproducible fictional e-commerce order lines; no real customer records."""
from pathlib import Path
import numpy as np
import pandas as pd

def generate():
    rng = np.random.default_rng(42)
    catalog = [("Cloud Headphones","Electronics",79,39),("Desk Lamp","Home",45,21),
        ("Canvas Backpack","Fashion",54,24),("Running Shoes","Fashion",95,48),
        ("Smart Watch","Electronics",149,80),("Ceramic Mug","Home",18,7),
        ("Yoga Mat","Fitness",32,12),("Travel Bottle","Fitness",25,9),
        ("Mechanical Keyboard","Electronics",110,55),("Linen Throw","Home",65,30)]
    rows = []
    order = 0
    for idx, start in enumerate(pd.date_range("2024-01-01", "2025-12-01",freq="MS")):
        count = int(100+idx*5+(45 if start.month in (11,12) else 0))
        for _ in range(count):
            order += 1
            date = start + pd.Timedelta(days=int(rng.integers(start.days_in_month)))
            customer = f"C{rng.integers(1,801):04d}"
            region = rng.choice(["Northeast","Midwest","South","West"],p=[.29,.20,.24,.27])
            for item in rng.choice(len(catalog),size=int(rng.integers(1,4)),replace=False):
                product, category, price, cost = catalog[item]
                rows.append([f"O{order:05d}", date.date(),customer,product,category,region,
                             int(rng.choice([1,2,3],p=[.75,.2,.05])),price,cost])
    return pd.DataFrame(rows,columns=["order_id","date","customer_id","product","category","region","quantity","unit_price","unit_cost"])

if __name__ == "__main__":
    target=Path(__file__).parent/"data"/"sample_orders.csv"
    target.parent.mkdir(exist_ok=True)
    generate().to_csv(target,index=False)
    print(target)
