"""Run the reproducible paper evaluation from a fresh checkout.

This script is intentionally dependency-free so reviewers can run it with the
system Python on macOS, Linux, or Windows.
"""

from __future__ import annotations

import os
import subprocess
import venv
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
VENV_DIR = ROOT_DIR / ".venv"


def venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def run(command: list[str]) -> None:
    print(f"\n$ {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=ROOT_DIR, check=True)


def main() -> int:
    if not VENV_DIR.exists():
        print(f"Creating virtual environment: {VENV_DIR}")
        venv.create(VENV_DIR, with_pip=True)

    python = venv_python()
    run([str(python), "-m", "pip", "install", "-r", "requirements-dev.txt"])
    run([str(python), "-m", "pytest", "-q"])
    run([str(python), "-m", "evaluator.cli", "run", "--all", "--repetitions", "5"])
    run([str(python), "-m", "evaluator.cli", "validate-artifacts", "--all"])

    print(
        """
Paper evaluation complete.

Primary results:
- reports/paper_summary.md
- reports/sample_report.md
- reports/results.json

Appendix data:
- reports/failure_modes.csv
- reports/per_task_appendix.csv
- reports/patch_controls.csv
- reports/claims_supported.md
- reports/sensitivity_analysis.md
- reports/reproducibility_manifest.json
""".strip()
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
