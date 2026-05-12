import argparse
import json
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from importlib import metadata as package_metadata
from pathlib import Path
from typing import Any, Optional

from evaluator.artifact_loader import load_gates, load_submission, load_tasks
from evaluator.artifact_standards import (
    artifact_conformance_scores,
    cross_artifact_failures,
    load_artifact_standards,
    validate_artifact_file,
    validation_to_dict,
)
from evaluator.code_metrics import collect_code_metrics
from evaluator.gate_engine import evaluate_gate
from evaluator.llm_harness import WORKFLOWS, generate_llm_submissions
from evaluator.patch_runner import apply_patch, copy_baseline
from evaluator.report import (
    build_reproducibility_manifest,
    file_sha256,
    overall_recommendation,
    render_claims_supported,
    render_failure_modes_csv,
    render_markdown,
    render_paper_summary,
    render_patch_controls_csv,
    render_per_task_appendix_csv,
    render_sensitivity_analysis,
    write_json_report,
)

ROOT = Path(__file__).resolve().parents[1]
REPRODUCIBILITY_REPORTS = [
    "results.json",
    "sample_report.md",
    "paper_summary.md",
    "failure_modes.csv",
    "per_task_appendix.csv",
    "patch_controls.csv",
    "claims_supported.md",
    "sensitivity_analysis.md",
]


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return parsed


def dependency_versions(requirements_path: Path) -> dict[str, str]:
    versions = {}
    for line in requirements_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "-e")):
            continue
        package_name = line
        for separator in ("<", ">", "=", "~", "!"):
            package_name = package_name.split(separator, 1)[0]
        package_name = package_name.strip()
        try:
            versions[package_name] = package_metadata.version(package_name)
        except package_metadata.PackageNotFoundError:
            versions[package_name] = "not-installed"
    return dict(sorted(versions.items()))


def current_git_commit() -> str:
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else "unavailable"


def evaluate_submission(
    task: dict[str, Any],
    workflow: str,
    gates: dict[str, dict[str, Any]],
    skip_code_checks: bool,
    submissions_root: Path,
    standards_root: Path,
) -> dict[str, Any]:
    submission_dir = submissions_root / task["id"] / workflow
    submission = load_submission(submission_dir)
    standards = load_artifact_standards(standards_root)
    code = {
        "pytest_status": "skipped",
        "patch_status": "skipped",
        "patch_sha256": file_sha256(submission.patch_file)
        if submission.patch_file.exists()
        else None,
    }

    if skip_code_checks:
        code["patch_changed_lines"] = 0
    else:
        with tempfile.TemporaryDirectory() as temp:
            run_dir = Path(temp) / "repo"
            copy_baseline(ROOT, run_dir)
            patch_result = apply_patch(run_dir, submission.patch_file)
            code["patch_status"] = patch_result.status
            if patch_result.status == "pass":
                code.update(collect_code_metrics(run_dir, submission.patch_file, task["id"]))

    gate_results = {}
    for gate_name in task["relevant_gates"]:
        gate = gates[gate_name]
        artifact_scores = artifact_conformance_scores(
            submission,
            list(gate.get("artifact_standard_checks", {})),
            standards,
        )
        artifact_score_dict = {
            artifact_id: validation_to_dict(score)
            for artifact_id, score in artifact_scores.items()
        }
        result = evaluate_gate(gate, submission, code, artifact_score_dict)
        cross_failures = cross_artifact_failures(submission, gate_name)
        if cross_failures:
            result.cross_artifact_failures = cross_failures
            result.threshold_failures.extend(
                f"cross_artifact:{failure}" for failure in cross_failures
            )
            result.score = max(0, result.score - 15 * len(cross_failures))
            result.status = "fail"
            result.artifact_readiness_pass = False
        gate_results[gate_name] = {
            "status": result.status,
            "score": result.score,
            "missing_artifacts": result.missing_artifacts,
            "failed_binary_checks": result.failed_binary_checks,
            "threshold_failures": result.threshold_failures,
            "rubric_failures": result.rubric_failures,
            "cross_artifact_failures": result.cross_artifact_failures,
            "artifact_readiness_pass": result.artifact_readiness_pass,
            "coverage_policy_pass": result.coverage_policy_pass,
            "task_oracle_pass": result.task_oracle_pass,
            "artifact_standard_scores": artifact_score_dict,
        }

    result = {
        "task_id": task["id"],
        "workflow": workflow,
        "code": code,
        "gates": gate_results,
    }
    result["overall"] = overall_recommendation(result)
    return result


