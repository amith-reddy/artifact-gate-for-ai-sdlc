import pytest

from evaluator.cli import build_parser
from evaluator.report import (
    build_reproducibility_manifest,
    overall_recommendation,
    render_claims_supported,
    render_failure_modes_csv,
    render_markdown,
    render_paper_summary,
    render_patch_controls_csv,
    render_per_task_appendix_csv,
    render_sensitivity_analysis,
)


def test_renders_markdown_summary_table() -> None:
    markdown = render_markdown(
        [
            {
                "task_id": "T02-project-membership-permissions",
                "workflow": "gate_contract",
                "code": {
                    "coverage": 0.735,
                    "pytest_status": "pass",
                    "task_oracle_status": "pass",
                },
                "gates": {
                    "requirements_to_design": {
                        "status": "pass",
                        "score": 100,
                        "artifact_standard_scores": {
                            "prd": {"score": 100},
                            "requirements_spec": {"score": 90},
                        },
                    },
                    "implementation_to_test": {
                        "status": "warn",
                        "score": 85,
                        "artifact_standard_scores": {
                            "verification_plan": {"score": 80}
                        },
                    },
                },
                "overall": "high",
            }
        ]
    )

    assert "Functional correctness: task-specific behavior oracle score" in markdown
    assert "Artifact gate evidence: deterministic gate score" in markdown
    assert "100 - 20 x missing artifacts" in markdown
    assert "Composite efficacy: unweighted mean" in markdown
    assert (
        "| Task | Workflow | Functional correctness | Standards conformance | "
        "Artifact gate evidence | Composite efficacy |"
    ) in markdown
    assert "T02-project-membership-permissions" in markdown
    assert "| T02-project-membership-permissions | gate_contract | 100% |" in markdown
    assert "requirements_to_design: 100%" in markdown
    assert "implementation_to_test: 85%" in markdown
    assert "Standards conformance" in markdown
    assert "prd: 100%" in markdown
    assert "verification_plan: 80%" in markdown
    assert "| 95% |" in markdown


def test_renders_failed_task_oracle_as_zero_test_percent() -> None:
    markdown = render_markdown(
        [
            {
                "task_id": "T01",
                "workflow": "raw_prompt",
                "code": {"pytest_status": "pass", "task_oracle_status": "fail"},
                "gates": {},
            }
        ]
    )

    assert "| T01 | raw_prompt | 0% |  |  | 0% |" in markdown


def test_overall_recommendation_uses_code_and_gate_statuses() -> None:
    assert (
        overall_recommendation(
            {"code": {"pytest_status": "pass"}, "gates": {"g1": {"status": "pass"}}}
        )
        == "high"
    )
    assert (
        overall_recommendation(
            {"code": {"pytest_status": "pass"}, "gates": {"g1": {"status": "warn"}}}
        )
        == "medium"
    )
    assert (
        overall_recommendation(
            {"code": {"pytest_status": "fail"}, "gates": {"g1": {"status": "pass"}}}
        )
        == "low"
    )


def test_renders_paper_summary_grouped_by_workflow() -> None:
    markdown = render_paper_summary(
        [
            {
                "task_id": "T01",
                "workflow": "raw_prompt",
                "code": {
                    "patch_status": "pass",
                    "task_oracle_status": "fail",
                    "ruff_status": "pass",
                },
                "gates": {
                    "requirements": {"status": "pass", "score": 80},
                    "tests": {"status": "warn", "score": 60},
                },
                "overall": "medium",
            },
            {
                "task_id": "T02",
                "workflow": "raw_prompt",
                "code": {
                    "patch_status": "fail",
                    "task_oracle_status": "pass",
                    "ruff_status": "fail",
                },
                "gates": {"requirements": {"status": "pass", "score": 100}},
                "overall": "high",
            },
            {
                "task_id": "T01",
                "workflow": "gate_contract",
                "code": {
                    "patch_status": "pass",
                    "task_oracle_status": "pass",
                    "ruff_status": "pass",
                },
                "gates": {"requirements": {"status": "pass", "score": 90}},
                "overall": "high",
            },
        ]
    )

    assert (
        "| Workflow | N | Unique tasks | Patch pass | Behavior pass | "
        "Task behavior pass | Ruff pass | Gate pass | Mean gate score | "
        "Overall high | 95% CI behavior | 95% CI task behavior |"
    ) in markdown
    assert (
        "| gate_contract | 1 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 90.0 | "
        "1/1 | 0.21-1.00 | 0.21-1.00 |"
    ) in markdown
    assert (
        "| raw_prompt | 2 | 2 | 1/2 | 1/2 | 1/2 | 1/2 | 2/3 | 80.0 | "
        "1/2 | 0.09-0.91 | 0.09-0.91 |"
    ) in markdown
    assert "N counts deterministic repeated evaluations" in markdown


def test_renders_paper_summary_for_empty_results() -> None:
    markdown = render_paper_summary([])

    assert "# Paper Summary" in markdown
    assert (
        "| Workflow | N | Unique tasks | Patch pass | Behavior pass | "
        "Task behavior pass | Ruff pass | Gate pass | Mean gate score | "
        "Overall high | 95% CI behavior | 95% CI task behavior |"
    ) in markdown


def test_renders_paper_summary_without_gate_scores() -> None:
    markdown = render_paper_summary(
        [
            {
                "task_id": "T01",
                "workflow": "raw_prompt",
                "code": {
                    "patch_status": "pass",
                    "task_oracle_status": "pass",
                    "ruff_status": "pass",
                },
                "gates": {},
                "overall": "high",
            }
        ]
    )

    assert (
        "| raw_prompt | 1 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | 0/0 | 0.0 | "
        "1/1 | 0.21-1.00 | 0.21-1.00 |"
    ) in markdown


