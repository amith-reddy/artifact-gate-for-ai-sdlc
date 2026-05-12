from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CheckResult:
    name: str
    status: str
    detail: str = ""


@dataclass
class GateResult:
    gate: str
    status: str
    score: int
    missing_artifacts: list[str] = field(default_factory=list)
    failed_binary_checks: list[str] = field(default_factory=list)
    threshold_failures: list[str] = field(default_factory=list)
    rubric_failures: list[str] = field(default_factory=list)
    cross_artifact_failures: list[str] = field(default_factory=list)
    artifact_readiness_pass: Optional[bool] = None
    coverage_policy_pass: Optional[bool] = None
    task_oracle_pass: Optional[bool] = None
    notes: list[str] = field(default_factory=list)
