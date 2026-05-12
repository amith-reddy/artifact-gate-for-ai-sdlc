from pathlib import Path

from evaluator.artifact_loader import load_tasks

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = {"raw_prompt", "spec_driven", "gate_contract"}


def test_every_task_has_three_seeded_submissions() -> None:
    tasks = load_tasks(ROOT / "tasks")

    for task_id in tasks:
        task_dir = ROOT / "submissions" / task_id
        assert task_dir.is_dir(), task_id
        assert {path.name for path in task_dir.iterdir() if path.is_dir()} == WORKFLOWS
        for workflow in WORKFLOWS:
            submission_dir = task_dir / workflow
            assert (submission_dir / "metadata.yaml").is_file()
            assert (submission_dir / "changes.patch").is_file()
            assert (submission_dir / "artifacts").is_dir()
            assert any((submission_dir / "artifacts").iterdir())


def test_submission_patches_change_application_or_tests() -> None:
    tasks = load_tasks(ROOT / "tasks")
    allowed_prefixes = (
        "baseline_app/app/",
        "baseline_app/tests/",
        "task_oracles/",
    )

    for task_id in tasks:
        task_dir = ROOT / "submissions" / task_id
        for workflow in WORKFLOWS:
            patch_file = task_dir / workflow / "changes.patch"
            patch_text = patch_file.read_text()
            touched_paths = [
                line.removeprefix("diff --git a/").split(" b/", 1)[0]
                for line in patch_text.splitlines()
                if line.startswith("diff --git a/")
            ]

            assert touched_paths, f"{task_id}/{workflow} has an empty patch"
            assert any(
                path.startswith(allowed_prefixes) for path in touched_paths
            ), f"{task_id}/{workflow} does not change application or test code: {touched_paths}"
            assert not all(
                path.startswith("submission_markers/") for path in touched_paths
            ), f"{task_id}/{workflow} is marker-only"
