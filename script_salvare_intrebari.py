"""
Sample questions from ChartQAPro and classify them into:
comparatie, tendinta, calcul, neraspunsabil.

Changes vs. the first version:
- "Unanswerable" is detected from the answer, not from keywords.
- Trend requires a temporal cue (years, "over time", "from ... to", ...).
- Each category has its own cap; a full category skips the question
  instead of letting it fall into another category.
- The dataset is shuffled with a fixed seed (reproducible, not order-biased).
- Metadata keeps script_category / final_category / verified fields for
  the manual verification pass.
"""
import io
import json
import os
import re

from datasets import load_dataset
from PIL import Image

SEED = 42
TARGETS = {"comparatie": 12, "tendinta": 12, "calcul": 12, "neraspunsabil": 6}
OUT_DIR = "dataset_proiect"
METADATA_FILE = "metadata_proiect.json"

YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
TREND_WORDS = [
    "trend", "over time", "increase", "decrease", "increased", "decreased",
    "grow", "grew", "growth", "decline", "declined", "rise", "rose", "fell",
    "change from", "from year", "over the", "since ",
]
CALC_WORDS = [
    "ratio", "average", "mean ", "sum", "total", "combined", "product",
    "multiplied", "times", "how many times", "percentage of", "per cent of",
    "what percentage", "proportion", "share of",
]
COMP_WORDS = [
    "difference", "higher", "lower", "greater", "more", "less", "larger",
    "smaller", "maximum", "minimum", "most", "least", "compare", "than",
    " or ", "which",
]


def first_item(value):
    """ChartQAPro fields may be a list (conversation turns) or a string."""
    if isinstance(value, list):
        return (str(value[0]) if value else ""), len(value)
    return str(value), 1


def classify(question, answer):
    q = question.lower()
    if answer.strip().lower() == "unanswerable":
        return "neraspunsabil"
    has_time = bool(YEAR_RE.search(q)) or any(w in q for w in TREND_WORDS)
    has_calc = any(w in q for w in CALC_WORDS)
    has_comp = any(w in q for w in COMP_WORDS)
    # Trend needs a temporal cue; a year range such as "from 2007 to 2016" counts.
    if has_time and (len(YEAR_RE.findall(q)) >= 1 and (" to " in q or "from" in q or "between" in q)
                     or any(w in q for w in TREND_WORDS)):
        return "tendinta"
    if has_calc:
        return "calcul"
    if has_comp:
        return "comparatie"
    return "altele"


def save_image(img_data, path):
    if isinstance(img_data, dict) and "bytes" in img_data:
        Image.open(io.BytesIO(img_data["bytes"])).save(path)
    elif isinstance(img_data, bytes):
        Image.open(io.BytesIO(img_data)).save(path)
    else:
        img_data.save(path)


def main():
    print("Loading ChartQAPro...")
    dataset = load_dataset("ahmed-masry/ChartQAPro")
    print("Columns:", dataset["test"].column_names)

    rows = dataset["test"].filter(
        lambda x: x["Paragraph"] is not None and str(x["Paragraph"]).strip() != ""
    )
    rows = rows.shuffle(seed=SEED)
    print(f"Valid rows (with Paragraph): {len(rows)}")

    for cat in TARGETS:
        os.makedirs(f"{OUT_DIR}/{cat}", exist_ok=True)

    counts = {cat: 0 for cat in TARGETS}
    selected = []
    seen_questions = set()

    for i, row in enumerate(rows):
        question, n_turns = first_item(row["Question"])
        answer, _ = first_item(row["Answer"])
        key = question.strip().lower()
        if not question or key in seen_questions:
            continue

        cat = classify(question, answer)
        if cat not in TARGETS or counts[cat] >= TARGETS[cat]:
            continue

        idx = counts[cat] + 1
        img_path = f"{OUT_DIR}/{cat}/chart_{idx}.png"
        try:
            save_image(row["image"], img_path)
        except Exception as e:
            print(f"Image error {img_path}: {e}")
            continue

        counts[cat] += 1
        seen_questions.add(key)
        selected.append({
            "id": f"{cat}_{idx}",
            "path": img_path,
            "source_index": i,            # position in the shuffled split (seed fixed)
            "n_turns": n_turns,           # >1 means the question came from a conversation
            "script_category": cat,
            "final_category": cat,        # edit during manual verification
            "verified": False,
            "answer_in_context": None,    # "yes" / "partial" / "no", filled manually
            "notes": "",
            "question": question,
            "answer": answer,
            "context": row["Paragraph"],
        })

        if all(counts[c] >= TARGETS[c] for c in TARGETS):
            break

    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(selected, f, ensure_ascii=False, indent=4)

    print("\nDone.")
    for cat, n in counts.items():
        print(f"  {cat}: {n}/{TARGETS[cat]}")
    print(f"Total: {len(selected)} -> {METADATA_FILE}")


if __name__ == "__main__":
    main()