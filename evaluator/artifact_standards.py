import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import yaml

CANONICAL_ARTIFACTS = [
    "prd",
    "requirements_spec",
    "acceptance_criteria",
    "traceability_map",
    "design_doc",
    "implementation_plan",
    "verification_plan",
    "verification_report",
    "pull_request",
    "review_record",
    "release_plan",
    "operability_evidence",
    "role_approvals",
]

ARTIFACT_ALIASES = {
    "prd": ["prd", "idea_brief"],
    "requirements_spec": ["requirements_spec"],
    "acceptance_criteria": ["acceptance_criteria"],
    "traceability_map": ["traceability_map"],
    "design_doc": ["design_doc"],
    "implementation_plan": ["implementation_plan", "task_plan", "implementation_notes"],
    "verification_plan": ["verification_plan", "test_plan"],
    "verification_report": ["verification_report", "test_report", "coverage_report"],
    "pull_request": ["pull_request", "pr_description", "traceability_evidence"],
    "review_record": ["review_record", "review_notes", "resolved_comment_log"],
    "release_plan": ["release_plan", "release_notes", "rollback_plan"],
    "operability_evidence": [
        "operability_evidence",
        "metrics_plan",
        "metrics_evidence",
        "alert_notes",
        "runbook_notes",
    ],
    "role_approvals": ["role_approvals"],
}

REQUIREMENT_ID_RE = re.compile(r"\bREQ-[A-Za-z0-9_.-]+\b")

@dataclass(frozen=True)
class ArtifactStandard:
    artifact_id: str
    standard: str
    required_fields: list[str]
    description: str


@dataclass(frozen=True)
class ArtifactValidation:
    artifact_id: str
    source_artifact: Optional[str]
    score: int
    missing_fields: list[str]
    path: Optional[Path]


def _read_artifact(path: Path) -> dict[str, Any]:
    text = path.read_text() if path.exists() else ""
    parsed: dict[str, Any] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        if key:
            parsed[key] = value.strip() or True
    return parsed


def load_artifact_standards(root: Path) -> dict[str, ArtifactStandard]:
    standards_path = root / "standards.yaml"
    data = yaml.safe_load(standards_path.read_text())
    artifact_specs = data.get("artifacts") if isinstance(data, dict) else None
    if not isinstance(artifact_specs, dict):
        raise ValueError(f"Missing artifact standards in {standards_path}")

    standards = {}
    for artifact_id, spec in artifact_specs.items():
        if not isinstance(spec, dict):
            raise ValueError(f"Invalid standard for artifact {artifact_id!r} in {standards_path}")
        required_fields = spec.get("required_fields")
        if not isinstance(required_fields, list) or not all(
            isinstance(field, str) for field in required_fields
        ):
            raise ValueError(
                f"Invalid required_fields for artifact {artifact_id!r} in {standards_path}"
            )
        standards[artifact_id] = ArtifactStandard(
            artifact_id=artifact_id,
            standard=spec["standard"],
            required_fields=required_fields,
            description=spec.get("description", ""),
        )
    return standards


def validate_artifact_file(
    artifact_id: str,
    path: Path,
    standards: dict[str, ArtifactStandard],
    source_artifact: Optional[str] = None,
) -> ArtifactValidation:
    standard = standards[artifact_id]
    data = _read_artifact(path)
    missing = [
        field
        for field in standard.required_fields
        if field not in data or data[field] in (None, "", [])
    ]
    if not path.exists():
        missing = list(standard.required_fields)
    score = max(0, 100 - len(missing) * 20)
    return ArtifactValidation(
        artifact_id=artifact_id,
        source_artifact=source_artifact or artifact_id,
        score=score,
        missing_fields=missing,
        path=path if path.exists() else None,
    )


def _artifact_path(submission_path: Path, artifact_name: str) -> Path:
    return submission_path / "artifacts" / f"{artifact_name}.md"


