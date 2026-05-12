import ast
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from evaluator.patch_runner import CommandResult, count_patch_changed_lines

BRANCH_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.ExceptHandler,
    ast.BoolOp,
    ast.IfExp,
)
PYTEST_DURATION_RE = re.compile(r"in \d+\.\d+s")
MEMORY_ADDRESS_RE = re.compile(r"0x[0-9a-fA-F]+")
RELATIVE_REPO_MARKER_RE = re.compile(r"(?:\.\./)+\.*<repo>/")
VOLATILE_REPO_PATH_RE = re.compile(
    r"(?:(?:\.\./)+(?:private/)?(?:var/folders|tmp)|(?:/private)?/(?:var/folders|tmp))/"
    r"[^\s:]*?/repo/"
)


def run_command(command: list[str], cwd: Path) -> CommandResult:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError as exc:
        return CommandResult(status="unavailable", output=str(exc), returncode=127)
    status = "pass" if completed.returncode == 0 else "fail"
    output = completed.stdout + completed.stderr
    if "No module named ruff" in output or "No module named coverage" in output:
        status = "unavailable"
    return CommandResult(
        status=status,
        output=output,
        returncode=completed.returncode,
    )


def stable_command_output(output: str, app_dir: Path) -> str:
    normalized = output.replace(str(app_dir), "<repo>")
    normalized = VOLATILE_REPO_PATH_RE.sub("<repo>/", normalized)
    normalized = RELATIVE_REPO_MARKER_RE.sub("<repo>/", normalized)
    normalized = PYTEST_DURATION_RE.sub("in <duration>s", normalized)
    return MEMORY_ADDRESS_RE.sub("0x<addr>", normalized)


def run_pytest(app_dir: Path) -> CommandResult:
    return run_command(["python3", "-m", "pytest", "baseline_app/tests", "-q"], app_dir)


def run_coverage(app_dir: Path) -> CommandResult:
    return run_command(
        ["python3", "-m", "coverage", "run", "-m", "pytest", "baseline_app/tests", "-q"],
        app_dir,
    )


def run_coverage_json(app_dir: Path, task_id: str) -> CommandResult:
    oracle_dir = task_oracle_path(app_dir, task_id)
    if not oracle_dir.exists():
        return CommandResult(
            status="unavailable",
            output=f"Missing task oracle directory: {oracle_dir}",
            returncode=2,
        )
    result = run_command(
        [
            "python3",
            "-m",
            "coverage",
            "run",
            "-m",
            "pytest",
            "baseline_app/tests",
            str(oracle_dir),
            "-q",
        ],
        app_dir,
    )
    if result.status != "pass":
        return result
    json_result = run_command(
        ["python3", "-m", "coverage", "json", "-o", "coverage.json", "--fail-under=0"],
        app_dir,
    )
    if json_result.status != "pass":
        return json_result
    return CommandResult(status="pass", output=(app_dir / "coverage.json").read_text())


def coverage_percent(coverage_json: str) -> float:
    data = json.loads(coverage_json)
    return round(data["totals"]["percent_covered"] / 100, 4)


def run_ruff(app_dir: Path) -> CommandResult:
    return run_command(
        ["python3", "-m", "ruff", "check", "baseline_app", "task_oracles"],
        app_dir,
    )


def task_oracle_path(app_dir: Path, task_id: str) -> Path:
    return app_dir / "task_oracles" / task_id


def run_task_oracle(app_dir: Path, task_id: str) -> CommandResult:
    oracle_dir = task_oracle_path(app_dir, task_id)
    if not oracle_dir.exists():
        return CommandResult(
            status="unavailable",
            output=f"Missing task oracle directory: {oracle_dir}",
            returncode=2,
        )
    return run_command(["python3", "-m", "pytest", str(oracle_dir), "-q"], app_dir)


def cyclomatic_complexity(source: str) -> int:
    tree = ast.parse(source)
    return 1 + sum(isinstance(node, BRANCH_NODES) for node in ast.walk(tree))


def function_complexities(source: str) -> list[int]:
    tree = ast.parse(source)
    function_nodes = (ast.FunctionDef, ast.AsyncFunctionDef)
    return [
        1 + sum(isinstance(child, BRANCH_NODES) for child in ast.walk(node))
        for node in ast.walk(tree)
        if isinstance(node, function_nodes)
    ]


def max_app_complexity(app_dir: Path) -> int:
    """Return the maximum per-function complexity across app code.

    Gate evidence should reflect the most complex unit a reviewer must reason
    about, not the sum of unrelated handlers that happen to share a module.
    """
    complexities = []
    for path in (app_dir / "baseline_app" / "app").glob("*.py"):
        complexities.extend(function_complexities(path.read_text()))
    return max(complexities, default=1)


def collect_code_metrics(app_dir: Path, patch_file: Path, task_id: str) -> dict[str, Any]:
    pytest_result = run_pytest(app_dir)
    ruff_result = run_ruff(app_dir)
    oracle_result = run_task_oracle(app_dir, task_id)
    coverage_result = run_coverage_json(app_dir, task_id)
    pytest_output = stable_command_output(pytest_result.output, app_dir)
    ruff_output = stable_command_output(ruff_result.output, app_dir)
    oracle_output = stable_command_output(oracle_result.output, app_dir)
    coverage_output = stable_command_output(coverage_result.output, app_dir)
    return {
        "pytest_status": pytest_result.status,
        "pytest_output": pytest_output[-1000:],
        "ruff_status": ruff_result.status,
        "ruff_output": ruff_output[-1000:],
        "task_oracle_status": oracle_result.status,
        "task_oracle_output": oracle_output[-1000:],
        "coverage": coverage_percent(coverage_result.output)
        if coverage_result.status == "pass"
        else None,
        "coverage_status": coverage_result.status,
        "coverage_output": coverage_output[-1000:],
        "complexity": max_app_complexity(app_dir),
        "patch_changed_lines": count_patch_changed_lines(patch_file) if patch_file.exists() else 0,
    }


def write_metrics(path: Path, metrics: dict[str, Any]) -> None:
    path.write_text(json.dumps(metrics, indent=2, sort_keys=True))
