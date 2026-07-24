# skills.md

skills:
  - name: retrieve_policy
    description: >
      Loads a .txt policy file and returns its content as structured numbered
      sections, preserving clause numbers, headings, and original wording.
    input: >
      File path to a plain-text policy document (e.g., ../data/policy-documents/policy_hr_leave.txt).
    output: >
      A structured list of sections, each containing: clause number, clause title
      (if present), and full clause text exactly as written in the source file.
    error_handling: >
      If the file path is invalid, the file is empty, or the content is not a
      recognizable policy document, return an error message and refuse to proceed.
      Do not fabricate or infer content.

  - name: summarize_policy
    description: >
      Takes structured policy sections and produces a compliant summary that
      preserves every clause, all multi-condition obligations, and original
      binding verb strength — with clause references throughout.
    input: >
      Structured numbered sections as returned by retrieve_policy (clause number,
      title, and full text for each section).
    output: >
      A plain-text summary where each clause is represented with its clause
      reference (e.g., [Clause 2.3]), all conditions are explicitly preserved,
      binding verbs retain original strength, and no external information is added.
      Clauses that cannot be summarised without meaning loss are quoted verbatim
      and flagged with [VERBATIM — meaning loss risk].
    error_handling: >
      If input sections are missing, malformed, or empty, return an error and
      refuse to generate a summary. If a clause contains ambiguous language,
      preserve the original wording rather than interpreting it. Never guess,
      soften, or omit.
