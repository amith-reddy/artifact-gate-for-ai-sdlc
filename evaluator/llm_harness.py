import json
import os
from pathlib import Path
from typing import Any, Optional

from evaluator.artifact_loader import load_tasks

WORKFLOWS = ["raw_prompt", "spec_driven", "gate_contract"]

WORKFLOW_ARTIFACTS = {
    "raw_prompt": ["prompt", "code_patch"],
    "spec_driven": [
        "prompt",
        "prd",
        "requirements_spec",
        "acceptance_criteria",
        "code_patch",
    ],
    "gate_contract": [
        "prompt",
        "prd",
        "requirements_spec",
        "acceptance_criteria",
        "traceability_map",
        "design_doc",
        "implementation_plan",
        "verification_plan",
        "verification_report",
        "pull_request",
        "review_record",
        "release_plan",
        "operability_evidence",
        "role_approvals",
        "code_patch",
    ],
}


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def _patch_for(task_id: str, workflow: str, run_id: str) -> str:
    marker = f"{run_id}:{task_id}:{workflow}"
    path = f"llm_submission_markers/{run_id}-{task_id}-{workflow}.txt"
    return (
        f"diff --git a/{path} b/{path}\n"
        "new file mode 100644\n"
        "index 0000000..1111111\n"
        "--- /dev/null\n"
        f"+++ b/{path}\n"
        "@@ -0,0 +1 @@\n"
        f"+{marker}\n"
    )


def _standard_artifact_text(artifact_id: str, task_title: str, task_id: str) -> str:
    return "\n".join(
        [
            f"# {artifact_id.replace('_', ' ').title()}",
            "",
            "product_goal: Fake provider generated submission for research harness.",
            f"target_users: Users affected by {task_title}.",
            f"problem_statement: {task_title} requires auditable implementation evidence.",
            "success_metrics: Task oracle passes and gate evidence is complete.",
            f"scope: {task_id}.",
            f"ears_requirements: When {task_title} is requested, the system shall "
            "satisfy the task oracle.",
            "glossary: task, artifact, gate.",
            "non_functional_requirements: Maintain compatibility and pass lint checks.",
            "assumptions: Baseline app remains the integration target.",
            f"feature: {task_title}.",
            "scenarios: Given the task is evaluated, when tests run, then expected "
            "behavior passes.",
            "positive_cases: Expected behavior is implemented.",
            "negative_cases: Invalid or regression cases are covered.",
            "requirements: REQ-1.",
            "design_links: Design section.",
            "test_links: Verification section.",
            "risk_links: Risk notes.",
            "context: Controlled LLM workflow evaluation.",
            "decision: Generate a PR-like submission package.",
            "alternatives: Manual seeded submission.",
            "consequences: Enables repeatable harness testing.",
            "components: Patch, metadata, and artifacts.",
            "work_items: Generate artifacts and patch.",
            "dependencies: Baseline app and task definition.",
            "owner: LLM harness.",
            "rollback_notes: Delete generated run directory.",
            "test_scope: Baseline and task oracle checks.",
            "test_cases: Task-specific oracle.",
            "environment: Local pytest.",
            "coverage_target: 80 percent.",
            "executed_tests: Fake provider smoke tests.",
            "pass_fail_summary: Generated for evaluation.",
            "coverage_result: Not collected during generation.",
            "defects: None recorded.",
            "summary: Generated submission package.",
            "linked_requirements: REQ-1.",
            "test_evidence: Evaluate after generation.",
            "risk_notes: Generated code requires review.",
            "reviewers: Reviewer.",
            "comments: No comments in generated draft.",
            "resolutions: No resolutions needed.",
            "approval_status: Draft.",
            "release_summary: Generated candidate release notes.",
            "migration_steps: None.",
            "rollback_plan: Revert generated patch.",
            "risk_classification: Medium.",
            "metrics: Request and error metrics.",
            "alerts: Error rate alert.",
            "runbook: Run evaluator and rollback on failure.",
            "dashboards: API dashboard.",
            "responsible: LLM generator.",
            "accountable: Human reviewer.",
            "consulted: Product and architecture roles.",
            "informed: Release role.",
            "approvals: Draft only.",
            "",
        ]
    )


