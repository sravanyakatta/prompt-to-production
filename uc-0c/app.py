"""
UC-0C app.py — Budget Growth Calculator Agent
Computes per-ward, per-category growth rates from municipal budget data.
Operates strictly at the ward+category level — never aggregates across wards
or categories. Flags null values as data integrity issues.

Run:
  python app.py \
    --input ../data/budget/ward_budget.csv \
    --ward "Ward 1 – Kasba" \
    --category "Roads & Pothole Repair" \
    --growth-type MoM \
    --output growth_output.csv
"""

import argparse
import csv
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Skill: load_dataset
# Reads CSV, validates columns, reports null count and which rows before returning
# ---------------------------------------------------------------------------

REQUIRED_COLUMNS = ["period", "ward", "category", "budgeted_amount", "actual_spend"]


def load_dataset(file_path: str) -> dict:
    """
    Loads a budget CSV file, validates required columns, identifies null
    actual_spend values, and returns the validated dataset with null report.

    Returns:
        Dict with keys: data (list of dicts), null_report (list of dicts),
        available_wards (set), available_categories (set)
    Raises:
        SystemExit on invalid path, empty file, or missing columns.
    """
    path = Path(file_path)

    if not path.exists():
        print(f"ERROR: File not found — {file_path}")
        sys.exit(1)

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames

        if not fieldnames:
            print(f"ERROR: CSV file is empty or has no headers — {file_path}")
            sys.exit(1)

        # Validate required columns
        missing_cols = [col for col in REQUIRED_COLUMNS if col not in fieldnames]
        if missing_cols:
            print(f"ERROR: Missing required columns: {missing_cols}. "
                  f"Available: {fieldnames}")
            sys.exit(1)

        rows = list(reader)

    if not rows:
        print(f"ERROR: CSV has headers but no data rows — {file_path}")
        sys.exit(1)

    # Identify null actual_spend values
    null_report = []
    data = []
    available_wards = set()
    available_categories = set()

    for row in rows:
        available_wards.add(row["ward"])
        available_categories.add(row["category"])

        actual_spend = row.get("actual_spend", "").strip()

        if not actual_spend:
            null_report.append({
                "period": row["period"],
                "ward": row["ward"],
                "category": row["category"],
                "reason": row.get("notes", "No reason provided").strip() or "No reason provided",
            })
            row["actual_spend"] = None
        else:
            row["actual_spend"] = float(actual_spend)

        row["budgeted_amount"] = float(row["budgeted_amount"])
        data.append(row)

    # Report nulls upfront
    print(f"Loaded {len(data)} rows from {file_path}")
    print(f"Null actual_spend rows: {len(null_report)}")

    if null_report:
        print("\n--- NULL REPORT (flagged before computation) ---")
        for entry in null_report:
            print(f"  {entry['period']} | {entry['ward']} | {entry['category']} | "
                  f"Reason: {entry['reason']}")
        print("--- END NULL REPORT ---\n")

    return {
        "data": data,
        "null_report": null_report,
        "available_wards": available_wards,
        "available_categories": available_categories,
    }


# ---------------------------------------------------------------------------
# Skill: compute_growth
# Takes ward + category + growth_type, returns per-period table with formula
# ---------------------------------------------------------------------------

def compute_growth(dataset: dict, ward: str, category: str, growth_type: str) -> list[dict]:
    """
    Filters dataset by ward+category, computes per-period growth rates,
    shows formula in every row, flags null periods as not-computed.

    Returns:
        List of dicts with keys: period, actual_spend, previous_spend,
        growth_rate, formula, flag
    Raises:
        SystemExit if ward/category not found or growth_type invalid.
    """
    # Validate growth_type
    if growth_type not in ("MoM", "YoY"):
        print(f"ERROR: Invalid growth type '{growth_type}'. Must be 'MoM' or 'YoY'.")
        print("Refusing to proceed — please specify --growth-type MoM or --growth-type YoY.")
        sys.exit(1)

    # Validate ward exists
    if ward not in dataset["available_wards"]:
        print(f"ERROR: Ward '{ward}' not found in dataset.")
        print(f"Available wards: {sorted(dataset['available_wards'])}")
        sys.exit(1)

    # Validate category exists
    if category not in dataset["available_categories"]:
        print(f"ERROR: Category '{category}' not found in dataset.")
        print(f"Available categories: {sorted(dataset['available_categories'])}")
        sys.exit(1)

    # Filter data for requested ward + category
    filtered = [
        row for row in dataset["data"]
        if row["ward"] == ward and row["category"] == category
    ]

    if not filtered:
        print(f"ERROR: No data found for ward '{ward}', category '{category}'.")
        sys.exit(1)

    # Sort by period
    filtered.sort(key=lambda r: r["period"])

    # Compute growth
    results = []

    for i, row in enumerate(filtered):
        period = row["period"]
        actual_spend = row["actual_spend"]

        result = {
            "period": period,
            "actual_spend": actual_spend,
            "previous_spend": None,
            "growth_rate": None,
            "formula": "",
            "flag": "",
        }

        # Handle null actual_spend
        if actual_spend is None:
            # Find the reason from null report
            reason = "Unknown"
            for null_entry in dataset["null_report"]:
                if (null_entry["period"] == period and
                        null_entry["ward"] == ward and
                        null_entry["category"] == category):
                    reason = null_entry["reason"]
                    break

            result["flag"] = f"NULL — not computed. Reason: {reason}"
            result["formula"] = "N/A — actual_spend is null"
            results.append(result)
            continue

        # First period — no prior period for comparison
        if i == 0:
            result["formula"] = "N/A — no prior period"
            result["flag"] = ""
            results.append(result)
            continue

        # Get previous period
        if growth_type == "MoM":
            prev_row = filtered[i - 1]
        else:  # YoY — find same month previous year
            target_year = int(period[:4]) - 1
            target_period = f"{target_year}{period[4:]}"
            prev_row = None
            for r in filtered:
                if r["period"] == target_period:
                    prev_row = r
                    break
            if prev_row is None:
                result["formula"] = f"N/A — no matching period {target_period} for YoY"
                result["flag"] = ""
                results.append(result)
                continue

        prev_spend = prev_row["actual_spend"]
        result["previous_spend"] = prev_spend

        # Handle null previous period
        if prev_spend is None:
            result["flag"] = "NULL — prior period actual_spend is missing"
            result["formula"] = f"{growth_type} = cannot compute — prior period is null"
            results.append(result)
            continue

        # Compute growth rate
        if prev_spend == 0:
            result["growth_rate"] = None
            result["formula"] = f"{growth_type} = ({actual_spend} - 0) / 0 × 100 = undefined (division by zero)"
            result["flag"] = "Division by zero — prior period spend is 0"
        else:
            growth_rate = ((actual_spend - prev_spend) / prev_spend) * 100
            result["growth_rate"] = round(growth_rate, 1)
            sign = "+" if growth_rate >= 0 else ""
            result["formula"] = (
                f"{growth_type} = ({actual_spend} - {prev_spend}) / {prev_spend} × 100 "
                f"= {sign}{result['growth_rate']}%"
            )

        results.append(result)

    return results


