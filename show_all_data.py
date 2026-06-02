import pandas as pd
import os

base = r"C:\Users\b0961\Desktop\aqi-tw-personal-main\data"

files = {
    "Civil IoT (raw)": "raw_civil_iot.csv",
    "LASS-net (raw)": "raw_lass.csv",
    "EPA realtime (raw)": "raw_epa_realtime.csv",
    "Open-Meteo (clean)": "clean_open_meteo.csv",
}

for label, fname in files.items():
    path = os.path.join(base, fname)
    print(f"\n{'='*60}")
    print(f"[{label}] -> {fname}")
    print(f"Path: {path}")
    print(f"{'='*60}")

    if not os.path.exists(path):
        print("FILE NOT FOUND")
        continue

    df = pd.read_csv(path)
    print(f"Total rows: {len(df)}")
    print(f"Total columns: {len(df.columns)}")
    print(f"Columns: {list(df.columns)}")

    null_cols = df.isnull().sum()
    null_cols = null_cols[null_cols > 0]
    print(f"\nNull stats:")
    if null_cols.empty:
        print("  [OK] No null values")
    else:
        for col, cnt in null_cols.items():
            print(f"  {col}: {cnt}")

    print(f"\nFirst 3 rows:")
    print(df.head(3).to_string())
    print()