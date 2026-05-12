from pathlib import Path

from evaluator.artifact_loader import load_gates, load_tasks

ROOT = Path(__file__).resolve().parents[2]


def test_loads_all_gate_contracts() -> None:
    gates = load_gates(ROOT / "gates")

    expected = {
        "idea_to_requirements",
        "requirements_to_design",
        "design_to_implementation",
        "implementation_to_test",
        "test_to_pr",
        "review_to_release",
        "observability_readiness",
    }
    assert set(gates) == expected
    for gate in gates.values():
        assert set(gate) >= {
            "gate",
            "input_artifacts",
            "quantitative_checks",
            "rubric_checks",
            "binary_checks",
            "responsible_roles",
            "decision",
        }


def test_loads_all_task_definitions() -> None:
    tasks = load_tasks(ROOT / "tasks")

    assert len(tasks) == 8
    assert "T02-project-membership-permissions" in tasks
    for task_id, task in tasks.items():
        assert task["id"] == task_id
        assert task["workflows"] == ["raw_prompt", "spec_driven", "gate_contract"]
        assert task["relevant_gates"]
        assert task["metric_focus"]
