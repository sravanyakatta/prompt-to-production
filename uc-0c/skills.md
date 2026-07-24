# skills.md

skills:
  - name: load_dataset
    description: >
      Reads a budget CSV file, validates that all required columns are present,
      identifies and reports null actual_spend values with their row details and
      reasons from the notes column — before returning the validated dataset.
    input: >
      File path to a CSV file containing columns: period, ward, category,
      budgeted_amount, actual_spend, notes (e.g., ../data/budget/ward_budget.csv).
    output: >
      A validated dataset structure containing: the full data table, a count of
      null actual_spend rows, and a detailed null report listing each null row's
      period, ward, category, and reason from the notes column. The null report
      is presented upfront before any computation proceeds.
    error_handling: >
      If the file path is invalid, the file is empty, or required columns
      (period, ward, category, budgeted_amount, actual_spend) are missing,
      return an error message and refuse to proceed. Do not infer column names
      or fabricate data. If the dataset has zero rows after filtering for the
      requested ward+category, report this clearly and refuse to compute.

  - name: compute_growth
    description: >
      Takes a ward, category, and growth type (MoM or YoY), filters the dataset,
      and computes per-period growth rates — showing the formula used in every
      row and flagging null periods as not-computed.
    input: >
      Ward name (string), category name (string), growth type (MoM or YoY),
      and the validated dataset as returned by load_dataset.
    output: >
      A per-period growth table containing: period, actual_spend, previous_period
      actual_spend, growth rate (percentage), and formula used (e.g., MoM =
      (19.7 - 14.8) / 14.8 × 100 = +33.1%). Null actual_spend periods are
      marked as "NULL — not computed" with the reason from the notes column.
      The first period shows "N/A — no prior period" for growth.
    error_handling: >
      If growth type is not specified or is not one of MoM/YoY, refuse and
      ask the user to specify — never default silently. If the ward or category
      does not exist in the dataset, return an error listing available wards
      and categories. If a previous period has null actual_spend, flag the
      current period's growth as "NULL — prior period missing" rather than
      computing with zero or skipping. Never interpolate, zero-fill, or
      silently exclude null values.
