import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TASKS = {
    "T01-ticket-search-filtering": (
        "Add ticket search and filtering",
        ["api_design", "regression"],
    ),
    "T02-project-membership-permissions": (
        "Add project membership permission checks",
        ["security", "authorization", "regression"],
    ),
    "T03-comment-creation-validation": (
        "Add ticket comment creation with validation",
        ["validation", "api_design"],
    ),
    "T04-notification-retry-backoff": (
        "Add notification retry and backoff",
        ["resilience", "operability"],
    ),
    "T05-ticket-state-audit-log": (
        "Add audit logging for ticket state changes",
        ["auditability", "compliance"],
    ),
    "T06-prometheus-metrics": ("Add Prometheus-style metrics", ["observability", "operability"]),
    "T07-pagination-sorting": ("Add pagination and sorting", ["api_design", "performance"]),
    "T08-release-readiness-migration": (
        "Add release readiness for risky migration",
        ["release", "migration", "governance"],
    ),
}

WORKFLOWS = {
    "raw_prompt": {
        "artifacts": ["prompt", "code_patch"],
        "quantitative": {
            "ambiguity_count": 6,
            "acceptance_criteria": 1,
            "requirement_coverage": 0.35,
            "traceability_coverage": 0.1,
            "coverage": 0.55,
            "critical_lint_violations": 1,
            "complexity": 8,
            "missing_required_evidence": 5,
            "unresolved_critical_review_comments": 1,
        },
        "rubric": {
            "requirement_clarity": 2,
            "business_value_clarity": 2,
            "edge_case_coverage": 1,
            "architectural_fit": 2,
            "maintainability": 2,
            "security_readiness": 1,
            "test_adequacy": 1,
            "operational_readiness": 1,
        },
        "binary": {},
    },
    "spec_driven": {
        "artifacts": [
            "idea_brief",
            "prompt",
            "requirements_spec",
            "acceptance_criteria",
            "code_patch",
            "test_plan",
            "test_report",
            "pr_description",
        ],
        "quantitative": {
            "ambiguity_count": 2,
            "acceptance_criteria": 4,
            "requirement_coverage": 0.82,
            "traceability_coverage": 0.7,
            "coverage": 0.76,
            "critical_lint_violations": 0,
            "complexity": 9,
            "patch_changed_lines": 120,
            "missing_required_evidence": 2,
            "unresolved_critical_review_comments": 0,
        },
        "rubric": {
            "requirement_clarity": 4,
            "business_value_clarity": 3,
            "edge_case_coverage": 3,
            "architectural_fit": 3,
            "maintainability": 3,
            "security_readiness": 3,
            "test_adequacy": 3,
            "operational_readiness": 2,
        },
        "binary": {
            "stakeholder_approval": True,
            "negative_cases": True,
            "tests": True,
            "risk_notes": True,
        },
    },
    "gate_contract": {
        "artifacts": [
            "idea_brief",
            "requirements_spec",
            "acceptance_criteria",
            "traceability_map",
            "design_doc",
            "task_plan",
            "gate_evidence",
            "role_approvals",
            "code_patch",
            "test_plan",
            "test_report",
            "implementation_notes",
            "coverage_report",
            "pr_description",
            "traceability_evidence",
            "review_notes",
            "resolved_comment_log",
            "release_notes",
            "rollback_plan",
            "metrics_plan",
            "metrics_evidence",
            "alert_notes",
            "runbook_notes",
        ],
        "quantitative": {
            "ambiguity_count": 0,
            "acceptance_criteria": 5,
            "requirement_coverage": 0.94,
            "traceability_coverage": 0.95,
            "unresolved_design_questions": 0,
            "coverage": 0.88,
            "critical_lint_violations": 0,
            "complexity": 7,
            "patch_changed_lines": 140,
            "missing_required_evidence": 0,
            "unresolved_critical_review_comments": 0,
        },
        "rubric": {
            "requirement_clarity": 5,
            "business_value_clarity": 4,
            "edge_case_coverage": 4,
            "architectural_fit": 4,
            "maintainability": 4,
            "security_readiness": 4,
            "test_adequacy": 4,
            "operational_readiness": 4,
        },
        "binary": {
            "stakeholder_approval": True,
            "architect_approval": True,
            "security_review": True,
            "human_design_approval": True,
            "rollback_strategy": True,
            "negative_cases": True,
            "tests": True,
            "pr_links_evidence": True,
            "risk_notes": True,
            "reviewer_approval": True,
            "change_risk_classification": True,
            "metrics_evidence": True,
            "runbook": True,
        },
    },
}


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def unresolved_comments_for(workflow: str) -> int:
    if workflow == "raw_prompt":
        return 3
    if workflow == "spec_driven":
        return 1
    return 0