# ---------------------------------------------------------------------------
# Output writer
# ---------------------------------------------------------------------------

def write_output(results: list[dict], output_path: str, ward: str, category: str, growth_type: str) -> None:
    """Write the growth results to a CSV file."""
    out_path = Path(output_path)

    fieldnames = ["period", "actual_spend", "previous_spend", "growth_rate", "formula", "flag"]

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        # Write header comment
        f.write(f"# Ward: {ward}\n")
        f.write(f"# Category: {category}\n")
        f.write(f"# Growth Type: {growth_type}\n")
        f.write(f"# Rows: {len(results)}\n")
        f.write("#\n")

        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def _validate_no_aggregation(ward: str, category: str) -> None:
    """Refuse if ward or category suggest aggregation across multiple."""
    aggregation_keywords = ["all", "total", "combined", "aggregate", "sum"]
    for keyword in aggregation_keywords:
        if keyword in ward.lower() or keyword in category.lower():
            print(f"ERROR: Aggregation detected — '{ward}' / '{category}' suggests "
                  f"cross-ward or cross-category aggregation.")
            print("This agent refuses to aggregate across wards or categories.")
            print("Please specify a single ward and single category.")
            sys.exit(1)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="UC-0C: Budget Growth Calculator — per-ward, per-category, formula-shown"
    )
    parser.add_argument(
        "--input", required=True,
        help="Path to the budget CSV (e.g., ../data/budget/ward_budget.csv)"
    )
    parser.add_argument(
        "--ward", required=True,
        help="Ward name to compute growth for (e.g., 'Ward 1 – Kasba')"
    )
    parser.add_argument(
        "--category", required=True,
        help="Category to compute growth for (e.g., 'Roads & Pothole Repair')"
    )
    parser.add_argument(
        "--growth-type", required=False, default=None,
        help="Growth type: MoM (month-over-month) or YoY (year-over-year). REQUIRED."
    )
    parser.add_argument(
        "--output", required=True,
        help="Path for the output growth CSV (e.g., growth_output.csv)"
    )
    args = parser.parse_args()

    # Enforcement: growth-type must be specified — refuse if not
    if not args.growth_type:
        print("ERROR: --growth-type not specified.")
        print("Refusing to proceed — please specify --growth-type MoM or --growth-type YoY.")
        print("This agent does not default silently to a formula.")
        sys.exit(1)

    # Enforcement: refuse aggregation
    _validate_no_aggregation(args.ward, args.category)

    # Skill 1: Load dataset
    print(f"Loading dataset: {args.input}")
    dataset = load_dataset(args.input)

    # Skill 2: Compute growth
    print(f"Computing {args.growth_type} growth for: {args.ward} / {args.category}")
    results = compute_growth(dataset, args.ward, args.category, args.growth_type)

    # Write output
    write_output(results, args.output, args.ward, args.category, args.growth_type)

    # Summary
    null_count = sum(1 for r in results if "NULL" in r.get("flag", ""))
    computed_count = sum(1 for r in results if r["growth_rate"] is not None)
    print(f"\nResults written to: {args.output}")
    print(f"  Total periods: {len(results)}")
    print(f"  Computed: {computed_count}")
    print(f"  Null/flagged: {null_count}")
    print("Done — formula shown per row, nulls flagged, no aggregation.")


if __name__ == "__main__":
    main()