def run(args: argparse.Namespace) -> int:
    tasks = load_tasks(ROOT / "tasks")
    gates = load_gates(ROOT / "gates")
    selected = [args.task] if args.task else sorted(tasks)
    submissions_root = Path(args.submissions_root)
    if not submissions_root.is_absolute():
        submissions_root = ROOT / submissions_root
    report_dir = Path(args.report_dir)
    if not report_dir.is_absolute():
        report_dir = ROOT / report_dir
    results = []
    for task_id in selected:
        for workflow in tasks[task_id]["workflows"]:
            for repetition in range(args.repetitions):
                result = evaluate_submission(
                    tasks[task_id],
                    workflow,
                    gates,
                    args.skip_code_checks,
                    submissions_root,
                    ROOT / "artifact_standards",
                )
                result["repetition"] = repetition + 1
                results.append(result)

    reports = report_dir
    reports.mkdir(parents=True, exist_ok=True)
    write_json_report(results, reports / "results.json")
    (reports / "sample_report.md").write_text(render_markdown(results))
    (reports / "paper_summary.md").write_text(render_paper_summary(results))
    (reports / "failure_modes.csv").write_text(render_failure_modes_csv(results))
    (reports / "per_task_appendix.csv").write_text(render_per_task_appendix_csv(results))
    (reports / "patch_controls.csv").write_text(render_patch_controls_csv(results))
    (reports / "claims_supported.md").write_text(render_claims_supported())
    (reports / "sensitivity_analysis.md").write_text(render_sensitivity_analysis(results))
    report_hashes = {
        report_name: file_sha256(reports / report_name)
        for report_name in REPRODUCIBILITY_REPORTS
        if (reports / report_name).exists()
    }
    manifest = build_reproducibility_manifest(
        results=results,
        command=getattr(args, "invocation", None)
        or [sys.executable, "-m", "evaluator.cli", "run"],
        report_hashes=report_hashes,
        git_commit=current_git_commit(),
        generated_at=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        python_version=sys.version.split()[0],
        dependency_versions=dependency_versions(ROOT / "requirements-dev.txt"),
    )
    (reports / "reproducibility_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )
    print(json.dumps({"results": len(results), "report": str(reports / "sample_report.md")}))
    return 0


def validate_artifacts(args: argparse.Namespace) -> int:
    standards_root = ROOT / "artifact_standards"
    standards = load_artifact_standards(standards_root)
    validations = []
    if args.all:
        for artifact_id in sorted(standards):
            validations.append(
                validate_artifact_file(
                    artifact_id,
                    standards_root / "examples" / "positive" / f"{artifact_id}.yaml",
                    standards,
                )
            )
    else:
        submission_path = Path(args.submission)
        if not submission_path.is_absolute():
            submission_path = ROOT / submission_path
        submission = load_submission(submission_path)
        validations = list(
            artifact_conformance_scores(
                submission,
                sorted(standards),
                standards,
            ).values()
        )
    failing = [validation for validation in validations if validation.score < 85]
    print(
        json.dumps(
            {
                "validated": len(validations),
                "failed": len(failing),
                "failures": [validation_to_dict(validation) for validation in failing],
            },
            sort_keys=True,
        )
    )
    return 1 if failing else 0


def generate_llm(args: argparse.Namespace) -> int:
    output_root = (
        Path(args.output_root) if args.output_root else ROOT / "submissions_llm" / args.run_id
    )
    if not output_root.is_absolute():
        output_root = ROOT / output_root
    task_ids = [args.task] if args.task else None
    generated = generate_llm_submissions(
        provider_name=args.provider,
        run_id=args.run_id,
        output_root=output_root,
        tasks_root=ROOT / "tasks",
        workflows=WORKFLOWS,
        task_ids=task_ids,
    )
    print(json.dumps({"generated": len(generated), "output_root": str(output_root)}))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m evaluator.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("--all", action="store_true")
    run_parser.add_argument("--task")
    run_parser.add_argument("--repetitions", type=positive_int, default=1)
    run_parser.add_argument("--skip-code-checks", action="store_true")
    run_parser.add_argument("--submissions-root", default="submissions")
    run_parser.add_argument("--report-dir", default="reports")
    run_parser.set_defaults(func=run)

    validate_parser = subparsers.add_parser("validate-artifacts")
    validate_group = validate_parser.add_mutually_exclusive_group(required=True)
    validate_group.add_argument("--all", action="store_true")
    validate_group.add_argument("--submission")
    validate_parser.set_defaults(func=validate_artifacts)

    llm_parser = subparsers.add_parser("generate-llm-submissions")
    llm_parser.add_argument("--provider", choices=["fake", "openai"], required=True)
    llm_parser.add_argument("--run-id", required=True)
    llm_parser.add_argument("--task")
    llm_parser.add_argument("--output-root")
    llm_parser.set_defaults(func=generate_llm)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.invocation = ["python3", "-m", "evaluator.cli", *(argv or sys.argv[1:])]
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
