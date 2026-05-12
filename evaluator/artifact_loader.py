import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ArtifactLoadError(ValueError):
    pass


@dataclass
class Submission:
    task_id: str
    workflow: str
    path: Path
    metadata: dict[str, Any]
    evidence: dict[str, Any]
    artifacts: set[str]
    patch_file: Path


def load_yaml(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise ArtifactLoadError(f"Malformed YAML-compatible JSON in {path}: {exc}") from exc


def load_gates(root: Path) -> dict[str, dict[str, Any]]:
    gates: dict[str, dict[str, Any]] = {}
    for path in sorted(root.glob("*.yaml")):
        if path.name == "schema.yaml":
            continue
        data = load_yaml(path)
        gates[data["gate"]] = data
    return gates


def load_tasks(root: Path) -> dict[str, dict[str, Any]]:
    tasks: dict[str, dict[str, Any]] = {}
    for path in sorted(root.glob("T*.yaml")):
        data = load_yaml(path)
        tasks[data["id"]] = data
    return tasks


def load_submission(submission_dir: Path) -> Submission:
    metadata_path = submission_dir / "metadata.yaml"
    evidence_path = submission_dir / "artifacts" / "gate_evidence.yaml"
    if not metadata_path.exists():
        raise ArtifactLoadError(f"Missing metadata: {metadata_path}")
    metadata = load_yaml(metadata_path)
    evidence = load_yaml(evidence_path) if evidence_path.exists() else {}
    artifacts = set(metadata.get("artifacts", []))
    return Submission(
        task_id=metadata["task_id"],
        workflow=metadata["workflow"],
        path=submission_dir,
        metadata=metadata,
        evidence=evidence,
        artifacts=artifacts,
        patch_file=submission_dir / "changes.patch",
    )
