from pathlib import Path

from evaluator.patch_runner import apply_patch, copy_baseline, count_patch_changed_lines


def test_copies_baseline_directory(tmp_path: Path) -> None:
    baseline = tmp_path / "baseline"
    baseline.mkdir()
    (baseline / "app.py").write_text("value = 1\n")
    run_dir = tmp_path / "run"

    copy_baseline(baseline, run_dir)

    assert (run_dir / "app.py").read_text() == "value = 1\n"


def test_applies_valid_patch(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "app.py").write_text("value = 1\n")
    patch = tmp_path / "change.patch"
    patch.write_text(
        "diff --git a/app.py b/app.py\n"
        "--- a/app.py\n"
        "+++ b/app.py\n"
        "@@ -1 +1 @@\n"
        "-value = 1\n"
        "+value = 2\n"
    )

    result = apply_patch(run_dir, patch)

    assert result.status == "pass"
    assert (run_dir / "app.py").read_text() == "value = 2\n"


def test_reports_rejected_patch(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "app.py").write_text("different = 1\n")
    patch = tmp_path / "change.patch"
    patch.write_text(
        "diff --git a/app.py b/app.py\n"
        "--- a/app.py\n"
        "+++ b/app.py\n"
        "@@ -1 +1 @@\n"
        "-value = 1\n"
        "+value = 2\n"
    )

    result = apply_patch(run_dir, patch)

    assert result.status == "fail"
    assert "patch" in result.output.lower()


def test_counts_changed_patch_lines(tmp_path: Path) -> None:
    patch = tmp_path / "change.patch"
    patch.write_text(
        "diff --git a/app.py b/app.py\n"
        "--- a/app.py\n"
        "+++ b/app.py\n"
        "@@ -1 +1,2 @@\n"
        "-value = 1\n"
        "+value = 2\n"
        "+name = 'demo'\n"
    )

    assert count_patch_changed_lines(patch) == 3
