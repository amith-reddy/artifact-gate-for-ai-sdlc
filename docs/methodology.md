# Evaluation Methodology

The repository compares workflow quality across the same baseline application, task suite, and evaluator.

## Workflows

- `raw_prompt`: represents direct prompt-to-code work with limited artifacts.
- `spec_driven`: represents a written specification before coding.
- `gate_contract`: represents role-aware artifact quality gates across SDLC phases.

## Code Metrics

Code metrics are collected after applying a submission patch to a clean copy of the baseline app.

- Functional correctness: pytest status and task behavior checks.
- Code quality: lint status, complexity evidence, and patch size.
- Coverage: expected to meet the gate threshold when coverage tooling is available.

## Computed Metrics

Patch application, baseline regression tests, task behavior oracles, ruff status, coverage, and static complexity are computed after applying each submission patch to a clean repository copy. Seeded evidence may provide lifecycle artifact measurements, but computed code metrics override evidence fields with the same key.

The paper summary reports both row-level counts and task-level counts. Row-level `N` includes deterministic seeded repetitions, while `Unique tasks` and `Task behavior pass` summarize the independent task units. This prevents repeated seeded evaluations from being interpreted as independent samples.

Patch SHA-256 hashes are recorded in the result set and rendered to `reports/patch_controls.csv`. This table identifies same-patch task strata where workflow differences are attributable to lifecycle evidence rather than different code patches.

## Artifact Gate Metrics

Gate contracts combine:

- Required artifact presence.
- Artifact standard conformance for PRD, EARS requirements, Gherkin acceptance criteria, traceability, design, verification, PR, review, release, operability, and role approvals.
- Quantitative thresholds such as requirement coverage, ambiguity count, coverage, complexity, and missing evidence count.
- Rubric scores on a 1-5 scale.
- Binary checks such as stakeholder approval, architect approval, reviewer approval, rollback plan, security review, and observability evidence.

Gate outcomes are:

- `pass`: required artifacts are present and all critical checks meet thresholds.
- `warn`: no critical check failed, but one or more rubric checks are below target.
- `fail`: required artifacts are missing, critical binary checks fail, or quantitative thresholds are missed.

Gate records also expose split readiness fields:

- `task_oracle_pass`: whether the task behavior oracle passed.
- `artifact_readiness_pass`: whether required artifacts and artifact-standard checks passed.
- `coverage_policy_pass`: whether a configured coverage threshold passed.

This split makes coverage-policy failures visible without obscuring artifact readiness.

Minimal cross-artifact consistency checks validate that requirement identifiers flow into traceability, verification, and pull-request evidence. Release-risk tasks require rollback evidence, and observability-risk tasks require metrics, alert, and runbook evidence.

## Role Awareness

Role evidence is stored in `metadata.yaml` and gate artifacts. The gate-contract workflow is expected to include explicit involvement from product, architecture, security, developer, test, reviewer, release, and observability roles where relevant.

## Review Burden

Review burden is represented through missing evidence, unresolved comments, critical comments, and risk flags. The evaluator reports these signals so downstream reviewers can see why a workflow produces more or less review work.

## Artifact Standards

Canonical artifacts live under `artifact_standards/`. Each artifact has required fields, a named industry convention, and positive/negative examples. The evaluator resolves legacy submission artifacts to canonical names, for example `idea_brief` maps to `prd`, `test_plan` maps to `verification_plan`, and `pr_description` maps to `pull_request`.

Artifact conformance is scored from 0 to 100. Gate contracts can require minimum conformance through `artifact_standard_checks`; below-threshold artifacts are counted as threshold failures while preserving the existing gate deduction formula.

## Real LLM Runs

Seeded submissions remain the deterministic benchmark. Real LLM submissions can be generated into `submissions_llm/<run_id>/` through `python3 -m evaluator.cli generate-llm-submissions`. The fake provider is deterministic and requires no network. The OpenAI provider is opt-in, requires `python3 -m pip install -e ".[llm]"`, and reads `OPENAI_API_KEY` plus optional `OPENAI_MODEL` from the environment.

## Blinded Rubric Review

Rubric review uses two blinded raters. Each rater receives anonymized submission packages with workflow labels removed, so scores are based on the submitted evidence rather than the workflow condition.

Cohen's kappa is calculated per rubric dimension before adjudication. Disagreements can then be resolved after the reliability measurement is recorded.

## Reproducibility

The evaluator is model-agnostic and does not require LLM API keys. Seeded submissions are static PR-like packages, so reports can be regenerated deterministically.

Each run writes `reports/reproducibility_manifest.json` with the command, git commit, Python version, dependency versions, generated report hashes, and patch hashes.

## Threats to Validity

The seeded submissions are deterministic synthetic packages, not live model generations. The paper should therefore claim that the evaluator distinguishes behavior, evidence, and lifecycle readiness in a controlled benchmark. Claims about real-world model superiority require additional runs with independently generated submissions, blinded rubric scoring, and larger task diversity.
