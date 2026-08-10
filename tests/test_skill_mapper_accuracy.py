# ── test_skill_mapper_accuracy.py ──────────────────────────────────────────
# Labeled accuracy eval for mapper/skill_mapper.py — the one ML component in
# the app (Sentence-BERT embedding fallback). tests/test_engine.py checks the
# deterministic scoring engine's logic; this checks the mapper's *predictions*
# against a hand-labeled ground truth, since nothing did that before.
#
# Run with: python tests/test_skill_mapper_accuracy.py
# ──────────────────────────────────────────────────────────────────────────

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mapper.skill_mapper import SkillMapper, DEFAULT_THRESHOLD

# Each case: (input text, expected mapped skill or None if it should be rejected)
# Grounded in the real vocabulary (data/career_dataset_v2.csv +
# data/proposed_skill_additions.csv) — every expected non-None value is an
# actual entry in one of those two files.

EXACT_ALIAS_CASES = [
    ("Python",     "Python"),      # exact
    ("Docker",     "Docker"),      # exact
    ("K8s",        "Kubernetes"),  # alias
    ("Postgres",   "PostgreSQL"),  # alias
    ("React.js",   "React"),       # alias
]

# Genuine paraphrases/synonyms of a real vocab skill — different words, no
# shared substring, so only the embedding fallback (not exact/alias) can
# catch these. This is the tier that actually needs measuring.
EMBEDDING_ACCEPT_CASES = [
    ("Convolutional Neural Networks",       "CNNs"),
    ("Natural Language Toolkit",             "NLTK"),
    ("Continuous Integration and Delivery",  "CI/CD"),
    ("Atlassian Confluence software",        "Atlassian Confluence"),
    ("Distributed computing",                "Distributed systems"),
    ("Unit tests",                           "Unit Testing"),
    ("Container orchestration platform",     "Kubernetes"),
    ("Version control",                      "Git"),
    ("Vulnerability scanning",               "Vulnerability Assessment"),
    ("Relational databases",                 "Relational database management system software"),
]

# Clearly unrelated to anything in the vocabulary — a correct mapper must
# reject all of these (accepted=False). This is where false positives
# (confidently mapping nonsense to a real skill) would show up.
REJECT_CASES = [
    "Underwater basket weaving",
    "Competitive eating",
    "Amateur taxidermy",
    "Professional whistling",
    "Medieval calligraphy",
    "Extreme ironing",
    "Gourmet cooking",
    "Birdwatching",
    "Stand-up comedy",
    "Recreational knitting",
]

# Real, resume-plausible tech terms that are NOT in the vocabulary — the
# tricky negatives. These are the ones most likely to tempt the embedding
# fallback into a false positive (e.g. "Rust" -> "Go" or "C++").
TRICKY_REJECT_CASES = [
    "Rust",
    "COBOL",
    "Fortran",
    "Apache NiFi",
    "Apache Beam",
    "Talend",
]


def evaluate(mapper, threshold=None):
    kwargs = {"min_confidence": threshold} if threshold is not None else {}
    rows = []  # (category, input, expected, actual, correct)

    for text, expected in EXACT_ALIAS_CASES:
        r = mapper.map_skill(text)
        rows.append(("exact/alias", text, expected, r["mapped"], r["mapped"] == expected))

    for text, expected in EMBEDDING_ACCEPT_CASES:
        result = mapper.map_skills([text], **kwargs) if threshold is not None else mapper.map_skill(text)
        actual = result["mapped_skills"][0] if threshold is not None and result["mapped_skills"] else (
            result["mapped"] if threshold is None else None
        )
        rows.append(("embedding-accept", text, expected, actual, actual == expected))

    for text in REJECT_CASES:
        result = mapper.map_skills([text], **kwargs) if threshold is not None else mapper.map_skill(text)
        accepted = bool(result["mapped_skills"]) if threshold is not None else result["accepted"]
        rows.append(("reject", text, None, "REJECTED" if not accepted else "WRONGLY ACCEPTED", not accepted))

    for text in TRICKY_REJECT_CASES:
        result = mapper.map_skills([text], **kwargs) if threshold is not None else mapper.map_skill(text)
        accepted = bool(result["mapped_skills"]) if threshold is not None else result["accepted"]
        rows.append(("tricky-reject", text, None, "REJECTED" if not accepted else "WRONGLY ACCEPTED", not accepted))

    return rows


def print_report(rows, label):
    print(f"\n{'='*70}\n  {label}\n{'='*70}")
    by_cat = {}
    for cat, text, expected, actual, correct in rows:
        by_cat.setdefault(cat, []).append((text, expected, actual, correct))

    total_correct = sum(1 for r in rows if r[4])
    print(f"  Overall: {total_correct}/{len(rows)} correct ({total_correct/len(rows)*100:.1f}%)\n")

    for cat, items in by_cat.items():
        correct = sum(1 for _, _, _, ok in items if ok)
        print(f"  {cat:<18} {correct}/{len(items)}")
        for text, expected, actual, ok in items:
            mark = "✅" if ok else "❌"
            if expected is not None:
                print(f"    {mark} {text:<38} expected={expected!r:<25} got={actual!r}")
            else:
                print(f"    {mark} {text:<38} got={actual}")
    return total_correct, len(rows)


if __name__ == "__main__":
    print("Loading mapper (default threshold = {:.2f})...".format(DEFAULT_THRESHOLD))
    mapper = SkillMapper()

    correct, total = print_report(evaluate(mapper), f"DEFAULT THRESHOLD ({DEFAULT_THRESHOLD})")

    print(f"\n{'='*70}\n  THRESHOLD SWEEP (embedding-accept + reject cases only)\n{'='*70}")
    print(f"  {'threshold':<10} {'embedding-accept acc.':<24} {'reject acc.':<14} {'tricky-reject acc.'}")
    for t in [0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]:
        rows = evaluate(mapper, threshold=t)
        by_cat = {}
        for cat, _, _, _, ok in rows:
            by_cat.setdefault(cat, []).append(ok)
        emb_acc = sum(by_cat.get("embedding-accept", [])) / max(len(by_cat.get("embedding-accept", [])), 1)
        rej_acc = sum(by_cat.get("reject", [])) / max(len(by_cat.get("reject", [])), 1)
        tricky_acc = sum(by_cat.get("tricky-reject", [])) / max(len(by_cat.get("tricky-reject", [])), 1)
        marker = "  <- current default" if abs(t - DEFAULT_THRESHOLD) < 1e-9 else ""
        print(f"  {t:<10.2f} {emb_acc*100:<23.0f}% {rej_acc*100:<13.0f}% {tricky_acc*100:.0f}%{marker}")

    print(f"\n  Total eval set size: {len(EXACT_ALIAS_CASES) + len(EMBEDDING_ACCEPT_CASES) + len(REJECT_CASES) + len(TRICKY_REJECT_CASES)} labeled cases")
    print(f"  Overall accuracy at default threshold: {correct}/{total} ({correct/total*100:.1f}%)")
