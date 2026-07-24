"""
UC-X app.py — Ask My Documents Agent
Answers employee questions strictly from three indexed policy documents.
Never blends claims from multiple documents. Uses a fixed refusal template
when questions fall outside document scope.

Run:
  python app.py
  (Interactive CLI — type questions, read answers.)
"""

import re
import sys
from pathlib import Path


# ---------------------------------------------------------------------------
# Constants from agents.md enforcement rules
# ---------------------------------------------------------------------------

REFUSAL_TEMPLATE = (
    "This question is not covered in the available policy documents "
    "(policy_hr_leave.txt, policy_it_acceptable_use.txt, policy_finance_reimbursement.txt). "
    "Please contact [relevant team] for guidance."
)

HEDGING_PHRASES = [
    "while not explicitly covered",
    "typically",
    "generally understood",
    "it is common practice",
    "it is likely that",
    "employees are generally expected to",
    "as is standard practice",
    "usually",
    "in most organisations",
]

# Resolve paths relative to this script's location
_SCRIPT_DIR = Path(__file__).resolve().parent

POLICY_FILES = [
    str(_SCRIPT_DIR / "../data/policy-documents/policy_hr_leave.txt"),
    str(_SCRIPT_DIR / "../data/policy-documents/policy_it_acceptable_use.txt"),
    str(_SCRIPT_DIR / "../data/policy-documents/policy_finance_reimbursement.txt"),
]


# ---------------------------------------------------------------------------
# Skill: retrieve_documents
# Loads all 3 policy files, indexes by document name and section number
# ---------------------------------------------------------------------------

def retrieve_documents(file_paths: list[str]) -> dict:
    """
    Loads all policy documents and parses them into sections indexed by
    document name and section number. Preserves original wording.

    Returns:
        Dict with keys: documents (list of parsed docs), index (flat searchable list)
    Raises:
        SystemExit if any file is missing or empty.
    """
    documents = []
    index = []

    for file_path in file_paths:
        path = Path(file_path)

        if not path.exists():
            print(f"ERROR: File not found — {file_path}")
            sys.exit(1)

        content = path.read_text(encoding="utf-8").strip()

        if not content:
            print(f"ERROR: File is empty — {file_path}")
            sys.exit(1)

        doc_name = path.name
        sections = _parse_sections(content)

        doc_entry = {
            "name": doc_name,
            "path": file_path,
            "sections": sections,
            "full_text": content,
        }
        documents.append(doc_entry)

        # Build flat index for searching
        for section in sections:
            index.append({
                "document": doc_name,
                "section_number": section["section_number"],
                "title": section["title"],
                "text": section["text"],
            })

    print(f"Loaded {len(documents)} document(s), {len(index)} section(s) indexed.")
    return {"documents": documents, "index": index}


def _parse_sections(content: str) -> list[dict]:
    """Parse a policy document into numbered sections."""
    # Match section headers like "2.3", "5.2", "3.1" etc.
    clause_pattern = re.compile(r"^(\d+\.\d+)\s*(.*)", re.MULTILINE)
    matches = list(clause_pattern.finditer(content))

    sections = []

    if not matches:
        # Try top-level sections (1., 2., 3.)
        section_pattern = re.compile(r"^(\d+)\.\s+(.*)", re.MULTILINE)
        section_matches = list(section_pattern.finditer(content))

        if not section_matches:
            sections.append({
                "section_number": "0",
                "title": "",
                "text": content,
            })
            return sections

        for i, match in enumerate(section_matches):
            start = match.start()
            end = section_matches[i + 1].start() if i + 1 < len(section_matches) else len(content)
            sections.append({
                "section_number": match.group(1),
                "title": match.group(2).strip(),
                "text": content[start:end].strip(),
            })
        return sections

    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        sections.append({
            "section_number": match.group(1),
            "title": match.group(2).strip().rstrip(":").strip(),
            "text": content[start:end].strip(),
        })

    return sections


# ---------------------------------------------------------------------------
# Skill: answer_question
# Searches indexed documents, returns single-source answer + citation OR refusal
# ---------------------------------------------------------------------------

