import numpy as np
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

sys.path.insert(0, str(Path(__file__).parents[1]))

from ragx.retriever import CareerRetriever, evidence_prompt, public_sources


class FakeModel:
    def encode(self, texts, **_kwargs):
        words = ("kubernetes", "accounting")
        return np.array([[text.lower().count(word) for word in words] for text in texts], dtype=np.float32)


def test_retrieval_returns_ranked_cited_sources():
    with TemporaryDirectory() as directory:
        corpus = Path(directory) / "knowledge.json"
        corpus.write_text(
            '{"roles": ['
            '{"Role":"MLOps Engineer","Description":"Deploys Kubernetes systems",'
            '"skills":[{"Skill":"Kubernetes","Importance":5,"SourceType":"Curated","SourceURL":"https://example.com/mlops"}]},'
            '{"Role":"Accountant","Description":"Maintains accounting records",'
            '"skills":[{"Skill":"Accounting","Importance":5,"SourceType":"O*NET","SourceURL":"https://example.com/accounting"}]}'
            ']}',
            encoding="utf-8",
        )

        results = CareerRetriever(FakeModel(), corpus).retrieve("Why learn Kubernetes?", top_k=1)

        assert results[0]["role"] == "MLOps Engineer"
        assert "[S1]" in evidence_prompt(results)
        assert public_sources(results)[0]["url"] == "https://example.com/mlops"


if __name__ == "__main__":
    test_retrieval_returns_ranked_cited_sources()
    print("RAG retrieval test passed")
