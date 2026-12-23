"""
Keep only the MOT failure/advisory items that belong to our South-East London car tests.
Items are joined to tests by test_id, using the filtered results files made by filter_mot_years.py.
"""
import glob
import os
import sys
from collections import Counter

YEARS = {
    2023: (os.path.join("dataset", "mot_se_london_cars_2023.csv"), os.path.join("testing_data_failure_items", "dft_test_item_extracts_2023", "*.csv")),
    2024: (os.path.join("dataset", "mot_se_london_cars_2024.csv"), os.path.join("testing_data_failure_items", "dft_test_item_extracts_2024", "*.csv")),
    2025: (os.path.join("dataset", "mot_se_london_cars_2025.csv"), os.path.join("testing_data_failure_items", "dft_test_item_extracts_2025", "*.csv")),
}
LOG = os.path.join("dataset", "docs", "log_items.txt")


def log(msg, fh):
    print(msg, flush=True)
    fh.write(msg + "\n")
    fh.flush()


def detect_separator(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        first = f.readline()
    if "|" in first:
        return "|"
    if "," in first:
        return ","
    raise SystemExit(f"Cannot tell the separator of {path}. First line: {first[:200]!r}")


def load_test_ids(results_file):
    with open(results_file, encoding="utf-8", errors="replace") as f:
        header = f.readline().rstrip("\r\n").split(",")
        i = header.index("test_id")
        return {line.split(",", i + 1)[i] for line in f if line.strip()}


def pick(header, *names):
    """Index of the first column whose name matches one of names (case-insensitive), else None."""
    low = [h.lower() for h in header]
    for n in names:
        if n in low:
            return low.index(n)
    return None


def main():
    os.makedirs(os.path.join("dataset", "docs"), exist_ok=True)
    with open(LOG, "w", encoding="utf-8") as lg:
        for year, (results_file, pattern) in YEARS.items():
            if not os.path.isfile(results_file):
                log(f"\n{year}: {results_file} not found, year skipped", lg)
                continue
            files = sorted(glob.glob(pattern))
            if not files:
                log(f"\n{year}: no item files match {pattern}, year skipped", lg)
                continue

            ids = load_test_ids(results_file)
            log(f"\n===== {year}: {len(ids):,} SE London test ids loaded from {results_file}", lg)

            out_file = os.path.join("dataset", f"mot_se_london_items_{year}.csv")
            counts = Counter()
            tests_with_items = set()
            out_header = None
            total = kept = bad = 0
            with open(out_file, "w", encoding="utf-8", newline="") as out:
                for fi, f in enumerate(files):
                    sep = detect_separator(f)
                    with open(f, encoding="utf-8", errors="replace", newline="") as fh:
                        header = [h.strip().strip('"') for h in fh.readline().rstrip("\r\n").split(sep)]
                        i_test = pick(header, "test_id")
                        i_rfr = pick(header, "rfr_id")
                        i_type = pick(header, "rfr_type_code", "rfr_type", "type_code")
                        i_dang = pick(header, "dangerous_mark", "dangerous")
                        if i_test is None or i_rfr is None:
                            raise SystemExit(f"{f}: no test_id or rfr_id column. Header: {header}")
                        if out_header is None:
                            out_header = header
                            out.write(",".join(["source_file"] + header) + "\n")
                            log(f"header ({os.path.basename(f)}, separator {sep!r}): {header}", lg)
                        elif header != out_header:
                            raise SystemExit(f"{f}: header differs from the first file of {year}: {header}")
                        n = len(header)
                        shown = 0
                        f_total = f_kept = 0
                        for raw in fh:
                            line = raw.rstrip("\r\n")
                            if not line:
                                continue
                            f_total += 1
                            if fi == 0 and shown < 5:
                                log(f"  sample line: {line}", lg)
                                shown += 1
                            parts = [p.strip('"') for p in line.split(sep)]
                            if len(parts) != n:
                                bad += 1
                                continue
                            tid = parts[i_test]
                            if tid not in ids:
                                continue
                            f_kept += 1
                            out.write(",".join([os.path.basename(f)] + parts) + "\n")
                            tests_with_items.add(tid)
                            counts[(parts[i_rfr],
                                    parts[i_type] if i_type is not None else "",
                                    parts[i_dang] if i_dang is not None else "")] += 1
                    total += f_total
                    kept += f_kept
                    log(f"{os.path.basename(f)}: rows {f_total:,} | kept {f_kept:,}", lg)

            with open(os.path.join("dataset", f"rfr_counts_{year}.csv"), "w", encoding="utf-8", newline="") as c:
                c.write("rfr_id,rfr_type_code,dangerous_mark,n_items\n")
                for (rfr, typ, dang), cnt in counts.most_common():
                    c.write(f"{rfr},{typ},{dang},{cnt}\n")

            log(f"{year} total rows {total:,} | kept {kept:,} | wrong field count {bad:,} | "
                f"SE tests with >=1 item {len(tests_with_items):,} of {len(ids):,} | saved {out_file}", lg)
    print("\nDone. Summary in", LOG)


if __name__ == "__main__":
    main()
