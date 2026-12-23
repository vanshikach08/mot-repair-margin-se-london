"""
Takes a random 1,000 SE London car tests per year (seed 42) and every defect item linked to them.
"""
import os

import pandas as pd

N_PER_YEAR = 1000
SEED = 42
OUT_DIR = os.path.join("github_repo", "data", "sample")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    tests, items = [], []
    for year in (2023, 2024, 2025):
        t = pd.read_csv(os.path.join("dataset", f"mot_se_london_cars_{year}.csv"), dtype=str)
        s = t.sample(n=N_PER_YEAR, random_state=SEED)
        s.insert(0, "year", year)
        tests.append(s)
        ids = set(s["test_id"])
        it = pd.read_csv(os.path.join("dataset", f"mot_se_london_items_{year}.csv"), dtype=str)
        it = it[it["test_id"].isin(ids)].copy()
        # 2023 calls the location column location_id; 2024+ call it mot_test_rfr_location_type_id. Use one name.
        it = it.rename(columns={"location_id": "mot_test_rfr_location_type_id"})
        it.insert(0, "year", year)
        items.append(it)
        print(f"{year}: {len(s):,} tests sampled from {len(t):,} | {len(it):,} linked items")
    pd.concat(tests).to_csv(os.path.join(OUT_DIR, "sample_tests_2023_2025.csv"), index=False)
    pd.concat(items).to_csv(os.path.join(OUT_DIR, "sample_items_2023_2025.csv"), index=False)
    print("Saved to", OUT_DIR)


if __name__ == "__main__":
    main()
