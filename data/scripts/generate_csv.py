import numpy as np
import pandas as pd
from datetime import timedelta
from pathlib import Path

# Constants
NUM_ROWS = 5000
OUTPUT_PATH = Path("/Users/achal/ask-my-data/data/sales.csv")

# Set random seed for reproducibility
rng = np.random.default_rng(42)

# Generate dates for the last year
end_date = pd.Timestamp.today().normalize()
start_date = end_date - pd.Timedelta(days=364)
all_dates = pd.date_range(start=start_date, end=end_date, freq="D")

# Sample data
regions = ["North", "South", "East", "West"]
products = ["Widget", "Gadget", "Doohickey", "Thingamajig", "Contraption"]

# Generate random data
selected_dates = rng.choice(all_dates, size=NUM_ROWS)
selected_regions = rng.choice(regions, size=NUM_ROWS)
selected_products = rng.choice(products, size=NUM_ROWS)

# Generate sales and profit with realistic values
sales = rng.gamma(shape=2.0, scale=100.0, size=NUM_ROWS)
margin = rng.normal(loc=0.3, scale=0.1, size=NUM_ROWS)
profit = sales * margin

# Round monetary values to 2 decimals
sales = np.round(sales, 2)
profit = np.round(profit, 2)

# Create DataFrame with proper date formatting
df = pd.DataFrame({
    "date": pd.to_datetime(selected_dates).strftime("%Y-%m-%d"),  # ISO format for dates
    "region": selected_regions,
    "product": selected_products,
    "sales": sales,
    "profit": profit,
})

# Save as CSV with proper types
OUTPUT_PATH.parent.mkdir(exist_ok=True)
df.to_csv(OUTPUT_PATH, index=False)
print(f"Wrote {len(df)} rows to {OUTPUT_PATH}")

# Display sample and data info
print("\nFirst few rows:")
print(df.head())
print("\nColumn types:")
print(df.dtypes)
