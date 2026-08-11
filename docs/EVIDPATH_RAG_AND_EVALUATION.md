# EvidPath RAG Architecture and Evaluation Pipeline

Last updated: August 11, 2026

## Executive summary

EvidPath uses a lightweight, in-memory Retrieval-Augmented Generation (RAG) system to ground career guidance in its occupational dataset. The system retrieves semantically relevant career records, combines them with deterministic skill-gap calculations, and asks Claude to explain the results in natural language with source citations.

This design was selected because EvidPath currently has a relatively small, mostly static corpus of approximately 205 career roles. An in-memory NumPy search is fast, inexpensive, and operationally simpler than deploying a dedicated vector database.

The repository contains component tests, deterministic scoring tests, retrieval tests, grounded-response tests, and an API smoke test. These show that the pipeline is connected and behaves correctly under controlled conditions. However, the project does not yet have a complete real-world RAG quality benchmark measuring retrieval relevance, citation faithfulness, and answer usefulness across the full career corpus.

## 1. RAG architecture

The central retrieval implementation is located in `ragx/retriever.py`. The explanation and chatbot logic is located in `ragx/rag_explainer.py`.

The pipeline operates as follows:

1. Load the EvidPath career dataset.
2. Convert every career role into a compact document containing the role name, description, and 20 most important skills.
3. Generate normalized semantic embeddings for the documents.
4. Generate an embedding for the user's question or skill-gap query.
5. Calculate cosine similarity using a NumPy dot product.
6. Select the three highest-scoring career documents.
7. Format them as evidence entries identified by `[S1]`, `[S2]`, and `[S3]`.
8. Add the evidence and deterministic career results to the Claude prompt.
9. Instruct Claude to preserve supplied scores, cite supporting evidence, and avoid inventing sources.
10. Return the generated response together with public source metadata.

In simplified form:

```text
User question or skill-gap result
              |
              v
      Semantic embedding
              |
              v
 In-memory similarity search
              |
              v
 Top three career documents
              |
              v
 Deterministic scores + evidence
              |
              v
      Grounded Claude prompt
              |
              v
 Explanation + cited sources
```

## 2. Why this RAG approach was selected

### 2.1 The corpus is small

EvidPath currently contains approximately 205 role documents. A normalized embedding matrix for a corpus this size can be searched efficiently in memory. A hosted vector database would add deployment work, credentials, network latency, and possible service costs without providing a meaningful performance advantage at the present scale.

### 2.2 Semantic retrieval handles natural language

Users do not always type exact occupation or skill names. For example, a user may ask about deploying machine-learning systems without using the term “MLOps.” Semantic embeddings can recognize related meaning where exact keyword matching may fail.

### 2.3 The application reuses an existing model

EvidPath already loads a sentence-transformer model for skill mapping. Reusing that model reduces memory duplication, additional dependencies, API calls, and infrastructure complexity.

### 2.4 Deterministic calculations stay outside the LLM

Python calculates skill coverage, weighted match scores, missing skills, project-evidence scores, and roadmap projections. Claude receives those results and explains them but is explicitly instructed not to recalculate them.

This separation reduces hallucination risk and makes the scoring behavior testable and reproducible.

### 2.5 Retrieved evidence can be inspected

Each retrieved result contains a source identifier, role, source name, URL when available, and similarity score. The generated answer can cite `[S1]`, `[S2]`, or `[S3]`, while the API can return the underlying source metadata to the frontend.

## 3. Why other approaches were not selected initially

| Alternative | Reason it was not selected initially |
| --- | --- |
| Keyword or BM25 search only | Exact matching is less effective for paraphrases, synonyms, and conversational questions. |
| Pinecone or Weaviate | Adds external infrastructure, latency, credentials, and cost for a very small corpus. |
| Chroma or FAISS | Useful as the corpus grows, but NumPy is sufficient for approximately 205 documents. |
| Knowledge graph | Can represent complex role relationships but requires substantially more modelling and maintenance. |
| Model fine-tuning | Does not automatically provide current factual grounding, traceable sources, or deterministic scoring. |
| Sending the complete dataset to Claude | Uses more tokens, increases latency, and introduces irrelevant context. |
| Pure LLM generation | Has a greater hallucination risk and cannot reliably explain where career claims originated. |

