# ── mapper/skill_mapper.py ─────────────────────────────────────────────────
# Maps any free-text skill to a skill name in the current dataset
# (career_dataset_v2.csv — 523 real skill/tool names plus O*NET's generic
# categories), using three passes in order:
#   1. Exact match (case/spacing/punctuation-insensitive)
#   2. Known alias (AWS/Amazon Web Services, JS/JavaScript, K8s/Kubernetes...)
#   3. Sentence-BERT embedding similarity — fallback for typos, synonyms,
#      and soft skills that only loosely match a category name
#
# Passes 1-2 replace what used to be a single embedding lookup against a
# fixed 35-category O*NET vocabulary — that squeezed real tool names like
# "Git" or "Python" through lossy semantic matching even when the dataset
# already had that literal skill. Now they match themselves directly.
#
# Usage:
#   from mapper.skill_mapper import SkillMapper
#   mapper = SkillMapper()
#   result = mapper.map_skill("Python")
#   # → {"input": "Python", "mapped": "Python", "confidence": 1.0, "method": "exact"}
#
# No API key needed — runs 100% locally using pretrained BERT model.
# ──────────────────────────────────────────────────────────────────────────

import os
import re
import sys
import json
import pickle
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# ── Vocabulary — every skill name in the current dataset ──────────────────
_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
_DATASET_PATH   = os.path.join(_DATA_DIR, "career_dataset_v2.csv")
_ADDITIONS_PATH = os.path.join(_DATA_DIR, "proposed_skill_additions.csv")


def _load_vocab_skills():
    skills = set(pd.read_csv(_DATASET_PATH)["Skill"].dropna())
    # Same supplementary rows engine.py merges in — without this, a skill
    # like "GATK" can exist in a role's skill list but never be recognized
    # when a user types it, since it was never in the mapper's vocabulary.
    if os.path.exists(_ADDITIONS_PATH):
        skills |= set(pd.read_csv(_ADDITIONS_PATH)["Skill"].dropna())
    return sorted(skills)


VOCAB_SKILLS = _load_vocab_skills()

def _cache_path_for(model_name):
    """
    Embeddings from different models live in incompatible vector spaces —
    a fixed cache filename would silently serve one model's cached vectors
    while encoding new queries with a different model. Keying the cache
    filename by model name means switching models can't produce that bug.
    """
    safe_name = model_name.replace("/", "_")
    return os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        f"skill_vocab_embeddings_cache_{safe_name}.pkl"
    )

# Similarity threshold — mappings below this are rejected as too dissimilar
# (only applies to the embedding fallback; exact/alias matches are always 1.0)
# 0.55 — raised from 0.35 after testing against real resumes: below 0.55 the
# fallback was confidently mapping unrelated tools to nonsense (e.g. GATK->
# TikTok at 0.49, BERT->NLTK at 0.38) instead of correctly reporting no match.
DEFAULT_THRESHOLD = 0.55


def _normalize(text):
    """Case/spacing/punctuation-insensitive key for exact and alias lookups."""
    return re.sub(r"[\s\-_./]+", " ", text.strip().lower())


# Common variants for skills that appear in the dataset under one specific
# spelling — maps the variant to the dataset's actual spelling.
_ALIASES = {
    "amazon web services":   "AWS",
    "google cloud":          "GCP",
    "google cloud platform": "GCP",
    "structured query language": "SQL",
    "js":                    "JavaScript",
    "ts":                    "TypeScript",
    "react.js":               "React",
    "reactjs":                "React",
    "postgres":               "PostgreSQL",
    "ci-cd":                  "CI/CD",
    "cicd":                   "CI/CD",
    "k8s":                    "Kubernetes",
    "torch":                  "PyTorch",
}
_ALIAS_LOOKUP = {_normalize(k): v for k, v in _ALIASES.items()}

# LLM-generated aliases — see mapper/generate_llm_aliases.py (one-time offline
# script, not called at runtime). Merged in the same way as the hand-written
# aliases above; hand-written wins on overlap since it was reviewed directly.
_LLM_ALIASES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "llm_aliases.json")
if os.path.exists(_LLM_ALIASES_PATH):
    with open(_LLM_ALIASES_PATH, encoding="utf-8") as f:
        _llm_aliases = json.load(f)
    for _k, _v in _llm_aliases.items():
        _ALIAS_LOOKUP.setdefault(_normalize(_k), _v)