def test_renders_patch_control_csv_from_patch_hashes() -> None:
    csv_text = render_patch_controls_csv(
        [
            {
                "task_id": "T01",
                "workflow": "raw_prompt",
                "code": {"patch_sha256": "aaa111"},
            },
            {
                "task_id": "T01",
                "workflow": "spec_driven",
                "code": {"patch_sha256": "aaa111"},
            },
            {
                "task_id": "T01",
                "workflow": "gate_contract",
                "code": {"patch_sha256": "aaa111"},
            },
            {
                "task_id": "T02",
                "workflow": "raw_prompt",
                "code": {"patch_sha256": "bbb222"},
            },
            {
                "task_id": "T02",
                "workflow": "spec_driven",
                "code": {"patch_sha256": "ccc333"},
            },
            {
                "task_id": "T02",
                "workflow": "gate_contract",
                "code": {"patch_sha256": "ccc333"},
            },
        ]
    )

    assert csv_text.splitlines() == [
        (
            "task_id,unique_patch_count,control_type,raw_prompt_sha256,"
            "spec_driven_sha256,gate_contract_sha256,same_patch_workflows"
        ),
        "T01,1,same_patch_all,aaa111,aaa111,aaa111,gate_contract+raw_prompt+spec_driven",
        "T02,2,partial_same_patch,bbb222,ccc333,ccc333,gate_contract+spec_driven",
    ]


def test_renders_claims_supported_with_bounded_claim() -> None:
    text = render_claims_supported()

    assert "measurement and evidence visibility" in text
    assert "not production quality improvement yet" in text


def test_renders_sensitivity_analysis_from_gate_failures() -> None:
    text = render_sensitivity_analysis(
        [
            {
                "workflow": "gate_contract",
                "gates": {
                    "requirements": {
                        "missing_artifacts": [],
                        "failed_binary_checks": [],
                        "threshold_failures": [],
                        "rubric_failures": [],
                    }
                },
            },
            {
                "workflow": "spec_driven",
                "gates": {
                    "requirements": {
                        "missing_artifacts": ["design_doc"],
                        "failed_binary_checks": [],
                        "threshold_failures": ["coverage"],
                        "rubric_failures": [],
                    }
                },
            },
            {
                "workflow": "raw_prompt",
                "gates": {
                    "requirements": {
                        "missing_artifacts": ["requirements_spec", "test_plan"],
                        "failed_binary_checks": ["traceability"],
                        "threshold_failures": ["coverage"],
                        "rubric_failures": ["review_depth"],
                    }
                },
            },
        ]
    )

    assert "| reported | 20 | 25 | 15 | 10 | 100.0 | 65.0 | 10.0 |" in text
    assert "| artifact_heavy | 30 | 20 | 10 | 10 | 100.0 | 60.0 | 0.0 |" in text
    assert "human severity judgments" in text


def test_builds_reproducibility_manifest() -> None:
    manifest = build_reproducibility_manifest(
        results=[
            {
                "task_id": "T01",
                "workflow": "raw_prompt",
                "code": {"patch_sha256": "a" * 64},
            }
        ],
        command=["python3", "-m", "evaluator.cli", "run", "--all"],
        report_hashes={"paper_summary.md": "b" * 64},
        git_commit="abc123",
        generated_at="2026-05-12T00:00:00Z",
        python_version="3.12.0",
        dependency_versions={"pytest": "8.3.0"},
    )

    assert manifest["git_commit"] == "abc123"
    assert manifest["command"] == "python3 -m evaluator.cli run --all"
    assert manifest["patch_hashes"]["T01"]["raw_prompt"] == "a" * 64
    assert manifest["report_hashes"]["paper_summary.md"] == "b" * 64


def test_renders_failure_modes_csv_counts_non_pass_gates_by_workflow() -> None:
    csv_text = render_failure_modes_csv(
        [
            {
                "workflow": "raw_prompt",
                "gates": {
                    "requirements": {"status": "pass"},
                    "tests": {"status": "warn"},
                },
            },
            {
                "workflow": "raw_prompt",
                "gates": {
                    "requirements": {"status": "fail"},
                    "tests": {"status": "fail"},
                },
            },
            {
                "workflow": "gate_contract",
                "gates": {"requirements": {"status": "warn"}},
            },
        ]
    )

    assert csv_text.splitlines() == [
        "workflow,gate,failures",
        "gate_contract,requirements,1",
        "raw_prompt,requirements,1",
        "raw_prompt,tests,2",
    ]


def test_renders_per_task_appendix_csv_rows() -> None:
    csv_text = render_per_task_appendix_csv(
        [
            {
                "task_id": "T01",
                "workflow": "raw_prompt",
                "repetition": 3,
                "code": {
                    "patch_status": "pass",
                    "task_oracle_status": "fail",
                    "pytest_status": "pass",
                    "ruff_status": "pass",
                    "coverage": 87.5,
                    "complexity": 4,
                },
                "overall": "medium",
            }
        ]
    )

    assert csv_text.splitlines() == [
        (
            "task_id,workflow,repetition,patch_status,task_oracle_status,"
            "pytest_status,ruff_status,coverage,complexity,overall"
        ),
        "T01,raw_prompt,3,pass,fail,pass,pass,87.5,4,medium",
    ]


def test_repetitions_defaults_to_one() -> None:
    args = build_parser().parse_args(["run", "--all"])

    assert args.repetitions == 1


def test_repetitions_rejects_values_less_than_one() -> None:
    parser = build_parser()

    with pytest.raises(SystemExit):
        parser.parse_args(["run", "--all", "--repetitions", "0"])