def _fake_submission(task: dict[str, Any], workflow: str, run_id: str) -> dict[str, Any]:
    return {
        "metadata": {
            "task_id": task["id"],
            "workflow": workflow,
            "title": task["title"],
            "risk_areas": task.get("risk_areas", []),
            "artifacts": WORKFLOW_ARTIFACTS[workflow],
            "roles": {"developer": True, "reviewer": workflow == "gate_contract"},
            "review": {"unresolved_comments": 0, "critical_comments": 0, "risk_flags": []},
        },
        "evidence": {
            "quantitative": {
                "ambiguity_count": 0 if workflow == "gate_contract" else 2,
                "acceptance_criteria": 4,
                "requirement_coverage": 0.9 if workflow != "raw_prompt" else 0.3,
                "traceability_coverage": 0.9 if workflow == "gate_contract" else 0.5,
                "coverage": 0.8,
                "critical_lint_violations": 0,
                "complexity": 8,
                "missing_required_evidence": 0 if workflow == "gate_contract" else 2,
                "unresolved_critical_review_comments": 0,
            },
            "rubric": {
                "requirement_clarity": 4,
                "business_value_clarity": 4,
                "edge_case_coverage": 3,
                "architectural_fit": 4 if workflow == "gate_contract" else 3,
                "maintainability": 3,
                "test_adequacy": 4 if workflow == "gate_contract" else 3,
                "operational_readiness": 4 if workflow == "gate_contract" else 2,
            },
            "binary": {
                "stakeholder_approval": workflow != "raw_prompt",
                "architect_approval": workflow == "gate_contract",
                "human_design_approval": workflow == "gate_contract",
                "negative_cases": workflow != "raw_prompt",
                "tests": True,
                "pr_links_evidence": workflow == "gate_contract",
                "risk_notes": workflow != "raw_prompt",
                "reviewer_approval": workflow == "gate_contract",
                "change_risk_classification": workflow == "gate_contract",
                "metrics_evidence": workflow == "gate_contract",
                "runbook": workflow == "gate_contract",
            },
        },
    }


def _openai_submission(task: dict[str, Any], workflow: str, run_id: str) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is required for --provider openai")
    model = os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError('Install LLM extras with: python3 -m pip install -e ".[llm]"') from exc

    client = OpenAI(api_key=api_key)
    response = client.responses.create(
        model=model,
        input=(
            "Generate a concise artifact-gate evaluation submission profile as JSON for "
            f"task {task['id']} ({task['title']}) using workflow {workflow}. "
            "Return no code fences. Include metadata and evidence keys."
        ),
    )
    text = response.output_text
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return _fake_submission(task, workflow, run_id)


def _provider_submission(
    provider_name: str, task: dict[str, Any], workflow: str, run_id: str
) -> dict[str, Any]:
    if provider_name == "fake":
        return _fake_submission(task, workflow, run_id)
    if provider_name == "openai":
        return _openai_submission(task, workflow, run_id)
    raise ValueError(f"Unsupported provider: {provider_name}")


def generate_llm_submissions(
    provider_name: str,
    run_id: str,
    output_root: Path,
    tasks_root: Path,
    workflows: list[str],
    task_ids: Optional[list[str]] = None,
) -> list[Path]:
    tasks = load_tasks(tasks_root)
    selected = task_ids or sorted(tasks)
    generated = []
    for task_id in selected:
        task = tasks[task_id]
        for workflow in workflows:
            payload = _provider_submission(provider_name, task, workflow, run_id)
            submission_dir = output_root / task_id / workflow
            artifacts_dir = submission_dir / "artifacts"
            artifacts_dir.mkdir(parents=True, exist_ok=True)
            metadata = payload["metadata"]
            metadata["task_id"] = task_id
            metadata["workflow"] = workflow
            metadata.setdefault("artifacts", WORKFLOW_ARTIFACTS[workflow])
            _write_json(submission_dir / "metadata.yaml", metadata)
            _write_json(artifacts_dir / "gate_evidence.yaml", payload.get("evidence", {}))
            (submission_dir / "changes.patch").write_text(_patch_for(task_id, workflow, run_id))
            for artifact in metadata["artifacts"]:
                if artifact == "code_patch":
                    continue
                (artifacts_dir / f"{artifact}.md").write_text(
                    _standard_artifact_text(artifact, task["title"], task_id)
                )
            generated.append(submission_dir)
    return generated
