import json
from pathlib import Path

import numpy as np


DATA_PATH = Path(__file__).parents[1] / "data" / "career_dataset_v2.json"


class CareerRetriever:
    """Small in-memory vector store over the project's sourced career corpus."""

    def __init__(self, model, data_path=DATA_PATH):
        self.model = model
        raw = json.loads(Path(data_path).read_text(encoding="utf-8"))
        self.documents = [self._document(role) for role in raw["roles"]]
        self.embeddings = None

    @staticmethod
    def _document(role):
        skills = sorted(role.get("skills", []), key=lambda item: item.get("Importance", 0), reverse=True)
        skill_names = [item["Skill"] for item in skills[:20]]
        source = next((item for item in skills if item.get("SourceURL")), {})
        return {
            "role": role["Role"],
            "text": f"{role['Role']}. {role.get('Description', '')} Important skills: {', '.join(skill_names)}.",
            "source": source.get("SourceType") or role.get("SourceVersion") or "Career Helper dataset",
            "url": source.get("SourceURL"),
        }

    def retrieve(self, query, top_k=3):
        if self.embeddings is None:
            self.embeddings = np.asarray(
                self.model.encode(
                    [doc["text"] for doc in self.documents],
                    show_progress_bar=False,
                    normalize_embeddings=True,
                ),
                dtype=np.float32,
            )

        query_embedding = np.asarray(
            self.model.encode([query], show_progress_bar=False, normalize_embeddings=True)[0],
            dtype=np.float32,
        )
        indices = np.argsort(self.embeddings @ query_embedding)[::-1][:top_k]
        return [
            {**self.documents[index], "id": f"S{rank}", "score": round(float(self.embeddings[index] @ query_embedding), 3)}
            for rank, index in enumerate(indices, 1)
        ]


def evidence_prompt(evidence):
    if not evidence:
        return "No supporting passages were retrieved."
    return "\n".join(
        f"[{item['id']}] {item['text']} Source: {item['source']} ({item['url'] or 'local dataset'})"
        for item in evidence
    )


def public_sources(evidence):
    return [
        {key: item[key] for key in ("id", "role", "source", "url", "score")}
        for item in evidence
    ]
