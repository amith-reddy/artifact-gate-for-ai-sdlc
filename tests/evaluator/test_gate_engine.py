from pathlib import Path

import pytest

from evaluator.artifact_loader import ArtifactLoadError, Submission, load_yaml
from evaluator.gate_engine import evaluate_gate


def submission(evidence: dict, artifacts: set[str]) -> Submission:
    return Submission(
        task_id="T02-project-membership-permissions",
        workflow="gate_contract",
        path=Path("submission"),
        metadata={"risk_areas": ["security"]},
        evidence=evidence,
        artifacts=artifacts,
        patch_file=Path("changes.patch"),
    )


def contract() -> dict:
    return {
        "gate": "requirements_to_design",
        "input_artifacts": ["requirements_spec", "traceability_map"],
        "quantitative_checks": {"requirement_coverage_min": 0.85},
        "rubric_checks": {"architectural_fit_min": 4},
        "binary_checks": {"architect_approval_required": True},
        "responsible_roles": {"approver": ["architect"]},
        "decision": {"pass": "advance", "warn": "review", "fail": "return"},
    }


def test_complete_evidence_passes_gate() -> None:
    result = evaluate_gate(
        contract(),
        submission(
            evidence={
                "quantitative": {"requirement_coverage": 0.9},
                "rubric": {"architectural_fit": 4},
                "binary": {"architect_approval": True},
            },
            artifacts={"requirements_spec", "traceability_map"},
        ),
    )

    assert result.status == "pass"
    assert result.score == 100


def test_missing_required_artifact_fails_gate() -> None:
    result = evaluate_gate(
        contract(),
        submission(
            evidence={
                "quantitative": {"requirement_coverage": 0.9},
                "rubric": {"architectural_fit": 4},
                "binary": {"architect_approval": True},
            },
            artifacts={"requirements_spec"},
        ),
    )

    assert result.status == "fail"
    assert result.missing_artifacts == ["traceability_map"]


def test_below_threshold_rubric_warns_gate() -> None:
    result = evaluate_gate(
        contract(),
        submission(
            evidence={
                "quantitative": {"requirement_coverage": 0.9},
                "rubric": {"architectural_fit": 3},
                "binary": {"architect_approval": True},
            },
            artifacts={"requirements_spec", "traceability_map"},
        ),
    )

    assert result.status == "warn"
    assert result.rubric_failures == ["architectural_fit 3 < 4"]


def test_failed_critical_binary_check_fails_gate() -> None:
    result = evaluate_gate(
        contract(),
        submission(
            evidence={
                "quantitative": {"requirement_coverage": 0.9},
                "rubric": {"architectural_fit": 4},
                "binary": {"architect_approval": False},
            },
            artifacts={"requirements_spec", "traceability_map"},
        ),
    )

    assert result.status == "fail"
    assert result.failed_binary_checks == ["architect_approval"]


def test_below_standard_artifact_fails_gate() -> None:
    result = evaluate_gate(
        {
            **contract(),
            "artifact_standard_checks": {
                "requirements_spec": {"score_min": 85},
                "traceability_map": {"score_min": 85},
            },
        },
        submission(
            evidence={
                "quantitative": {"requirement_coverage": 0.9},
                "rubric": {"architectural_fit": 4},
                "binary": {"architect_approval": True},
            },
            artifacts={"requirements_spec", "traceability_map"},
        ),
        artifact_scores={
            "requirements_spec": {"score": 70},
            "traceability_map": {"score": 100},
        },
    )

    assert result.status == "fail"
    assert result.score == 85
    assert result.threshold_failures == ["artifact_standard:requirements_spec 70 < 85"]


def test_gate_result_splits_artifact_readiness_from_coverage_policy() -> None:
    result = evaluate_gate(
        {
            "gate": "implementation_to_test",
            "input_artifacts": ["test_plan", "test_report", "implementation_notes"],
            "artifact_standard_checks": {
                "implementation_plan": {"score_min": 85},
                "verification_plan": {"score_min": 85},
                "verification_report": {"score_min": 85},
            },
            "quantitative_checks": {"coverage_min": 0.8},
            "rubric_checks": {},
            "binary_checks": {},
            "responsible_roles": {},
            "decision": {},
        },
        submission(
            evidence={"quantitative": {}},
            artifacts={"test_plan", "test_report", "implementation_notes"},
        ),
        code_metrics={"coverage": 0.2, "task_oracle_status": "pass"},
        artifact_scores={
            "implementation_plan": {"score": 100},
            "verification_plan": {"score": 100},
            "verification_report": {"score": 100},
        },
    )

    assert result.status == "fail"
    assert result.artifact_readiness_pass is True
    assert result.coverage_policy_pass is False
    assert result.task_oracle_pass is True


def test_malformed_evidence_raises_clear_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("{not-json")

    with pytest.raises(ArtifactLoadError, match="Malformed YAML-compatible JSON"):
        load_yaml(bad)
