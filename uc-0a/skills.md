# skills.md

skills:
  - name: classify_complaint
    description: >
      Takes a single complaint row (description text) and produces a classification
      with category, priority, reason, and flag — using only the allowed taxonomy
      and severity keyword rules.
    input: >
      A single complaint description string from a CSV row (e.g., "Large pothole
      near school causing children to walk on road").
    output: >
      A dict/record with four fields: category (exactly one of: Pothole, Flooding,
      Streetlight, Waste, Noise, Road Damage, Heritage Damage, Heat Hazard, Drain
      Blockage, Other), priority (Urgent if severity keywords present, Standard
      by default, Low for trivially low-impact), reason (one sentence citing
      specific words from the description), and flag (NEEDS_REVIEW if category
      is genuinely ambiguous, blank otherwise).
    error_handling: >
      If the description is empty, null, or contains no classifiable content,
      assign category: Other, flag: NEEDS_REVIEW, and reason: "Description is
      empty or unclassifiable." Never guess a category from insufficient data.
      If multiple categories seem equally valid, assign category: Other and flag:
      NEEDS_REVIEW — do not pick one arbitrarily.

  - name: batch_classify
    description: >
      Reads an input CSV of citizen complaints, applies classify_complaint to
      each row, and writes the classified output to a CSV file with all original
      columns plus category, priority, reason, and flag.
    input: >
      File path to an input CSV file containing a complaint description column
      (e.g., ../data/city-test-files/test_pune.csv).
    output: >
      A CSV file at the specified output path containing all original columns
      plus four new columns: category, priority, reason, flag. Every row is
      classified — no rows are skipped or dropped.
    error_handling: >
      If the input file path is invalid, the file is empty, or the CSV lacks a
      recognizable description column, return an error message and refuse to
      proceed. Do not fabricate classifications. If any individual row fails
      classification, mark it with flag: NEEDS_REVIEW rather than skipping it.