A hybrid semantic and keyword retriever could eventually improve exact skill-name and role-name matching. It is a reasonable future enhancement but is not essential at the current corpus size.

## 4. Current evaluation pipeline

The repository evaluates the application at several layers:

```text
Labelled skill examples
          |
          v
Skill-mapping evaluation
          |
          v
Deterministic scoring tests
          |
          v
Retrieval mechanics test
          |
          v
Grounded-response tests
          |
          v
Deployed API smoke test
```

### 4.1 Skill-mapper evaluation

`tests/test_skill_mapper_accuracy.py` contains 31 hand-labelled examples divided into four groups:

- Exact skills and aliases, such as `K8s` mapping to `Kubernetes`.
- Semantic paraphrases, such as `Version control` mapping to `Git`.
- Clearly unrelated inputs that should be rejected.
- Difficult negative examples such as `Rust`, `COBOL`, and `Apache Beam` that should not be incorrectly mapped to a different known skill.

The script also performs a threshold sweep from 0.40 to 0.70. This exposes the trade-off between accepting useful semantic matches and rejecting false positives.

Current limitation: it prints an evaluation report but is not implemented as a strict pytest quality gate. A poor accuracy result may therefore be displayed without causing continuous integration to fail.

### 4.2 Deterministic scoring evaluation

The following files verify the non-LLM calculations:

- `tests/test_engine.py`
- `tests/test_weighted_scoring.py`
- `tests/test_project_evidence_score.py`

They check that:

- Scores remain between 0% and 100%.
- Complete skill coverage produces 100%.
- Empty skill input produces 0%.
- Unknown roles are handled without fabricated results.
- Importance-weighted scoring behaves consistently.
- Role comparisons and recommendations remain correctly ordered.
- Project-evidence calculations use the intended formula.

### 4.3 Roadmap evaluation

`tests/test_roadmap_phases.py` verifies that:

- A custom roadmap contains learning phases.
- Phase names follow the expected format.
- Projected skill coverage increases through the sequence.
- The final projected score agrees with the final roadmap phase.

This proves logical consistency. It does not yet prove that a career expert would consider every generated progression realistic.

### 4.4 Retrieval evaluation

`tests/test_retriever.py` verifies that:

- A relevant document ranks above an irrelevant document for a controlled query.
- Results contain citation identifiers.
- Source URLs are preserved in public output.
- Documents are returned in similarity-score order.

The focused retrieval and grounding suite currently passes five tests.

The test uses a two-document synthetic corpus and a fake embedding model. It therefore proves that the retrieval mechanics work, but it does not measure the real embedding model's accuracy across all 205 career roles.

### 4.5 Grounded response and fallback evaluation

`tests/test_chat_app_help.py` verifies that:

- Product-navigation questions can be answered without an LLM request.
- Career questions continue through the grounded career-data path.
- The application uses deterministic skill-gap data when the LLM is unavailable.
- Common next-skill questions use the user's exact saved analysis instead of generating an unsupported estimate.

### 4.6 End-to-end smoke evaluation

`scripts/smoke_test.py` calls a running EvidPath backend over HTTP and checks:

1. API health.
2. Account registration.
3. Login and token creation.
4. Authenticated role retrieval.
5. Skill-gap analysis.
6. Roadmap generation.

This test confirms that important components work together in a deployed environment. It does not currently evaluate Google authentication, password-reset email delivery, resume upload, or the quality of generated RAG answers.

## 5. What the existing evidence proves

The existing tests demonstrate that:

