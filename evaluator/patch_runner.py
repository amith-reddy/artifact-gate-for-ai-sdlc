import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CommandResult:
    status: str
    output: str
    returncode: int = 0


def copy_baseline(baseline_dir: Path, run_dir: Path) -> None:
    if run_dir.exists():
        shutil.rmtree(run_dir)
    shutil.copytree(
        baseline_dir,
        run_dir,
        ignore=shutil.ignore_patterns(".git", ".worktrees", "__pycache__", ".pytest_cache"),
    )


def apply_patch(run_dir: Path, patch_file: Path) -> CommandResult:
    completed = subprocess.run(
        ["git", "apply", str(patch_file)],
        cwd=run_dir,
        text=True,
        capture_output=True,
        check=False,
    )
    output = completed.stdout + completed.stderr
    status = "pass" if completed.returncode == 0 else "fail"
    return CommandResult(status=status, output=output, returncode=completed.returncode)


def count_patch_changed_lines(patch_file: Path) -> int:
    changed = 0
    for line in patch_file.read_text().splitlines():
        if line.startswith(("+++", "---")):
            continue
        if line.startswith(("+", "-")):
            changed += 1
    return changed
