from pathlib import Path

from evaluator import code_metrics
from evaluator.code_metrics import (
    cyclomatic_complexity,
    max_app_complexity,
    run_coverage_json,
    run_ruff,
    stable_command_output,
    task_oracle_path,
)
from evaluator.patch_runner import CommandResult

ROOT = Path(__file__).resolve().parents[2]


def test_task_oracle_path_points_to_task_behavior_tests() -> None:
    assert task_oracle_path(ROOT, "T01-ticket-search-filtering") == (
        ROOT / "task_oracles" / "T01-ticket-search-filtering"
    )


def test_task_oracle_path_rejects_unknown_task() -> None:
    missing = task_oracle_path(ROOT, "T99-missing")
    assert missing == ROOT / "task_oracles" / "T99-missing"


def test_cyclomatic_complexity_counts_branches() -> None:
    source = """
def example(value):
    if value > 10:
        return "high"
    if value > 5:
        return "medium"
    return "low"
"""
    assert cyclomatic_complexity(source) == 3


def test_max_app_complexity_uses_max_function_not_module_total(tmp_path: Path) -> None:
    app_package = tmp_path / "baseline_app" / "app"
    app_package.mkdir(parents=True)
    (app_package / "handlers.py").write_text(
        """
def first(value):
    if value:
        return 1
    return 0


def second(value):
    if value:
        return 2
    return 0
"""
    )

    assert max_app_complexity(tmp_path) == 2


def test_run_coverage_json_rejects_missing_task_oracle(tmp_path: Path) -> None:
    result = run_coverage_json(tmp_path, "T99-missing")

    assert result.status == "unavailable"
    assert result.output == (
        f"Missing task oracle directory: {tmp_path / 'task_oracles' / 'T99-missing'}"
    )
    assert result.returncode == 2


def test_run_coverage_json_does_not_read_stale_json_on_json_failure(
    tmp_path: Path, monkeypatch
) -> None:
    oracle_dir = tmp_path / "task_oracles" / "T01-example"
    oracle_dir.mkdir(parents=True)
    (tmp_path / "coverage.json").write_text('{"totals": {"percent_covered": 100}}')
    results = [
        CommandResult(status="pass", output="tests passed"),
        CommandResult(status="fail", output="coverage failure", returncode=2),
    ]

    def fake_run_command(command: list[str], cwd: Path) -> CommandResult:
        return results.pop(0)

    monkeypatch.setattr(code_metrics, "run_command", fake_run_command)

    result = run_coverage_json(tmp_path, "T01-example")

    assert result.status == "fail"
    assert result.output == "coverage failure"
    assert result.returncode == 2


def test_run_coverage_json_ignores_report_fail_under(tmp_path: Path, monkeypatch) -> None:
    oracle_dir = tmp_path / "task_oracles" / "T01-example"
    oracle_dir.mkdir(parents=True)
    (tmp_path / "coverage.json").write_text('{"totals": {"percent_covered": 32.14}}')
    commands = []

    def fake_run_command(command: list[str], cwd: Path) -> CommandResult:
        commands.append(command)
        return CommandResult(status="pass", output="ok")

    monkeypatch.setattr(code_metrics, "run_command", fake_run_command)

    result = run_coverage_json(tmp_path, "T01-example")

    assert result.status == "pass"
    assert commands[1] == [
        "python3",
        "-m",
        "coverage",
        "json",
        "-o",
        "coverage.json",
        "--fail-under=0",
    ]


def test_run_ruff_scopes_to_evaluated_code_paths(tmp_path: Path, monkeypatch) -> None:
    commands = []

    def fake_run_command(command: list[str], cwd: Path) -> CommandResult:
        commands.append(command)
        return CommandResult(status="pass", output="ok")

    monkeypatch.setattr(code_metrics, "run_command", fake_run_command)

    result = run_ruff(tmp_path)

    assert result.status == "pass"
    assert commands == [
        [
            "python3",
            "-m",
            "ruff",
            "check",
            "baseline_app",
            "task_oracles",
        ]
    ]


def test_stable_command_output_removes_runtime_and_temp_paths(tmp_path: Path) -> None:
    app_dir = tmp_path / "repo"
    app_dir.mkdir()
    first = (
        f"{app_dir}/task_oracles/T01/test_behavior.py:17: AssertionError\n"
        "FAILED ../../../../private/var/folders/8j/example/T/tmpabc/repo/"
        "task_oracles/T01/test_behavior.py::test_case\n"
        "E        +  where False = <function search at 0x1013009d0>(...)\n"
        "6 passed in 0.35s\n"
    )
    second = (
        f"{app_dir}/task_oracles/T01/test_behavior.py:17: AssertionError\n"
        "FAILED ../../../../private/var/folders/8j/example/T/tmpxyz/repo/"
        "task_oracles/T01/test_behavior.py::test_case\n"
        "E        +  where False = <function search at 0x104c349d0>(...)\n"
        "6 passed in 0.91s\n"
    )

    assert stable_command_output(first, app_dir) == stable_command_output(second, app_dir)
    assert "tmpabc" not in stable_command_output(first, app_dir)
    assert "0.35s" not in stable_command_output(first, app_dir)
    assert "0x1013009d0" not in stable_command_output(first, app_dir)
    assert "<repo>/task_oracles/T01/test_behavior.py" in stable_command_output(first, app_dir)