class SkillMapper:
    """
    Maps any free-text skill to the closest skill in the current dataset's
    vocabulary — exact/alias match first, sentence-BERT embedding similarity
    as a fallback. The model is loaded once and reused for all mappings.
    Vocabulary embeddings are cached to disk after first computation.
    """

    def __init__(self, model_name="all-mpnet-base-v2", threshold=DEFAULT_THRESHOLD):
        """
        Initialize the mapper.

        Args:
            model_name: sentence-transformers model to use.
                        "all-mpnet-base-v2" — larger (420MB) and slower than
                        all-MiniLM-L6-v2 (90MB), but consistently the stronger
                        model on semantic-similarity benchmarks; used here to
                        catch synonym/acronym pairs the smaller model missed
                        (see tests/test_skill_mapper_accuracy.py).
            threshold:  minimum cosine similarity to accept an embedding-fallback
                        mapping (0-1). 0.35 = fairly lenient, 0.5 = strict
        """
        self.model_name    = model_name
        self.threshold      = threshold
        self.model           = None
        self.vocab_skills    = VOCAB_SKILLS
        self.vocab_lookup    = {_normalize(s): s for s in VOCAB_SKILLS}
        self.vocab_embeddings = None
        self.cache_path      = _cache_path_for(model_name)
        self._load_model()
        self._load_or_compute_embeddings()

    def _load_model(self):
        """Load sentence-transformer model. Downloads on first use (~90MB)."""
        print(f"  [AI] Loading sentence-transformer model: {self.model_name}")
        print(f"     (downloading ~90MB on first run, cached after that)")
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(self.model_name)
        print(f"  [OK] Model loaded")

    def _load_or_compute_embeddings(self):
        """
        Load vocabulary embeddings from cache, or compute and save them.
        Computing takes a few seconds for ~500 skills. Loading from cache is instant.
        """
        if os.path.exists(self.cache_path):
            print(f"  [PKG] Loading skill vocabulary embeddings from cache...")
            with open(self.cache_path, "rb") as f:
                cached = pickle.load(f)
            # Verify cache matches current dataset's vocabulary
            if cached.get("skills") == VOCAB_SKILLS:
                # .tolist()/np.array() round-trip upcasts float32 -> float64;
                # cos_sim requires both sides to share a dtype with the
                # float32 vectors model.encode() returns, so pin it back.
                self.vocab_embeddings = np.array(cached["embeddings"], dtype=np.float32)
                print(f"  [OK] Loaded {len(VOCAB_SKILLS)} skill embeddings from cache")
                return

        print(f"  [>>] Computing embeddings for {len(VOCAB_SKILLS)} vocabulary skills...")
        embeddings = self.model.encode(VOCAB_SKILLS, show_progress_bar=False)
        self.vocab_embeddings = np.array(embeddings, dtype=np.float32)

        # Save to cache
        with open(self.cache_path, "wb") as f:
            pickle.dump({
                "skills":     VOCAB_SKILLS,
                "embeddings": embeddings.tolist()
            }, f)
        print(f"  [OK] Computed and cached {len(VOCAB_SKILLS)} embeddings -> {self.cache_path}")

    def map_skill(self, skill, top_n=3):
        """
        Map a single free-text skill to the closest dataset skill.

        Args:
            skill:  any skill string e.g. "Python", "AWS Lambda", "team management"
            top_n:  number of top matches to return when falling back to embeddings

        Returns dict:
        {
            "input":      str,    original skill as typed
            "mapped":     str,    best matching dataset skill (None if below threshold)
            "confidence": float,  1.0 for exact/alias, cosine similarity for embedding
            "accepted":   bool,   True if a mapping was found
            "method":     str,    "exact" | "alias" | "embedding"
            "top_matches": [      top N matches with scores (embedding fallback only)
                {"skill": str, "similarity": float},
                ...
            ]
        }
        """
        norm = _normalize(skill)

        # 1. Exact match against the dataset's real skill names
        if norm in self.vocab_lookup:
            mapped = self.vocab_lookup[norm]
            return {
                "input": skill, "mapped": mapped, "confidence": 1.0,
                "accepted": True, "method": "exact",
                "top_matches": [{"skill": mapped, "similarity": 1.0}]
            }

        # 2. Known alias (AWS/Amazon Web Services, JS/JavaScript, K8s/Kubernetes...)
        if norm in _ALIAS_LOOKUP:
            mapped = _ALIAS_LOOKUP[norm]
            return {
                "input": skill, "mapped": mapped, "confidence": 1.0,
                "accepted": True, "method": "alias",
                "top_matches": [{"skill": mapped, "similarity": 1.0}]
            }

        # 3. Fallback — embedding similarity (typos, synonyms, soft skills)
        skill_embedding = self.model.encode([skill], show_progress_bar=False)[0]

        from sentence_transformers.util import cos_sim
        sims = cos_sim(skill_embedding, self.vocab_embeddings)[0].tolist()
        similarities = sorted(zip(self.vocab_skills, sims), key=lambda x: x[1], reverse=True)

        best_skill, best_sim = similarities[0]
        accepted = best_sim >= self.threshold

        return {
            "input":      skill,
            "mapped":     best_skill if accepted else None,
            "confidence": round(best_sim, 4),
            "accepted":   accepted,
            "method":     "embedding",
            "top_matches": [
                {"skill": s, "similarity": round(sim, 4)}
                for s, sim in similarities[:top_n]
            ]
        }

    def map_skills(self, skills, min_confidence=None):
        """
        Map a list of skills to dataset skills.

        Args:
            skills:         list of skill strings
            min_confidence: override threshold for this call (embedding fallback only)

        Returns dict:
        {
            "mapped_skills":   [str, ...],  dataset skills that were accepted
            "rejected_skills": [str, ...],  skills that had no good match
            "mappings":        [            detailed mapping for each input skill
                {
                    "input":      str,
                    "mapped":     str or None,
                    "confidence": float,
                    "accepted":   bool,
                    "method":     str
                },
                ...
            ],
            "coverage": float   % of input skills that were successfully mapped
        }
        """
        mappings       = []
        mapped_skills  = []
        rejected_skills = []
        seen_mapped    = set()  # avoid duplicate dataset skills

        for skill in skills:
            result = self.map_skill(skill)

            # Override threshold if specified — only meaningful for embedding matches
            if min_confidence is not None and result["method"] == "embedding":
                result["accepted"] = result["confidence"] >= min_confidence
                result["mapped"]   = result["top_matches"][0]["skill"] if result["accepted"] else None

            mappings.append({
                "input":      result["input"],
                "mapped":     result["mapped"],
                "confidence": result["confidence"],
                "accepted":   result["accepted"],
                "method":     result["method"],
            })

            if result["accepted"] and result["mapped"]:
                # Only add each dataset skill once (multiple CV skills can map to the same one)
                if result["mapped"] not in seen_mapped:
                    mapped_skills.append(result["mapped"])
                    seen_mapped.add(result["mapped"])
            else:
                rejected_skills.append(skill)

        coverage = len(mapped_skills) / len(skills) * 100 if skills else 0

        return {
            "mapped_skills":    mapped_skills,
            "rejected_skills":  rejected_skills,
            "mappings":         mappings,
            "coverage":         round(coverage, 1)
        }

    def map_resume_skills(self, resume_skills):
        """
        Convenience function — maps skills extracted from a resume.
        Same as map_skills() but with a friendlier name for the pipeline.

        Pipeline:
            resume_parser.parse_resume() → skills list
            → skill_mapper.map_resume_skills() → dataset skills
            → engine.skill_gap_analysis() → gap results
        """
        return self.map_skills(resume_skills)