- Semantic retrieval is wired into the API.
- Retrieved records are ranked and returned with citations.
- Skill-gap explanations and chatbot requests receive career evidence.
- Deterministic scores are calculated outside the LLM.
- Grounded fallback behavior works when the LLM is unavailable.
- Tested scoring and roadmap invariants remain stable.
- Core API endpoints can be exercised through the smoke-test workflow.

These are meaningful engineering checks. They establish that the RAG system functions technically under controlled conditions.

## 6. What the existing evidence does not prove

The current tests do not establish that:

- The correct career role appears in the top three results for most realistic questions.
- Every citation actually supports the sentence attached to it.
- Claude never adds an unsupported career claim.
- Generated guidance is more useful than a response without retrieval.
- Roadmaps are consistently realistic according to career-domain experts.
- Retrieval quality remains stable when the dataset changes.
- Production latency and generation cost meet a defined service target.

For that reason, the current system should be described as functionally tested, not comprehensively evaluated for real-world RAG quality.

## 7. Recommended formal RAG evaluation

### 7.1 Build a labelled evaluation dataset

Create 50 to 100 representative questions covering:

- Exact occupation names.
- Informal occupation descriptions.
- Skill-based career discovery.
- Career-transition questions.
- Ambiguous or multi-role questions.
- Questions with no support in the corpus.
- Exact skills, aliases, and semantic paraphrases.

For each question, record:

- One or more acceptable roles.
- The expected supporting source documents.
- Key facts a correct response should mention.
- Claims the response must not make.

### 7.2 Measure retrieval quality

Recommended retrieval metrics include:

- **Recall@3:** whether at least one expected document appears in the first three results.
- **Precision@3:** how many of the first three results are relevant.
- **Mean Reciprocal Rank:** how highly the first relevant result appears.
- **No-answer accuracy:** whether the system avoids presenting irrelevant evidence when the corpus does not support the question.

An appropriate initial target would be at least 85% Recall@3.

### 7.3 Measure answer quality

Each generated answer should be evaluated for:

- **Faithfulness:** claims are supported by retrieved evidence or deterministic application data.
- **Citation correctness:** cited sources support the associated statements.
- **Score preservation:** supplied deterministic values are not changed.
- **Relevance:** the response directly answers the question.
- **Actionability:** the recommended next steps are specific and useful.
- **Clarity:** the response is understandable to the intended user.

An appropriate initial target would be at least 95% citation correctness and zero alteration of deterministic scores.

### 7.4 Run an ablation comparison

Generate two answers for each evaluation question:

- One with retrieved evidence.
- One without retrieved evidence.

Blind human reviewers should compare the answers for factuality, specificity, trustworthiness, and usefulness. A useful initial goal would be for the RAG answer to be preferred in at least 70% of comparisons.

### 7.5 Track operational measurements

The evaluation should also record:

- Retrieval latency.
- Total response latency.
- Input and output token counts.
- Estimated generation cost.
- Empty or low-confidence retrieval frequency.
- Fallback frequency.
- LLM error and timeout rates.

### 7.6 Add continuous-integration gates

The formal evaluation should fail CI when:

- Recall@3 falls below the approved threshold.
- Citation correctness regresses.
- The model changes deterministic scores.
- Skill-mapping accuracy drops below its baseline.
- Required security, scoring, roadmap, or smoke checks fail.

## 8. Final assessment

EvidPath's current RAG design is appropriate for its present corpus size. It is inexpensive, easy to operate, semantically stronger than keyword-only search, and keeps important career calculations outside the LLM.

The current evaluation pipeline provides good component and regression coverage. It proves that retrieval, citations, deterministic calculations, fallback behavior, and core API integration are connected and functioning under tested conditions.

It does not yet constitute a complete production RAG evaluation. The next step is to introduce a representative labelled query set, retrieval metrics, citation and faithfulness scoring, human comparison, operational measurements, and CI quality thresholds.
