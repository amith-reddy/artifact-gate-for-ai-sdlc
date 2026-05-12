from pathlib import Path

from evaluator.artifact_loader import Submission
from evaluator.artifact_standards import (
    CANONICAL_ARTIFACTS,
    artifact_conformance_scores,
    cross_artifact_failures,
    load_artifact_standards,
    validate_artifact_file,
)

ROOT = Path(__file__).resolve().parents[2]


def test_loads_canonical_standards() -> None:
    standards = load_artifact_standards(ROOT / "artifact_standards")

    assert set(standards) == set(CANONICAL_ARTIFACTS)
    assert standards["prd"].standard == "Product Requirements Document"
    assert "problem_statement" in standards["prd"].required_fields
    assert standards["requirements_spec"].standard == "EARS"
    assert "ears_requirements" in standards["requirements_spec"].required_fields


def test_loads_standards_from_yaml_source(tmp_path: Path) -> None:
    (tmp_path / "standards.yaml").write_text(
        "artifacts:\n"
        "  prd:\n"
        "    standard: Source Of Truth PRD\n"
        "    description: Loaded from YAML.\n"
        "    required_fields: [source_field]\n"
    )

    standards = load_artifact_standards(tmp_path)

    assert list(standards) == ["prd"]
    assert standards["prd"].standard == "Source Of Truth PRD"
    assert standards["prd"].description == "Loaded from YAML."
    assert standards["prd"].required_fields == ["source_field"]


def test_positive_and_negative_examples_validate() -> None:
    standards = load_artifact_standards(ROOT / "artifact_standards")

    for artifact_id in standards:
        valid = validate_artifact_file(
            artifact_id,
            ROOT / "artifact_standards" / "examples" / "positive" / f"{artifact_id}.yaml",
            standards,
        )
        invalid = validate_artifact_file(
            artifact_id,
            ROOT / "artifact_standards" / "examples" / "negative" / f"{artifact_id}.yaml",
            standards,
        )

        assert valid.score == 100
        assert valid.missing_fields == []
        assert invalid.score < 85
        assert invalid.missing_fields


def test_legacy_artifacts_resolve_to_canonical_scores(tmp_path: Path) -> None:
    standards = load_artifact_standards(ROOT / "artifact_standards")
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    (artifacts / "idea_brief.md").write_text(
        "product_goal: Improve ticket search\n"
        "target_users: Support agents\n"
        "problem_statement: Search is slow\n"
        "success_metrics: Faster ticket lookup\n"
        "scope: API filtering\n"
    )
    (artifacts / "requirements_spec.md").write_text(
        "ears_requirements:\n"
        "- When a search query is provided, the system shall filter tickets by title.\n"
        "glossary: ticket, query\n"
        "non_functional_requirements: Backward compatible API\n"
        "assumptions: Existing tickets remain unchanged\n"
    )
    submission = Submission(
        task_id="T01",
        workflow="gate_contract",
        path=tmp_path,
        metadata={"artifacts": ["idea_brief", "requirements_spec"]},
        evidence={},
        artifacts={"idea_brief", "requirements_spec"},
        patch_file=tmp_path / "changes.patch",
    )

    scores = artifact_conformance_scores(submission, ["prd", "requirements_spec"], standards)

    assert scores["prd"].score == 100
    assert scores["prd"].source_artifact == "idea_brief"
    assert scores["requirements_spec"].score == 100


def test_cross_artifact_checks_require_requirement_ids_in_trace_tests_and_pr(
    tmp_path: Path,
) -> None:
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    (artifacts / "requirements_spec.md").write_text("requirements: REQ-7\n")
    (artifacts / "traceability_map.md").write_text("requirements: REQ-7\n")
    (artifacts / "test_report.md").write_text("executed_tests: task oracle\n")
    (artifacts / "pr_description.md").write_text("linked_requirements: REQ-7\n")
    submission = Submission(
        task_id="T01",
        workflow="gate_contract",
        path=tmp_path,
        metadata={"artifacts": []},
        evidence={},
        artifacts={
            "requirements_spec",
            "traceability_map",
            "test_report",
            "pr_description",
        },
        patch_file=tmp_path / "changes.patch",
    )

    failures = cross_artifact_failures(submission, "test_to_pr")

    assert failures == ["requirement_id:REQ-7 missing from test_report"]


def test_cross_artifact_checks_require_release_and_observability_evidence(
    tmp_path: Path,
) -> None:
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    submission = Submission(
        task_id="T08",
        workflow="raw_prompt",
        path=tmp_path,
        metadata={"risk_areas": ["release", "observability"]},
        evidence={},
        artifacts={"release_notes", "metrics_plan"},
        patch_file=tmp_path / "changes.patch",
    )

    assert cross_artifact_failures(submission, "review_to_release") == [
        "release_risk:rollback_plan missing"
    ]
    assert cross_artifact_failures(submission, "observability_readiness") == [
        "observability_risk:alert_notes missing",
        "observability_risk:runbook_notes missing",
    ]
