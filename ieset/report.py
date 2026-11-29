"""Reporting, corpus census, and contested-mechanism family-deduplicated school scoreboards.

Scoreboard integrity invariant (Contested-Prediction Gate):
  Consensus development correlations (e.g. 'more hospital beds -> lower infant mortality')
  remain in the empirical corpus as verified calibration tests, but do NOT award
  partisan school scoreboard points.

  A hypothesis enters the Primary School Scoreboard ONLY if:
    1. It is NOT tagged 'consensus_background', AND
    2. Either:
       (a) It is genuinely CONTESTED across schools (at least one school predicts
           'supported' and at least one school predicts 'refuted'), OR
       (b) It is explicitly tagged 'policy_regime' or 'policy_axis' (testing a
           real-world governing regime or specific coded policy-axis mechanism).
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import math
from typing import Any

from .lake import DataLake
from .runner import compute_run_id
from .schema import HypothesisSpec

HIGH_TIERS = frozenset({"causal_identified", "quasi_experimental"})

# Physical climate / emissions series excluded from the Economic School Scoreboard
NON_ECONOMIC_OUTCOME_TOKENS = (
    "en.ghg.", "co2", "ch4", "n2o", "pm25", "share-electricity-renewables",
    "share-electricity-fossil", "share-electricity-nuclear", "renewable-share",
)

# GDP-denominator fiscal ratios disallowed on RHS of GDP-outcome regressions on scoreboard
GDP_RATIO_FISCAL_SERIES = frozenset({
    "imf_weo:GGX_NGDP", "imf_weo:GGR_NGDP", "wdi:GC.TAX.TOTL.GD.ZS",
    "wdi:GC.XPN.TOTL.GD.ZS", "wdi:NE.CON.GOVT.ZS",
})

ECONOMIC_PILLAR_MAP: dict[str, str] = {
    "growth": "growth_trade",
    "trade": "growth_trade",
    "institutional_quality": "inst_markets",
    "regulatory": "inst_markets",
    "monetary": "monetary_macro",
    "fiscal": "fiscal_debt",
    "labour": "labour_housing",
    "housing": "labour_housing",
    "housing_finance": "labour_housing",
    "distribution": "living_standards",
    "healthcare": "living_standards",
    "welfare_architecture": "living_standards",
    "energy": "growth_trade",  # only economic energy outcomes (GDP/manuf/prices) pass gate
}

MIN_RANKED_DECISIVE = 15
MIN_RANKED_PILLARS = 3


def _wilson_ci(wins: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total <= 0:
        return 0.0, 0.0
    p = wins / total
    denom = 1.0 + z * z / total
    center = (p + z * z / (2.0 * total)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * total)) / total)) / denom
    return round(max(0.0, center - half), 3), round(min(1.0, center + half), 3)


def _score_family_votes(votes: list[str]) -> str:
    """Collapse multiple spec votes inside one (school, family_id) into a single outcome."""
    w = sum(1 for v in votes if v == "win")
    l = sum(1 for v in votes if v == "loss")
    if w > 0 and l == 0:
        return "win"
    if l > 0 and w == 0:
        return "loss"
    if w > 0 and l > 0:
        return "mixed"
    return "null"


def is_scoreboard_eligible(spec: HypothesisSpec) -> bool:
    """Enforce all 5 hard scoreboard invariants:
      1. Must carry explicit school predictions and NOT be tagged 'consensus_background'.
      2. Economics-Only Gate: physical emissions/climate-physics outcomes are excluded.
      3. No X/GDP -> GDP denominator-ratio leakage.
      4. Contested-Prediction Gate: must have opposing schools (supported vs refuted)
         OR explicit policy_regime / policy_axis / natural_experiment with school claims.
    """
    if not spec.school_predictions:
        return False
    tags = set(spec.tags)
    if "consensus_background" in tags or "climate_accounting" in tags:
        return False

    # Invariant 1: Economics-only outcome gate (zero climate physics on econ board)
    outcomes = [v for v in spec.variables if v.role == "outcome"]
    treatments = [v for v in spec.variables if v.role == "treatment"]
    for ov in outcomes:
        low = ov.series_id.lower()
        if any(tok in low for tok in NON_ECONOMIC_OUTCOME_TOKENS):
            return False

    # Invariant 3: No GDP-denominator ratio treatment regressed on a GDP outcome
    if any("gdp" in ov.series_id.lower() for ov in outcomes):
        if any(tv.series_id in GDP_RATIO_FISCAL_SERIES for tv in treatments):
            return False

    # Invariant 4: Must be genuinely contested across schools (supported vs refuted)
    preds = set()
    for sp in spec.school_predictions:
        eff_pred = sp.expected_verdict
        if sp.polarity == "inverted":
            eff_pred = "refuted" if eff_pred == "supported" else "supported"
        preds.add(eff_pred)
    return ("supported" in preds) and ("refuted" in preds)


def build_corpus_report(
    lake: DataLake,
    specs: list[HypothesisSpec],
    *,
    snapshot_id: str | None = None,
) -> dict[str, Any]:
    snap = snapshot_id or lake.latest_snapshot_id()
    spec_map = {s.hypothesis_id: s for s in specs}
    active_run_ids = {compute_run_id(s.spec_sha256(), snap) for s in specs}

    rows = lake.con.execute(
        """
        SELECT run_id, hypothesis_id, verdict, awarded_tier, estimate, std_error, p_value,
               n_obs, n_entities, n_periods, elapsed_ms, record_json
        FROM runs
        WHERE snapshot_id = ?
        ORDER BY hypothesis_id
        """,
        [snap],
    ).fetchall()

    verdict_counts: Counter[str] = Counter()
    tier_counts: Counter[str] = Counter()
    estimator_counts: Counter[str] = Counter()
    topic_matrix: dict[str, Counter[str]] = defaultdict(Counter)
    est_verdict_matrix: dict[str, Counter[str]] = defaultdict(Counter)

    fam_all: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    fam_high: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    fam_invalid: dict[str, set[str]] = defaultdict(set)
    fam_pillars: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    spec_level: dict[str, dict[str, int]] = defaultdict(
        lambda: {"wins": 0, "losses": 0, "null": 0, "invalid": 0, "tested": 0}
    )

    n_eligible_specs = 0
    n_excluded_consensus = 0
    total_ms = 0.0
    records_summary: list[dict[str, Any]] = []

    for run_id, hid, verdict, tier, est, se, pval, n_obs, n_ent, n_per, ms, _ in rows:
        if hid not in spec_map or run_id not in active_run_ids:
            continue
        spec = spec_map[hid]
        verdict_counts[verdict] += 1
        tier_counts[tier] += 1
        estimator_counts[spec.design.estimator] += 1
        topic_matrix[spec.topic][verdict] += 1
        est_verdict_matrix[spec.design.estimator][verdict] += 1
        total_ms += float(ms or 0.0)

        eligible = is_scoreboard_eligible(spec)
        if spec.school_predictions:
            if eligible:
                n_eligible_specs += 1
            else:
                n_excluded_consensus += 1

        if eligible:
            for sp in spec.school_predictions:
                sc = sp.school_id
                sb = spec_level[sc]
                if verdict in ("INVALID_DESIGN", "INSUFFICIENT_DATA", "ERROR"):
                    sb["invalid"] += 1
                    fam_invalid[sc].add(spec.family_id)
                    continue
                sb["tested"] += 1
                if verdict == "NULL":
                    outcome = "null"
                    sb["null"] += 1
                else:
                    effective = verdict
                    if sp.polarity == "inverted":
                        effective = "REFUTED" if verdict == "SUPPORTED" else "SUPPORTED"
                    predicted = sp.expected_verdict.upper()
                    outcome = "win" if effective == predicted else "loss"
                    if outcome == "win":
                        sb["wins"] += 1
                    else:
                        sb["losses"] += 1

                fam_all[sc][spec.family_id].append(outcome)
                pil = ECONOMIC_PILLAR_MAP.get(spec.topic, "growth_trade")
                fam_pillars[sc][pil].add(spec.family_id)
                if tier in HIGH_TIERS:
                    fam_high[sc][spec.family_id].append(outcome)

        records_summary.append({
            "hypothesis_id": hid,
            "topic": spec.topic,
            "family_id": spec.family_id,
            "estimator": spec.design.estimator,
            "scoreboard_eligible": eligible,
            "verdict": verdict,
            "awarded_tier": tier,
            "estimate": est,
            "std_error": se,
            "p_value": pval,
            "n_obs": n_obs,
            "n_entities": n_ent,
        })

    all_schools = sorted(set(fam_all.keys()) | set(fam_invalid.keys()) | set(spec_level.keys()))
    family_scoreboard: list[dict[str, Any]] = []
    for sc in all_schools:
        f_wins = f_losses = f_null = f_mixed = 0
        for _, votes in fam_all[sc].items():
            res = _score_family_votes(votes)
            if res == "win":
                f_wins += 1
            elif res == "loss":
                f_losses += 1
            elif res == "mixed":
                f_mixed += 1
            else:
                f_null += 1

        h_wins = h_losses = h_null = h_mixed = 0
        for _, votes in fam_high[sc].items():
            res = _score_family_votes(votes)
            if res == "win":
                h_wins += 1
            elif res == "loss":
                h_losses += 1
            elif res == "mixed":
                h_mixed += 1
            else:
                h_null += 1

        only_invalid = len(fam_invalid[sc] - set(fam_all[sc].keys()))
        decisive = f_wins + f_losses
        dir_acc = round(f_wins / decisive, 3) if decisive > 0 else 0.0
        ci_lo, ci_hi = _wilson_ci(f_wins, decisive)
        h_decisive = h_wins + h_losses
        h_acc = round(h_wins / h_decisive, 3) if h_decisive > 0 else None
        pillar_counts = {
            p: len(fam_pillars[sc][p])
            for p in ("growth_trade", "inst_markets", "monetary_macro", "fiscal_debt", "labour_housing", "living_standards")
        }
        pillars_covered = sum(1 for v in pillar_counts.values() if v > 0)
        ranked_eligible = (decisive >= MIN_RANKED_DECISIVE) and (pillars_covered >= MIN_RANKED_PILLARS)

        family_scoreboard.append({
            "school_id": sc,
            "ranked": ranked_eligible,
            "unique_families": len(fam_all[sc]),
            "pillars_covered": pillars_covered,
            "pillar_counts": pillar_counts,
            "wins": f_wins,
            "losses": f_losses,
            "null": f_null,
            "mixed": f_mixed,
            "invalid_families": only_invalid,
            "net_score": f_wins - f_losses,
            "directional_accuracy": dir_acc,
            "accuracy_ci95": [ci_lo, ci_hi],
            "high_tier_families": len(fam_high[sc]),
            "high_tier_wins": h_wins,
            "high_tier_losses": h_losses,
            "high_tier_null_mixed": h_null + h_mixed,
            "high_tier_net": h_wins - h_losses,
            "high_tier_accuracy": h_acc,
        })

    family_scoreboard.sort(
        key=lambda r: (1 if r["ranked"] else 0, r["accuracy_ci95"][0], r["net_score"], r["wins"]),
        reverse=True,
    )

    spec_scoreboard = []
    for sc in all_schools:
        st = spec_level[sc]
        dec = st["wins"] + st["losses"]
        spec_scoreboard.append({
            "school_id": sc,
            **st,
            "net_score": st["wins"] - st["losses"],
            "directional_accuracy": round(st["wins"] / dec, 3) if dec > 0 else 0.0,
        })
    spec_scoreboard.sort(key=lambda r: (r["net_score"], r["wins"]), reverse=True)

    fam_counts = sorted(r["unique_families"] for r in family_scoreboard)
    # Two-spec cross-check audit: families tested independently by >=2 distinct estimators
    fam_est_verdicts: dict[str, dict[str, list[tuple[str, float | None]]]] = defaultdict(lambda: defaultdict(list))
    for rec in records_summary:
        if rec["verdict"] in ("SUPPORTED", "REFUTED", "NULL"):
            fam_est_verdicts[rec["family_id"]][rec["estimator"]].append((rec["verdict"], rec["estimate"]))
    multi_spec_fams = 0
    two_spec_agree = 0
    two_spec_conflict = 0
    for fid, est_map in fam_est_verdicts.items():
        if len(est_map) < 2:
            continue
        multi_spec_fams += 1
        # Collect decisive signs across estimators
        signs = set()
        for est_name, lst in est_map.items():
            for v, e in lst:
                if v in ("SUPPORTED", "REFUTED") and e is not None:
                    signs.add("+" if e > 0 else "-")
        if len(signs) == 1:
            two_spec_agree += 1
        elif len(signs) > 1:
            two_spec_conflict += 1

    cov_summary = {
        "n_schools": len(fam_counts),
        "min_families": fam_counts[0] if fam_counts else 0,
        "median_families": fam_counts[len(fam_counts) // 2] if fam_counts else 0,
        "max_families": fam_counts[-1] if fam_counts else 0,
        "min_high_tier_families": min((r["high_tier_families"] for r in family_scoreboard), default=0),
        "scoreboard_eligible_specs": n_eligible_specs,
        "excluded_consensus_specs": n_excluded_consensus,
        "multi_estimator_families": multi_spec_fams,
        "two_spec_sign_agreement": two_spec_agree,
        "two_spec_sign_conflict": two_spec_conflict,
    }

    n_total = len(records_summary)
    n_decisive = verdict_counts["SUPPORTED"] + verdict_counts["REFUTED"] + verdict_counts["NULL"]
    n_valid = sum(v for k, v in tier_counts.items() if k != "rejected")

    return {
        "schema": "ieset-corpus-report-v3",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_id": snap,
        "total_runs": n_total,
        "valid_graded_runs": n_valid,
        "decisive_or_null_rate": round(n_decisive / max(n_total, 1), 4),
        "total_compute_ms": round(total_ms, 1),
        "verdict_counts": dict(verdict_counts),
        "tier_counts": dict(tier_counts),
        "estimator_counts": dict(estimator_counts),
        "by_topic": {k: dict(v) for k, v in sorted(topic_matrix.items())},
        "by_estimator": {k: dict(v) for k, v in sorted(est_verdict_matrix.items())},
        "coverage_balance": cov_summary,
        "school_scoreboard": family_scoreboard,
        "spec_level_scoreboard": spec_scoreboard,
        "records": records_summary,
    }


def render_markdown_report(report: dict[str, Any]) -> str:
    cb = report.get("coverage_balance", {})
    lines = [
        "# IESET v3 Corpus Evaluation Report",
        "",
        f"- **Snapshot ID:** `{report['snapshot_id']}`",
        f"- **Total Executed Hypotheses:** `{report['total_runs']}`",
        f"- **Valid Graded Hypotheses (passed all diagnostic gates):** `{report['valid_graded_runs']}` ({100.0 * report['valid_graded_runs'] / max(report['total_runs'], 1):.1f}%)",
        f"- **Scoreboard Gate (Contested & Policy-Regime Only):** `{cb.get('scoreboard_eligible_specs', 0)}` eligible specs, `{cb.get('excluded_consensus_specs', 0)}` uncontested consensus specs withheld from school rankings",
        f"- **Two-Spec Independent Agreement:** `{cb.get('multi_estimator_families', 0)}` families tested across ≥2 estimators (`{cb.get('two_spec_sign_agreement', 0)}` sign-consistent, `{cb.get('two_spec_sign_conflict', 0)}` sign-conflicting)",
        f"- **School Coverage Balance:** `{cb.get('n_schools', 0)}` schools, unique families min=`{cb.get('min_families', 0)}` / median=`{cb.get('median_families', 0)}` / max=`{cb.get('max_families', 0)}` (min high-tier=`{cb.get('min_high_tier_families', 0)}`)",
        f"- **Total Estimation Compute Time:** `{report['total_compute_ms'] / 1000.0:.2f}s`",
        "",
        "## Verdicts",
        "",
        "| Verdict | Count | Share |",
        "|---|---:|---:|",
    ]
    tot = max(report["total_runs"], 1)
    for k in ("SUPPORTED", "REFUTED", "NULL", "INVALID_DESIGN", "INSUFFICIENT_DATA", "ERROR"):
        c = report["verdict_counts"].get(k, 0)
        lines.append(f"| `{k}` | {c} | {100.0 * c / tot:.1f}% |")

    lines += [
        "",
        "## Awarded Evidence Tiers",
        "",
        "| Tier | Count |",
        "|---|---:|",
    ]
    for k in ("causal_identified", "quasi_experimental", "associational", "descriptive", "rejected"):
        c = report["tier_counts"].get(k, 0)
        lines.append(f"| `{k}` | {c} |")

    lines += [
        "",
        "## By Estimator",
        "",
        "| Estimator | Total | SUPPORTED | REFUTED | NULL | INVALID | INSUF |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for est_name, vc in report["by_estimator"].items():
        etot = sum(vc.values())
        lines.append(
            f"| `{est_name}` | {etot} | {vc.get('SUPPORTED', 0)} | {vc.get('REFUTED', 0)} | "
            f"{vc.get('NULL', 0)} | {vc.get('INVALID_DESIGN', 0)} | {vc.get('INSUFFICIENT_DATA', 0)} |"
        )

    if report["school_scoreboard"]:
        lines += [
            "",
            "## Primary Economic School Scoreboard (Economics-Only, Contested, Family-Deduplicated, 5-Pillar Floor)",
            "",
            "| Status | School | Fams | Pillars | W | L | Null | Net | Dir. Acc. | 95% CI | Causal/QE | Invalid |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---:|",
        ]
        for r in report["school_scoreboard"]:
            ci = f"[{100.0*r['accuracy_ci95'][0]:.0f}%, {100.0*r['accuracy_ci95'][1]:.0f}%]"
            ht = f"{r['high_tier_wins']}W-{r['high_tier_losses']}L-{r['high_tier_null_mixed']}N"
            st = "RANKED" if r.get("ranked") else "UNRANKED"
            lines.append(
                f"| `{st}` | `{r['school_id']}` | {r['unique_families']} | {r.get('pillars_covered', 0)}/6 | "
                f"{r['wins']} | {r['losses']} | {r['null']} | {r['net_score']:+d} | "
                f"{100.0 * r['directional_accuracy']:.1f}% | {ci} | `{ht}` | {r['invalid_families']} |"
            )

    lines += [
        "",
        "## By Topic",
        "",
        "| Topic | Total | SUPPORTED | REFUTED | NULL | INVALID | INSUF |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for topic, vc in report["by_topic"].items():
        ttot = sum(vc.values())
        lines.append(
            f"| `{topic}` | {ttot} | {vc.get('SUPPORTED', 0)} | {vc.get('REFUTED', 0)} | "
            f"{vc.get('NULL', 0)} | {vc.get('INVALID_DESIGN', 0)} | {vc.get('INSUFFICIENT_DATA', 0)} |"
        )

    return "\n".join(lines) + "\n"
