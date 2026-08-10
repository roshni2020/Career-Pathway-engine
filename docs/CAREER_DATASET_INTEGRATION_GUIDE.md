# Career Dataset v2 — architecture and implementation handoff

## Deliverables

- `career_dataset_v2.csv`: backward-compatible flat role-skill dataset. The first three columns remain `Role,Skill,Importance`.
- `career_dataset_v2.json`: canonical nested dataset with role metadata, skill provenance, exclusions and certifications.
- `career_dataset_v2.xlsx`: review workbook with role catalog, skills, active certifications, excluded roles and sources.

Dataset as of 2026-08-03: 205 student-facing roles, 8721 role-skill records and 69 excluded experienced/graduate roles.

## Architecture

```mermaid
flowchart TD
    A[O*NET baseline + custom roles] --> B[Versioned taxonomy loader]
    J[Licensed job APIs] --> K[Posting normalizer and deduplicator]
    K --> L[Skill extraction and market rollups]
    L --> B
    B --> C[Canonical skill IDs and aliases]
    C --> D[Resume extraction and embeddings]
    D --> E[Foundation match]
    D --> F[Current-market match]
    E --> G[Gap, roadmap, compare, hidden roles]
    F --> G
    G --> H[Checklist and course recommendations]
    G --> I[Profile-grounded RAG]
```

### Storage boundaries

- Public taxonomy schema: roles, skills, aliases, role-skill baselines, market rollups, sources and dataset versions.
- Private user schema: users, analyses, checklist state and saved results with row-level ownership.
- Private object storage: resume PDFs; use encryption and short-lived signed URLs.
- Private vector storage: per-user namespace; never mix raw resume chunks across users.
- Secrets: backend secret manager/environment only. Never ship Claude, YouTube, O*NET or job API keys to React.

### Suggested tables

1. `dataset_versions(id, version, effective_date, checksum, methodology)`
2. `roles(id, name, role_type, family, soc_equivalent, student_fit, description, active, dataset_version_id)`
3. `skills(id, canonical_name, category)`
4. `skill_aliases(alias, skill_id, source)`
5. `role_skills(role_id, skill_id, importance, priority, requirement_level, source_type, source_url, dataset_version_id)`
6. `job_postings(source, external_id, content_hash, role_id, title, company, location, seniority, url, posted_at, expires_at)`
7. `job_skill_mentions(posting_id, skill_id, required_preferred, confidence)`
8. `role_market_rollups(role_id, skill_id, market, seniority, window_start, window_end, posting_count, mention_rate, recency_weight)`
9. Existing private auth/history/checklist tables, each scoped by `user_id`.

Keep foundation and live-market scores separate. Do not silently combine survey-based O*NET importance with curated or posting-derived weights.

## Copy/paste prompt for another coding AI

You are updating an existing Career Pathway Intelligence application. Inspect the repository before editing. Preserve existing authentication, saved history and API response compatibility unless a migration is explicitly documented.

The new data files are:

- `career_dataset_v2.json` — canonical source of truth.
- `career_dataset_v2.csv` — backward-compatible flat export.
- `career_dataset_v2.xlsx` — human review artifact only; do not load it at runtime.

The old pipeline used a three-column `Role, Skill, Importance` O*NET subset and a separate `custom_roles.json`. Replace that split runtime path with one versioned dataset loader using the JSON file. The CSV may remain as a compatibility fallback. Do not discard provenance fields.

Implement the following:

1. Dataset loading and validation
   - Add a typed schema using Pydantic/dataclasses for metadata, roles, skills, certifications and excluded roles.
   - Validate unique `RoleID`, unique case-insensitive role-skill pairs, numeric importance from 0 to 5, valid skill categories and nonempty source/version fields.
   - Fail startup with an actionable message if validation fails.
   - Log only counts/checksums, never resume contents.
   - Excluded roles must not appear in default student discovery, hidden-role results or recommendations.
   - Allow an explicit `include_experienced_or_graduate=true` future option without changing the default.

2. Canonical taxonomy and aliases
   - Use `RoleID`, not display title, as the internal identifier.
   - Create canonical skill IDs by normalized case/spacing/punctuation, but preserve display names.
   - Add aliases for common variants: AWS/Amazon Web Services, GCP/Google Cloud, SQL/Structured Query Language, JS/JavaScript, TS/TypeScript, React.js/React, Postgres/PostgreSQL, CI-CD/CI/CD, K8s/Kubernetes, PyTorch/torch.
   - Do not merge conceptually different skills such as Java and JavaScript, R and RAG, C and C++, or Spark and PySpark.

