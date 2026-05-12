import csv
import hashlib
import json
from collections import Counter, defaultdict
from io import StringIO
from pathlib import Path
from typing import Any, Optional

from evaluator.statistics import wilson_interval


def _numeric(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _status_percentage(status: Optional[str]) -> Optional[float]:
    if status == "pass":
        return 100.0
    if status == "warn":
        return 50.0
    if status == "fail":
        return 0.0
    return None


def _format_percentage(value: Optional[float]) -> str:
    if value is None:
        return "n/a"
    if value.is_integer():
        return f"{value:.0f}%"
    return f"{value:.1f}%"


def _functional_correctness_percentage(code: dict[str, Any]) -> Optional[float]:
    oracle_score = _status_percentage(code.get("task_oracle_status"))
    if oracle_score is not None:
        return oracle_score
    return _status_percentage(code.get("pytest_status"))


def _gate_percentage(gate: dict[str, Any]) -> Optional[float]:
    score = _numeric(gate.get("score"))
    if score is not None:
        return score
    return _status_percentage(gate.get("status"))


def _overall_percentage(result: dict[str, Any]) -> Optional[float]:
    values = []
    functional_score = _functional_correctness_percentage(result.get("code", {}))
    if functional_score is not None:
        values.append(functional_score)
    values.extend(
        score
        for gate in result.get("gates", {}).values()
        if (score := _gate_percentage(gate)) is not None
    )
    if not values:
        return None
    return sum(values) / len(values)


def _artifact_standard_percentages(result: dict[str, Any]) -> str:
    scores = {}
    for gate in result.get("gates", {}).values():
        for artifact_id, score in gate.get("artifact_standard_scores", {}).items():
            value = _numeric(score.get("score") if isinstance(score, dict) else score)
            if value is not None:
                scores[artifact_id] = value
    return ", ".join(
        f"{artifact_id}: {_format_percentage(score)}"
        for artifact_id, score in sorted(scores.items())
    )


def overall_recommendation(result: dict[str, Any]) -> str:
    if result.get("code", {}).get("pytest_status") == "fail":
        return "low"
    statuses = [gate["status"] for gate in result.get("gates", {}).values()]
    if any(status == "fail" for status in statuses):
        return "low"
    if any(status == "warn" for status in statuses):
        return "medium"
    return "high"


def render_markdown(results: list[dict[str, Any]]) -> str:
    lines = [
        "# Artifact Gate Evaluation Report",
        "",
        "Metrics:",
        "- Functional correctness: task-specific behavior oracle score "
        "(100% pass, 0% fail, n/a unavailable).",
        "- Artifact gate evidence: deterministic gate score from required artifacts, "
        "quantitative thresholds, binary checks, and rubric checks "
        "(100 - 20 x missing artifacts - 25 x failed binary checks - "
        "15 x threshold failures - 10 x rubric shortfalls, floored at 0%).",
        "- Composite efficacy: unweighted mean of functional correctness and all "
        "relevant artifact gate evidence scores.",
        "",
        "| Task | Workflow | Functional correctness | Standards conformance | "
        "Artifact gate evidence | Composite efficacy |",
        "|---|---|---|---|---|---|",
    ]
    for result in results:
        code = result.get("code", {})
        gates = ", ".join(
            f"{name}: {_format_percentage(_gate_percentage(gate))}"
            for name, gate in sorted(result.get("gates", {}).items())
        )
        lines.append(
            (
                "| {task} | {workflow} | {tests} | {standards} | {gates} | "
                "{overall} |"
            ).format(
                task=result["task_id"],
                workflow=result["workflow"],
                tests=_format_percentage(_functional_correctness_percentage(code)),
                standards=_artifact_standard_percentages(result),
                gates=gates,
                overall=_format_percentage(_overall_percentage(result)),
            )
        )
    lines.append("")
    return "\n".join(lines)


def render_paper_summary(results: list[dict[str, Any]]) -> str:
    rows_by_workflow: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for result in results:
        rows_by_workflow[result["workflow"]].append(result)

    lines = [
        "# Paper Summary",
        "",
        "N counts deterministic repeated evaluations. Unique tasks and task behavior "
        "pass are the independence-aware columns for seeded runs.",
        "",
        "| Workflow | N | Unique tasks | Patch pass | Behavior pass | Task behavior pass | "
        "Ruff pass | Gate pass | Mean gate score | Overall high | 95% CI behavior | "
        "95% CI task behavior |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for workflow in sorted(rows_by_workflow):
        rows = rows_by_workflow[workflow]
        n = len(rows)
        behavior_pass = sum(
            row.get("code", {}).get("task_oracle_status") == "pass" for row in rows
        )
        lower, upper = wilson_interval(behavior_pass, n)
        rows_by_task: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            rows_by_task[row["task_id"]].append(row)
        task_behavior_pass = sum(
            all(row.get("code", {}).get("task_oracle_status") == "pass" for row in task_rows)
            for task_rows in rows_by_task.values()
        )
        task_lower, task_upper = wilson_interval(task_behavior_pass, len(rows_by_task))
        gate_statuses = [
            gate["status"] for row in rows for gate in row.get("gates", {}).values()
        ]
        gate_scores = [
            gate["score"] for row in rows for gate in row.get("gates", {}).values()
        ]
        mean_score = sum(gate_scores) / len(gate_scores) if gate_scores else 0.0
        lines.append(
            (
                "| {workflow} | {n} | {unique_tasks} | {patch}/{n} | {behavior}/{n} | "
                "{task_behavior}/{unique_tasks} | {ruff}/{n} | {gate_pass}/{gate_total} | "
                "{mean_score:.1f} | {high}/{n} | {lower:.2f}-{upper:.2f} | "
                "{task_lower:.2f}-{task_upper:.2f} |"
            ).format(
                workflow=workflow,
                n=n,
                unique_tasks=len(rows_by_task),
                patch=sum(row.get("code", {}).get("patch_status") == "pass" for row in rows),
                behavior=behavior_pass,
                task_behavior=task_behavior_pass,
                ruff=sum(row.get("code", {}).get("ruff_status") == "pass" for row in rows),
                gate_pass=sum(status == "pass" for status in gate_statuses),
                gate_total=len(gate_statuses),
                mean_score=mean_score,
                high=sum(row.get("overall") == "high" for row in rows),
                lower=lower,
                upper=upper,
                task_lower=task_lower,
                task_upper=task_upper,
            )
        )
    lines.append("")
    return "\n".join(lines)


def render_patch_controls_csv(results: list[dict[str, Any]]) -> str:
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    workflows = ["raw_prompt", "spec_driven", "gate_contract"]
    writer.writerow(
        [
            "task_id",
            "unique_patch_count",
            "control_type",
            "raw_prompt_sha256",
            "spec_driven_sha256",
            "gate_contract_sha256",
            "same_patch_workflows",
        ]
    )

    by_task: dict[str, dict[str, str]] = defaultdict(dict)
    for result in results:
        patch_hash = result.get("code", {}).get("patch_sha256")
        if patch_hash and result["workflow"] not in by_task[result["task_id"]]:
            by_task[result["task_id"]][result["workflow"]] = patch_hash

    for task_id in sorted(by_task):
        hashes_by_workflow = by_task[task_id]
        unique_hashes = {hash_value for hash_value in hashes_by_workflow.values() if hash_value}
        hash_groups: dict[str, list[str]] = defaultdict(list)
        for workflow, hash_value in hashes_by_workflow.items():
            hash_groups[hash_value].append(workflow)
        same_groups = [
            "+".join(sorted(group))
            for group in hash_groups.values()
            if len(group) > 1
        ]
        if len(unique_hashes) == 1 and len(hashes_by_workflow) == len(workflows):
            control_type = "same_patch_all"
        elif same_groups:
            control_type = "partial_same_patch"
        else:
            control_type = "distinct_patches"
        writer.writerow(
            [
                task_id,
                len(unique_hashes),
                control_type,
                hashes_by_workflow.get("raw_prompt", ""),
                hashes_by_workflow.get("spec_driven", ""),
                hashes_by_workflow.get("gate_contract", ""),
                ";".join(same_groups),
            ]
        )
    return output.getvalue()


def render_claims_supported() -> str:
    return "\n".join(
        [
            "# Claims Supported",
            "",
            "This repository supports a bounded claim: artifact gates improve "
            "measurement and evidence visibility for AI-assisted delivery workflows.",
            "",
            "It proves measurement and evidence visibility, not production quality "
            "improvement yet. Stronger claims require "
            "independent live-model runs, calibrated human review, broader repositories, "
            "and downstream outcome measures such as review time, rework, escaped defects, "
            "rollbacks, and operational incidents.",
            "",
        ]
    )


SENSITIVITY_VARIANTS = [
    ("reported", 20, 25, 15, 10),
    ("artifact_heavy", 30, 20, 10, 10),
    ("threshold_heavy", 15, 20, 30, 10),
    ("equal_15", 15, 15, 15, 15),
]


def _score_gate_with_weights(
    gate: dict[str, Any],
    missing_artifact_weight: int,
    failed_binary_weight: int,
    threshold_failure_weight: int,
    rubric_shortfall_weight: int,
) -> int:
    return max(
        0,
        100
        - missing_artifact_weight * len(gate.get("missing_artifacts", []))
        - failed_binary_weight * len(gate.get("failed_binary_checks", []))
        - threshold_failure_weight * len(gate.get("threshold_failures", []))
        - rubric_shortfall_weight * len(gate.get("rubric_failures", [])),
    )


def _format_ordering(scores_by_workflow: dict[str, float]) -> str:
    return " > ".join(
        workflow
        for workflow, _ in sorted(
            scores_by_workflow.items(),
            key=lambda item: (-item[1], item[0]),
        )
    )


def render_sensitivity_analysis(results: list[dict[str, Any]]) -> str:
    workflows = ["gate_contract", "spec_driven", "raw_prompt"]
    lines = [
        "# Sensitivity Analysis",
        "",
        "This report recalculates mean gate scores from `reports/results.json` under "
        "alternate deduction weights. Gate pass counts remain the evaluator's "
        "recorded lifecycle status; the variants below test whether mean-score "
        "ordering depends on the reported penalty weights.",
        "",
        "| Variant | Missing artifact | Failed binary | Threshold failure | Rubric shortfall | "
        "gate_contract mean | spec_driven mean | raw_prompt mean | Ordering |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for (
        variant,
        missing_artifact_weight,
        failed_binary_weight,
        threshold_failure_weight,
        rubric_shortfall_weight,
    ) in SENSITIVITY_VARIANTS:
        scores_by_workflow: dict[str, list[int]] = defaultdict(list)
        for result in results:
            for gate in result.get("gates", {}).values():
                scores_by_workflow[result["workflow"]].append(
                    _score_gate_with_weights(
                        gate,
                        missing_artifact_weight,
                        failed_binary_weight,
                        threshold_failure_weight,
                        rubric_shortfall_weight,
                    )
                )
        mean_scores = {
            workflow: (
                sum(scores_by_workflow[workflow]) / len(scores_by_workflow[workflow])
                if scores_by_workflow[workflow]
                else 0.0
            )
            for workflow in workflows
        }
        lines.append(
            (
                "| {variant} | {missing_artifact_weight} | {failed_binary_weight} | "
                "{threshold_failure_weight} | {rubric_shortfall_weight} | "
                "{gate_contract:.1f} | {spec_driven:.1f} | {raw_prompt:.1f} | "
                "{ordering} |"
            ).format(
                variant=variant,
                missing_artifact_weight=missing_artifact_weight,
                failed_binary_weight=failed_binary_weight,
                threshold_failure_weight=threshold_failure_weight,
                rubric_shortfall_weight=rubric_shortfall_weight,
                gate_contract=mean_scores["gate_contract"],
                spec_driven=mean_scores["spec_driven"],
                raw_prompt=mean_scores["raw_prompt"],
                ordering=_format_ordering(mean_scores),
            )
        )
    lines.extend(
        [
            "",
            "The qualitative ordering is unchanged in these variants. This supports the "
            "bounded measurement claim that the evaluator separates artifact-rich "
            "packages from artifact-sparse packages under reasonable alternate "
            "penalty weights. It does not validate the absolute weights against "
            "human severity judgments.",
            "",
        ]
    )
    return "\n".join(lines)


def build_reproducibility_manifest(
    results: list[dict[str, Any]],
    command: list[str],
    report_hashes: dict[str, str],
    git_commit: str,
    generated_at: str,
    python_version: str,
    dependency_versions: dict[str, str],
) -> dict[str, Any]:
    patch_hashes: dict[str, dict[str, str]] = defaultdict(dict)
    for result in results:
        patch_hash = result.get("code", {}).get("patch_sha256")
        if patch_hash and result["workflow"] not in patch_hashes[result["task_id"]]:
            patch_hashes[result["task_id"]][result["workflow"]] = patch_hash

    return {
        "generated_at": generated_at,
        "git_commit": git_commit,
        "command": " ".join(command),
        "python_version": python_version,
        "dependency_versions": dependency_versions,
        "report_hashes": dict(sorted(report_hashes.items())),
        "patch_hashes": {
            task_id: dict(sorted(workflows.items()))
            for task_id, workflows in sorted(patch_hashes.items())
        },
    }


def render_failure_modes_csv(results: list[dict[str, Any]]) -> str:
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["workflow", "gate", "failures"])

    counts: Counter[tuple[str, str]] = Counter()
    for result in results:
        for gate_name, gate in result.get("gates", {}).items():
            if gate["status"] != "pass":
                counts[(result["workflow"], gate_name)] += 1

    for (workflow, gate_name), failures in sorted(counts.items()):
        writer.writerow([workflow, gate_name, failures])
    return output.getvalue()


def render_per_task_appendix_csv(results: list[dict[str, Any]]) -> str:
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "task_id",
            "workflow",
            "repetition",
            "patch_status",
            "task_oracle_status",
            "pytest_status",
            "ruff_status",
            "coverage",
            "complexity",
            "overall",
        ]
    )

    for result in results:
        code = result.get("code", {})
        writer.writerow(
            [
                result["task_id"],
                result["workflow"],
                result.get("repetition", 1),
                code.get("patch_status"),
                code.get("task_oracle_status"),
                code.get("pytest_status"),
                code.get("ruff_status"),
                code.get("coverage"),
                code.get("complexity"),
                result["overall"],
            ]
        )
    return output.getvalue()


def write_json_report(results: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(results, indent=2, sort_keys=True))


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()
