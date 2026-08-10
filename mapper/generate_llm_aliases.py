# ── mapper/generate_llm_aliases.py ─────────────────────────────────────────
# One-time offline generator — NOT called at runtime.
#
# The skill vocabulary (career_dataset_v2.csv, 523 skills) will never contain
# every real-world tool name a resume might list (GATK, samtools, Streamlit...).
# Rather than guess with embedding similarity (proven unreliable for niche
# acronyms — see mapper/skill_mapper.py's threshold comment) or make the live
# app depend on a Claude API call per request, this script asks Claude ONCE,
# offline, to map a curated list of common tools to the dataset's real skill
# names where a genuine equivalent exists. The output is saved as a static
# JSON file that skill_mapper.py loads at import time — no live API calls,
# same as the hand-written _ALIASES dict, just LLM-assisted instead of
# manually curated.
#
# Re-run this only if career_dataset_v2.csv changes or the candidate list grows:
#   python mapper/generate_llm_aliases.py
# ──────────────────────────────────────────────────────────────────────────

import os
import sys
import json
import re

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from core.anthropic_client import get_api_key, call_claude
from mapper.skill_mapper import VOCAB_SKILLS, _normalize

OUTPUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "llm_aliases.json")

# Common tools/libraries/acronyms that plausibly appear on real resumes but
# are unlikely to be literal entries in the dataset's 523-skill vocabulary.
# Spans the domains actually exercised so far (ML/data, bioinformatics, web,
# cloud/devops) plus the specific terms already confirmed to mis-map.
CANDIDATES = [
    # ML / data science
    "BERT", "GPT", "LSTM", "KNN", "SVM", "TF-IDF", "VADER", "Word2Vec", "GloVe",
    "XGBoost", "LightGBM", "CatBoost", "Keras", "spaCy", "NLTK", "Hugging Face",
    "Transformers library", "CUDA", "ONNX", "MLflow", "Airflow", "Spark", "PySpark",
    "Kafka", "dbt", "Databricks", "Pickle", "Jupyter Notebook", "Matplotlib",
    "Seaborn", "Plotly", "Streamlit", "Dash",
    # Bioinformatics
    "GATK", "BWA", "samtools", "bowtie", "STAR aligner", "DESeq2", "edgeR",
    "Biopython", "PLINK", "VCFtools", "IGV", "Nextflow", "SnpEff", "ANNOVAR",
    "Cytoscape", "PyMOL", "LIMS", "qPCR", "PCR", "Western Blot", "Flow Cytometry",
    "Sanger Sequencing", "CRISPR-Cas9",
    # Web / backend
    "Node.js", "Express.js", "Next.js", "Vue.js", "Angular", "Svelte", "Webpack",
    "Vite", "Jest", "Cypress", "Selenium", "Postman", "Swagger", "OpenAPI", "JWT",
    "OAuth", "Nginx", "RabbitMQ", "Celery", "Pytest",
    # Cloud / devops
    "Terraform", "Ansible", "Jenkins", "CircleCI", "Prometheus", "Grafana",
    "Elasticsearch", "Logstash", "Kibana", "Librosa",
]


def main():
    api_key = get_api_key()

    vocab_lookup = {_normalize(s) for s in VOCAB_SKILLS}
    to_ask = [term for term in CANDIDATES if _normalize(term) not in vocab_lookup]

    print(f"{len(CANDIDATES)} candidates, {len(to_ask)} need an alias lookup "
          f"({len(CANDIDATES) - len(to_ask)} already exact-match the vocab)")

    vocab_list = "\n".join(VOCAB_SKILLS)
    terms_list = "\n".join(to_ask)

    prompt = f"""You are mapping real-world tool/skill names to a fixed vocabulary of skill names from a career-skills dataset.

VOCABULARY (the only valid target values — you must copy an entry exactly as written, or use null):
{vocab_list}

TERMS TO MAP:
{terms_list}

For each term, decide if it has a genuine, specific equivalent already in the vocabulary above.
- Only map a term if the vocabulary entry means essentially the same thing (e.g. "Postgres" -> "PostgreSQL" is valid; "GATK" -> "Bioinformatics" is NOT valid, that's a generic category, not an equivalent).
- If no vocabulary entry is a genuine equivalent, use null. Do not force a loose or generic match.

Return ONLY a JSON object mapping each term to either an exact vocabulary string or null. No markdown, no explanation, no code fences."""

    print("Calling Claude once...")
    response = call_claude(prompt, api_key, max_tokens=4000)

    # Strip accidental code fences if the model adds them anyway
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", response.strip())
    result = json.loads(cleaned)

    # Validate: every non-null value must be a real vocab entry
    vocab_set = set(VOCAB_SKILLS)
    valid, dropped = {}, []
    for term, mapped in result.items():
        if mapped is None:
            continue
        if mapped in vocab_set:
            valid[term] = mapped
        else:
            dropped.append((term, mapped))

    if dropped:
        print(f"\nDropped {len(dropped)} invalid (hallucinated) mappings:")
        for term, mapped in dropped:
            print(f"  {term} -> {mapped!r} (not in vocabulary)")

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(valid, f, indent=2, sort_keys=True)

    print(f"\nSaved {len(valid)} LLM-generated aliases -> {OUTPUT_PATH}")
    print(f"{len(to_ask) - len(valid) - len(dropped)} terms correctly had no equivalent (left unmapped)")


if __name__ == "__main__":
    main()
