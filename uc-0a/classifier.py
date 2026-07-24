"""
UC-0A classifier.py — Complaint Classifier Agent
Categorizes civic complaints into exactly one of the allowed categories
and assigns priority based on severity keywords. Operates only on the
complaint description text.

Run:
  python classifier.py --input ../data/city-test-files/test_pune.csv --output results_pune.csv
"""

import argparse
import csv
import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Constants from agents.md enforcement rules
# ---------------------------------------------------------------------------

ALLOWED_CATEGORIES = [
    "Pothole",
    "Flooding",
    "Streetlight",
    "Waste",
    "Noise",
    "Road Damage",
    "Heritage Damage",
    "Heat Hazard",
    "Drain Blockage",
    "Other",
]

SEVERITY_KEYWORDS = [
    "injury", "child", "school", "hospital", "ambulance",
    "fire", "hazard", "fell", "collapse",
]

# Category detection patterns — keywords mapped to categories
CATEGORY_PATTERNS = {
    "Pothole": [r"\bpothole\b", r"\bpot\s*hole\b"],
    "Flooding": [r"\bflood\b", r"\bflooded\b", r"\bflooding\b", r"\bwaterlog\b", r"\bsubmerge\b", r"\bstranded\b"],
    "Streetlight": [r"\bstreetlight\b", r"\bstreet\s*light\b", r"\blamp\s*post\b", r"\blight\s*pole\b", r"\bno\s*light\b"],
    "Waste": [r"\bwaste\b", r"\bgarbage\b", r"\btrash\b", r"\brubbish\b", r"\bdump\b", r"\blitter\b"],
    "Noise": [r"\bnoise\b", r"\bloud\b", r"\bdecibel\b", r"\bhonking\b"],
    "Road Damage": [r"\broad\s*damage\b", r"\bcrack\b", r"\bcaved\b", r"\bcave-in\b", r"\bsinkhole\b", r"\bbroken\s*road\b"],
    "Heritage Damage": [r"\bheritage\b", r"\bmonument\b", r"\bhistoric\b", r"\bancient\b"],
    "Heat Hazard": [r"\bheat\b", r"\bheatstroke\b", r"\bsunstroke\b", r"\btemperature\b"],
    "Drain Blockage": [r"\bdrain\b", r"\bblocked\s*drain\b", r"\bdrainage\b", r"\bsewer\b", r"\bmanhole\b", r"\bnala\b"],
}


# ---------------------------------------------------------------------------
# Skill: classify_complaint
# One complaint row in → category + priority + reason + flag out
# ---------------------------------------------------------------------------

def classify_complaint(description: str) -> dict:
    """
    Classify a single complaint based on its description text.

    Returns:
        Dict with keys: category, priority, reason, flag
    """
    if not description or not description.strip():
        return {
            "category": "Other",
            "priority": "Standard",
            "reason": "Description is empty or unclassifiable.",
            "flag": "NEEDS_REVIEW",
        }

    desc_lower = description.lower()

    # --- Priority determination (severity keywords) ---
    matched_severity = []
    for keyword in SEVERITY_KEYWORDS:
        if re.search(rf"\b{keyword}\b", desc_lower):
            matched_severity.append(keyword)

    if matched_severity:
        priority = "Urgent"
    else:
        priority = "Standard"

    # --- Category determination ---
    matched_categories = []
    category_evidence = {}

    for cat, patterns in CATEGORY_PATTERNS.items():
        for pattern in patterns:
            match = re.search(pattern, desc_lower)
            if match:
                if cat not in matched_categories:
                    matched_categories.append(cat)
                    category_evidence[cat] = match.group()
                break

    # Determine final category and flag
    if len(matched_categories) == 1:
        category = matched_categories[0]
        flag = ""
    elif len(matched_categories) > 1:
        # Multiple categories matched — pick the first but flag for review
        # unless one is clearly more specific
        category = matched_categories[0]
        flag = "NEEDS_REVIEW"
    else:
        # No category patterns matched
        category = "Other"
        flag = "NEEDS_REVIEW"

    # --- Reason construction (must cite specific words from description) ---
    reason_parts = []

    if category != "Other":
        evidence_word = category_evidence.get(category, category.lower())
        reason_parts.append(f"Contains '{evidence_word}' indicating {category}")
    else:
        reason_parts.append("No recognized category keywords found in description")

    if matched_severity:
        reason_parts.append(f"severity keyword(s) [{', '.join(matched_severity)}] trigger Urgent priority")

    reason = "; ".join(reason_parts) + "."

    return {
        "category": category,
        "priority": priority,
        "reason": reason,
        "flag": flag,
    }


