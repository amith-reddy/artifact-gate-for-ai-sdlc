# Paper Summary

N counts deterministic repeated evaluations. Unique tasks and task behavior pass are the independence-aware columns for seeded runs.

| Workflow | N | Unique tasks | Patch pass | Behavior pass | Task behavior pass | Ruff pass | Gate pass | Mean gate score | Overall high | 95% CI behavior | 95% CI task behavior |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gate_contract | 40 | 8 | 40/40 | 40/40 | 8/8 | 40/40 | 140/175 | 97.0 | 5/40 | 0.91-1.00 | 0.68-1.00 |
| raw_prompt | 40 | 8 | 40/40 | 15/40 | 3/8 | 40/40 | 0/175 | 0.0 | 0/40 | 0.24-0.53 | 0.14-0.69 |
| spec_driven | 40 | 8 | 40/40 | 30/40 | 6/8 | 40/40 | 25/175 | 14.3 | 0/40 | 0.60-0.86 | 0.41-0.93 |

Sensitivity analysis over alternate gate-score penalty weights is reported in `reports/sensitivity_analysis.md`. The mean gate-score ordering is unchanged across the reported, artifact-heavy, threshold-heavy, and equal-penalty variants: gate_contract > spec_driven > raw_prompt.
