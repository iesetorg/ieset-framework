"""Strict typed schema for IESET v3 Hypothesis Specs, Decision Rules, and Results.

Design invariant: ZERO prose parsing. Every statistical design choice, variable
binding, transform pipeline, sample restriction, validity gate, and primary
decision rule is represented as typed, canonically serializable data.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
import hashlib
import json
from typing import Any

SUPPORTED_TRANSFORMS = frozenset({
    "level",
    "log",
    "log1p",
    "diff",
    "pct_change",
    "yoy_pct",
    "lag1",
    "lag2",
    "lag3",
    "lead1",
    "rolling3_mean",
    "rolling5_mean",
    "zscore",
})

SUPPORTED_ESTIMATORS = frozenset({
    "panel_twfe",
    "event_study",
    "did_staggered",
    "synth_control",
    "local_proj",
    "iv_2sls",
    "bilateral",
    "period_growth",
    "time_series_break",
})

SUPPORTED_CLAIMED_TIERS = frozenset({
    "causal_identified",
    "quasi_experimental",
    "associational",
    "descriptive",
})

SUPPORTED_DIRECTIONS = frozenset({"+", "-", "nonzero"})

SUPPORTED_ROLES = frozenset({
    "outcome",
    "treatment",
    "control",
    "instrument",
})


class SpecValidationError(ValueError):
    """Raised when a hypothesis specification violates the v3 schema contract."""


def _sanitize_json(obj: Any) -> Any:
    """Recursively convert non-finite floats (NaN/Inf) to None for strict JSON compliance."""
    if isinstance(obj, float):
        return obj if (obj == obj and abs(obj) != float("inf")) else None
    if isinstance(obj, dict):
        return {k: _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json(v) for v in obj]
    return obj


def canonical_json(obj: Any) -> str:
    """Deterministic UTF-8 JSON representation for content addressing."""
    return json.dumps(_sanitize_json(obj), sort_keys=True, separators=(",", ":"), allow_nan=False)


def sha256_json(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class VariableSpec:
    name: str
    role: str
    series_id: str
    transform: str = "level"
    winsorize: tuple[float, float] | None = None

    def validate(self) -> None:
        if not self.name or not self.name.replace("_", "").isalnum():
            raise SpecValidationError(f"Invalid variable name: {self.name!r}")
        if self.role not in SUPPORTED_ROLES:
            raise SpecValidationError(f"Unsupported role {self.role!r} for {self.name}")
        if not self.series_id or ":" not in self.series_id:
            raise SpecValidationError(
                f"series_id must be canonical '<publisher>:<code...>', got {self.series_id!r}"
            )
        if self.transform not in SUPPORTED_TRANSFORMS:
            raise SpecValidationError(f"Unsupported transform: {self.transform!r}")
        if self.winsorize is not None:
            lo, hi = self.winsorize
            if not (0.0 <= lo < hi <= 1.0):
                raise SpecValidationError(f"Invalid winsorize bounds: {self.winsorize}")

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> VariableSpec:
        w = d.get("winsorize")
        return cls(
            name=str(d["name"]),
            role=str(d["role"]),
            series_id=str(d["series_id"]),
            transform=str(d.get("transform", "level")),
            winsorize=(float(w[0]), float(w[1])) if w is not None else None,
        )


@dataclass(frozen=True)
class SampleSpec:
    entities: tuple[str, ...]
    start_year: int
    end_year: int
    frequency: str = "A"
    min_obs: int = 20
    min_entities: int = 1
    exclude_entities: tuple[str, ...] = ()

    def validate(self) -> None:
        if not self.entities:
            raise SpecValidationError("sample.entities must be non-empty")
        if self.start_year >= self.end_year:
            raise SpecValidationError(
                f"sample.start_year ({self.start_year}) must be < end_year ({self.end_year})"
            )
        if self.frequency not in ("A", "Q", "M"):
            raise SpecValidationError(f"Unsupported frequency: {self.frequency!r}")
        if self.min_obs < 4:
            raise SpecValidationError(f"sample.min_obs must be >= 4, got {self.min_obs}")
        if self.min_entities < 1:
            raise SpecValidationError("sample.min_entities must be >= 1")

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> SampleSpec:
        return cls(
            entities=tuple(str(x) for x in d["entities"]),
            start_year=int(d["start_year"]),
            end_year=int(d["end_year"]),
            frequency=str(d.get("frequency", "A")),
            min_obs=int(d.get("min_obs", 20)),
            min_entities=int(d.get("min_entities", 1)),
            exclude_entities=tuple(str(x) for x in d.get("exclude_entities", ())),
        )


@dataclass(frozen=True)
class DesignSpec:
    estimator: str
    params: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if self.estimator not in SUPPORTED_ESTIMATORS:
            raise SpecValidationError(f"Unsupported estimator: {self.estimator!r}")

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> DesignSpec:
        return cls(
            estimator=str(d["estimator"]),
            params=dict(d.get("params") or {}),
        )


@dataclass(frozen=True)
class DecisionRule:
    """Explicit machine-evaluable falsification rule separating validity from effect."""
    expected_direction: str              # "+", "-", or "nonzero"
    min_abs_effect: float = 0.0          # minimum practical magnitude |beta| >= min_abs_effect
    alpha: float = 0.05                  # significance threshold (two-sided p < alpha)
    max_pretrend_p: float | None = None  # deprecated alias guard; use min_pretrend_p
    min_pretrend_p: float = 0.10         # pre-trend test must NOT reject at this level (p >= 0.10)
    min_first_stage_f: float = 10.0      # IV weak-instrument floor
    max_pre_rmspe_ratio: float | None = None  # optional synth fit ceiling (pre_rmspe / pre_sd)

    def validate(self) -> None:
        if self.expected_direction not in SUPPORTED_DIRECTIONS:
            raise SpecValidationError(f"Invalid expected_direction: {self.expected_direction!r}")
        if self.min_abs_effect < 0:
            raise SpecValidationError("min_abs_effect must be >= 0")
        if not (0.0 < self.alpha < 1.0):
            raise SpecValidationError(f"alpha must be in (0, 1), got {self.alpha}")
        if not (0.0 <= self.min_pretrend_p <= 1.0):
            raise SpecValidationError("min_pretrend_p must be in [0, 1]")

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> DecisionRule:
        return cls(
            expected_direction=str(d["expected_direction"]),
            min_abs_effect=float(d.get("min_abs_effect", 0.0)),
            alpha=float(d.get("alpha", 0.05)),
            min_pretrend_p=float(d.get("min_pretrend_p", 0.10)),
            min_first_stage_f=float(d.get("min_first_stage_f", 10.0)),
            max_pre_rmspe_ratio=(
                float(d["max_pre_rmspe_ratio"]) if d.get("max_pre_rmspe_ratio") is not None else None
            ),
        )


@dataclass(frozen=True)
class SchoolPrediction:
    school_id: str
    expected_verdict: str  # "supported" | "refuted"
    polarity: str = "aligned"  # "aligned" | "inverted"

    def validate(self) -> None:
        if not self.school_id:
            raise SpecValidationError("school_id cannot be empty")
        if self.expected_verdict not in ("supported", "refuted"):
            raise SpecValidationError(f"Invalid expected_verdict: {self.expected_verdict!r}")
        if self.polarity not in ("aligned", "inverted"):
            raise SpecValidationError(f"Invalid polarity: {self.polarity!r}")

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> SchoolPrediction:
        return cls(
            school_id=str(d["school_id"]),
            expected_verdict=str(d["expected_verdict"]),
            polarity=str(d.get("polarity", "aligned")),
        )


@dataclass(frozen=True)
class HypothesisSpec:
    schema_version: str
    hypothesis_id: str
    topic: str
    family_id: str
    claim: str
    claimed_tier: str
    design: DesignSpec
    sample: SampleSpec
    variables: tuple[VariableSpec, ...]
    decision_rule: DecisionRule
    prior_confidence: float = 0.5
    tags: tuple[str, ...] = ()
    school_predictions: tuple[SchoolPrediction, ...] = ()
    provenance: dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        if self.schema_version != "ieset-v3":
            raise SpecValidationError(f"schema_version must be 'ieset-v3', got {self.schema_version!r}")
        if not self.hypothesis_id or len(self.hypothesis_id) < 3:
            raise SpecValidationError(f"Invalid hypothesis_id: {self.hypothesis_id!r}")
        if not self.topic or not self.family_id or not self.claim:
            raise SpecValidationError("topic, family_id, and claim are required")
        if self.claimed_tier not in SUPPORTED_CLAIMED_TIERS:
            raise SpecValidationError(f"Invalid claimed_tier: {self.claimed_tier!r}")
        if not (0.0 <= self.prior_confidence <= 1.0):
            raise SpecValidationError("prior_confidence must be in [0, 1]")

        self.design.validate()
        self.sample.validate()
        self.decision_rule.validate()

        if not self.variables:
            raise SpecValidationError("At least one variable is required")
        seen_names: set[str] = set()
        roles: list[str] = []
        for v in self.variables:
            v.validate()
            if v.name in seen_names:
                raise SpecValidationError(f"Duplicate variable name: {v.name}")
            seen_names.add(v.name)
            roles.append(v.role)

        if "outcome" not in roles:
            raise SpecValidationError("At least one variable with role='outcome' is required")
        if self.design.estimator in ("panel_twfe", "local_proj", "iv_2sls", "period_growth"):
            if "treatment" not in roles:
                raise SpecValidationError(
                    f"Estimator {self.design.estimator!r} requires a role='treatment' variable"
                )
        if self.design.estimator == "iv_2sls" and "instrument" not in roles:
            raise SpecValidationError("Estimator 'iv_2sls' requires a role='instrument' variable")

        for sp in self.school_predictions:
            sp.validate()

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        # Convert tuples to lists for YAML/JSON cleanliness
        d["sample"]["entities"] = list(self.sample.entities)
        d["sample"]["exclude_entities"] = list(self.sample.exclude_entities)
        d["variables"] = [
            {**asdict(v), "winsorize": list(v.winsorize) if v.winsorize else None}
            for v in self.variables
        ]
        d["tags"] = list(self.tags)
        d["school_predictions"] = [asdict(s) for s in self.school_predictions]
        return d

    def spec_sha256(self) -> str:
        """Content hash of the mathematically relevant specification fields."""
        payload = self.to_dict()
        # Exclude non-computational prose metadata if needed? No — hash the entire spec
        # so any edit (including claim/rule) mints a fresh deterministic run_id.
        return sha256_json(payload)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> HypothesisSpec:
        spec = cls(
            schema_version=str(d.get("schema_version", "ieset-v3")),
            hypothesis_id=str(d["hypothesis_id"]),
            topic=str(d["topic"]),
            family_id=str(d.get("family_id") or d["hypothesis_id"]),
            claim=str(d["claim"]),
            claimed_tier=str(d.get("claimed_tier", "associational")),
            design=DesignSpec.from_dict(d["design"]),
            sample=SampleSpec.from_dict(d["sample"]),
            variables=tuple(VariableSpec.from_dict(v) for v in d["variables"]),
            decision_rule=DecisionRule.from_dict(d["decision_rule"]),
            prior_confidence=float(d.get("prior_confidence", 0.5)),
            tags=tuple(str(t) for t in d.get("tags", ())),
            school_predictions=tuple(
                SchoolPrediction.from_dict(s) for s in d.get("school_predictions", ())
            ),
            provenance=dict(d.get("provenance") or {}),
        )
        spec.validate()
        return spec


@dataclass(frozen=True)
class DiagnosticGate:
    name: str
    passed: bool
    value: float | str | None
    threshold: str
    detail: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class EstimationOutput:
    estimator: str
    status: str  # "ok" | "insufficient_data" | "estimation_error"
    estimate: float | None
    std_error: float | None
    p_value: float | None
    ci_low: float | None
    ci_high: float | None
    n_obs: int
    n_entities: int
    n_periods: int
    gates: tuple[DiagnosticGate, ...] = ()
    details: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "estimator": self.estimator,
            "status": self.status,
            "estimate": self.estimate,
            "std_error": self.std_error,
            "p_value": self.p_value,
            "ci_low": self.ci_low,
            "ci_high": self.ci_high,
            "n_obs": self.n_obs,
            "n_entities": self.n_entities,
            "n_periods": self.n_periods,
            "gates": [g.to_dict() for g in self.gates],
            "details": self.details,
            "error": self.error,
        }


@dataclass(frozen=True)
class RunRecord:
    run_id: str
    hypothesis_id: str
    spec_sha256: str
    snapshot_id: str
    engine_version: str
    verdict: str             # SUPPORTED | REFUTED | NULL | INVALID_DESIGN | INSUFFICIENT_DATA | ERROR
    awarded_tier: str        # causal_identified | quasi_experimental | associational | descriptive | rejected
    verdict_reason: str
    estimation: EstimationOutput
    series_hashes: dict[str, str]
    elapsed_ms: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "hypothesis_id": self.hypothesis_id,
            "spec_sha256": self.spec_sha256,
            "snapshot_id": self.snapshot_id,
            "engine_version": self.engine_version,
            "verdict": self.verdict,
            "awarded_tier": self.awarded_tier,
            "verdict_reason": self.verdict_reason,
            "estimation": self.estimation.to_dict(),
            "series_hashes": self.series_hashes,
            "elapsed_ms": self.elapsed_ms,
        }