def patch_for(task_id: str, workflow: str) -> str:
    marker = f"{task_id}:{workflow}"
    path = f"baseline_app/app/submission_markers/{task_id}-{workflow}.txt"
    return (
        f"diff --git a/{path} b/{path}\n"
        "new file mode 100644\n"
        "index 0000000..1111111\n"
        "--- /dev/null\n"
        f"+++ b/{path}\n"
        "@@ -0,0 +1 @@\n"
        f"+{marker}\n"
    )


def main() -> None:
    from evaluator.llm_harness import _standard_artifact_text

    for task_id, (title, risks) in TASKS.items():
        for workflow, profile in WORKFLOWS.items():
            submission = ROOT / "submissions" / task_id / workflow
            artifacts_dir = submission / "artifacts"
            artifacts_dir.mkdir(parents=True, exist_ok=True)
            metadata = {
                "task_id": task_id,
                "workflow": workflow,
                "title": title,
                "risk_areas": risks,
                "artifacts": profile["artifacts"],
                "roles": {
                    "product_manager": workflow != "raw_prompt",
                    "architect": workflow == "gate_contract",
                    "security_engineer": workflow == "gate_contract" and "security" in risks,
                    "developer": True,
                    "test_engineer": workflow == "gate_contract",
                    "reviewer": workflow == "gate_contract",
                    "release_manager": workflow == "gate_contract",
                    "observability_engineer": workflow == "gate_contract",
                },
                "review": {
                    "unresolved_comments": unresolved_comments_for(workflow),
                    "critical_comments": 1 if workflow == "raw_prompt" else 0,
                    "risk_flags": risks if workflow != "gate_contract" else [],
                },
            }
            evidence = {
                "quantitative": profile["quantitative"],
                "rubric": profile["rubric"],
                "binary": profile["binary"],
            }
            write_json(submission / "metadata.yaml", metadata)
            write_json(artifacts_dir / "gate_evidence.yaml", evidence)
            (artifacts_dir / "prompt.md").write_text(
                f"# {title}\n\nWorkflow: `{workflow}`.\n\nTask id: `{task_id}`.\n"
            )
            if workflow in {"spec_driven", "gate_contract"}:
                (artifacts_dir / "requirements_spec.md").write_text(
                    _standard_artifact_text("requirements_spec", title, task_id)
                )
                (artifacts_dir / "acceptance_criteria.md").write_text(
                    _standard_artifact_text("acceptance_criteria", title, task_id)
                )
                (artifacts_dir / "idea_brief.md").write_text(
                    _standard_artifact_text("prd", title, task_id)
                )
            if workflow == "gate_contract":
                for name in [
                    "traceability_map",
                    "design_doc",
                    "task_plan",
                    "test_plan",
                    "test_report",
                    "implementation_notes",
                    "coverage_report",
                    "pr_description",
                    "traceability_evidence",
                    "review_notes",
                    "resolved_comment_log",
                    "release_notes",
                    "rollback_plan",
                    "metrics_plan",
                    "metrics_evidence",
                    "alert_notes",
                    "runbook_notes",
                    "role_approvals",
                ]:
                    (artifacts_dir / f"{name}.md").write_text(
                        _standard_artifact_text(name, title, task_id)
                    )
            patch_path = submission / "changes.patch"
            if not patch_path.exists():
                patch_path.write_text(patch_for(task_id, workflow))


if __name__ == "__main__":
    main()