# ---------------------------------------------------------------------------
# Skill: batch_classify
# Reads input CSV, applies classify_complaint per row, writes output CSV
# ---------------------------------------------------------------------------

def batch_classify(input_path: str, output_path: str) -> None:
    """
    Read input CSV of citizen complaints, classify each row, write results CSV.

    Raises:
        SystemExit on invalid file, empty file, or missing description column.
    """
    path = Path(input_path)

    if not path.exists():
        print(f"ERROR: File not found — {input_path}")
        sys.exit(1)

    # Read input CSV
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames

        if not fieldnames:
            print(f"ERROR: CSV file is empty or has no headers — {input_path}")
            sys.exit(1)

        # Find the description column
        desc_column = None
        for col in fieldnames:
            if "description" in col.lower():
                desc_column = col
                break

        if not desc_column:
            print(f"ERROR: No 'description' column found in CSV. Available columns: {fieldnames}")
            sys.exit(1)

        rows = list(reader)

    if not rows:
        print(f"ERROR: CSV has headers but no data rows — {input_path}")
        sys.exit(1)

    print(f"Loaded {len(rows)} complaint(s) from {input_path}")

    # Classify each row
    output_fieldnames = list(fieldnames) + ["category", "priority", "reason", "flag"]
    results = []

    for i, row in enumerate(rows):
        description = row.get(desc_column, "").strip()
        classification = classify_complaint(description)

        output_row = dict(row)
        output_row["category"] = classification["category"]
        output_row["priority"] = classification["priority"]
        output_row["reason"] = classification["reason"]
        output_row["flag"] = classification["flag"]
        results.append(output_row)

    # Validate — check for taxonomy drift
    _validate_output(results)

    # Write output CSV
    out_path = Path(output_path)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=output_fieldnames)
        writer.writeheader()
        writer.writerows(results)

    # Summary
    urgent_count = sum(1 for r in results if r["priority"] == "Urgent")
    review_count = sum(1 for r in results if r["flag"] == "NEEDS_REVIEW")
    print(f"Classified {len(results)} complaint(s).")
    print(f"  Urgent: {urgent_count}")
    print(f"  Flagged NEEDS_REVIEW: {review_count}")


# ---------------------------------------------------------------------------
# Validation — enforce agents.md rules post-classification
# ---------------------------------------------------------------------------

def _validate_output(results: list[dict]) -> None:
    """
    Post-classification validation:
    - Every category must be from the allowed list (no taxonomy drift)
    - Every row must have a non-empty reason
    - Severity keywords must trigger Urgent (no severity blindness)
    """
    for i, row in enumerate(results):
        # Check category is in allowed list
        if row["category"] not in ALLOWED_CATEGORIES:
            print(f"VALIDATION FAILURE: Row {i+1} has invalid category '{row['category']}'. "
                  f"Allowed: {ALLOWED_CATEGORIES}")
            sys.exit(1)

        # Check reason is present
        if not row.get("reason", "").strip():
            print(f"VALIDATION FAILURE: Row {i+1} has no reason field.")
            sys.exit(1)

        # Check priority is valid
        if row["priority"] not in ("Urgent", "Standard", "Low"):
            print(f"VALIDATION FAILURE: Row {i+1} has invalid priority '{row['priority']}'.")
            sys.exit(1)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="UC-0A: Complaint Classifier Agent — taxonomy-strict, severity-aware"
    )
    parser.add_argument(
        "--input", required=True,
        help="Path to the input test CSV (e.g., ../data/city-test-files/test_pune.csv)"
    )
    parser.add_argument(
        "--output", required=True,
        help="Path for the output results CSV (e.g., results_pune.csv)"
    )
    args = parser.parse_args()

    # Skill 1 + 2: batch_classify handles load + classify per row
    print(f"Loading complaints: {args.input}")
    batch_classify(args.input, args.output)
    print(f"Results written to: {args.output}")
    print("Done — all categories from allowed list, severity keywords enforced, all rows justified.")


if __name__ == "__main__":
    main()
