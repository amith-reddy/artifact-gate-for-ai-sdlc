# Paper Results Format

## Main Table

| Workflow | N | Patch pass | Behavior pass | Ruff pass | Gate pass | Mean gate score | Overall high | 95% CI behavior |
|---|---:|---:|---:|---:|---:|---:|---:|---:|

Use this table in the main paper because it separates code execution, behavior correctness, static quality, lifecycle gates, and recommendation outcome.

## Failure-Mode Table

| Workflow | Gate | Failures |
|---|---|---:|

Use this table to explain where workflows fail: requirements, design, test, review, release, or observability.

## Appendix Table

| Task ID | Workflow | Repetition | Patch status | Task oracle status | Pytest status | Ruff status | Coverage | Complexity | Overall |
|---|---|---:|---|---|---|---|---:|---:|---|

Use this table for appendix-grade detail. Include one row per task, workflow, and repetition with patch status, task oracle status, pytest status, ruff status, coverage, complexity, gate statuses, and overall recommendation.