def answer_question(question: str, doc_index: dict) -> str:
    """
    Searches the document index for relevant sections, returns a single-source
    answer with citation or the refusal template.

    Rules enforced:
    - Never blend claims from two documents
    - Every answer cites document name + section number
    - If not found, use exact refusal template
    - Never use hedging phrases

    Returns:
        Answer string with citation, or the refusal template.
    """
    if not question or not question.strip():
        return REFUSAL_TEMPLATE

    index = doc_index["index"]
    question_lower = question.lower()

    # Extract keywords from question (remove stop words)
    stop_words = {"can", "i", "the", "a", "an", "is", "are", "do", "does", "what",
                  "how", "when", "where", "my", "for", "to", "of", "on", "in", "it",
                  "be", "that", "this", "with", "from", "or", "and", "if"}
    words = re.findall(r"\b[a-z]+\b", question_lower)
    keywords = [w for w in words if w not in stop_words and len(w) > 2]

    # Score each section by keyword relevance
    scored_sections = []
    for entry in index:
        text_lower = entry["text"].lower()
        title_lower = entry["title"].lower()

        score = 0
        for kw in keywords:
            if kw in text_lower:
                score += text_lower.count(kw)
            if kw in title_lower:
                score += 3  # Title matches are more relevant

        if score > 0:
            scored_sections.append((score, entry))

    # Sort by score descending
    scored_sections.sort(key=lambda x: x[0], reverse=True)

    if not scored_sections:
        return REFUSAL_TEMPLATE

    # Check if top results come from multiple documents
    top_score = scored_sections[0][0]
    top_entries = [entry for score, entry in scored_sections if score >= top_score * 0.7]

    # Group by document
    docs_matched = set(entry["document"] for entry in top_entries)

    # If only one document matches strongly — use it
    # If multiple documents match — use only the highest scoring one (single-source rule)
    best_entry = scored_sections[0][1]
    source_doc = best_entry["document"]

    # Collect all relevant sections from the SAME document only
    relevant_sections = [
        entry for score, entry in scored_sections
        if entry["document"] == source_doc and score >= top_score * 0.3
    ]

    # Build answer from single source
    answer_parts = []
    answer_parts.append(f"Source: {source_doc}\n")

    for section in relevant_sections[:3]:  # Limit to top 3 sections from same doc
        section_text = section["text"].strip()
        # Clean excessive whitespace
        section_text = re.sub(r"\s+", " ", section_text)

        answer_parts.append(
            f"[{source_doc}, Section {section['section_number']}] {section_text}"
        )

    answer = "\n\n".join(answer_parts)

    # Validate — no hedging phrases
    _validate_answer(answer)

    return answer


def _validate_answer(answer: str) -> None:
    """Ensure no hedging phrases crept into the answer."""
    answer_lower = answer.lower()
    for phrase in HEDGING_PHRASES:
        if phrase in answer_lower:
            print(f"VALIDATION WARNING: Hedging phrase detected — '{phrase}'. "
                  f"This should not appear in answers sourced directly from documents.")


# ---------------------------------------------------------------------------
# Interactive CLI
# ---------------------------------------------------------------------------

def run_interactive(doc_index: dict) -> None:
    """Run interactive question-answering loop."""
    print("\n" + "=" * 60)
    print("ASK MY DOCUMENTS — Policy Q&A Agent")
    print("=" * 60)
    print("Type your question and press Enter.")
    print("Type 'quit' or 'exit' to stop.\n")
    print(f"Documents loaded: {', '.join(d['name'] for d in doc_index['documents'])}")
    print("-" * 60 + "\n")

    while True:
        try:
            question = input("Q: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not question:
            continue

        if question.lower() in ("quit", "exit", "q"):
            print("Exiting.")
            break

        answer = answer_question(question, doc_index)
        print(f"\nA: {answer}\n")
        print("-" * 60 + "\n")


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main():
    print("UC-X: Ask My Documents — Policy Q&A Agent")
    print("Loading and indexing policy documents...\n")

    # Skill 1: Retrieve and index documents
    doc_index = retrieve_documents(POLICY_FILES)

    # Skill 2: Interactive Q&A
    run_interactive(doc_index)


if __name__ == "__main__":
    main()
