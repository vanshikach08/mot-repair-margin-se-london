#Author
Vanshika Choudhary
ID: 001528067 
# Estimated repair margin drivers from MOT data (south-east London)

MSc Business Analytics dissertation (BUSI1783), University of Greenwich.

## Research questions

1. Which job and vehicle characteristics drive estimated repair margin in the collected data?
2. How reliably do linear regression, random forest and XGBoost (with SHAP) recover those drivers as the records become smaller and less clean?

Estimated margin is calculated from public prices and stated assumptions. It is not the profit of any real garage.

## Data

The project uses two datasets.

1. **MOT tests and defects (open government data, retrieved, filtered and linked with my own code).**
   Source: DVSA anonymised MOT tests and results, https://open.data.dvsa.gov.uk/mot-anonymised/index.html
   (results files and failure-item files for 2023, 2024 and 2025, plus the lookup tables).
   Filter: class 4 cars tested at stations in postcode areas SE, BR, CR and DA.
   Result: 2,893,806 tests and 4,970,413 linked defect records.
   The raw and full filtered files are too large for GitHub. `data/sample/` holds a random sample
   (1,000 tests per year, seed 42) with all their defect items; `data/lookup/` decodes the defect codes. Run the scripts below to rebuild the full data.
2. **Repair prices (collected from public websites).**
   `data/prices/price_collection_workbook.xlsx`: hourly labour rates, fitted job prices and parts prices
   for 15 repair jobs, one row per price with its source URL and collection date, and the margin calculation.
   `data/prices/prices.csv`: the same 83 prices as one flat table (labour, fitted jobs, parts) with price ex VAT,
   date, URL and a short note.
   Labour cost in the margin = wage x (1 + 0.29). The 0.29 covers employer National Insurance, minimum pension
   and paid holiday (2026/27 rules, worked out in the Assumptions sheet). Workshop overheads are not included, so the
   result is a contribution margin; Margin_Calc also shows it at 0, 0.5 and 1.0.

## Reproducing the MOT dataset

Download the DVSA results and failure-item files and the lookup tables into the folder layout below, then run
from that folder (Python 3.10, pandas):

```
dft_test_result_extracts_2023\   dft_test_result_extract_2023*.csv  (one full-year file)
dft_test_result_extracts_2024\   dft_test_result_extract_2024MM.csv (12 monthly files)
dft_test_result_extracts_2025\   dft_test_result_extract_2025MM.csv
testing_data_failure_items\dft_test_item_extracts_2023\  test_item.csv
testing_data_failure_items\dft_test_item_extracts_2024\  dft_test_item_extract_2024MM.csv
testing_data_failure_items\dft_test_item_extracts_2025\  dft_test_item_extract_2025MM.csv
dataset\lookup\                  DVSA lookup tables
```

| Step | Script | Output |
| --- | --- | --- |
| 1 | `scripts/filter_mot_years.py`  | `dataset/mot_se_london_cars_YEAR.csv` |
| 2 | `scripts/filter_items.py`  | `dataset/mot_se_london_items_YEAR.csv`, `dataset/rfr_counts_YEAR.csv` |
| 3 | `scripts/profile_years.py` | `dataset/docs/profile_years.txt` (data quality summary) |
| 4 | `scripts/make_sample.py` | `data/sample/` |

`filter_mot_years.py` detects the separator per file (the 2023 file is pipe separated, the 2024 and 2025
files are comma separated) and parses each line on its own, so stray quote marks in model names cannot
break the read. Rows that cannot be parsed safely are written to a rejects file (none occurred).

## Repository layout

```
scripts/          download filters, profiling, sample maker
data/sample/      small filtered sample (tests + linked defect items)
data/prices/      price collection workbook
data/lookup/      DVSA lookup tables (decode rfr_id into defect descriptions and systems)
docs/             extraction logs and the data quality profile
notebooks/        analysis notebook (aggregated outputs only)
```

No registrations, names or personal data are stored. The full filtered files are kept off GitHub because of their size.
