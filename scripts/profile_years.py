"""
Compare the three filtered SE London car files (2023, 2024, 2025) 
"""
import os
import sys

import pandas as pd

FILES = {2023: os.path.join("dataset", "mot_se_london_cars_2023.csv"),
         2024: os.path.join("dataset", "mot_se_london_cars_2024.csv"),
         2025: os.path.join("dataset", "mot_se_london_cars_2025.csv")}
OUT = os.path.join("dataset", "docs", "profile_years.txt")
USECOLS = ["test_id", "vehicle_id", "test_date", "test_type", "test_result", "test_mileage",
           "postcode_area", "make", "model", "fuel_type", "cylinder_capacity", "first_use_date"]


def section(title):
    print("\n" + "=" * 70 + "\n" + title + "\n" + "=" * 70)


def main():
    frames = []
    for year, path in FILES.items():
        d = pd.read_csv(path, dtype=str, usecols=USECOLS)
        d["year"] = year
        frames.append(d)
    df = pd.concat(frames, ignore_index=True)
    df["test_date"] = pd.to_datetime(df["test_date"], errors="coerce")
    df["first_use_date"] = pd.to_datetime(df["first_use_date"], errors="coerce")
    df["mileage"] = pd.to_numeric(df["test_mileage"], errors="coerce")
    df["cc"] = pd.to_numeric(df["cylinder_capacity"], errors="coerce")
    df["age"] = (df["test_date"] - df["first_use_date"]).dt.days / 365.25

    section("Rows, vehicles, dates")
    g = df.groupby("year")
    print(pd.DataFrame({"rows": g.size(), "vehicles": g["vehicle_id"].nunique(),
                        "first": g["test_date"].min().dt.date, "last": g["test_date"].max().dt.date,
                        "dup_test_id": g["test_id"].apply(lambda s: int(s.duplicated().sum()))}).to_string())
    print("test_id shared across years:", int(df["test_id"].duplicated().sum()))
    v = df.groupby("vehicle_id")["year"].nunique()
    print("vehicles seen in 1 / 2 / 3 years:", v.value_counts().sort_index().to_dict())

    section("Missing values by year (share)")
    print(df.groupby("year")[["test_mileage", "make", "model", "fuel_type", "cylinder_capacity", "first_use_date"]]
          .apply(lambda x: x.isna().mean()).round(4).to_string())

    section("Data quality flags by year (counts)")
    print(pd.DataFrame({
        "mileage_0": g["mileage"].apply(lambda s: int((s == 0).sum())),
        "mileage_gt_400k": g["mileage"].apply(lambda s: int((s > 400000).sum())),
        "age_lt_0": g["age"].apply(lambda s: int((s < 0).sum())),
        "age_gt_30": g["age"].apply(lambda s: int((s > 30).sum())),
        "cc_0_or_missing": g["cc"].apply(lambda s: int(((s == 0) | s.isna()).sum())),
    }).to_string())

    section("Fuel type codes by year (counts)")
    print(pd.crosstab(df["fuel_type"].fillna("<missing>"), df["year"]).to_string())

    nt = df[df["test_type"] == "NT"].copy()
    nt["fail"] = (nt["test_result"] == "F").astype(int)
    nt["prs"] = (nt["test_result"] == "PRS").astype(int)

    section("First tests (NT): fail and PRS rate by year")
    print(nt.groupby("year").agg(n=("fail", "size"), fail=("fail", "mean"), prs=("prs", "mean")).round(4).to_string())

    section("Fail rate by age band and year (NT)")
    nt["age_band"] = pd.cut(nt["age"], [-1, 3, 5, 8, 11, 14, 18, 200],
                            labels=["<=3", "3-5", "5-8", "8-11", "11-14", "14-18", "18+"])
    print(nt.pivot_table(index="age_band", columns="year", values="fail", aggfunc="mean", observed=True).round(3).to_string())

    section("Fail rate by postcode area and year (NT)")
    print(nt.pivot_table(index="postcode_area", columns="year", values="fail", aggfunc="mean").round(3).to_string())

    section("Top 15 makes (share of NT tests) and their fail rate, all years")
    mk = nt.groupby("make").agg(n=("fail", "size"), fail=("fail", "mean"))
    mk["share"] = mk["n"] / mk["n"].sum()
    print(mk.sort_values("n", ascending=False).head(15).round(3).to_string())

    section("Top 15 make + model (NT tests, all years)")
    print(nt.groupby(["make", "model"]).size().sort_values(ascending=False).head(15).to_string())

    section("Median age and mileage by year (NT)")
    print(nt.groupby("year")[["age", "mileage"]].median().round(1).to_string())


if __name__ == "__main__":
    with open(OUT, "w", encoding="utf-8") as fh:
        sys.stdout = fh
        main()
    sys.stdout = sys.__stdout__
    print("Saved", OUT)
