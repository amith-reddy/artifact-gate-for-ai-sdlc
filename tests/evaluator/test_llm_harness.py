from pathlib import Path

from evaluator.artifact_loader import load_submission
from evaluator.llm_harness import generate_llm_submissions

ROOT = Path(__file__).resolve().parents[2]


def test_fake_provider_generates_deterministic_submission(tmp_path: Path) -> None:
    output_root = tmp_path / "submissions_llm" / "smoke"

    generated = generate_llm_submissions(
        provider_name="fake",
        run_id="smoke",
        output_root=output_root,
        tasks_root=ROOT / "tasks",
        workflows=["raw_prompt", "spec_driven", "gate_contract"],
        task_ids=["T01-ticket-search-filtering"],
    )

    assert len(generated) == 3
    submission_dir = output_root / "T01-ticket-search-filtering" / "gate_contract"
    submission = load_submission(submission_dir)
    assert submission.workflow == "gate_contract"
    assert "requirements_spec" in submission.artifacts
    assert (submission_dir / "changes.patch").read_text().startswith("diff --git")
    assert "Fake provider generated submission" in (
        submission_dir / "artifacts" / "requirements_spec.md"
    ).read_text()
