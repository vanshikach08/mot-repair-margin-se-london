"""
Filter DVSA open MOT result files to South-East London cars, one year at a time.
"""
import csv
import glob
import os
import re
import sys

import pandas as pd


################### SETTINGS

FILE_PATTERN = "dft_test_result_extracts_2024\\dft_test_result_extract_2024*"
OUTPUT_FILE = "mot_se_london_cars_2024.csv"

POSTCODE_AREAS = {"SE", "BR", "CR", "DA"}
TEST_CLASSES = {"4"}                  # 4 = cars and light vans
RESULTS_TO_KEEP = {"P", "F", "PRS"}   # drops abandoned tests (ABA, ABR)
KEEP_TEST_TYPES = {"NT", "RT"}        # normal test, retest

# Output columns, identical for every year (2024+ completed_date is dropped).
COLUMNS = ["test_id", "vehicle_id", "test_date", "test_class_id", "test_type", "test_result",
           "test_mileage", "postcode_area", "make", "model", "colour", "fuel_type",
           "cylinder_capacity", "first_use_date"]



DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")
INT_RE = re.compile(r"^\d+$")


def detect_separator(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        first = f.readline()
    if "|" in first:
        return "|"
    if "," in first:
        return ","
    raise SystemExit(f"Cannot tell the separator of {path}. First line: {first[:120]!r}")


def looks_valid(rec):
    """Checks on fields that never contain free text. Used to accept a repaired row."""
    return (INT_RE.match(rec["test_id"]) is not None
            and INT_RE.match(rec["vehicle_id"]) is not None
            and DATE_RE.match(rec["test_date"]) is not None
            and (rec["test_mileage"] == "" or INT_RE.match(rec["test_mileage"]) is not None)
            and (rec["cylinder_capacity"] == "" or INT_RE.match(rec["cylinder_capacity"]) is not None)
            and (rec["first_use_date"] == "" or DATE_RE.match(rec["first_use_date"]) is not None)
            and len(rec["fuel_type"]) <= 30)


def repair(parts, header):
    """Rebuild a row with too many fields by merging the extras into the model name.
    Fields before and after 'model' are taken from the two ends of the row."""
    n_extra = len(parts) - len(header)
    i_model = header.index("model")
    left = parts[:i_model]
    right = parts[i_model + 1 + n_extra:]
    model = ",".join(parts[i_model:i_model + 1 + n_extra])
    return dict(zip(header, left + [model] + right))


def main():
    global FILE_PATTERN, OUTPUT_FILE
    if len(sys.argv) == 3:
        FILE_PATTERN, OUTPUT_FILE = sys.argv[1], sys.argv[2]
    elif len(sys.argv) != 1:
        raise SystemExit("Use: py -3.10 filter_mot_years.py [FILE_PATTERN OUTPUT_FILE]")
    print(f"Pattern: {FILE_PATTERN} -> {OUTPUT_FILE}")

    files = sorted(f for f in glob.glob(FILE_PATTERN) if os.path.isfile(f))
    if not files:
        raise SystemExit(f"No files match '{FILE_PATTERN}'.")

    rejects_file = os.path.splitext(OUTPUT_FILE)[0] + "_rejects.txt"
    repaired_file = os.path.splitext(OUTPUT_FILE)[0] + "_repaired.txt"   # raw line of every repaired row, for checking
    kept = []
    totals = {"rows": 0, "kept": 0, "repaired": 0, "rejected": 0}

    with open(rejects_file, "w", encoding="utf-8", newline="") as rej, \
            open(repaired_file, "w", encoding="utf-8", newline="") as rep:
        for f in files:
            sep = detect_separator(f)
            c = {"rows": 0, "kept": 0, "repaired": 0, "rejected": 0}
            with open(f, encoding="utf-8", errors="replace", newline="") as fh:
                # Each line is parsed on its own, so a stray quote mark can never swallow later lines.
                header = [h.strip().strip('"') for h in fh.readline().rstrip("\r\n").split(sep)]
                missing = [col for col in COLUMNS if col not in header]
                if missing:
                    raise SystemExit(f"{f}: columns missing with separator {sep!r}: {missing}")
                i_class = header.index("test_class_id")
                i_area = header.index("postcode_area")
                n = len(header)
                for raw in fh:
                    line = raw.rstrip("\r\n")
                    if not line:
                        continue
                    c["rows"] += 1
                    parts = line.split(sep)
                    m = len(parts)
                    if m <= i_area:
                        continue
                    # class and area sit before any free-text field, so they are in place in every row
                    if parts[i_class] not in TEST_CLASSES or parts[i_area] not in POSTCODE_AREAS:
                        continue
                    was_repaired = False
                    if m != n and '"' in line:
                        # a properly quoted field with the separator inside, e.g. "GOLF, GTI"
                        q = next(csv.reader([line], delimiter=sep))
                        if len(q) == n:
                            parts, m = q, n
                    if m == n:
                        rec = dict(zip(header, parts))
                    elif m > n:
                        rec = repair(parts, header)
                        if not looks_valid(rec):
                            rej.write(f"{os.path.basename(f)}\trow {c['rows']}\t{line}\n")
                            c["rejected"] += 1
                            continue
                        was_repaired = True
                        rep.write(f"{os.path.basename(f)}\trow {c['rows']}\tmodel={rec['model']!r}\t{line}\n")
                    else:
                        rej.write(f"{os.path.basename(f)}\trow {c['rows']}\t{line}\n")
                        c["rejected"] += 1
                        continue
                    if rec["test_result"] not in RESULTS_TO_KEEP or rec["test_type"] not in KEEP_TEST_TYPES:
                        continue
                    row = [os.path.basename(f)] + [rec[col] for col in COLUMNS]
                    kept.append(row)
                    c["kept"] += 1
                    c["repaired"] += was_repaired
            for k in totals:
                totals[k] += c[k]
            print(f"{os.path.basename(f)}: separator {sep!r} | rows {c['rows']:,} | kept {c['kept']:,} "
                  f"| repaired {c['repaired']:,} | rejected {c['rejected']:,}", flush=True)

    if not kept:
        raise SystemExit("No rows matched. Check the filters.")

    df = pd.DataFrame(kept, columns=["source_file"] + COLUMNS)
    td = pd.to_datetime(df["test_date"], errors="coerce")
    fu = pd.to_datetime(df["first_use_date"], errors="coerce")
    df["vehicle_age_years"] = ((td - fu).dt.days / 365.25).round(1)
    df.to_csv(OUTPUT_FILE, index=False)

    print(f"\nTotal rows read: {totals['rows']:,} | kept: {totals['kept']:,} | repaired: {totals['repaired']:,} "
          f"| rejected: {totals['rejected']:,}")
    print(f"Saved to {OUTPUT_FILE} | rejected rows: {rejects_file} | repaired rows: {repaired_file}")
    print("Test dates:", td.min().date(), "to", td.max().date())
    print("Duplicate test_id:", int(df["test_id"].duplicated().sum()))
    print("Result mix:\n", df["test_result"].value_counts(normalize=True).round(3).to_string())
    print("Tests per postcode area:\n", df["postcode_area"].value_counts().to_string())


if __name__ == "__main__":
    main()