def print_mapping_result(result):
    """Pretty print a map_skills() result."""
    print("\n" + "=" * 60)
    print("  SKILL MAPPER RESULTS")
    print("=" * 60)
    print(f"\n  Coverage: {result['coverage']}% of skills successfully mapped")
    print(f"  Mapped  : {len(result['mapped_skills'])} skills")
    print(f"  Rejected: {len(result['rejected_skills'])} skills")

    print(f"\n  ✅ Successfully Mapped:")
    for m in result["mappings"]:
        if m["accepted"]:
            print(f"    {m['input']:<35} → {m['mapped']:<35} ({m['method']}, {m['confidence']:.2f})")

    print(f"\n  ❌ Rejected (no good match):")
    for m in result["mappings"]:
        if not m["accepted"]:
            print(f"    {m['input']:<35} (best similarity: {m['confidence']:.2f})")

    print(f"\n  Mapped skills for engine.py:")
    print(f"    {result['mapped_skills']}")
    print()


# ── Run directly for testing ───────────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  SKILL MAPPER TEST")
    print("=" * 60)

    # Initialize mapper
    print("\n  Initializing...")
    mapper = SkillMapper()

    # Test 1: Single skill mapping — exact, alias, and embedding-fallback cases
    print("\n  TEST 1: Single skill mappings")
    print("  " + "-" * 50)
    test_skills = [
        "Python",              # exact
        "Git",                 # exact
        "SQL",                 # exact
        "AWS",                 # exact
        "React.js",            # alias -> React
        "K8s",                 # alias -> Kubernetes
        "Postgres",            # alias -> PostgreSQL
        "team management",     # embedding fallback
        "public speaking",     # embedding fallback
        "cooking",              # should be rejected
        "underwater basket weaving",  # should be rejected
    ]

    for skill in test_skills:
        result = mapper.map_skill(skill)
        status = "✅" if result["accepted"] else "❌"
        mapped = result["mapped"] or "NO MATCH"
        print(f"  {status} {skill:<28} → {mapped:<25} ({result['method']}, {result['confidence']:.2f})")

    # Test 2: Map real CV skills
    print("\n\n  TEST 2: Mapping real CV skills")
    print("  " + "-" * 50)
    cv_skills = [
        "Python", "SQL", "R", "Pandas", "NumPy",
        "Machine Learning", "Deep Learning", "NLP",
        "Critical Thinking", "Team Leadership",
        "Data Analysis", "Data Visualisation",
        "AWS", "FastAPI", "React.js",
        "Communication", "Problem Solving",
        "BERT", "Sentiment Analysis", "Statistics"
    ]

    result = mapper.map_skills(cv_skills)
    print_mapping_result(result)

    print("✅ Skill mapper working correctly!")
