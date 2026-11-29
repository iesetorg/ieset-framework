"""Static site JSON exporter for the IESET v3 public web platform.

Single Source of Truth invariant:
  Every number, scoreboard ranking, confidence interval, policy-matrix count,
  diagnostic gate, series hash, and reproduction receipt displayed on the
  website is exported deterministically from the pinned DuckDB lake + validated
  v3 specs + reproduction receipt. Zero hardcoded figures exist in the UI.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

import yaml

from . import ENGINE_VERSION
from .lake import DataLake
from .policy_map import POLICY_DOCTRINE_MATRIX
from .report import (
    ECONOMIC_PILLAR_MAP,
    HIGH_TIERS,
    MIN_RANKED_DECISIVE,
    MIN_RANKED_PILLARS,
    _score_family_votes,
    build_corpus_report,
    is_scoreboard_eligible,
)
from .runner import compute_run_id
from .schema import HypothesisSpec, _sanitize_json

PILLAR_META: list[dict[str, str]] = [
    {
        "id": "growth_trade",
        "label": "Growth & Trade",
        "short": "Growth/Trade",
        "description": "Long-run GDP/capita growth, trade openness, tariffs, industrial upgrading, and economic energy costs.",
    },
    {
        "id": "inst_markets",
        "label": "Institutions & Markets",
        "short": "Institutions",
        "description": "Property rights, rule of law, market liberalization, regulatory burden, and privatization vs nationalization.",
    },
    {
        "id": "monetary_macro",
        "label": "Monetary & Macro",
        "short": "Monetary",
        "description": "Money growth and inflation, central bank independence, policy-rate transmission, credit booms, and banking crises.",
    },
    {
        "id": "fiscal_debt",
        "label": "Fiscal & Debt",
        "short": "Fiscal/Debt",
        "description": "Public debt sustainability, fiscal rules, sovereign currency insulation, austerity scarring, and corporate/capital taxation.",
    },
    {
        "id": "labour_housing",
        "label": "Labour & Housing",
        "short": "Labour/Housing",
        "description": "Labour-market flexibility, unemployment dynamics, working hours, and housing-credit/supply dynamics.",
    },
    {
        "id": "living_standards",
        "label": "Living Standards & Distribution",
        "short": "Living Std.",
        "description": "Poverty reduction, life expectancy, wealth/income concentration, financialization, and welfare architectures.",
    },
]

POLICY_META: dict[str, dict[str, str]] = {
    "property_rights_growth": {
        "label": "Property Rights & Rule of Law -> Growth",
        "pillar": "inst_markets",
        "description": "Secure private property rights, rule of law, and anti-expropriation institutions drive investment, firm entry, and long-run GDP/capita growth.",
    },
    "market_liberalization_growth": {
        "label": "Market Liberalization & Deregulation -> Growth",
        "pillar": "inst_markets",
        "description": "Product-market deregulation, privatization, and market liberalization raise productivity and real per-capita output.",
    },
    "trade_openness_prosperity": {
        "label": "Trade Openness & WTO Accession -> Prosperity",
        "pillar": "growth_trade",
        "description": "Lower tariff barriers and deeper trade integration raise exports, productivity, and real incomes.",
    },
    "tariff_protection_industry": {
        "label": "Tariff & Infant-Industry Protection -> Manufacturing",
        "pillar": "growth_trade",
        "description": "Selective tariff protection builds durable domestic manufacturing capacity and industrial employment.",
    },
    "money_growth_inflation": {
        "label": "Money Growth -> Inflation & Nominal Anchors",
        "pillar": "monetary_macro",
        "description": "Excess monetary expansion drives inflation; central bank independence and inflation targeting anchor price stability.",
    },
    "credit_boom_asset_bubble": {
        "label": "Credit Expansion -> Asset Bubbles & Crises",
        "pillar": "monetary_macro",
        "description": "Sustained private-credit expansion inflates real house prices and raises medium-run banking crisis and NPL risk.",
    },
    "rate_hike_cools_prices": {
        "label": "Policy Rate Hikes -> Disinflation",
        "pillar": "monetary_macro",
        "description": "Tightening central bank policy rates cools inflation and real asset/housing price growth.",
    },
    "debt_restraint_fiscal_rules": {
        "label": "Fiscal Rules & Debt Restraint -> Macro Stability",
        "pillar": "fiscal_debt",
        "description": "Binding fiscal discipline and lower public debt/GDP reduce sovereign yields and support investment and growth.",
    },
    "sovereign_fx_debt_insulation": {
        "label": "Floating Sovereign Currency -> Yield Insulation",
        "pillar": "fiscal_debt",
        "description": "Monetary sovereignty with a floating currency insulates sovereign borrowing costs compared with pegged or currency-union regimes.",
    },
    "lower_corporate_capital_tax": {
        "label": "Lower Corporate & Capital Taxes -> Investment",
        "pillar": "fiscal_debt",
        "description": "Cutting statutory corporate and capital-gains tax rates stimulates private investment, FDI inflows, and growth.",
    },
    "state_intervention_drag": {
        "label": "Price/FX Controls & Nationalization -> Macro Drag",
        "pillar": "inst_markets",
        "description": "Pervasive price controls, FX rationing, and sectoral nationalizations cause macroeconomic underperformance.",
    },
    "central_planning_stagnation": {
        "label": "Central Planning Retention -> Output Stagnation",
        "pillar": "inst_markets",
        "description": "Retaining command-economy central planning produces long-run real GDP stagnation relative to market-reforming peers.",
    },
    "austerity_scarring": {
        "label": "Fiscal Austerity & Shock Therapy -> Output Scarring",
        "pillar": "fiscal_debt",
        "description": "Rapid fiscal consolidation or shock-therapy transitions inflict persistent unemployment and output scarring.",
    },
    "labour_flexibility_employment": {
        "label": "Labour-Market Flexibility -> Lower Unemployment",
        "pillar": "labour_housing",
        "description": "Lower hiring/firing rigidities and product-market entry barriers reduce structural and youth unemployment.",
    },
    "redistribution_lowers_inequality": {
        "label": "Taxes & Transfers -> Post-Tax Gini (Calibration)",
        "pillar": "living_standards",
        "description": "First-order transfer arithmetic: progressive taxes and cash transfers reduce post-tax Gini. Uncontested calibration mechanism (excluded from partisan rankings).",
    },
    "financialization_inequality": {
        "label": "Financialization & Deregulation -> Top-1% Share",
        "pillar": "living_standards",
        "description": "Capital-share expansion and financial deregulation increase top-1% income/wealth concentration and reduce labour's income share.",
    },
    "growth_living_standards": {
        "label": "Economic Growth -> Poverty Reduction & Longevity",
        "pillar": "living_standards",
        "description": "Sustained per-capita GDP growth reduces extreme poverty and raises life expectancy and living standards.",
    },
    "industrial_policy_upgrading": {
        "label": "Directed Industrial Policy -> Catch-Up Upgrading",
        "pillar": "growth_trade",
        "description": "State-guided industrial subsidies and directed capital formation accelerate industrial catch-up and export complexity.",
    },
    "energy_mandate_economic_drag": {
        "label": "Energy Mandates -> Industrial & Cost Drag",
        "pillar": "growth_trade",
        "description": "Binding energy-transition mandates and premature firm-power phaseouts raise industrial costs and weigh on manufacturing output.",
    },
    "working_hours_wellbeing": {
        "label": "Shorter Working Hours -> Higher Wellbeing",
        "pillar": "labour_housing",
        "description": "Shorter annual working hours raise longevity and subjective wellbeing holding income constant.",
    },
    "wealth_tax_redistribution": {
        "label": "Wealth & Inheritance Taxes -> Lower Concentration",
        "pillar": "living_standards",
        "description": "Statutory net-wealth and inheritance taxes durably compress top-1% wealth concentration.",
    },
    "banking_crisis_scarring": {
        "label": "Banking Crises -> Deep Persistent Output Loss",
        "pillar": "monetary_macro",
        "description": "Systemic banking crises inflict deep, persistent output, investment, and employment scarring.",
    },
}

TIER_RANK = {
    "causal_identified": 4,
    "quasi_experimental": 3,
    "associational": 2,
    "descriptive": 1,
    "rejected": 0,
}

# 14 sharp, high-conviction economic belief statements wired directly to real,
# bit-exact reproduced DuckDB hypotheses. `agree_matches_supported`:
#   True  -> Agreeing with the statement predicts the anchor hypothesis is SUPPORTED.
#   False -> Agreeing with the statement predicts the anchor hypothesis is REFUTED
#            (reverses framing so smash-Agree cannot game the score).
QUIZ_ANCHORS: list[dict[str, Any]] = [
    {
        "id": "q01_market_reforms_gdp",
        "pillar": "inst_markets",
        "axis": "market_freedom",
        "axis_sign": 1,
        "tag": "MARKET REFORMS",
        "statement": "Major market-liberalization and deregulation waves reliably raise real GDP per capita over time.",
        "spicy_sub": "Does unleashing prices, competition, and private ownership actually deliver higher real income?",
        "hypothesis_id": "did_market_reform_wave_ny_gdp_pcap_kd",
        "agree_matches_supported": True,
        "policy_key": "market_liberalization_growth",
        "policy_invert": False,
        "confirmed_quip": "Callaway-Sant'Anna staggered DiD confirms sustained real GDP/capita gains post-liberalization.",
        "wrecked_quip": "Staggered DiD across major reform waves shows real per-capita output rose significantly.",
    },
    {
        "id": "q02_shock_therapy_collapse",
        "pillar": "inst_markets",
        "axis": "institutional_gradualism",
        "axis_sign": -1,
        "tag": "SHOCK THERAPY",
        "statement": "Overnight 'shock therapy' privatization without rule-of-law institutions inflicts severe short-run output collapse.",
        "spicy_sub": "Can you drop markets from a helicopter into a command economy without an institutional floor?",
        "hypothesis_id": "sc_russia_1992_shock_therapy_gdppc",
        "agree_matches_supported": True,
        "policy_key": "austerity_scarring",
        "policy_invert": False,
        "confirmed_quip": "Synthetic control against Maddison macrohistory confirms Russia's deep post-1992 output plunge.",
        "wrecked_quip": "Synthetic control confirms massive short-run collapse when privatization outran legal institutions.",
    },
    {
        "id": "q03_corp_tax_unemp",
        "pillar": "fiscal_debt",
        "axis": "market_freedom",
        "axis_sign": 1,
        "tag": "CORPORATE TAXES",
        "statement": "Slashing statutory corporate tax rates meaningfully reduces unemployment across economies.",
        "spicy_sub": "Supply-side staple or trickle-down folklore? What do staggered tax-cut waves actually do to jobs?",
        "hypothesis_id": "did_corporate_tax_cut_wave_unemp_total",
        "agree_matches_supported": True,
        "policy_key": "lower_corporate_capital_tax",
        "policy_invert": False,
        "confirmed_quip": "Causal staggered DiD finds a statistically significant drop in unemployment after corporate tax cuts.",
        "wrecked_quip": "Causal staggered DiD shows corporate tax-cut waves significantly lowered unemployment.",
    },
    {
        "id": "q04_corp_tax_fdi_myth",
        "pillar": "fiscal_debt",
        "axis": "market_freedom",
        "axis_sign": 1,
        "tag": "FDI MAGNET",
        "statement": "Cutting corporate tax rates automatically unleashes a sustained surge in net foreign direct investment (FDI).",
        "spicy_sub": "Every finance minister promises an FDI flood after a tax cut. Does the causal data actually show it?",
        "hypothesis_id": "did_corporate_tax_cut_wave_bx_klt_dinv_wd_gd_zs",
        "agree_matches_supported": True,
        "policy_key": "lower_corporate_capital_tax",
        "policy_invert": False,
        "confirmed_quip": "You dodged the supply-side overclaim: staggered DiD refutes a reliable net FDI surge.",
        "wrecked_quip": "Plot twist: staggered DiD refutes the FDI-surge promise even though domestic unemployment fell.",
    },
    {
        "id": "q05_debt_brake_rules",
        "pillar": "fiscal_debt",
        "axis": "monetary_fiscal_orthodoxy",
        "axis_sign": 1,
        "tag": "FISCAL RULES",
        "statement": "Constitutional debt brakes are mostly political theater—governments blow past them and debt keeps climbing anyway.",
        "spicy_sub": "Do hard constitutional fiscal rules like Switzerland's 2003 debt brake actually bend the debt curve?",
        "hypothesis_id": "sc_che_2003_debt_brake_debt",
        "agree_matches_supported": False,
        "policy_key": "debt_restraint_fiscal_rules",
        "policy_invert": True,
        "confirmed_quip": "Synthetic control confirms Switzerland's constitutional debt brake durably bent public debt below peers.",
        "wrecked_quip": "Not theater: synthetic control confirms the 2003 Swiss debt brake sharply lowered debt-to-GDP vs donors.",
    },
    {
        "id": "q06_gov_spend_multiplier",
        "pillar": "fiscal_debt",
        "axis": "market_freedom",
        "axis_sign": -1,
        "tag": "FISCAL STIMULUS",
        "statement": "Ramping up real government consumption per capita reliably lifts next-year real GDP per capita.",
        "spicy_sub": "Stripping out GDP-denominator illusions: does higher real state consumption actually pump output?",
        "hypothesis_id": "bal_twfe_pk_real_gov_cons_gdppc_global",
        "agree_matches_supported": True,
        "policy_key": "austerity_scarring",
        "policy_invert": False,
        "confirmed_quip": "Using denominator-free real levels, global TWFE refutes a positive next-year GDP lift from state consumption.",
        "wrecked_quip": "Refuted on denominator-free real series: higher real government consumption did not lift next-year GDP/cap.",
    },
    {
        "id": "q07_debt_150yr_drag",
        "pillar": "fiscal_debt",
        "axis": "monetary_fiscal_orthodoxy",
        "axis_sign": 1,
        "tag": "150-YEAR DEBT",
        "statement": "High public debt-to-GDP ratios don't hurt long-run growth—fears of sovereign debt drag are overstated.",
        "spicy_sub": "Across 150 years of Jordà-Schularick-Taylor macrohistory (1870-2020), does debt drag growth or not?",
        "hypothesis_id": "twfe_jst_debt_growth_1870_2020",
        "agree_matches_supported": False,
        "policy_key": "debt_restraint_fiscal_rules",
        "policy_invert": True,
        "confirmed_quip": "150 years of JST macrohistory confirms higher lagged debt-to-GDP predicts slower real per-capita growth.",
        "wrecked_quip": "150 years of JST data disagrees: higher lagged public debt-to-GDP significantly predicts slower growth.",
    },
    {
        "id": "q08_cbi_inflation",
        "pillar": "monetary_macro",
        "axis": "monetary_fiscal_orthodoxy",
        "axis_sign": 1,
        "tag": "CENTRAL BANKS",
        "statement": "Granting central banks political independence systematically anchors lower CPI inflation.",
        "spicy_sub": "Technocratic gold standard or neoliberal dogma? What happens when politicians lose control of the printing press?",
        "hypothesis_id": "pax_twfe_axis_cbi_inflation",
        "agree_matches_supported": True,
        "policy_key": "money_growth_inflation",
        "policy_invert": False,
        "confirmed_quip": "Policy-axis TWFE confirms shifts toward central bank independence systematically lower CPI inflation.",
        "wrecked_quip": "Policy-axis TWFE confirms independent central banks systematically deliver lower CPI inflation.",
    },
    {
        "id": "q09_money_printing_inflation",
        "pillar": "monetary_macro",
        "axis": "monetary_fiscal_orthodoxy",
        "axis_sign": 1,
        "tag": "MONETARY EXPANSION",
        "statement": "Expansionary monetary policy stances rarely cause meaningful consumer price inflation in modern economies.",
        "spicy_sub": "Is 'inflation is always and everywhere a monetary phenomenon' dead, or still alive in the panel data?",
        "hypothesis_id": "pax_twfe_axis_mon_exp_inflation",
        "agree_matches_supported": False,
        "policy_key": "money_growth_inflation",
        "policy_invert": True,
        "confirmed_quip": "Policy-axis TWFE confirms monetary-expansion policy stances significantly accelerate CPI inflation.",
        "wrecked_quip": "Friedman still has teeth: expansionary monetary policy stances reliably drive higher CPI inflation.",
    },
    {
        "id": "q10_credit_boom_npls",
        "pillar": "monetary_macro",
        "axis": "monetary_fiscal_orthodoxy",
        "axis_sign": 1,
        "tag": "CREDIT BOOMS",
        "statement": "Rapid private-credit booms systematically leave behind surging bad loans and banking fragility three years later.",
        "spicy_sub": "Austrian/Minsky warning: do rapid lending expansions end in clean growth or non-performing loans?",
        "hypothesis_id": "hs_twfe_bis_priv_credit_npl_global",
        "agree_matches_supported": True,
        "policy_key": "credit_boom_asset_bubble",
        "policy_invert": False,
        "confirmed_quip": "Global BIS credit panel confirms lagged private credit surges significantly raise bank NPL ratios 3 years out.",
        "wrecked_quip": "BIS panel data backs Minsky and Hayek: private credit booms systematically spike bad loans 3 years later.",
    },
    {
        "id": "q11_tariffs_hitech",
        "pillar": "growth_trade",
        "axis": "market_freedom",
        "axis_sign": 1,
        "tag": "TARIFFS & TECH",
        "statement": "Raising import tariffs shields domestic champions and boosts a country's high-tech export competitiveness.",
        "spicy_sub": "The neo-mercantilist comeback: do higher tariff walls actually build world-beating high-tech exporters?",
        "hypothesis_id": "ri_twfe_reg_tariff_hitech_exports_global",
        "agree_matches_supported": False,
        "policy_key": "trade_openness_prosperity",
        "policy_invert": True,
        "confirmed_quip": "Global WITS tariff regressions confirm higher applied tariffs reduce high-tech export competitiveness.",
        "wrecked_quip": "WITS panel data refutes the tariff-champions story: higher tariff walls drag high-tech exports down.",
    },
    {
        "id": "q12_state_gini_compression",
        "pillar": "living_standards",
        "axis": "market_freedom",
        "axis_sign": -1,
        "tag": "REDISTRIBUTION",
        "statement": "State-interventionist democratic-socialist policy waves do measurably compress income inequality (Gini).",
        "spicy_sub": "Whatever their growth trade-offs, do heavy state-interventionist episodes actually narrow the Gini gap?",
        "hypothesis_id": "es_state_intervention_wave_si_pov_gini",
        "agree_matches_supported": True,
        "policy_key": "financialization_inequality",
        "policy_invert": False,
        "confirmed_quip": "Quasi-experimental event study confirms state-interventionist waves measurably lower Gini inequality.",
        "wrecked_quip": "Honest data cuts both ways: event-study evidence confirms these waves do compress measured Gini.",
    },
    {
        "id": "q13_growth_crushes_poverty",
        "pillar": "living_standards",
        "axis": "market_freedom",
        "axis_sign": 1,
        "tag": "GROWTH VS DEGROWTH",
        "statement": "GDP growth is largely a mirage for the poor—rising GDP per capita does very little to cut extreme poverty.",
        "spicy_sub": "Degrowth thesis vs classical economics: does growing the pie actually lift the bottom?",
        "hypothesis_id": "twfe_gdppc_to_poverty_global",
        "agree_matches_supported": False,
        "policy_key": "growth_living_standards",
        "policy_invert": True,
        "confirmed_quip": "Global TWFE overwhelmingly confirms within-country GDP/capita growth slashes extreme poverty.",
        "wrecked_quip": "Global panel data demolishes the anti-growth claim: GDP/capita growth sharply crushes extreme poverty.",
    },
    {
        "id": "q14_green_mandate_drag",
        "pillar": "growth_trade",
        "axis": "market_freedom",
        "axis_sign": 1,
        "tag": "ENERGY MANDATES",
        "statement": "Strict environmental regulatory mandates act as a measurable near-term drag on real GDP per capita.",
        "spicy_sub": "Free-lunch 'green growth' or real economic trade-off? What does cross-country stringency data show?",
        "hypothesis_id": "ri_twfe_econ_env_str_gdppc_drag_global",
        "agree_matches_supported": True,
        "policy_key": "energy_mandate_economic_drag",
        "policy_invert": False,
        "confirmed_quip": "Cross-country TWFE confirms stricter coded environmental regulation acts as a near-term drag on real GDP/cap.",
        "wrecked_quip": "No free lunch in the panel: stricter environmental regulatory stringency shows a significant drag on GDP/cap.",
    },
]


def _load_school_metadata(legacy_root: Path | None) -> dict[str, dict[str, Any]]:
    """Read school metadata headers from bundled data/schools.yaml (or optional legacy positions/*.yaml)."""
    meta: dict[str, dict[str, Any]] = {}
    bundled_path = Path(__file__).resolve().parents[1] / "data" / "schools.yaml"
    if bundled_path.exists():
        try:
            entries = yaml.safe_load(bundled_path.read_text(encoding="utf-8")) or []
            for entry in entries:
                sid = entry.get("school_id")
                if sid:
                    meta[str(sid)] = dict(entry)
        except Exception:
            pass
    if legacy_root is None:
        return meta
    pos_dir = legacy_root / "positions"
    if not pos_dir.exists():
        return meta

    for f in sorted(pos_dir.glob("*.yaml")):
        if f.name.startswith("_"):
            continue
        header_lines: list[str] = []
        with f.open("r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("falsifiable_specific_claims:"):
                    break
                header_lines.append(line)
        try:
            doc = yaml.safe_load("".join(header_lines)) or {}
        except Exception:
            continue
        pid = doc.get("position_id")
        if not pid:
            continue
        mp = doc.get("map") or {}
        meta[str(pid)] = {
            "school_id": str(pid),
            "name": str(doc.get("school") or pid.replace("_", " ").title()),
            "short_name": str(doc.get("short_name") or doc.get("school") or pid),
            "family": str(mp.get("family") or ""),
            "origin_year": mp.get("origin_year"),
            "spectrum_x": mp.get("spectrum_x"),
            "parent_position_ids": list(mp.get("parent_position_ids") or []),
            "anti_link_ids": list(mp.get("anti_link_ids") or []),
            "proponents": [str(x) for x in (doc.get("proponents") or [])],
            "key_texts": [str(x) for x in (doc.get("key_texts") or [])],
            "steelman": str(doc.get("steelman") or "").strip(),
        }
    return meta


def _write_json(path: Path, payload: Any, *, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = _sanitize_json(payload)
    if compact:
        text = json.dumps(clean, sort_keys=True, separators=(",", ":"), allow_nan=False)
    else:
        text = json.dumps(clean, indent=2, sort_keys=True, allow_nan=False)
    path.write_text(text + "\n", encoding="utf-8")


def _school_outcome(verdict: str, expected_verdict: str, polarity: str) -> str:
    if verdict in ("INVALID_DESIGN", "INSUFFICIENT_DATA", "ERROR"):
        return "invalid"
    if verdict == "NULL":
        return "null"
    effective = verdict
    if polarity == "inverted":
        effective = "REFUTED" if verdict == "SUPPORTED" else "SUPPORTED"
    return "win" if effective == expected_verdict.upper() else "loss"


def export_site_data(
    lake: DataLake,
    specs: list[HypothesisSpec],
    out_dir: Path,
    *,
    snapshot_id: str | None = None,
    legacy_root: Path | None = None,
    reproduction_receipt_path: Path | None = None,
) -> dict[str, Any]:
    """Export the full deterministic JSON API powering the IESET v3 static website."""
    snap = snapshot_id or lake.latest_snapshot_id()
    if snap is None:
        raise RuntimeError("No snapshot found in DuckDB lake")

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Build canonical corpus report (single source of truth for all scoreboard math)
    report = build_corpus_report(lake, specs, snapshot_id=snap)
    spec_map = {s.hypothesis_id: s for s in specs}
    active_run_ids = {compute_run_id(s.spec_sha256(), snap) for s in specs}

    # 2. Load full RunRecord JSON for every active run from DuckDB
    run_rows = lake.con.execute(
        """
        SELECT run_id, hypothesis_id, record_json
        FROM runs
        WHERE snapshot_id = ?
        ORDER BY hypothesis_id
        """,
        [snap],
    ).fetchall()
    run_records: dict[str, dict[str, Any]] = {}
    for run_id, hid, rec_json in run_rows:
        if hid in spec_map and run_id in active_run_ids:
            run_records[hid] = json.loads(rec_json)

    # 3. Load canonical data lake catalog
    pub_rows = lake.con.execute(
        """
        SELECT publisher, COUNT(*) AS n_series, SUM(n_obs) AS total_obs,
               MIN(min_year) AS earliest_year, MAX(max_year) AS latest_year
        FROM series_catalog
        GROUP BY publisher
        ORDER BY n_series DESC, publisher ASC
        """
    ).fetchall()
    publishers = [
        {
            "publisher": r[0],
            "n_series": int(r[1]),
            "total_obs": int(r[2]),
            "earliest_year": int(r[3]) if r[3] is not None else None,
            "latest_year": int(r[4]) if r[4] is not None else None,
        }
        for r in pub_rows
    ]
    series_rows = lake.con.execute(
        """
        SELECT series_id, publisher, n_entities, n_obs, min_year, max_year, data_sha256
        FROM series_catalog
        ORDER BY publisher ASC, series_id ASC
        """
    ).fetchall()
    series_list = [
        {
            "series_id": r[0],
            "publisher": r[1],
            "n_entities": int(r[2]),
            "n_obs": int(r[3]),
            "min_year": int(r[4]) if r[4] is not None else None,
            "max_year": int(r[5]) if r[5] is not None else None,
            "data_sha256": r[6],
        }
        for r in series_rows
    ]
    total_obs = sum(p["total_obs"] for p in publishers)
    earliest_year = min((p["earliest_year"] for p in publishers if p["earliest_year"] is not None), default=None)
    latest_year = max((p["latest_year"] for p in publishers if p["latest_year"] is not None), default=None)

    # 4. Load reproduction receipt
    repro: dict[str, Any] = {}
    if reproduction_receipt_path and reproduction_receipt_path.exists():
        repro = json.loads(reproduction_receipt_path.read_text(encoding="utf-8"))

    # 5. Load legacy school metadata (steelmans, proponents, key texts)
    school_meta = _load_school_metadata(legacy_root)

    # 6. Precompute policy-matrix lookup signatures -> policy_key
    # Map (frozenset(sup), frozenset(ref)) -> list[policy_key]
    matrix_sig_map: dict[tuple[frozenset[str], frozenset[str]], list[str]] = defaultdict(list)
    for pkey, (sup, ref) in POLICY_DOCTRINE_MATRIX.items():
        matrix_sig_map[(frozenset(sup), frozenset(ref))].append(pkey)

    policy_emp: dict[str, dict[str, Any]] = {
        pkey: {
            "total_specs": 0,
            "families": set(),
            "supported": 0,
            "refuted": 0,
            "null": 0,
            "invalid": 0,
            "causal_qe": 0,
            "sample_hypothesis_ids": [],
        }
        for pkey in POLICY_DOCTRINE_MATRIX
    }

    # 7. Assemble per-school family details, hypotheses_index, and per-topic detail payloads
    school_fam_records: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    hypotheses_index: list[dict[str, Any]] = []
    by_topic_details: dict[str, dict[str, Any]] = defaultdict(dict)

    for spec in sorted(specs, key=lambda s: s.hypothesis_id):
        hid = spec.hypothesis_id
        rec = run_records.get(hid)
        if rec is None:
            continue
        est = rec["estimation"]
        verdict = rec["verdict"]
        tier = rec["awarded_tier"]
        eligible = is_scoreboard_eligible(spec)
        pillar = ECONOMIC_PILLAR_MAP.get(spec.topic, "growth_trade")

        # Match spec to policy mechanism(s)
        spec_sup: set[str] = set()
        spec_ref: set[str] = set()
        sp_list: list[dict[str, Any]] = []
        for sp in spec.school_predictions:
            eff_pred = sp.expected_verdict
            if sp.polarity == "inverted":
                eff_pred = "refuted" if eff_pred == "supported" else "supported"
            if eff_pred == "supported":
                spec_sup.add(sp.school_id)
            else:
                spec_ref.add(sp.school_id)
            outc = _school_outcome(verdict, sp.expected_verdict, sp.polarity)
            sp_list.append({
                "school_id": sp.school_id,
                "expected_verdict": sp.expected_verdict,
                "polarity": sp.polarity,
                "outcome": outc,
            })
            if eligible:
                school_fam_records[sp.school_id][spec.family_id].append({
                    "hypothesis_id": hid,
                    "family_id": spec.family_id,
                    "topic": spec.topic,
                    "pillar": pillar,
                    "claim": spec.claim,
                    "estimator": spec.design.estimator,
                    "verdict": verdict,
                    "awarded_tier": tier,
                    "estimate": est["estimate"],
                    "std_error": est["std_error"],
                    "p_value": est["p_value"],
                    "n_obs": est["n_obs"],
                    "n_entities": est["n_entities"],
                    "expected_verdict": eff_pred,
                    "outcome": outc,
                })

        matched_policies: list[str] = []
        sig = (frozenset(spec_sup), frozenset(spec_ref))
        inv_sig = (frozenset(spec_ref), frozenset(spec_sup))
        if sig in matrix_sig_map:
            matched_policies = list(matrix_sig_map[sig])
        elif inv_sig in matrix_sig_map:
            matched_policies = list(matrix_sig_map[inv_sig])
        elif eligible:
            # Fallback: best Jaccard overlap within matching pillar for legacy/regime suites
            best_pk: str | None = None
            best_score = 0.0
            for pkey, (psup, pref) in POLICY_DOCTRINE_MATRIX.items():
                if POLICY_META.get(pkey, {}).get("pillar") != pillar:
                    continue
                ps, pr = frozenset(psup), frozenset(pref)
                if not (ps and pr):
                    continue
                u1 = len((spec_sup | ps) | (spec_ref | pr))
                j_dir = (len(spec_sup & ps) + len(spec_ref & pr)) / max(u1, 1)
                j_inv = (len(spec_sup & pr) + len(spec_ref & ps)) / max(u1, 1)
                sc_j = max(j_dir, j_inv)
                if sc_j > best_score:
                    best_score = sc_j
                    best_pk = pkey
            if best_pk and best_score >= 0.40:
                matched_policies = [best_pk]

        for pkey in matched_policies:
            pe = policy_emp[pkey]
            pe["total_specs"] += 1
            pe["families"].add(spec.family_id)
            if verdict == "SUPPORTED":
                pe["supported"] += 1
            elif verdict == "REFUTED":
                pe["refuted"] += 1
            elif verdict == "NULL":
                pe["null"] += 1
            else:
                pe["invalid"] += 1
            if tier in HIGH_TIERS:
                pe["causal_qe"] += 1
            if len(pe["sample_hypothesis_ids"]) < 6:
                pe["sample_hypothesis_ids"].append(hid)

        hypotheses_index.append({
            "id": hid,
            "family_id": spec.family_id,
            "topic": spec.topic,
            "pillar": pillar,
            "estimator": spec.design.estimator,
            "claim": spec.claim,
            "verdict": verdict,
            "awarded_tier": tier,
            "scoreboard_eligible": eligible,
            "estimate": round(est["estimate"], 6) if est["estimate"] is not None else None,
            "std_error": round(est["std_error"], 6) if est["std_error"] is not None else None,
            "p_value": round(est["p_value"], 6) if est["p_value"] is not None else None,
            "n_obs": est["n_obs"],
            "n_entities": est["n_entities"],
            "n_periods": est["n_periods"],
            "n_schools": len(spec.school_predictions),
            "tags": list(spec.tags),
        })

        by_topic_details[spec.topic][hid] = {
            "hypothesis_id": hid,
            "family_id": spec.family_id,
            "topic": spec.topic,
            "pillar": pillar,
            "claim": spec.claim,
            "tags": list(spec.tags),
            "scoreboard_eligible": eligible,
            "policy_keys": matched_policies,
            "run_id": rec["run_id"],
            "spec_sha256": rec["spec_sha256"],
            "snapshot_id": rec["snapshot_id"],
            "engine_version": rec["engine_version"],
            "verdict": verdict,
            "awarded_tier": tier,
            "claimed_tier": spec.claimed_tier,
            "verdict_reason": rec["verdict_reason"],
            "estimate": est["estimate"],
            "std_error": est["std_error"],
            "p_value": est["p_value"],
            "ci_low": est["ci_low"],
            "ci_high": est["ci_high"],
            "n_obs": est["n_obs"],
            "n_entities": est["n_entities"],
            "n_periods": est["n_periods"],
            "elapsed_ms": rec["elapsed_ms"],
            "error": est["error"],
            "gates": est["gates"],
            "design": {
                "estimator": spec.design.estimator,
                "params": spec.design.params,
            },
            "sample": {
                "entities": list(spec.sample.entities),
                "exclude_entities": list(spec.sample.exclude_entities),
                "start_year": spec.sample.start_year,
                "end_year": spec.sample.end_year,
                "frequency": spec.sample.frequency,
                "min_obs": spec.sample.min_obs,
                "min_entities": spec.sample.min_entities,
            },
            "decision_rule": {
                "expected_direction": spec.decision_rule.expected_direction,
                "min_abs_effect": spec.decision_rule.min_abs_effect,
                "alpha": spec.decision_rule.alpha,
                "min_pretrend_p": spec.decision_rule.min_pretrend_p,
                "min_first_stage_f": spec.decision_rule.min_first_stage_f,
            },
            "variables": [
                {
                    "name": v.name,
                    "role": v.role,
                    "series_id": v.series_id,
                    "transform": v.transform,
                    "data_sha256": rec["series_hashes"].get(v.series_id),
                }
                for v in spec.variables
            ],
            "school_predictions": sp_list,
            "reproduce_cmd": f"python -m ieset reproduce --snapshot {snap} --workers 4",
        }

    # 8. Enrich scoreboard.json with school metadata and per-family audit records
    spec_sb_map = {r["school_id"]: r for r in report["spec_level_scoreboard"]}
    enriched_schools: list[dict[str, Any]] = []
    rank_counter = 0
    for row in report["school_scoreboard"]:
        sc = row["school_id"]
        if row["ranked"]:
            rank_counter += 1
        meta = school_meta.get(sc, {})
        spec_st = spec_sb_map.get(sc, {})

        # Collapse each family into a single representative audit entry
        fam_entries: list[dict[str, Any]] = []
        for fid, items in sorted(school_fam_records[sc].items()):
            valid_items = [it for it in items if it["outcome"] != "invalid"]
            if valid_items:
                fam_outcome = _score_family_votes([it["outcome"] for it in valid_items])
                high_items = [it for it in valid_items if it["awarded_tier"] in HIGH_TIERS]
                high_outcome = _score_family_votes([it["outcome"] for it in high_items]) if high_items else None
                # Pick highest-tier decisive spec as representative
                rep = sorted(
                    valid_items,
                    key=lambda it: (
                        1 if it["outcome"] in ("win", "loss") else 0,
                        TIER_RANK.get(it["awarded_tier"], 0),
                        it["n_obs"] or 0,
                    ),
                    reverse=True,
                )[0]
            else:
                fam_outcome = "invalid"
                high_outcome = None
                rep = items[0]

            fam_entries.append({
                "family_id": fid,
                "topic": rep["topic"],
                "pillar": rep["pillar"],
                "outcome": fam_outcome,
                "high_tier_outcome": high_outcome,
                "n_specs": len(items),
                "representative_hypothesis_id": rep["hypothesis_id"],
                "claim": rep["claim"],
                "estimator": rep["estimator"],
                "verdict": rep["verdict"],
                "awarded_tier": rep["awarded_tier"],
                "estimate": round(rep["estimate"], 6) if rep["estimate"] is not None else None,
                "std_error": round(rep["std_error"], 6) if rep["std_error"] is not None else None,
                "p_value": round(rep["p_value"], 6) if rep["p_value"] is not None else None,
                "n_obs": rep["n_obs"],
                "n_entities": rep["n_entities"],
                "expected_verdict": rep["expected_verdict"],
            })

        # Sort family audit list: wins/losses first, then high-tier, then id
        order_map = {"win": 0, "loss": 1, "mixed": 2, "null": 3, "invalid": 4}
        fam_entries.sort(
            key=lambda x: (
                order_map.get(x["outcome"], 9),
                -TIER_RANK.get(x["awarded_tier"], 0),
                x["family_id"],
            )
        )

        enriched_schools.append({
            "rank": rank_counter if row["ranked"] else None,
            "school_id": sc,
            "name": meta.get("name", sc.replace("_", " ").title()),
            "short_name": meta.get("short_name", sc.replace("_", " ").title()),
            "family": meta.get("family", ""),
            "origin_year": meta.get("origin_year"),
            "spectrum_x": meta.get("spectrum_x"),
            "proponents": meta.get("proponents", []),
            "key_texts": meta.get("key_texts", []),
            "steelman": meta.get("steelman", ""),
            **row,
            "decisive": row["wins"] + row["losses"],
            "spec_wins": spec_st.get("wins", 0),
            "spec_losses": spec_st.get("losses", 0),
            "spec_null": spec_st.get("null", 0),
            "spec_invalid": spec_st.get("invalid", 0),
            "families": fam_entries,
        })

    # 9. Build policy_matrix.json
    school_name_map = {s["school_id"]: s["short_name"] for s in enriched_schools}
    policy_rows: list[dict[str, Any]] = []
    for pkey, (sup, ref) in POLICY_DOCTRINE_MATRIX.items():
        pmeta = POLICY_META.get(pkey, {"label": pkey, "pillar": "growth_trade", "description": ""})
        pe = policy_emp[pkey]
        policy_rows.append({
            "policy_key": pkey,
            "label": pmeta["label"],
            "pillar": pmeta["pillar"],
            "description": pmeta["description"],
            "contested": bool(sup and ref),
            "supported_schools": list(sup),
            "refuted_schools": list(ref),
            "empirical": {
                "total_specs": pe["total_specs"],
                "unique_families": len(pe["families"]),
                "supported": pe["supported"],
                "refuted": pe["refuted"],
                "null": pe["null"],
                "invalid": pe["invalid"],
                "causal_qe": pe["causal_qe"],
                "sample_hypothesis_ids": pe["sample_hypothesis_ids"],
            },
        })

    # 10. Build summary.json
    cb = report["coverage_balance"]
    agree_denom = cb["two_spec_sign_agreement"] + cb["two_spec_sign_conflict"]
    agree_pct = round(100.0 * cb["two_spec_sign_agreement"] / agree_denom, 1) if agree_denom > 0 else None

    summary_payload = {
        "schema": "ieset-site-summary-v3",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "engine_version": ENGINE_VERSION,
        "snapshot_id": snap,
        "total_runs": report["total_runs"],
        "valid_graded_runs": report["valid_graded_runs"],
        "pass_rate": round(100.0 * report["valid_graded_runs"] / max(report["total_runs"], 1), 1),
        "total_compute_ms": report["total_compute_ms"],
        "verdict_counts": report["verdict_counts"],
        "tier_counts": report["tier_counts"],
        "estimator_counts": report["estimator_counts"],
        "by_topic": report["by_topic"],
        "by_estimator": report["by_estimator"],
        "coverage_balance": {
            **cb,
            "two_spec_agreement_pct": agree_pct,
            "ranked_schools": sum(1 for s in enriched_schools if s["ranked"]),
            "total_schools": len(enriched_schools),
            "min_ranked_decisive": MIN_RANKED_DECISIVE,
            "min_ranked_pillars": MIN_RANKED_PILLARS,
        },
        "lake": {
            "n_series": len(series_list),
            "total_obs": total_obs,
            "n_publishers": len(publishers),
            "earliest_year": earliest_year,
            "latest_year": latest_year,
        },
        "reproduction": {
            "exact_match": bool(repro.get("exact_match", False)),
            "checked": repro.get("checked", 0),
            "matched": repro.get("matched", 0),
            "mismatch_count": repro.get("mismatch_count", 0),
            "atol": repro.get("atol", 1e-10),
            "elapsed_seconds": repro.get("elapsed_seconds"),
            "verified_utc": repro.get("verified_utc"),
        },
    }

    # Write all static JSON outputs
    _write_json(out_dir / "summary.json", summary_payload)
    _write_json(
        out_dir / "scoreboard.json",
        {
            "schema": "ieset-site-scoreboard-v3",
            "snapshot_id": snap,
            "engine_version": ENGINE_VERSION,
            "min_ranked_decisive": MIN_RANKED_DECISIVE,
            "min_ranked_pillars": MIN_RANKED_PILLARS,
            "pillars": PILLAR_META,
            "schools": enriched_schools,
        },
    )
    _write_json(
        out_dir / "policy_matrix.json",
        {
            "schema": "ieset-site-policy-matrix-v3",
            "snapshot_id": snap,
            "pillars": PILLAR_META,
            "school_order": [s["school_id"] for s in enriched_schools],
            "school_names": school_name_map,
            "policies": policy_rows,
        },
    )
    _write_json(out_dir / "hypotheses_index.json", hypotheses_index, compact=True)
    topic_dir = out_dir / "hypotheses_by_topic"
    topic_dir.mkdir(parents=True, exist_ok=True)
    for topic, mapping in sorted(by_topic_details.items()):
        _write_json(topic_dir / f"{topic}.json", mapping, compact=True)

    _write_json(
        out_dir / "catalog.json",
        {
            "schema": "ieset-site-catalog-v3",
            "snapshot_id": snap,
            "total_series": len(series_list),
            "total_obs": total_obs,
            "n_publishers": len(publishers),
            "earliest_year": earliest_year,
            "latest_year": latest_year,
            "publishers": publishers,
            "series": series_list,
        },
        compact=True,
    )
    if repro:
        _write_json(out_dir / "reproduction.json", repro)

    # 11. Build quiz.json wired directly to live DuckDB anchor hypotheses & 16 schools
    all_details_by_id: dict[str, dict[str, Any]] = {}
    for topic_map in by_topic_details.values():
        all_details_by_id.update(topic_map)

    quiz_questions: list[dict[str, Any]] = []
    for idx_q, qa in enumerate(QUIZ_ANCHORS, start=1):
        hid = qa["hypothesis_id"]
        det = all_details_by_id.get(hid)
        if det is None:
            raise RuntimeError(f"Quiz anchor hypothesis {hid!r} not found in exported runs")

        # Determine whether Agree (+1) or Disagree (-1) aligns with the live empirical verdict
        verdict = det["verdict"]
        if verdict == "SUPPORTED":
            empirical_side = "agree" if qa["agree_matches_supported"] else "disagree"
        elif verdict == "REFUTED":
            empirical_side = "disagree" if qa["agree_matches_supported"] else "agree"
        else:
            empirical_side = "contested"

        # School stance vector for this statement (+1 = school agrees, -1 = school disagrees)
        psup, pref = POLICY_DOCTRINE_MATRIX[qa["policy_key"]]
        if qa["policy_invert"]:
            agree_schools = list(pref)
            disagree_schools = list(psup)
        else:
            agree_schools = list(psup)
            disagree_schools = list(pref)

        quiz_questions.append({
            "number": idx_q,
            "id": qa["id"],
            "pillar": qa["pillar"],
            "axis": qa["axis"],
            "axis_sign": qa["axis_sign"],
            "tag": qa["tag"],
            "statement": qa["statement"],
            "spicy_sub": qa["spicy_sub"],
            "empirical_side": empirical_side,
            "confirmed_quip": qa["confirmed_quip"],
            "wrecked_quip": qa["wrecked_quip"],
            "agree_schools": agree_schools,
            "disagree_schools": disagree_schools,
            "evidence": {
                "hypothesis_id": hid,
                "topic": det["topic"],
                "claim": det["claim"],
                "estimator": det["design"]["estimator"],
                "verdict": verdict,
                "awarded_tier": det["awarded_tier"],
                "estimate": round(det["estimate"], 4) if det["estimate"] is not None else None,
                "std_error": round(det["std_error"], 4) if det["std_error"] is not None else None,
                "p_value": round(det["p_value"], 6) if det["p_value"] is not None else None,
                "n_obs": det["n_obs"],
                "n_entities": det["n_entities"],
                "run_id": det["run_id"],
                "spec_sha256": det["spec_sha256"],
            },
        })

    quiz_school_refs = [
        {
            "school_id": s["school_id"],
            "name": s["name"],
            "short_name": s["short_name"],
            "rank": s["rank"],
            "directional_accuracy": s["directional_accuracy"],
            "wins": s["wins"],
            "losses": s["losses"],
            "net_score": s["net_score"],
            "spectrum_x": s["spectrum_x"],
        }
        for s in enriched_schools
    ]

    _write_json(
        out_dir / "quiz.json",
        {
            "schema": "ieset-site-quiz-v3",
            "snapshot_id": snap,
            "engine_version": ENGINE_VERSION,
            "total_corpus_runs": report["total_runs"],
            "questions": quiz_questions,
            "schools": quiz_school_refs,
        },
    )

    return {
        "out_dir": str(out_dir),
        "snapshot_id": snap,
        "hypotheses_exported": len(hypotheses_index),
        "topics_exported": len(by_topic_details),
        "schools_exported": len(enriched_schools),
        "ranked_schools": sum(1 for s in enriched_schools if s["ranked"]),
        "series_exported": len(series_list),
    }
