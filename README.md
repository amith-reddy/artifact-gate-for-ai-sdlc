# Artifact Gate Evaluation Sample Repo

This repository compares three AI-assisted delivery workflows against the same FastAPI issue tracker baseline:

- `raw_prompt`: prompt plus code patch with minimal lifecycle evidence.
- `spec_driven`: requirements/spec artifacts plus code patch.
- `gate_contract`: role-aware SDLC artifacts, quality gate evidence, and code patch.

The evaluator scores code outcomes separately from artifact quality gates. A submission can pass behavior tests while still failing requirements, design, review, release, or observability evidence checks.

## Repo Layout

- `baseline_app/`: small FastAPI issue tracker/task service.
- `gates/`: lifecycle quality gate contracts.
- `artifact_standards/`: canonical artifact standards, schemas, and examples.
- `tasks/`: 8 synthetic enterprise-style tasks.
- `submissions/`: seeded patch-based submissions for each task/workflow pair.
- `submissions_llm/`: optional generated submissions from real or fake LLM providers.
- `evaluator/`: model-agnostic scoring CLI.
- `reports/`: generated JSON and Markdown reports.

## Reproduce The Paper Results

```console
python scripts/run_benchmark.py
```

This command creates `.venv` if needed, installs dependencies, runs the test suite, runs the seeded evaluation with 5 repetitions, validates artifact standards, and writes the report files.

Check these outputs after the command finishes:

- `reports/results.json`: raw task/workflow/repetition records.
- `reports/sample_report.md`: Markdown task/workflow gate summary.
- `reports/paper_summary.md`: paper-ready aggregate workflow table.
- `reports/failure_modes.csv`: workflow-by-gate failure counts.
- `reports/per_task_appendix.csv`: per-task, per-workflow, per-repetition appendix data.
- `reports/patch_controls.csv`: patch-hash controls showing same-patch and partial same-patch task strata.
- `reports/claims_supported.md`: bounded claim statement for reviewers.
- `reports/sensitivity_analysis.md`: alternate gate-score weight checks.
- `reports/reproducibility_manifest.json`: command, environment, dependency, report hash, and patch hash manifest.

## Optional Commands

Run only the tests:

```console
python3 -m pytest -q
```

Run one task through the evaluator:

```console
python3 -m evaluator.cli run --task T02-project-membership-permissions --skip-code-checks
```

Validate one submission against canonical artifact standards:

```console
python3 -m evaluator.cli validate-artifacts --submission submissions/T01-ticket-search-filtering/gate_contract
```

## Real LLM Evaluation

The repository can generate PR-like submissions with a fake provider for CI or an OpenAI provider for real model runs. The default install does not require API keys.

Smoke-test the harness without network access:

```console
python3 -m evaluator.cli generate-llm-submissions \
  --provider fake \
  --run-id smoke \
  --task T01-ticket-search-filtering
python3 -m evaluator.cli run \
  --task T01-ticket-search-filtering \
  --submissions-root submissions_llm/smoke \
  --report-dir reports/llm_smoke \
  --skip-code-checks
```

Run with OpenAI:

```console
python3 -m pip install -e ".[llm]"
export OPENAI_API_KEY="..."
export OPENAI_MODEL="gpt-4.1-mini"
python3 -m evaluator.cli generate-llm-submissions \
  --provider openai \
  --run-id openai-smoke \
  --task T01-ticket-search-filtering
python3 -m evaluator.cli run \
  --all \
  --submissions-root submissions_llm/openai-smoke \
  --report-dir reports/openai_smoke
```

Generated runs are isolated by `--run-id`, so seeded reports remain reproducible.

## Adding A Task

1. Add `tasks/<task_id>.yaml`.
2. Add `submissions/<task_id>/raw_prompt`.
3. Add `submissions/<task_id>/spec_driven`.
4. Add `submissions/<task_id>/gate_contract`.
5. Include `metadata.yaml`, `artifacts/gate_evidence.yaml`, supporting artifacts, and `changes.patch`.
6. Run `python3 -m pytest tests/evaluator/test_submission_inventory.py -q`.

See `docs/methodology.md` for the scoring model and methodology.