def _source_artifact(submission: Any, artifact_id: str) -> Optional[str]:
    aliases = ARTIFACT_ALIASES.get(artifact_id, [artifact_id])
    return next((alias for alias in aliases if alias in submission.artifacts), None)


def _artifact_text(submission: Any, artifact_name: str) -> str:
    path = _artifact_path(submission.path, artifact_name)
    return path.read_text() if path.exists() else ""


def _canonical_artifact_text(submission: Any, artifact_id: str) -> tuple[Optional[str], str]:
    source = _source_artifact(submission, artifact_id)
    return (source, _artifact_text(submission, source)) if source else (None, "")


def _requirement_ids(submission: Any) -> set[str]:
    _, text = _canonical_artifact_text(submission, "requirements_spec")
    return set(REQUIREMENT_ID_RE.findall(text))


def _require_ids_in_artifacts(
    submission: Any, artifact_ids: list[str], requirement_ids: set[str]
) -> list[str]:
    failures = []
    for artifact_id in artifact_ids:
        source, text = _canonical_artifact_text(submission, artifact_id)
        if not source:
            continue
        for requirement_id in sorted(requirement_ids):
            if requirement_id not in text:
                failures.append(f"requirement_id:{requirement_id} missing from {source}")
    return failures


def cross_artifact_failures(submission: Any, gate_name: str) -> list[str]:
    """Return cheap consistency failures across related lifecycle artifacts."""
    failures: list[str] = []
    requirement_ids = _requirement_ids(submission)
    if requirement_ids:
        if gate_name == "requirements_to_design":
            failures.extend(
                _require_ids_in_artifacts(
                    submission,
                    ["traceability_map", "design_doc"],
                    requirement_ids,
                )
            )
        elif gate_name == "implementation_to_test":
            failures.extend(
                _require_ids_in_artifacts(submission, ["verification_plan"], requirement_ids)
            )
        elif gate_name == "test_to_pr":
            failures.extend(
                _require_ids_in_artifacts(
                    submission,
                    ["traceability_map", "verification_report", "pull_request"],
                    requirement_ids,
                )
            )

    risk_areas = set(submission.metadata.get("risk_areas", []))
    if gate_name == "review_to_release" and risk_areas.intersection(
        {"release", "migration", "governance"}
    ):
        if not ({"release_notes", "release_plan"} & submission.artifacts):
            failures.append("release_risk:release_notes missing")
        if "rollback_plan" not in submission.artifacts:
            failures.append("release_risk:rollback_plan missing")

    if gate_name == "observability_readiness" and risk_areas.intersection(
        {"observability", "operability"}
    ):
        metric_artifacts = {"metrics_plan", "metrics_evidence", "operability_evidence"}
        if not (metric_artifacts & submission.artifacts):
            failures.append("observability_risk:metrics_evidence missing")
        if "alert_notes" not in submission.artifacts:
            failures.append("observability_risk:alert_notes missing")
        if "runbook_notes" not in submission.artifacts:
            failures.append("observability_risk:runbook_notes missing")

    return failures


def artifact_conformance_scores(
    submission: Any,
    artifact_ids: list[str],
    standards: dict[str, ArtifactStandard],
) -> dict[str, ArtifactValidation]:
    scores = {}
    for artifact_id in artifact_ids:
        source = _source_artifact(submission, artifact_id)
        if source is None:
            scores[artifact_id] = ArtifactValidation(
                artifact_id=artifact_id,
                source_artifact=None,
                score=0,
                missing_fields=list(standards[artifact_id].required_fields),
                path=None,
            )
            continue
        scores[artifact_id] = validate_artifact_file(
            artifact_id,
            _artifact_path(submission.path, source),
            standards,
            source_artifact=source,
        )
    return scores


def validation_to_dict(validation: ArtifactValidation) -> dict[str, Any]:
    return {
        "score": validation.score,
        "missing_fields": validation.missing_fields,
        "source_artifact": validation.source_artifact,
    }
