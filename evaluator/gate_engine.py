from typing import Any, Optional

from evaluator.artifact_loader import Submission
from evaluator.scoring import GateResult


def _evidence_key(check_name: str, suffix: str) -> str:
    if check_name.endswith(suffix):
        return check_name[: -len(suffix)]
    return check_name


def _binary_key(check_name: str) -> str:
    for suffix in (
        "_required",
        "_required_for_security_risk",
        "_required_for_risky_change",
        "_must_pass",
    ):
        if check_name.endswith(suffix):
            return check_name[: -len(suffix)]
    return check_name


def evaluate_gate(
    contract: dict[str, Any],
    submission: Submission,
    code_metrics: Optional[dict[str, Any]] = None,
    artifact_scores: Optional[dict[str, Any]] = None,
) -> GateResult:
    evidence = submission.evidence or {}
    quantitative = dict(evidence.get("quantitative", {}))
    rubric = evidence.get("rubric", {})
    binary = evidence.get("binary", {})
    if code_metrics:
        quantitative.update(code_metrics)

    missing_artifacts = sorted(set(contract["input_artifacts"]) - submission.artifacts)
    threshold_failures: list[str] = []
    rubric_failures: list[str] = []
    failed_binary_checks: list[str] = []
    artifact_standard_failures: list[str] = []

    for check_name, expected in contract.get("quantitative_checks", {}).items():
        if check_name.endswith("_min"):
            key = _evidence_key(check_name, "_min")
            actual = quantitative.get(key)
            if actual is None or actual < expected:
                threshold_failures.append(f"{key} {actual} < {expected}")
        elif check_name.endswith("_max"):
            key = _evidence_key(check_name, "_max")
            actual = quantitative.get(key)
            if actual is None or actual > expected:
                threshold_failures.append(f"{key} {actual} > {expected}")

    for artifact_id, check in contract.get("artifact_standard_checks", {}).items():
        expected = check.get("score_min", 85)
        actual = None
        if artifact_scores and artifact_id in artifact_scores:
            artifact_score = artifact_scores[artifact_id]
            actual = (
                artifact_score.get("score")
                if isinstance(artifact_score, dict)
                else getattr(artifact_score, "score", None)
            )
        if actual is None or actual < expected:
            failure = f"artifact_standard:{artifact_id} {actual} < {expected}"
            artifact_standard_failures.append(failure)
            threshold_failures.append(failure)

    for check_name, expected in contract.get("rubric_checks", {}).items():
        key = _evidence_key(check_name, "_min")
        actual = rubric.get(key)
        if actual is None or actual < expected:
            rubric_failures.append(f"{key} {actual} < {expected}")

    for check_name, required in contract.get("binary_checks", {}).items():
        if not required:
            continue
        key = _binary_key(check_name)
        if binary.get(key) is not True:
            failed_binary_checks.append(key)

    if missing_artifacts or failed_binary_checks or threshold_failures:
        status = "fail"
    elif rubric_failures:
        status = "warn"
    else:
        status = "pass"

    deductions = (
        len(missing_artifacts) * 20
        + len(failed_binary_checks) * 25
        + len(threshold_failures) * 15
        + len(rubric_failures) * 10
    )
    score = max(0, 100 - deductions)
    quantitative_checks = contract.get("quantitative_checks", {})
    has_coverage_policy = any(check.startswith("coverage_") for check in quantitative_checks)
    coverage_failures = [
        failure for failure in threshold_failures if failure.startswith("coverage ")
    ]
    task_oracle_status = (code_metrics or {}).get("task_oracle_status")

    return GateResult(
        gate=contract["gate"],
        status=status,
        score=score,
        missing_artifacts=missing_artifacts,
        failed_binary_checks=failed_binary_checks,
        threshold_failures=threshold_failures,
        rubric_failures=rubric_failures,
        artifact_readiness_pass=not missing_artifacts and not artifact_standard_failures,
        coverage_policy_pass=(not coverage_failures if has_coverage_policy else None),
        task_oracle_pass=(
            task_oracle_status == "pass" if task_oracle_status in {"pass", "fail"} else None
        ),
    )
