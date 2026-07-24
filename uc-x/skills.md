# skills.md

skills:
  - name: retrieve_documents
    description: >
      Loads all three policy documents, parses them into sections indexed by
      document name and section number, and returns a searchable structure
      preserving original wording and clause boundaries.
    input: >
      File paths to the three policy documents: policy_hr_leave.txt,
      policy_it_acceptable_use.txt, and policy_finance_reimbursement.txt
      (e.g., ../data/policy-documents/policy_hr_leave.txt).
    output: >
      A structured index where each entry contains: document name, section
      number, section title (if present), and full section text exactly as
      written in the source file. The index is searchable by keyword and
      section number.
    error_handling: >
      If any file path is invalid, a file is empty, or a file is not a
      recognizable policy document, return an error identifying which file
      failed and refuse to proceed with that document. Do not fabricate
      content or infer sections. If a document has no recognizable section
      structure, load it as a single block and flag it for manual review.

  - name: answer_question
    description: >
      Takes a user question, searches the indexed documents for the most
      relevant single-source answer, and returns either a cited answer from
      one document+section or the exact refusal template — never a blended
      multi-document response.
    input: >
      A natural language question string from the user (e.g., "Can I carry
      forward unused annual leave?") and the document index as returned by
      retrieve_documents.
    output: >
      Either: (a) a direct answer citing exactly one source document name and
      section number (e.g., [policy_hr_leave.txt, Section 2.6]), preserving
      all conditions and obligations from that section, with no hedging phrases
      added — OR (b) the exact refusal template: "This question is not covered
      in the available policy documents (policy_hr_leave.txt,
      policy_it_acceptable_use.txt, policy_finance_reimbursement.txt). Please
      contact [relevant team] for guidance."
    error_handling: >
      If the document index is empty or not loaded, return an error and refuse
      to answer. If a question matches content in multiple documents, answer
      from the single most directly relevant document only — never blend. If
      blending would be required to give a complete answer, use the refusal
      template instead. Never hedge with phrases like "while not explicitly
      covered" or "typically". Never soften prohibitions or drop conditions.