3. Resume parser and skill mapper
   - Update `parser/resume_parser.py` to extract technical tools, domain knowledge, essential/transferable skills and certifications separately.
   - Update `mapper/skill_mapper.py` so exact alias matching runs first, embedding similarity second and an optional contextual disambiguation step last.
   - Persist match method and confidence.
   - Rebuild the embedding index from active roles/skills in dataset v2. Never reuse the old index without a version/checksum match.
   - Do not claim soft skills from a keyword alone; mark them as self-reported or evidence-limited.

4. Scoring
   - Produce two transparent subscores:
     a. Foundation match: O*NET essential, transferable and knowledge rows.
     b. Technical/current-market match: technical tools and posting-derived signals.
   - Keep source-specific weights distinguishable. O*NET values are survey importance; custom/new-role values are curation weights documented in dataset metadata.
   - Normalize within each role and skill category before combining.
   - Default combined display score: 45% foundation, 55% technical for CS/custom roles; 60% foundation, 40% technical for other O*NET roles. Put these percentages in configuration, not code constants.
   - Treat specialization skills as optional; missing them must not penalize a student as heavily as missing core skills.
   - Return a score explanation listing matched core skills, missing core skills, optional specializations, source and dataset version.

5. Re-run and update every feature
   - `/api/skill-gap`: use active role IDs and category-aware scoring; report core/recommended/specialization gaps separately.
   - `/api/roadmap`: order prerequisites and core foundations before vendor tools; do not generate a course for broad traits such as Critical Thinking without a concrete learning objective.
   - `/api/courses`: query only actionable missing skills; cache YouTube results; keep API key server-side; handle quota/no-result cases.
   - `/api/compare`: compare category-adjusted skill profiles, education/student-fit and optional market signals.
   - `/api/overview`: show role type, family, SOC equivalent, student fit, description, core skills and data provenance.
   - `/api/hidden-roles`: exclude the 69 removed roles by default; require minimum evidence across at least two skill categories; avoid recommending a role from one shared generic skill.
   - `/api/skill-roi`: calculate expected match-score gain if a missing skill is added. Use priority, transferability across active roles and optional live-market prevalence. Return the formula inputs.
   - `/api/checklist*`: migrate stored role titles to RoleID. Preserve completed items where canonical skill aliases match. Record unmapped legacy items instead of deleting them.
   - RAG chatbot: ground answers in saved user analysis plus dataset-v2 role/skill/source metadata. Include dataset version and avoid presenting curated weights as employer-survey statistics.
   - Dashboard, Roadmap, Compare, Discover and Courses React pages: update labels for skill category, priority, student fit and data source without breaking existing navigation.

6. Optional live-market layer
   - Implement connectors behind feature flags for O*NET, Adzuna, Greenhouse, Lever and USAJOBS. Do not scrape LinkedIn.
   - Normalize titles through role aliases and SOC equivalents.
   - Deduplicate by provider external ID and normalized content hash.
   - Extract required and preferred skills separately, with confidence.
   - Aggregate rolling 30/90-day skill mention rates by role, location and seniority.
   - Store raw descriptions only if provider terms permit; otherwise store IDs, URLs, dates, hashes and derived aggregates.
   - Never allow one duplicated aggregator feed to dominate demand scoring.

7. Security and auth verification
   - Confirm `api/db.py:create_user` hashes passwords with Argon2id or bcrypt and `authenticate_user` verifies hashes. Never store plaintext or reversible passwords.
   - Ensure resume files and parsed content are private to the owning `user_id`.
   - Do not include resumes or personal data in application logs, shared vector indexes or analytics events.

8. Migration and tests
   - Create an idempotent migration from old role titles and custom-role names to new RoleID values.
   - Add unit tests for schema validation, alias collisions, mapper confidence, scoring normalization, exclusion policy and checklist migration.
   - Add integration tests for all listed API routes.
   - Evaluate at least five synthetic resumes: software engineering, AI/ML, data analytics, cybersecurity and computational biology.
   - Compare old versus new top-five roles and explain every material ranking change.
   - Verify no excluded role appears in default results.
   - Verify the frontend builds, backend tests pass and every route returns the dataset version.

Before implementing, report the files/modules you found and a concise migration plan. After implementation, provide changed files, database migrations, test results, evaluation results, known limitations and exact commands to run locally. Do not fabricate successful tests or live API access.

## Required O*NET attribution

This package includes information from the O*NET 30.3 Database by the U.S. Department of Labor, Employment and Training Administration, used under the CC BY 4.0 license. This package modifies and adds information; USDOL/ETA has not approved, endorsed or tested those modifications.
