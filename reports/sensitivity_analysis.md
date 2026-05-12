# Sensitivity Analysis

This report recalculates mean gate scores from `reports/results.json` under alternate deduction weights. Gate pass counts remain the evaluator's recorded lifecycle status; the variants below test whether mean-score ordering depends on the reported penalty weights.

| Variant | Missing artifact | Failed binary | Threshold failure | Rubric shortfall | gate_contract mean | spec_driven mean | raw_prompt mean | Ordering |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| reported | 20 | 25 | 15 | 10 | 97.0 | 14.3 | 0.0 | gate_contract > spec_driven > raw_prompt |
| artifact_heavy | 30 | 20 | 10 | 10 | 98.0 | 16.3 | 0.0 | gate_contract > spec_driven > raw_prompt |
| threshold_heavy | 15 | 20 | 30 | 10 | 94.0 | 14.3 | 0.0 | gate_contract > spec_driven > raw_prompt |
| equal_15 | 15 | 15 | 15 | 15 | 97.0 | 14.3 | 0.0 | gate_contract > spec_driven > raw_prompt |

The qualitative ordering is unchanged in these variants. This supports the bounded measurement claim that the evaluator separates artifact-rich packages from artifact-sparse packages under reasonable alternate penalty weights. It does not validate the absolute weights against human severity judgments.
