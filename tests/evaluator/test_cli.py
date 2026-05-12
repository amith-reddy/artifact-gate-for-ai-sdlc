from pathlib import Path

from evaluator.cli import build_parser, main

ROOT = Path(__file__).resolve().parents[2]


def test_run_parser_accepts_submissions_root_and_report_dir() -> None:
    args = build_parser().parse_args(
        [
            "run",
            "--all",
            "--submissions-root",
            "submissions_llm/smoke",
            "--report-dir",
            "reports/llm_smoke",
        ]
    )

    assert args.submissions_root == "submissions_llm/smoke"
    assert args.report_dir == "reports/llm_smoke"


def test_run_cli_writes_credibility_reports(tmp_path: Path, capsys) -> None:
    report_dir = tmp_path / "reports"

    code = main(
        [
            "run",
            "--task",
            "T01-ticket-search-filtering",
            "--skip-code-checks",
            "--report-dir",
            str(report_dir),
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert '"results": 3' in output
    assert (report_dir / "claims_supported.md").exists()
    assert (report_dir / "patch_controls.csv").exists()
    assert (report_dir / "reproducibility_manifest.json").exists()
    assert (report_dir / "sensitivity_analysis.md").exists()


def test_validate_artifacts_cli_all_passes(capsys) -> None:
    code = main(["validate-artifacts", "--all"])

    output = capsys.readouterr().out
    assert code == 0
    assert "validated" in output


def test_generate_fake_llm_cli_creates_submission(tmp_path: Path, capsys) -> None:
    output_root = tmp_path / "llm" / "smoke"

    code = main(
        [
            "generate-llm-submissions",
            "--provider",
            "fake",
            "--run-id",
            "smoke",
            "--task",
            "T01-ticket-search-filtering",
            "--output-root",
            str(output_root),
        ]
    )

    output = capsys.readouterr().out
    assert code == 0
    assert '"generated": 3' in output
    assert (output_root / "T01-ticket-search-filtering" / "raw_prompt" / "metadata.yaml").exists()
