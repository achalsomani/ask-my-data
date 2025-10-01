import numpy as np
import pandas as pd
from pathlib import Path

NUM_ROWS = 5000
OUTPUT_PATH = Path("/Users/achal/ask-my-data/data/sales.parquet")

rng = np.random.default_rng(42)

end_date = pd.Timestamp.today().normalize()
start_date = end_date - pd.Timedelta(days=364)
all_dates = pd.date_range(start=start_date, end=end_date, freq="D")

regions = ["North", "South", "East", "West"]
products = ["Widget", "Gadget", "Doohickey", "Thingamajig", "Contraption"]

selected_dates = rng.choice(all_dates, size=NUM_ROWS)
selected_regions = rng.choice(regions, size=NUM_ROWS)
selected_products = rng.choice(products, size=NUM_ROWS)

sales = rng.gamma(shape=2.0, scale=100.0, size=NUM_ROWS)
margin = rng.normal(loc=0.3, scale=0.1, size=NUM_ROWS)
profit = sales * margin

sales = np.round(sales, 2)
profit = np.round(profit, 2)

df = pd.DataFrame(
    {
        "date": pd.to_datetime(selected_dates),
        "region": selected_regions,
        "product": selected_products,
        "sales": sales,
        "profit": profit,
    }
)

try:
    df.to_parquet(OUTPUT_PATH, index=False)
except Exception as exc:
    raise SystemExit(f"Failed to write parquet: {exc}")

print(f"Wrote {len(df)} rows to {OUTPUT_PATH}")
