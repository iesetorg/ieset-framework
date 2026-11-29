"""Systematic Domain Hypothesis Corpus Generator & Legacy v1 Compiler for IESET v3.

Builds a clean, strictly typed, multi-estimator empirical hypothesis corpus
anchored exclusively to verified canonical series present in the DataLake.
Zero prose-parsing; every spec declares explicit variables, transforms,
estimators, diagnostic thresholds, decision rules, and school attributions.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import yaml

from .lake import DataLake
from .schema import HypothesisSpec


def _write_yaml_suite(path: Path, specs: list[dict[str, Any]]) -> int:
    # Strictly validate every spec before writing a single byte
    validated: list[dict[str, Any]] = []
    seen: set[str] = set()
    for d in specs:
        hid = d["hypothesis_id"]
        if hid in seen:
            continue
        spec = HypothesisSpec.from_dict(d)
        seen.add(hid)
        validated.append(spec.to_dict())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(validated, sort_keys=False, allow_unicode=True, width=110),
        encoding="utf-8",
    )
    return len(validated)


def _sp(school: str, expected: str = "supported", polarity: str = "aligned") -> dict[str, str]:
    return {"school_id": school, "expected_verdict": expected, "polarity": polarity}


def _spec(
    *,
    hid: str,
    topic: str,
    family_id: str,
    claim: str,
    claimed_tier: str,
    estimator: str,
    params: dict[str, Any],
    entities: list[str],
    start_year: int,
    end_year: int,
    variables: list[dict[str, Any]],
    direction: str,
    min_abs_effect: float = 0.0,
    alpha: float = 0.05,
    min_obs: int = 20,
    min_entities: int = 2,
    min_pretrend_p: float = 0.10,
    min_first_stage_f: float = 10.0,
    max_pre_rmspe_ratio: float | None = None,
    prior: float = 0.55,
    tags: list[str] | None = None,
    schools: list[dict[str, str]] | None = None,
    exclude_entities: list[str] | None = None,
    provenance: dict[str, Any] | None = None,
) -> dict[str, Any]:
    rule: dict[str, Any] = {
        "expected_direction": direction,
        "min_abs_effect": min_abs_effect,
        "alpha": alpha,
        "min_pretrend_p": min_pretrend_p,
        "min_first_stage_f": min_first_stage_f,
    }
    if max_pre_rmspe_ratio is not None:
        rule["max_pre_rmspe_ratio"] = max_pre_rmspe_ratio
    return {
        "schema_version": "ieset-v3",
        "hypothesis_id": hid,
        "topic": topic,
        "family_id": family_id,
        "claim": claim,
        "claimed_tier": claimed_tier,
        "design": {"estimator": estimator, "params": params},
        "sample": {
            "entities": entities,
            "start_year": start_year,
            "end_year": end_year,
            "frequency": "A",
            "min_obs": min_obs,
            "min_entities": min_entities,
            "exclude_entities": exclude_entities or [],
        },
        "variables": variables,
        "decision_rule": rule,
        "prior_confidence": prior,
        "tags": tags or [],
        "school_predictions": schools or [],
        "provenance": provenance or {"origin": "ieset_v3_battery"},
    }


# ---------------------------------------------------------------------------
# Suite 1: Canonical Natural Experiments & Structural Breaks
# ---------------------------------------------------------------------------

def _build_natural_experiments(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    # 1A. Bilateral comparative natural experiments
    bilateral_cases = [
        # (id, topic, claim, treated, comp, series, transform, y0, y1, dir, schools)
        (
            "nat_chile_vs_venezuela_gdppc", "institutional_quality",
            "Chile outperformed Venezuela in cumulative log real GDP per capita over 1999-2023.",
            ["CHL"], ["VEN"], "wdi:NY.GDP.PCAP.KD", "log", 1999, 2023, "+",
            [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian"), _sp("marxist_leninist", "refuted")],
        ),
        (
            "nat_chile_vs_venezuela_maddison", "institutional_quality",
            "Chile outperformed Venezuela in Maddison historical log GDP per capita over 1999-2022.",
            ["CHL"], ["VEN"], "maddison:gdppc", "log", 1999, 2018, "+",
            [_sp("classical_liberal"), _sp("chicago_monetarism")],
        ),
        (
            "nat_botswana_vs_zimbabwe_gdppc", "institutional_quality",
            "Botswana outperformed Zimbabwe in cumulative log real GDP per capita over 1980-2023.",
            ["BWA"], ["ZWE"], "wdi:NY.GDP.PCAP.KD", "log", 1980, 2023, "+",
            [_sp("institutionalism"), _sp("classical_liberal"), _sp("chicago_monetarism")],
        ),
        (
            "nat_botswana_vs_zimbabwe_post2000", "institutional_quality",
            "Botswana diverged sharply ahead of Zimbabwe in log real GDP per capita after 2000.",
            ["BWA"], ["ZWE"], "wdi:NY.GDP.PCAP.KD", "log", 1998, 2023, "+",
            [],  # sensitivity check on nat_botswana_vs_zimbabwe_gdppc — no double-count
        ),
        (
            "nat_singapore_vs_malaysia_gdppc", "growth",
            "Singapore outperformed Malaysia in cumulative log real GDP per capita over 1965-2023.",
            ["SGP"], ["MYS"], "wdi:NY.GDP.PCAP.KD", "log", 1965, 2023, "+",
            [_sp("classical_liberal"), _sp("developmentalism"), _sp("chicago_monetarism")],
        ),
        (
            "nat_korea_vs_philippines_gdppc", "growth",
            "South Korea dramatically outperformed the Philippines in log real GDP per capita over 1960-2023.",
            ["KOR"], ["PHL"], "wdi:NY.GDP.PCAP.KD", "log", 1960, 2023, "+",
            [_sp("developmentalism"), _sp("classical_liberal")],
        ),
        (
            "nat_cuba_vs_domrep_gdppc", "growth",
            "Dominican Republic outperformed Cuba in cumulative log real GDP per capita over 1970-2023.",
            ["DOM"], ["CUB"], "wdi:NY.GDP.PCAP.KD", "log", 1970, 2023, "+",
            [_sp("classical_liberal"), _sp("austrian"), _sp("marxist_leninist", "refuted")],
        ),
        (
            "nat_cuba_vs_domrep_life_exp", "healthcare",
            "Cuba maintained higher life expectancy than the Dominican Republic over 1970-2023.",
            ["CUB"], ["DOM"], "wdi:SP.DYN.LE00.IN", "level", 1970, 2023, "+",
            [_sp("marxist_leninist"), _sp("classical_liberal", "refuted"), _sp("austrian", "refuted")],
        ),
        (
            "nat_cuba_vs_domrep_infant_mortality", "healthcare",
            "Cuba maintained lower infant mortality than the Dominican Republic over 1970-2023.",
            ["CUB"], ["DOM"], "wdi:SP.DYN.IMRT.IN", "level", 1970, 2023, "-",
            [_sp("marxist_leninist"), _sp("classical_liberal", "refuted"), _sp("austrian", "refuted")],
        ),
        (
            "nat_post_soviet_reformers_vs_laggards_gdppc", "institutional_quality",
            "Rapid post-Soviet market reformers (EST, POL, CZE, LTU, LVA) outperformed state-retention peers (BLR, UKR, RUS) in log GDP per capita over 1995-2023.",
            ["EST", "POL", "CZE", "LTU", "LVA"], ["BLR", "UKR", "RUS"], "wdi:NY.GDP.PCAP.KD", "log", 1995, 2023, "+",
            [_sp("classical_liberal"), _sp("austrian"), _sp("ordoliberal"), _sp("marxist_leninist", "refuted")],
        ),
        (
            "nat_post_soviet_reformers_vs_laggards_life_exp", "healthcare",
            "Post-Soviet market reformers achieved larger gains in life expectancy than state-retention peers over 1995-2023.",
            ["EST", "POL", "CZE", "LTU", "LVA"], ["BLR", "UKR", "RUS"], "wdi:SP.DYN.LE00.IN", "level", 1995, 2023, "+",
            [_sp("classical_liberal"), _sp("ordoliberal")],
        ),
        (
            "nat_asian_convergence_vs_western_2000_2023", "growth",
            "Emerging Asian economies (CHN, IND, VNM, KHM, IDN, BGD) outgrew Western advanced economies in cumulative log GDP per capita over 2000-2023.",
            ["CHN", "IND", "VNM", "KHM", "IDN", "BGD"], ["USA", "GBR", "DEU", "FRA", "ITA", "CAN"],
            "wdi:NY.GDP.PCAP.KD", "log", 2000, 2023, "+",
            [_sp("developmentalism"), _sp("new_keynesian"), _sp("classical_liberal")],
        ),
        (
            "nat_mauritius_vs_ssa_gdppc", "trade",
            "Mauritius export-oriented liberalization outperformed Sub-Saharan African peers in log GDP per capita over 1980-2023.",
            ["MUS"], ["KEN", "GHA", "SEN", "TZA", "ZMB", "CIV", "CMR"], "wdi:NY.GDP.PCAP.KD", "log", 1980, 2023, "+",
            [_sp("classical_liberal"), _sp("developmentalism")],
        ),
        (
            "nat_ireland_vs_eu_gdppc", "fiscal",
            "Ireland outperformed Eurozone peers in cumulative log real GDP per capita over 1987-2023.",
            ["IRL"], ["DEU", "FRA", "ITA", "ESP", "BEL", "NLD"], "wdi:NY.GDP.PCAP.KD", "log", 1987, 2023, "+",
            [_sp("classical_liberal"), _sp("chicago_monetarism")],
        ),
        (
            "nat_nordic_vs_anglo_gini", "distribution",
            "Nordic economies maintained lower Gini inequality than Anglo-Saxon economies over 1990-2023.",
            ["DNK", "FIN", "NOR", "SWE"], ["USA", "GBR", "AUS", "CAN"], "wdi:SI.POV.GINI", "level", 1990, 2023, "-",
            [_sp("social_democratic")],  # uncontested first-order transfer compression — calibration only
        ),
        (
            "nat_nordic_vs_anglo_life_exp", "healthcare",
            "Nordic economies maintained higher mean life expectancy than Anglo-Saxon economies over 1990-2023.",
            ["DNK", "FIN", "NOR", "SWE"], ["USA", "GBR", "AUS", "CAN"], "wdi:SP.DYN.LE00.IN", "level", 1990, 2023, "+",
            [_sp("social_democratic")],
        ),
        (
            "nat_costa_rica_vs_usa_life_exp", "healthcare",
            "Costa Rica achieved comparable or higher life expectancy gains relative to the United States over 1980-2023.",
            ["CRI"], ["USA"], "wdi:SP.DYN.LE00.IN", "level", 1980, 2023, "+",
            [_sp("social_democratic"), _sp("degrowth")],
        ),
        (
            "nat_vietnam_vs_philippines_gdppc", "growth",
            "Vietnam post-Doi-Moi outperformed the Philippines in cumulative log GDP per capita over 1986-2023.",
            ["VNM"], ["PHL"], "wdi:NY.GDP.PCAP.KD", "log", 1986, 2023, "+",
            [_sp("developmentalism"), _sp("market_socialist")],
        ),
    ]

    for cid, topic, claim, trt, cmp_e, sid, tr, y0, y1, direction, schools in bilateral_cases:
        if sid not in avail:
            continue
        mode = "mean_diff" if ("maintained" in claim.lower()) else "cumulative_diff"
        specs.append(_spec(
            hid=cid,
            topic=topic,
            family_id=cid,
            claim=claim,
            claimed_tier="descriptive",
            estimator="bilateral",
            params={"treated_entities": trt, "comparator_entities": cmp_e, "mode": mode, "window_years": 3},
            entities=sorted(set(trt + cmp_e)),
            start_year=y0,
            end_year=y1,
            variables=[{"name": "y", "role": "outcome", "series_id": sid, "transform": tr}],
            direction=direction,
            min_obs=10,
            min_entities=2,
            alpha=0.05,
            prior=0.75,
            tags=["natural_experiment", "bilateral"],
            schools=schools,
        ))

    # 1B. Synthetic Control quasi-experimental case studies
    synth_cases = [
        # (hid, topic, claim, treated, event_yr, donors_group, series, transform, y0, y1, dir, demean, schools)
        (
            "sc_venezuela_chavismo_1999_gdppc", "institutional_quality",
            "Following the 1999 Chavismo regime shift, Venezuela's log real GDP per capita fell below its synthetic Latin American donor counterfactual.",
            "VEN", 1999, ["LATAM"], "wdi:NY.GDP.PCAP.KD", "log", 1980, 2022, "-", False,
            [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"), _sp("marxist_leninist", "refuted")],
        ),
        (
            "sc_chile_1975_reform_gdppc", "growth",
            "Following mid-1970s market liberalization, Chile's long-run log real GDP per capita rose above its synthetic Latin American counterfactual.",
            "CHL", 1975, ["LATAM"], "wdi:NY.GDP.PCAP.KD", "log", 1960, 2015, "+", False,
            [_sp("chicago_monetarism"), _sp("classical_liberal")],
        ),
        (
            "sc_ireland_1987_reform_gdppc", "fiscal",
            "Following 1987 fiscal stabilization and low-tax integration, Ireland's log real GDP per capita rose above its synthetic OECD counterfactual.",
            "IRL", 1987, ["OECD"], "wdi:NY.GDP.PCAP.KD", "log", 1970, 2019, "+", False,
            [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("ordoliberal")],
        ),
        (
            "sc_poland_1990_transition_gdppc", "institutional_quality",
            "Following 1990 Balcerowicz market reforms, Poland's log GDP per capita outperformed its synthetic counterfactual.",
            "POL", 1990, ["GLOBAL"], "maddison:gdppc", "log", 1970, 2018, "+", True,
            [_sp("classical_liberal"), _sp("ordoliberal"), _sp("austrian")],
        ),
        (
            "sc_china_1978_deng_reform_gdppc", "growth",
            "Following 1978 Deng Xiaoping market opening, China's log real GDP per capita accelerated above its synthetic counterfactual.",
            "CHN", 1978, ["ASIA_EM", "LATAM", "AFRICA"], "wdi:NY.GDP.PCAP.KD", "log", 1962, 2018, "+", False,
            [_sp("developmentalism"), _sp("classical_liberal"), _sp("market_socialist")],
        ),
        (
            "sc_china_2001_wto_exports", "trade",
            "Following 2001 WTO accession, China's log real GDP per capita exceeded its synthetic emerging-market counterfactual.",
            "CHN", 2001, ["ASIA_EM", "LATAM", "EMERGING"], "wdi:NY.GDP.PCAP.KD", "log", 1985, 2022, "+", True,
            [_sp("classical_liberal"), _sp("developmentalism")],
        ),
        (
            "sc_india_1991_liberalization_gdppc", "growth",
            "Following 1991 trade and industrial liberalization, India's log real GDP per capita rose above its synthetic counterfactual.",
            "IND", 1991, ["ASIA_EM", "AFRICA", "LATAM"], "wdi:NY.GDP.PCAP.KD", "log", 1970, 2022, "+", False,
            [_sp("classical_liberal"), _sp("developmentalism")],
        ),
        (
            "sc_india_1991_trade_openness", "trade",
            "Following 1991 liberalization, India's trade-to-GDP share rose above its synthetic counterfactual.",
            "IND", 1991, ["ASIA_EM", "AFRICA", "LATAM"], "wdi:NE.TRD.GNFS.ZS", "level", 1970, 2022, "+", False,
            [_sp("classical_liberal"), _sp("chicago_monetarism")],
        ),
        (
            "sc_vietnam_1986_doi_moi_gdppc", "growth",
            "Following 1986 Doi Moi market reforms, Vietnam's log GDP per capita outperformed its synthetic developing-country counterfactual.",
            "VNM", 1986, ["ASIA_EM", "AFRICA", "LATAM"], "maddison:gdppc", "log", 1970, 2018, "+", False,
            [_sp("developmentalism"), _sp("market_socialist"), _sp("classical_liberal")],
        ),
        (
            "sc_mauritius_1980_epz_gdppc", "trade",
            "Following export-processing-zone liberalization around 1980, Mauritius outperformed its synthetic African counterfactual in log GDP per capita.",
            "MUS", 1980, ["AFRICA"], "wdi:NY.GDP.PCAP.KD", "log", 1965, 2020, "+", True,
            [_sp("classical_liberal"), _sp("developmentalism")],
        ),
        (
            "sc_zimbabwe_2000_land_seizure_gdppc", "institutional_quality",
            "Following 2000 fast-track land expropriation, Zimbabwe's log real GDP per capita collapsed below its synthetic African counterfactual.",
            "ZWE", 2000, ["AFRICA"], "wdi:NY.GDP.PCAP.KD", "log", 1980, 2018, "-", False,
            [_sp("institutionalism"), _sp("classical_liberal"), _sp("austrian")],
        ),
        (
            "sc_sweden_1993_fiscal_reform_gdppc", "fiscal",
            "Following 1993 post-crisis fiscal rules and deregulation, Sweden's log real GDP per capita outperformed its synthetic OECD counterfactual.",
            "SWE", 1993, ["OECD"], "wdi:NY.GDP.PCAP.KD", "log", 1975, 2019, "+", False,
            [_sp("ordoliberal"), _sp("social_democratic"), _sp("new_keynesian")],
        ),
        (
            "sc_australia_1983_hawke_keating_gdppc", "regulatory",
            "Following 1983 Hawke-Keating floating FX and deregulation reforms, Australia's log GDP per capita outperformed its synthetic OECD counterfactual.",
            "AUS", 1983, ["OECD"], "wdi:NY.GDP.PCAP.KD", "log", 1965, 2015, "+", False,
            [_sp("classical_liberal"), _sp("new_keynesian")],
        ),
        (
            "sc_uk_1979_thatcher_gdppc", "regulatory",
            "Following 1979 market deregulation and privatization, UK log real GDP per capita rose relative to its synthetic OECD counterfactual.",
            "GBR", 1979, ["OECD"], "wdi:NY.GDP.PCAP.KD", "log", 1960, 2007, "+", False,
            [_sp("chicago_monetarism"), _sp("classical_liberal"), _sp("post_keynesian", "refuted")],
        ),
        (
            "sc_germany_2003_hartz_unemployment", "labour",
            "Following 2003-2005 Agenda 2010 / Hartz labour market reforms, Germany's unemployment rate fell below its synthetic OECD counterfactual.",
            "DEU", 2004, ["OECD"], "wdi:SL.UEM.TOTL.ZS", "level", 1991, 2019, "-", True,
            [_sp("ordoliberal"), _sp("classical_liberal"), _sp("post_keynesian", "refuted")],
        ),
        (
            "sc_japan_1991_bubble_burst_gdppc", "monetary",
            "Following the 1991 asset-bubble collapse, Japan's log real GDP per capita lagged its synthetic OECD counterfactual.",
            "JPN", 1991, ["OECD"], "wdi:NY.GDP.PCAP.KD", "log", 1970, 2019, "-", False,
            [_sp("post_keynesian"), _sp("austrian"), _sp("new_keynesian")],
        ),
        (
            "sc_greece_2010_sovereign_crisis_gdppc", "fiscal",
            "Following the 2010 sovereign debt crisis and austerity adjustment, Greece's log real GDP per capita fell sharply below its synthetic OECD counterfactual.",
            "GRC", 2010, ["OECD"], "wdi:NY.GDP.PCAP.KD", "log", 1990, 2022, "-", False,
            [_sp("post_keynesian"), _sp("new_keynesian"), _sp("mmt")],
        ),
        (
            "sc_italy_1999_euro_adoption_gdppc", "monetary",
            "Following 1999 Eurozone adoption, Italy's log real GDP per capita underperformed its synthetic non-Euro OECD counterfactual.",
            "ITA", 1999, ["USA", "GBR", "CAN", "AUS", "NZL", "JPN", "CHE", "NOR", "SWE", "DNK", "KOR", "ISR", "ITA"],
            "wdi:NY.GDP.PCAP.KD", "log", 1975, 2019, "-", False,
            [_sp("post_keynesian"), _sp("mmt"), _sp("chicago_monetarism")],
        ),
        (
            "sc_argentina_2002_default_gdppc", "monetary",
            "Following the 2001-2002 convertibility collapse and default, Argentina's inflation accelerated above its synthetic LATAM counterfactual.",
            "ARG", 2002, ["LATAM"], "imf_weo:PCPIPCH", "log1p", 1992, 2022, "+", True,
            [_sp("chicago_monetarism"), _sp("austrian")],
        ),
        (
            "sc_estonia_1992_flat_tax_reform_gdppc", "fiscal",
            "Following 1992-1994 currency board and flat-tax liberalization, Estonia outperformed synthetic European/post-Soviet donors in log GDP per capita.",
            "EST", 1994, ["CEE", "POST_SOVIET", "OECD"], "maddison:gdppc", "log", 1980, 2018, "+", True,
            [_sp("classical_liberal"), _sp("ordoliberal")],
        ),
        (
            "sc_canada_1989_nafta_trade_gdppc", "trade",
            "Following 1989 CUSFTA / 1994 NAFTA trade integration, Canada's trade-to-GDP share rose above its synthetic OECD counterfactual.",
            "CAN", 1989, ["OECD"], "wdi:NE.TRD.GNFS.ZS", "level", 1970, 2015, "+", False,
            [_sp("classical_liberal"), _sp("chicago_monetarism")],
        ),
        (
            "sc_mexico_1994_nafta_trade", "trade",
            "Following 1994 NAFTA entry, Mexico's trade-to-GDP share rose above its synthetic Latin American counterfactual.",
            "MEX", 1994, ["LATAM"], "wdi:NE.TRD.GNFS.ZS", "level", 1975, 2019, "+", False,
            [_sp("classical_liberal"), _sp("chicago_monetarism")],
        ),
        (
            "sc_singapore_1965_independence_gdppc", "growth",
            "Following 1965 open-trade institutional buildout, Singapore outperformed its synthetic Asian/emerging counterfactual in log GDP per capita.",
            "SGP", 1968, ["ASIA_EM", "LATAM", "SGP"], "wdi:NY.GDP.PCAP.KD", "log", 1960, 2015, "+", True,
            [_sp("classical_liberal"), _sp("developmentalism")],
        ),
        (
            "sc_nz_1984_rogernomics_inflation", "monetary",
            "Following 1984-1990 deregulation and inflation targeting, New Zealand's CPI inflation fell below its synthetic OECD counterfactual.",
            "NZL", 1990, ["OECD"], "wdi:FP.CPI.TOTL.ZG", "level", 1970, 2015, "-", True,
            [_sp("chicago_monetarism"), _sp("new_keynesian")],
        ),
    ]

    for hid, topic, claim, trt, eyr, grp, sid, tr, y0, y1, direction, demean, schools in synth_cases:
        if sid not in avail:
            continue
        ents = sorted(set(grp + [trt]))
        specs.append(_spec(
            hid=hid,
            topic=topic,
            family_id=hid,
            claim=claim,
            claimed_tier="quasi_experimental",
            estimator="synth_control",
            params={
                "treated_entity": trt,
                "event_year": eyr,
                "demean": demean,
                "min_pre_years": 5,
                "min_post_years": 5,
                "max_pre_rmspe_ratio": 0.45,
            },
            entities=ents,
            start_year=y0,
            end_year=y1,
            variables=[{"name": "y", "role": "outcome", "series_id": sid, "transform": tr}],
            direction=direction,
            alpha=0.15,  # permutation p-value resolution with ~10-20 donors
            min_obs=30,
            min_entities=5,
            max_pre_rmspe_ratio=0.45,
            prior=0.70,
            tags=["natural_experiment", "synthetic_control"],
            schools=schools,
        ))

    # 1C. Single-country structural break time-series tests
    ts_breaks = [
        ("ts_usa_volcker_1981_disinflation", "monetary", "USA", 1982, "wdi:FP.CPI.TOTL.ZG", "level", 1965, 2000, "-", "level_shift",
         "Following the 1979-1981 Volcker tightening, US CPI inflation fell sharply in 1982-2000 relative to 1965-1981.",
         [_sp("chicago_monetarism"), _sp("new_keynesian")]),
        ("ts_chn_deng_1978_growth_accel", "growth", "CHN", 1978, "wdi:NY.GDP.PCAP.KD.ZG", "level", 1961, 2015, "+", "level_shift",
         "Post-1978 Deng Xiaoping reforms shifted China's annual real GDP per capita growth rate upward.",
         [_sp("developmentalism"), _sp("classical_liberal"), _sp("market_socialist")]),
        ("ts_ind_1991_reform_growth_accel", "growth", "IND", 1991, "wdi:NY.GDP.PCAP.KD.ZG", "level", 1965, 2019, "+", "level_shift",
         "Post-1991 liberalization shifted India's annual real GDP per capita growth rate upward.",
         [_sp("classical_liberal"), _sp("developmentalism")]),
        ("ts_ind_1991_reform_trade_share", "trade", "IND", 1991, "wdi:NE.TRD.GNFS.ZS", "level", 1965, 2019, "+", "level_shift",
         "Post-1991 liberalization structurally raised India's trade-to-GDP ratio.",
         [_sp("classical_liberal")]),
        ("ts_usa_1971_fiat_inflation_shift", "monetary", "USA", 1971, "wdi:FP.CPI.TOTL.ZG", "level", 1960, 1990, "+", "level_shift",
         "Ending Bretton Woods gold convertibility in 1971 coincided with higher average US CPI inflation in 1971-1990.",
         [_sp("austrian"), _sp("chicago_monetarism")]),
        ("ts_jpn_1991_stagnation_growth_drop", "monetary", "JPN", 1991, "wdi:NY.GDP.PCAP.KD.ZG", "level", 1965, 2019, "-", "level_shift",
         "Following the 1991 asset bubble burst, Japan's annual real GDP per capita growth fell permanently.",
         [_sp("post_keynesian"), _sp("austrian")]),
        ("ts_ven_1999_chavismo_inflation", "monetary", "VEN", 1999, "imf_weo:PCPIPCH", "log1p", 1980, 2022, "+", "level_shift",
         "Venezuela's inflation regime shifted sharply higher under post-1999 fiscal-monetary dominance.",
         [_sp("chicago_monetarism"), _sp("austrian")]),
        ("ts_deu_2005_hartz_unemployment", "labour", "DEU", 2005, "wdi:SL.UEM.TOTL.ZS", "level", 1991, 2019, "-", "level_shift",
         "Germany's unemployment rate shifted downward after the 2003-2005 Hartz labour reforms.",
         [_sp("ordoliberal"), _sp("classical_liberal")]),
        ("ts_chn_2005_renewable_share", "energy", "CHN", 2006, "owid:share-electricity-renewables", "level", 1990, 2024, "+", "slope_change",
         "Following China's 2005 Renewable Energy Law, the upward trend in China's renewable electricity share accelerated.",
         [_sp("developmentalism"), _sp("eco_socialist")]),
        ("ts_deu_2000_energiewende_renewables", "energy", "DEU", 2000, "owid:share-electricity-renewables", "level", 1985, 2024, "+", "slope_change",
         "Following Germany's 2000 EEG feed-in tariff, renewable electricity share growth accelerated.",
         [_sp("eco_socialist"), _sp("social_democratic")]),
        ("ts_gbr_1997_boe_independence_inflation", "monetary", "GBR", 1997, "wdi:FP.CPI.TOTL.ZG", "level", 1970, 2019, "-", "level_shift",
         "Following 1997 Bank of England operational independence, UK average CPI inflation fell.",
         [_sp("new_keynesian"), _sp("chicago_monetarism")]),
        ("ts_bra_1994_plano_real_inflation", "monetary", "BRA", 1995, "imf_weo:PCPIPCH", "log1p", 1980, 2015, "-", "level_shift",
         "Following Brazil's 1994 Plano Real currency stabilization, log inflation fell permanently.",
         [_sp("chicago_monetarism"), _sp("new_keynesian")]),
        ("ts_swe_1993_fiscal_rule_debt", "fiscal", "SWE", 1996, "imf_weo:GGXWDG_NGDP", "level", 1980, 2019, "-", "slope_change",
         "Following Sweden's mid-1990s fiscal surplus framework, public debt-to-GDP reversed onto a downward trajectory.",
         [_sp("ordoliberal"), _sp("social_democratic")]),
        ("ts_irl_1987_fiscal_consolidation_growth", "fiscal", "IRL", 1987, "wdi:NY.GDP.PCAP.KD.ZG", "level", 1970, 2007, "+", "level_shift",
         "Following Ireland's 1987 fiscal consolidation and openness strategy, real GDP per capita growth accelerated.",
         [_sp("classical_liberal"), _sp("ordoliberal")]),
    ]

    for hid, topic, ent, byr, sid, tr, y0, y1, direction, mode, claim, schools in ts_breaks:
        if sid not in avail:
            continue
        specs.append(_spec(
            hid=hid,
            topic=topic,
            family_id=hid,
            claim=claim,
            claimed_tier="descriptive",
            estimator="time_series_break",
            params={"break_year": byr, "mode": mode, "include_trend": (mode == "slope_change"), "hac_lags": 3},
            entities=[ent],
            start_year=y0,
            end_year=y1,
            variables=[{"name": "y", "role": "outcome", "series_id": sid, "transform": tr}],
            direction=direction,
            min_obs=12,
            min_entities=1,
            alpha=0.05,
            prior=0.75,
            tags=["structural_break", "time_series"],
            schools=schools,
        ))

    return specs


# ---------------------------------------------------------------------------
# Suite 2: Staggered Policy Waves (Callaway-Sant'Anna DiD + Event Study)
# ---------------------------------------------------------------------------

def _build_staggered_waves(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    waves = [
        (
            "wto_accession", "trade",
            {"CHN": 2001, "EST": 1999, "LVA": 1999, "LTU": 2001, "HRV": 2000, "JOR": 2000, "OMN": 2000, "SAU": 2005, "VNM": 2007, "UKR": 2008, "RUS": 2012},
            ["GLOBAL"], 1990, 2022,
            [
                ("wdi:NE.TRD.GNFS.ZS", "level", "+", "WTO accession raises trade-to-GDP share.", [_sp("classical_liberal"), _sp("chicago_monetarism")]),
                ("wdi:NY.GDP.PCAP.KD", "log", "+", "WTO accession raises real GDP per capita.", [_sp("classical_liberal"), _sp("developmentalism")]),
                ("wdi:BX.KLT.DINV.WD.GD.ZS", "level", "+", "WTO accession increases net FDI inflows (% GDP).", [_sp("classical_liberal")]),
                ("wdi:NE.EXP.GNFS.ZS", "level", "+", "WTO accession raises exports as a share of GDP.", [_sp("classical_liberal"), _sp("developmentalism")]),
                ("wdi:NV.IND.MANF.ZS", "level", "+", "WTO accession expands manufacturing share of GDP.", [_sp("developmentalism")]),
                ("wdi:SP.DYN.LE00.IN", "level", "+", "WTO accession is followed by gains in life expectancy.", [_sp("classical_liberal")]),
                ("wdi:FP.CPI.TOTL.ZG", "log1p", "-", "WTO accession lowers domestic consumer price inflation.", [_sp("classical_liberal")]),
            ],
        ),
        (
            "inflation_targeting", "monetary",
            {"NZL": 1990, "CAN": 1991, "GBR": 1992, "SWE": 1993, "AUS": 1993, "CZE": 1998, "POL": 1998, "BRA": 1999, "CHL": 1999, "COL": 1999, "ZAF": 2000, "MEX": 2001, "NOR": 2001, "HUN": 2001, "PER": 2002, "PHL": 2002, "IDN": 2005, "TUR": 2006},
            ["OECD", "EMERGING", "LATAM"], 1982, 2022,
            [
                ("wdi:FP.CPI.TOTL.ZG", "log1p", "-", "Adopting central bank inflation targeting reduces CPI inflation.", [_sp("new_keynesian"), _sp("chicago_monetarism"), _sp("mmt", "refuted")]),
                ("imf_weo:PCPIPCH", "log1p", "-", "Adopting inflation targeting reduces IMF WEO headline inflation.", [_sp("new_keynesian"), _sp("chicago_monetarism")]),
                ("wdi:NY.GDP.PCAP.KD.ZG", "level", "+", "Inflation targeting does not depress and modestly supports real GDP per capita growth.", [_sp("new_keynesian")]),
                ("wdi:SL.UEM.TOTL.ZS", "level", "-", "Inflation targeting lowers unemployment over the medium run.", [_sp("new_keynesian"), _sp("post_keynesian", "refuted")]),
                ("fraser_efw:sound_money", "level", "+", "Inflation targeting improves Fraser Sound Money scores.", [_sp("chicago_monetarism"), _sp("new_keynesian")]),
                ("imf_weo:GGXWDG_NGDP", "level", "-", "Inflation targeting curbs public debt accumulation (% GDP).", [_sp("ordoliberal")]),
            ],
        ),
        (
            "eu_eastern_enlargement", "trade",
            {"POL": 2004, "CZE": 2004, "HUN": 2004, "SVK": 2004, "SVN": 2004, "EST": 2004, "LVA": 2004, "LTU": 2004, "ROU": 2007, "BGR": 2007, "HRV": 2013},
            ["OECD", "CEE", "POST_SOVIET"], 1995, 2023,
            [
                ("wdi:NY.GDP.PCAP.KD", "log", "+", "EU eastern enlargement raised log real GDP per capita in acceding states.", [_sp("classical_liberal"), _sp("ordoliberal"), _sp("institutionalism")]),
                ("wdi:NE.TRD.GNFS.ZS", "level", "+", "EU eastern enlargement expanded trade openness (% GDP).", [_sp("classical_liberal")]),
                ("wdi:SL.UEM.TOTL.ZS", "level", "-", "EU eastern enlargement reduced unemployment in acceding states.", [_sp("classical_liberal"), _sp("ordoliberal")]),
                ("wgi:RL.EST", "level", "+", "EU eastern enlargement strengthened WGI Rule of Law.", [_sp("institutionalism"), _sp("ordoliberal")]),
                ("wgi:CC.EST", "level", "+", "EU eastern enlargement improved WGI Control of Corruption.", [_sp("institutionalism")]),
                ("wdi:SP.DYN.LE00.IN", "level", "+", "EU eastern enlargement raised life expectancy in acceding states.", [_sp("social_democratic"), _sp("classical_liberal")]),
                ("wdi:EN.GHG.CO2.PC.CE.AR5", "level", "-", "EU eastern enlargement reduced CO2 emissions per capita.", [_sp("eco_socialist"), _sp("social_democratic")]),
            ],
        ),
        (
            "euro_adoption", "monetary",
            {"AUT": 1999, "BEL": 1999, "DEU": 1999, "ESP": 1999, "FIN": 1999, "FRA": 1999, "IRL": 1999, "ITA": 1999, "NLD": 1999, "PRT": 1999, "GRC": 2001, "SVN": 2007, "SVK": 2009, "EST": 2011, "LVA": 2014, "LTU": 2015},
            ["OECD", "EU"], 1990, 2022,
            [
                ("wdi:NE.TRD.GNFS.ZS", "level", "+", "Euro adoption increased trade openness among Eurozone members.", [_sp("ordoliberal"), _sp("new_keynesian")]),
                ("wdi:FP.CPI.TOTL.ZG", "level", "-", "Euro adoption reduced CPI inflation relative to non-Euro OECD peers.", [_sp("ordoliberal"), _sp("chicago_monetarism")]),
                ("wdi:NY.GDP.PCAP.KD", "log", "+", "Euro adoption raised real GDP per capita relative to non-Euro OECD peers.", [_sp("ordoliberal"), _sp("post_keynesian", "refuted"), _sp("mmt", "refuted")]),
                ("wdi:SL.UEM.TOTL.ZS", "level", "+", "Loss of monetary sovereignty under the Euro raised unemployment relative to non-Euro peers.", [_sp("post_keynesian"), _sp("mmt"), _sp("ordoliberal", "refuted")]),
                ("imf_weo:GGXWDG_NGDP", "level", "+", "Euro adoption was followed by higher public debt-to-GDP ratios relative to non-Euro OECD.", [_sp("mmt"), _sp("post_keynesian")]),
            ],
        ),
        (
            "democratic_transition", "institutional_quality",
            {"ARG": 1983, "BRA": 1985, "PHL": 1986, "KOR": 1988, "CHL": 1990, "POL": 1990, "HUN": 1990, "CZE": 1990, "GHA": 1993, "ZAF": 1994, "IDN": 1999, "MEX": 2000, "PER": 2001},
            ["GLOBAL"], 1972, 2019,
            [
                ("wdi:NY.GDP.PCAP.KD", "log", "+", "Democratic transitions raise long-run log real GDP per capita (Acemoglu et al. 2019).", [_sp("institutionalism"), _sp("social_democratic")]),
                ("wdi:SP.DYN.IMRT.IN", "level", "-", "Democratic transitions accelerate reductions in infant mortality.", [_sp("institutionalism"), _sp("social_democratic")]),
                ("wdi:SE.SEC.ENRR", "level", "+", "Democratic transitions expand secondary school enrollment.", [_sp("institutionalism"), _sp("social_democratic")]),
                ("wdi:GC.TAX.TOTL.GD.ZS", "level", "+", "Democratic transitions expand fiscal tax capacity (% GDP).", [_sp("institutionalism")]),
                ("wdi:NE.TRD.GNFS.ZS", "level", "+", "Democratic transitions increase trade openness.", [_sp("classical_liberal"), _sp("institutionalism")]),
                ("fraser_efw:summary_index", "level", "+", "Democratic transitions improve economic freedom scores.", [_sp("classical_liberal"), _sp("institutionalism")]),
            ],
        ),
        (
            "banking_crisis_onset", "monetary",
            {"FIN": 1991, "SWE": 1991, "MEX": 1994, "JPN": 1997, "KOR": 1997, "THA": 1997, "IDN": 1997, "ARG": 2001, "TUR": 2000, "USA": 2008, "GBR": 2008, "ESP": 2008, "IRL": 2008, "GRC": 2008, "ISL": 2008},
            ["OECD", "EMERGING"], 1985, 2020,
            [
                ("wdi:NY.GDP.PCAP.KD", "log", "-", "Systemic banking crises cause persistent log GDP per capita losses.", [_sp("post_keynesian"), _sp("new_keynesian"), _sp("austrian")]),
                ("wdi:SL.UEM.TOTL.ZS", "level", "+", "Systemic banking crises persistently elevate unemployment.", [_sp("post_keynesian"), _sp("new_keynesian")]),
                ("imf_weo:GGXWDG_NGDP", "level", "+", "Systemic banking crises sharply raise public debt-to-GDP ratios.", [_sp("austrian"), _sp("post_keynesian"), _sp("ordoliberal")]),
                ("wdi:FS.AST.PRVT.GD.ZS", "level", "-", "Systemic banking crises trigger sustained private credit deleveraging.", [_sp("post_keynesian"), _sp("austrian")]),
                ("imf_weo:NID_NGDP", "level", "-", "Systemic banking crises depress aggregate investment (% GDP).", [_sp("post_keynesian"), _sp("new_keynesian")]),
            ],
        ),
    ]

    for wave_id, topic, cohorts, ents, y0, y1, outcomes in waves:
        for sid, tr, direction, claim, schools in outcomes:
            if sid not in avail:
                continue
            short_s = sid.split(":")[1].lower().replace(".", "_")
            # 1) Callaway-Sant'Anna Staggered DiD
            specs.append(_spec(
                hid=f"did_{wave_id}_{short_s}",
                topic=topic,
                family_id=f"{wave_id}_{short_s}",
                claim=f"[Staggered DiD] {claim}",
                claimed_tier="causal_identified",
                estimator="did_staggered",
                params={"cohorts": cohorts, "control_group": "not_yet_treated", "max_horizon": 7, "pre_periods": 4},
                entities=ents,
                start_year=y0,
                end_year=y1,
                variables=[{"name": "y", "role": "outcome", "series_id": sid, "transform": tr}],
                direction=direction,
                min_obs=40,
                min_entities=8,
                alpha=0.05,
                min_pretrend_p=0.10,
                prior=0.60,
                tags=["staggered_did", wave_id],
                schools=schools,
            ))
            # 2) Dynamic Event Study (two-spec cross-check!)
            specs.append(_spec(
                hid=f"es_{wave_id}_{short_s}",
                topic=topic,
                family_id=f"{wave_id}_{short_s}",
                claim=f"[Event Study] {claim}",
                claimed_tier="quasi_experimental",
                estimator="event_study",
                params={"events": cohorts, "pre_window": 4, "post_window": 7},
                entities=ents,
                start_year=y0,
                end_year=y1,
                variables=[{"name": "y", "role": "outcome", "series_id": sid, "transform": tr}],
                direction=direction,
                min_obs=40,
                min_entities=8,
                alpha=0.05,
                min_pretrend_p=0.10,
                prior=0.60,
                tags=["event_study", wave_id],
                schools=schools,
            ))

    return specs


# ---------------------------------------------------------------------------
# Suite 3: Instrumental Variables (JST Trilemma IV + Lagged-Endogeneity IV)
# ---------------------------------------------------------------------------

def _build_iv_specs(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    # 3A. Jordà-Schularick-Taylor Monetary Trilemma IV (jst:jsttrilemmaiv -> jst:stir)
    if "jst:jsttrilemmaiv" in avail and "jst:stir" in avail:
        jst_outcomes = [
            ("jst:rgdpmad", "pct_change", "-", "Monetary tightening (instrumented by Trilemma IV) slows real GDP growth.", [_sp("new_keynesian"), _sp("chicago_monetarism")]),
            ("jst:cpi", "pct_change", "-", "Monetary tightening (Trilemma IV) reduces CPI inflation.", [_sp("chicago_monetarism"), _sp("new_keynesian")]),
            ("jst:hpnom", "pct_change", "-", "Monetary tightening (Trilemma IV) cools nominal house price growth.", [_sp("austrian"), _sp("new_keynesian")]),
            ("jst:tloans", "pct_change", "-", "Monetary tightening (Trilemma IV) slows total private credit growth.", [_sp("austrian"), _sp("post_keynesian")]),
            ("jst:tmort", "pct_change", "-", "Monetary tightening (Trilemma IV) slows mortgage credit expansion.", [_sp("austrian"), _sp("new_keynesian")]),
            ("jst:ltrate", "level", "+", "Short-term rate hikes (Trilemma IV) pass through into long-term bond yields.", [_sp("new_keynesian"), _sp("chicago_monetarism")]),
            ("jst:bond_rate", "level", "+", "Short-term rate hikes (Trilemma IV) lift sovereign bond rates.", [_sp("new_keynesian")]),
            ("jst:unemp", "level", "+", "Monetary tightening (Trilemma IV) raises unemployment (short-run Phillips trade-off).", [_sp("new_keynesian"), _sp("post_keynesian")]),
            ("jst:rconsbarro", "pct_change", "-", "Monetary tightening (Trilemma IV) dampens real consumption growth.", [_sp("new_keynesian")]),
            ("jst:iy", "level", "-", "Monetary tightening (Trilemma IV) reduces the investment-to-GDP ratio.", [_sp("austrian"), _sp("new_keynesian")]),
            ("jst:eq_tr", "level", "-", "Monetary tightening (Trilemma IV) lowers real equity total returns.", [_sp("austrian"), _sp("chicago_monetarism")]),
            ("jst:money", "pct_change", "-", "Monetary tightening (Trilemma IV) slows broad money growth.", [_sp("chicago_monetarism")]),
        ]
        for era_name, y0, y1 in [("full_1870_2020", 1870, 2020), ("postwar_1950_2020", 1950, 2020), ("fiat_1971_2020", 1971, 2020)]:
            for out_s, out_tr, direction, claim, schools in jst_outcomes:
                if out_s not in avail:
                    continue
                short_o = out_s.split(":")[1]
                specs.append(_spec(
                    hid=f"iv_jst_trilemma_{short_o}_{era_name}",
                    topic="monetary",
                    family_id=f"jst_trilemma_{short_o}",
                    claim=f"[{era_name}] {claim}",
                    claimed_tier="causal_identified",
                    estimator="iv_2sls",
                    params={"entity_fe": True, "time_fe": True},
                    entities=["GLOBAL"],
                    start_year=y0,
                    end_year=y1,
                    variables=[
                        {"name": "y", "role": "outcome", "series_id": out_s, "transform": out_tr},
                        {"name": "rate", "role": "treatment", "series_id": "jst:stir", "transform": "level"},
                        {"name": "z", "role": "instrument", "series_id": "jst:jsttrilemmaiv", "transform": "level"},
                    ],
                    direction=direction,
                    min_obs=80,
                    min_entities=8,
                    min_first_stage_f=10.0,
                    prior=0.65,
                    tags=["iv_2sls", "jst_trilemma"],
                    schools=schools,
                ))

    # 3B. Lagged-regressor IV (lag3 instrumenting endogenous contemporaneous level) across macro panels
    iv_pairs = [
        ("trade_openness_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wdi:NE.TRD.GNFS.ZS", "level", "+",
         "Trade openness (lag-3 IV) raises real GDP per capita.", [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("property_rights_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:legal_system_property_rights", "level", "+",
         "Legal system & property rights (lag-3 IV) raise real GDP per capita.", [_sp("institutionalism"), _sp("classical_liberal"), _sp("austrian")]),
        ("rule_of_law_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "wgi:RL.EST", "level", "+",
         "Rule of Law (lag-3 IV) raises real GDP per capita.", [_sp("institutionalism"), _sp("ordoliberal")]),
        ("rule_of_law_fdi", "institutional_quality", "wdi:BX.KLT.DINV.WD.GD.ZS", "level", "wgi:RL.EST", "level", "+",
         "Rule of Law (lag-3 IV) attracts higher FDI inflows (% GDP).", [_sp("institutionalism"), _sp("classical_liberal")]),
        ("debt_gdppc_growth", "fiscal", "imf_weo:NGDP_RPCH", "level", "imf_weo:GGXWDG_NGDP", "level", "-",
         "Higher public debt-to-GDP (lag-3 IV) slows real GDP growth.", [_sp("ordoliberal"), _sp("chicago_monetarism"), _sp("mmt", "refuted")]),
        ("gov_spending_growth", "fiscal", "wdi:NY.GDP.PCAP.KD.ZG", "level", "imf_weo:GGX_NGDP", "level", "-",
         "Higher general government spending share (lag-3 IV) slows real GDP per capita growth.", [_sp("classical_liberal"), _sp("austrian"), _sp("post_keynesian", "refuted")]),
        ("money_growth_inflation", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "wdi:FM.LBL.BMNY.ZG", "log1p", "+",
         "Broad money growth (lag-2 IV) drives CPI inflation.", [_sp("chicago_monetarism"), _sp("austrian")]),
        ("human_capital_tfp", "growth", "pwt:rtfpna", "log", "pwt:hc", "log", "+",
         "Human capital accumulation (lag-3 IV) increases total factor productivity.", [_sp("new_keynesian"), _sp("social_democratic"), _sp("institutionalism")]),
        ("tariff_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wits:weighted_mean_applied_tariff", "level", "-",
         "Higher applied tariff rates (lag-3 IV) reduce real GDP per capita.", [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("developmentalism", "refuted")]),
        ("capital_openness_fdi", "trade", "wdi:BX.KLT.DINV.WD.GD.ZS", "level", "chinn_ito:kaopen", "level", "+",
         "Capital account openness (lag-3 IV) increases FDI inflows.", [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("renewables_co2_pc", "energy", "wdi:EN.GHG.CO2.PC.CE.AR5", "log", "owid:share-electricity-renewables", "level", "-",
         "Higher renewable electricity share (lag-3 IV) lowers CO2 emissions per capita.", [_sp("eco_socialist"), _sp("social_democratic")]),
        ("private_credit_gdppc", "monetary", "wdi:NY.GDP.PCAP.KD", "log", "wdi:FS.AST.PRVT.GD.ZS", "log", "+",
         "Financial deepening (private credit % GDP, lag-3 IV) supports real GDP per capita.", [_sp("new_keynesian"), _sp("classical_liberal")]),
        ("democracy_infant_mort", "institutional_quality", "wdi:SP.DYN.IMRT.IN", "log", "polity5:polity2", "level", "-",
         "Higher democracy scores (lag-3 IV) reduce infant mortality.", [_sp("institutionalism"), _sp("social_democratic")]),
        ("education_spend_hdi", "healthcare", "undp_hdi:hdi", "level", "wdi:SE.XPD.TOTL.GD.ZS", "level", "+",
         "Public education spending (% GDP, lag-3 IV) raises Human Development Index.", [_sp("social_democratic"), _sp("new_keynesian")]),
    ]

    for pid, topic, y_s, y_tr, x_s, x_tr, direction, claim, schools in iv_pairs:
        if y_s not in avail or x_s not in avail:
            continue
        for grp_name, grp in [("global", ["GLOBAL"]), ("oecd", ["OECD"]), ("emerging", ["EMERGING", "LATAM", "ASIA_EM"])]:
            specs.append(_spec(
                hid=f"iv_lag_{pid}_{grp_name}",
                topic=topic,
                family_id=f"iv_{pid}",
                claim=f"[{grp_name.upper()}] {claim}",
                claimed_tier="quasi_experimental",
                estimator="iv_2sls",
                params={"entity_fe": True, "time_fe": True},
                entities=grp,
                start_year=1990,
                end_year=2023,
                variables=[
                    {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                    {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
                    {"name": "z", "role": "instrument", "series_id": x_s, "transform": "lag2" if "money" in pid else "lag3"},
                ],
                direction=direction,
                min_obs=60,
                min_entities=10,
                min_first_stage_f=10.0,
                prior=0.60,
                tags=["iv_2sls", "lagged_iv", grp_name],
                schools=schools,
            ))

    return specs


# ---------------------------------------------------------------------------
# Suite 4: Jordà Local Projections Impulse Responses (h = 1, 3, 5)
# ---------------------------------------------------------------------------

def _build_local_projections(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    lp_pairs = [
        # (id, topic, y_s, y_tr, x_s, x_tr, dir, y0, y1, claim, schools)
        ("money_to_cpi", "monetary", "wdi:FP.CPI.TOTL", "log", "wdi:FM.LBL.BMNY.ZG", "level", "+", 1975, 2023,
         "Broad money growth shocks cumulatively raise the consumer price level.", [_sp("chicago_monetarism"), _sp("austrian")]),
        ("money_to_gdp", "monetary", "wdi:NY.GDP.PCAP.KD", "log", "wdi:FM.LBL.BMNY.ZG", "level", "+", 1975, 2023,
         "Broad money growth shocks raise short-to-medium-run real GDP per capita.", [_sp("new_keynesian"), _sp("post_keynesian")]),
        ("gov_spend_to_gdp", "fiscal", "wdi:NY.GDP.PCAP.KD", "log", "derived:imf_real_gov_spend_pc", "pct_change", "+", 1985, 2023,
         "Increases in real government spending per capita (denominator-free) stimulate cumulative real GDP per capita.", [_sp("new_keynesian"), _sp("post_keynesian"), _sp("mmt"), _sp("austrian", "refuted")]),
        ("gov_spend_to_debt", "fiscal", "imf_weo:GGXWDG_NGDP", "level", "derived:imf_real_gov_spend_pc", "pct_change", "+", 1985, 2023,
         "Increases in real government spending per capita cumulatively raise public debt-to-GDP.", [_sp("ordoliberal"), _sp("chicago_monetarism")]),
        ("gov_spend_to_cpi", "fiscal", "imf_weo:PCPI", "log", "derived:imf_real_gov_spend_pc", "pct_change", "+", 1985, 2023,
         "Increases in real government spending per capita raise the price level.", [_sp("chicago_monetarism"), _sp("austrian")]),
        ("gov_spend_to_invest", "fiscal", "derived:wdi_real_priv_invest_pc", "log", "derived:imf_real_gov_spend_pc", "pct_change", "-", 1985, 2023,
         "Increases in real government spending per capita crowd out real private investment per capita.", [_sp("classical_liberal"), _sp("austrian"), _sp("post_keynesian", "refuted"), _sp("mmt", "refuted")]),
        ("deficit_to_gdp", "fiscal", "wdi:NY.GDP.PCAP.KD", "log", "imf_weo:GGXCNL_NGDP", "diff", "-", 1985, 2023,
         "Fiscal balance improvements (surplus/austerity) contract short-run real GDP per capita.", [_sp("post_keynesian"), _sp("new_keynesian"), _sp("ordoliberal", "refuted")]),
        ("deficit_to_ca", "fiscal", "imf_weo:BCA_NGDPD", "level", "imf_weo:GGXCNL_NGDP", "diff", "+", 1985, 2023,
         "Fiscal balance improvements strengthen the current account (twin-deficits mechanism).", [_sp("new_keynesian"), _sp("chicago_monetarism")]),
        ("debt_to_gdp", "fiscal", "wdi:NY.GDP.PCAP.KD", "log", "imf_weo:GGXWDG_NGDP", "diff", "-", 1985, 2023,
         "Public debt surges depress subsequent cumulative real GDP per capita.", [_sp("ordoliberal"), _sp("chicago_monetarism"), _sp("mmt", "refuted")]),
        ("credit_to_gdp", "monetary", "wdi:NY.GDP.PCAP.KD", "log", "wdi:FS.AST.PRVT.GD.ZS", "diff", "-", 1975, 2023,
         "Rapid private credit expansions predict subsequent medium-run output slowdowns (boom-bust).", [_sp("austrian"), _sp("post_keynesian")]),
        ("credit_to_cpi", "monetary", "wdi:FP.CPI.TOTL", "log", "wdi:FS.AST.PRVT.GD.ZS", "diff", "+", 1975, 2023,
         "Private credit expansions raise the consumer price level.", [_sp("austrian"), _sp("chicago_monetarism")]),
        ("trade_to_gdp", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wdi:NE.TRD.GNFS.ZS", "diff", "+", 1970, 2023,
         "Trade openness expansions raise cumulative real GDP per capita.", [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("tariff_to_gdp", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wits:weighted_mean_applied_tariff", "diff", "-", 1988, 2022,
         "Applied tariff hikes reduce subsequent cumulative real GDP per capita.", [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("tariff_to_exports", "trade", "wdi:NE.EXP.GNFS.ZS", "level", "wits:weighted_mean_applied_tariff", "diff", "-", 1988, 2022,
         "Applied tariff hikes depress subsequent exports (% GDP).", [_sp("classical_liberal")]),
        ("fdi_to_gdp", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wdi:BX.KLT.DINV.WD.GD.ZS", "diff", "+", 1975, 2023,
         "FDI inflow surges raise cumulative real GDP per capita.", [_sp("classical_liberal"), _sp("developmentalism")]),
        ("efw_to_gdp", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:summary_index", "diff", "+", 1980, 2023,
         "Improvements in economic freedom raise cumulative real GDP per capita.", [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian")]),
        ("prop_rights_to_gdp", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:legal_system_property_rights", "diff", "+", 1980, 2023,
         "Strengthening property rights raises cumulative real GDP per capita.", [_sp("institutionalism"), _sp("classical_liberal"), _sp("austrian")]),
        ("rol_to_gdp", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "wgi:RL.EST", "diff", "+", 1996, 2023,
         "Rule-of-law improvements raise cumulative real GDP per capita.", [_sp("institutionalism"), _sp("ordoliberal")]),
        ("rol_to_invest", "institutional_quality", "imf_weo:NID_NGDP", "level", "wgi:RL.EST", "diff", "+", 1996, 2023,
         "Rule-of-law improvements raise domestic investment (% GDP).", [_sp("institutionalism"), _sp("classical_liberal")]),
        ("sound_money_to_cpi", "monetary", "wdi:FP.CPI.TOTL", "log", "fraser_efw:sound_money", "diff", "-", 1980, 2023,
         "Improvements in sound-money institutions reduce cumulative price-level growth.", [_sp("chicago_monetarism"), _sp("austrian")]),
        ("kaopen_to_gdp", "trade", "wdi:NY.GDP.PCAP.KD", "log", "chinn_ito:kaopen", "diff", "+", 1975, 2021,
         "Capital account liberalization raises cumulative real GDP per capita.", [_sp("classical_liberal"), _sp("post_keynesian", "refuted")]),
        ("polity_to_gdp", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "polity5:polity2", "diff", "+", 1970, 2020,
         "Democratization improvements raise medium-run real GDP per capita.", [_sp("institutionalism"), _sp("social_democratic")]),
        ("renewables_to_co2", "energy", "wdi:EN.GHG.CO2.PC.CE.AR5", "log", "owid:share-electricity-renewables", "diff", "-", 1990, 2023,
         "Increases in renewable electricity share reduce cumulative CO2 per capita.", [_sp("eco_socialist"), _sp("social_democratic")]),
        ("jst_rate_to_gdp", "monetary", "jst:rgdpmad", "log", "jst:stir", "diff", "-", 1950, 2020,
         "Short-term policy rate hikes contract cumulative real GDP per capita (JST macrohistory).", [_sp("new_keynesian"), _sp("chicago_monetarism")]),
        ("jst_rate_to_hp", "housing_finance", "jst:hpnom", "log", "jst:stir", "diff", "-", 1950, 2020,
         "Short-term interest rate hikes depress cumulative nominal house prices (JST macrohistory).", [_sp("austrian"), _sp("new_keynesian")]),
        ("jst_credit_to_hp", "housing_finance", "jst:hpnom", "log", "jst:tloans", "pct_change", "+", 1950, 2020,
         "Private credit surges inflate cumulative nominal house prices (JST macrohistory).", [_sp("austrian"), _sp("post_keynesian")]),
        ("jst_credit_to_gdp", "monetary", "jst:rgdpmad", "log", "jst:tloans", "pct_change", "-", 1950, 2020,
         "Credit booms predict medium-run cumulative output slowdowns (JST macrohistory).", [_sp("austrian"), _sp("post_keynesian")]),
        ("jst_money_to_cpi", "monetary", "jst:cpi", "log", "jst:money", "pct_change", "+", 1950, 2020,
         "Broad money growth shocks cumulatively lift the CPI level (JST macrohistory).", [_sp("chicago_monetarism"), _sp("austrian")]),
    ]

    for lid, topic, y_s, y_tr, x_s, x_tr, direction, y0, y1, claim, schools in lp_pairs:
        if y_s not in avail or x_s not in avail:
            continue
        sample_sets = [("global", ["GLOBAL"])] if lid.startswith("jst_") else [
            ("global", ["GLOBAL"]), ("oecd", ["OECD"]), ("emerging", ["EMERGING", "LATAM", "ASIA_EM"])
        ]
        for sname, ents in sample_sets:
            for h in (1, 3, 5):
                # Horizon-appropriate attribution:
                # - Credit boom-bust (ABCT/Minsky) predicts medium-run bust (h>=3), NOT h=1 boom!
                # - Real gov spending has contemporaneous h=1 procyclical simultaneity; score at h>=3 only.
                h_schools = schools
                if h == 1 and lid in (
                    "credit_to_gdp", "jst_credit_to_gdp",
                    "gov_spend_to_gdp", "gov_spend_to_invest", "gov_spend_to_cpi",
                ):
                    h_schools = []
                specs.append(_spec(
                    hid=f"lp_{lid}_{sname}_h{h}",
                    topic=topic,
                    family_id=f"lp_{lid}_{sname}",
                    claim=f"[{sname.upper()}, h={h}y] {claim}",
                    claimed_tier="associational",
                    estimator="local_proj",
                    params={"horizon": h, "max_horizon": h, "cumulative": True, "lags": 2, "entity_fe": True, "time_fe": True},
                    entities=ents,
                    start_year=y0,
                    end_year=y1,
                    variables=[
                        {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                        {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
                    ],
                    direction=direction,
                    min_obs=40,
                    min_entities=8,
                    prior=0.60,
                    tags=["local_projection", f"h{h}", sname],
                    schools=h_schools,
                ))

    return specs


# ---------------------------------------------------------------------------
# Suite 5: Long-Run Cross-Country Period-Mean Associations (HC3, 1 obs/country)
# ---------------------------------------------------------------------------

def _build_period_growth(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    pg_pairs = [
        ("friedman_m2_inflation", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "wdi:FM.LBL.BMNY.ZG", "log1p", "+",
         "Long-run country-average broad money growth predicts long-run CPI inflation (Friedman quantity theory).",
         [_sp("chicago_monetarism"), _sp("austrian"), _sp("new_keynesian")]),
        ("efw_summary_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:summary_index", "level", "+",
         "Higher average economic freedom is associated with higher long-run log GDP per capita.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian")]),
        ("efw_proprights_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:legal_system_property_rights", "level", "+",
         "Stronger average property rights are associated with higher long-run log GDP per capita.",
         [_sp("institutionalism"), _sp("classical_liberal"), _sp("austrian")]),
        ("efw_proprights_tfp", "growth", "pwt:rtfpna", "log", "fraser_efw:legal_system_property_rights", "level", "+",
         "Stronger average property rights are associated with higher total factor productivity.",
         [_sp("institutionalism"), _sp("classical_liberal")]),
        ("efw_sound_money_inflation", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "fraser_efw:sound_money", "level", "-",
         "Higher average Fraser Sound Money scores predict lower long-run CPI inflation.",
         [_sp("chicago_monetarism"), _sp("austrian")]),
        ("efw_trade_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:freedom_to_trade_internationally", "level", "+",
         "Greater average freedom to trade internationally predicts higher long-run GDP per capita.",
         [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("wgi_rol_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "wgi:RL.EST", "level", "+",
         "Higher average Rule of Law predicts higher long-run GDP per capita.",
         [_sp("institutionalism"), _sp("ordoliberal"), _sp("classical_liberal")]),
        ("wgi_corruption_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "wgi:CC.EST", "level", "+",
         "Stronger Control of Corruption predicts higher long-run GDP per capita.",
         [_sp("institutionalism"), _sp("ordoliberal")]),
        ("wgi_goveff_hdi", "institutional_quality", "undp_hdi:hdi", "level", "wgi:GE.EST", "level", "+",
         "Higher Government Effectiveness predicts higher Human Development Index.",
         [_sp("institutionalism"), _sp("social_democratic"), _sp("developmentalism")]),
        ("wgi_rol_life_exp", "healthcare", "wdi:SP.DYN.LE00.IN", "level", "wgi:RL.EST", "level", "+",
         "Stronger Rule of Law predicts higher long-run life expectancy.",
         [_sp("institutionalism"), _sp("classical_liberal")]),
        ("wgi_rol_infant_mort", "healthcare", "wdi:SP.DYN.IMRT.IN", "log", "wgi:RL.EST", "level", "-",
         "Stronger Rule of Law predicts lower infant mortality.",
         [_sp("institutionalism")]),
        ("tax_share_gini", "distribution", "wdi:SI.POV.GINI", "level", "wdi:GC.TAX.TOTL.GD.ZS", "level", "-",
         "Higher average tax revenue share (% GDP) is associated with lower Gini inequality.",
         [_sp("social_democratic"), _sp("democratic_socialist")]),
        ("gov_spend_gini", "distribution", "wdi:SI.POV.GINI", "level", "imf_weo:GGX_NGDP", "level", "-",
         "Higher average general government spending (% GDP) is associated with lower Gini inequality.",
         [_sp("social_democratic"), _sp("democratic_socialist")]),
        ("gov_spend_poverty", "distribution", "wdi:SI.POV.DDAY", "level", "imf_weo:GGX_NGDP", "level", "-",
         "Higher average general government spending (% GDP) is associated with lower extreme poverty.",
         [_sp("social_democratic"), _sp("new_keynesian")]),
        ("gov_spend_growth", "fiscal", "wdi:NY.GDP.PCAP.KD.ZG", "level", "imf_weo:GGX_NGDP", "level", "-",
         "Higher average government spending share (% GDP) is associated with slower long-run GDP per capita growth.",
         [_sp("classical_liberal"), _sp("austrian"), _sp("social_democratic", "refuted")]),
        ("tax_share_growth", "fiscal", "wdi:NY.GDP.PCAP.KD.ZG", "level", "wdi:GC.TAX.TOTL.GD.ZS", "level", "-",
         "Higher average tax-to-GDP share is associated with slower long-run GDP per capita growth.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("social_democratic", "refuted")]),
        ("debt_gdp_growth", "fiscal", "imf_weo:NGDP_RPCH", "level", "imf_weo:GGXWDG_NGDP", "level", "-",
         "Higher average public debt-to-GDP is associated with slower long-run real GDP growth.",
         [_sp("ordoliberal"), _sp("chicago_monetarism"), _sp("mmt", "refuted")]),
        ("investment_rate_growth", "growth", "imf_weo:NGDP_RPCH", "level", "imf_weo:NID_NGDP", "level", "+",
         "Higher average investment-to-GDP ratio predicts faster long-run real GDP growth.",
         [_sp("developmentalism"), _sp("new_keynesian"), _sp("classical_liberal")]),
        ("savings_rate_growth", "growth", "imf_weo:NGDP_RPCH", "level", "imf_weo:NGSD_NGDP", "level", "+",
         "Higher average national saving rate predicts faster long-run real GDP growth.",
         [_sp("austrian"), _sp("developmentalism"), _sp("classical_liberal")]),
        ("trade_openness_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wdi:NE.TRD.GNFS.ZS", "log", "+",
         "Higher average trade openness is associated with higher long-run GDP per capita.",
         [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("tariff_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wits:weighted_mean_applied_tariff", "level", "-",
         "Higher average applied tariffs are associated with lower long-run GDP per capita.",
         [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("human_capital_gdppc", "growth", "pwt:rgdpe_per_capita", "log", "pwt:hc", "log", "+",
         "Higher average human capital predicts higher long-run real GDP per capita.",
         [_sp("new_keynesian"), _sp("social_democratic"), _sp("institutionalism")]),
        ("schooling_life_exp", "healthcare", "undp_hdi:life_expectancy", "level", "undp_hdi:mean_years_schooling", "level", "+",
         "Higher mean years of schooling strongly predicts higher life expectancy.",
         [_sp("social_democratic"), _sp("institutionalism")]),
        ("gdppc_life_exp", "healthcare", "wdi:SP.DYN.LE00.IN", "level", "wdi:NY.GDP.PCAP.KD", "log", "+",
         "Higher long-run GDP per capita predicts higher life expectancy (Preston curve).",
         [_sp("classical_liberal"), _sp("developmentalism"), _sp("degrowth", "refuted")]),
        ("gdppc_infant_mort", "healthcare", "wdi:SP.DYN.IMRT.IN", "log", "wdi:NY.GDP.PCAP.KD", "log", "-",
         "Higher long-run GDP per capita predicts lower infant mortality.",
         [_sp("classical_liberal"), _sp("developmentalism")]),
        ("gdppc_poverty", "distribution", "wdi:SI.POV.DDAY", "level", "wdi:NY.GDP.PCAP.KD", "log", "-",
         "Higher long-run GDP per capita strongly predicts lower extreme poverty.",
         [_sp("classical_liberal"), _sp("developmentalism"), _sp("degrowth", "refuted")]),
        ("gdppc_co2_pc", "energy", "wdi:EN.GHG.CO2.PC.CE.AR5", "log", "wdi:NY.GDP.PCAP.KD", "log", "+",
         "Higher long-run GDP per capita is associated with higher CO2 emissions per capita.",
         [_sp("degrowth"), _sp("eco_socialist")]),
        ("nuclear_co2_intensity", "energy", "owid:co2-intensity", "log", "owid:share-electricity-nuclear", "level", "-",
         "Higher nuclear electricity share is associated with lower carbon intensity of GDP.",
         [_sp("classical_liberal"), _sp("developmentalism")]),
        ("renewables_co2_intensity", "energy", "owid:co2-intensity", "log", "owid:share-electricity-renewables", "level", "-",
         "Higher renewable electricity share is associated with lower carbon intensity of GDP.",
         [_sp("eco_socialist"), _sp("social_democratic")]),
        ("elec_access_gdppc", "energy", "wdi:NY.GDP.PCAP.KD", "log", "wdi:EG.ELC.ACCS.ZS", "level", "+",
         "Higher electricity access strongly predicts higher real GDP per capita.",
         [_sp("developmentalism"), _sp("classical_liberal")]),
        ("eci_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "owid:economic-complexity-index", "level", "+",
         "Higher Economic Complexity Index strongly predicts higher long-run GDP per capita.",
         [_sp("developmentalism"), _sp("institutionalism")]),
        ("private_credit_gdppc", "monetary", "wdi:NY.GDP.PCAP.KD", "log", "wdi:FS.AST.PRVT.GD.ZS", "log", "+",
         "Deeper private credit markets (% GDP) are associated with higher long-run GDP per capita.",
         [_sp("new_keynesian"), _sp("classical_liberal")]),
        ("democracy_hdi", "institutional_quality", "undp_hdi:hdi", "level", "polity5:polity2", "level", "+",
         "Higher average democracy scores are associated with higher Human Development Index.",
         [_sp("institutionalism"), _sp("social_democratic")]),
        ("fertility_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "wdi:SP.DYN.TFRT.IN", "level", "-",
         "Lower fertility rates are strongly associated with higher long-run GDP per capita.",
         [_sp("new_keynesian"), _sp("classical_liberal")]),
    ]

    for pid, topic, y_s, y_tr, x_s, x_tr, direction, claim, schools in pg_pairs:
        if y_s not in avail or x_s not in avail:
            continue
        for era_tag, y0, y1 in [("1980_2023", 1980, 2023), ("2000_2023", 2000, 2023)]:
            for grp_tag, grp in [("global", ["GLOBAL"]), ("oecd", ["OECD"]), ("developing", ["LATAM", "ASIA_EM", "AFRICA", "MENA"])]:
                if grp_tag == "oecd" and "poverty" in pid:
                    continue
                specs.append(_spec(
                    hid=f"pg_{pid}_{grp_tag}_{era_tag}",
                    topic=topic,
                    family_id=f"pg_{pid}",
                    claim=f"[{grp_tag.upper()} {era_tag}] {claim}",
                    claimed_tier="associational",
                    estimator="period_growth",
                    params={"min_years_per_unit": 6},
                    entities=grp,
                    start_year=y0,
                    end_year=y1,
                    variables=[
                        {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                        {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
                    ],
                    direction=direction,
                    min_obs=10,
                    min_entities=10,
                    alpha=0.05,
                    prior=0.65,
                    tags=["period_growth", grp_tag, era_tag],
                    schools=schools,
                ))

    return specs


# ---------------------------------------------------------------------------
# Suite 6: Systematic Panel TWFE Mechanism Matrix (Heterogeneity & Robustness)
# ---------------------------------------------------------------------------

def _build_panel_twfe_matrix(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    # Curated, theoretically grounded treatment -> outcome mechanism pairs
    # Each entry: (slug, topic, y_s, y_tr, x_s, x_tr, ctrl_list, dir, claim, schools)
    mechanisms = [
        # --- MONETARY ---
        ("m2_growth_cpi", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "wdi:FM.LBL.BMNY.ZG", "log1p",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "+",
         "Within countries, faster broad money growth increases CPI inflation.",
         [_sp("chicago_monetarism"), _sp("austrian"), _sp("new_keynesian")]),
        ("m2_lag1_cpi", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "wdi:FM.LBL.BMNY.ZG", "lag1",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "+",
         "Lagged broad money growth predicts higher CPI inflation within countries.",
         [_sp("chicago_monetarism"), _sp("austrian")]),
        ("sound_money_cpi", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "fraser_efw:sound_money", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Improvements in sound-money institutions reduce CPI inflation within countries.",
         [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal")]),
        ("sound_money_gdppc", "monetary", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:sound_money", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Improvements in sound-money scores raise real GDP per capita within countries.",
         [_sp("chicago_monetarism"), _sp("austrian")]),
        ("credit_gdp_growth", "monetary", "wdi:NY.GDP.PCAP.KD.ZG", "level", "wdi:FS.AST.PRVT.GD.ZS", "diff",
         [("infl", "wdi:FP.CPI.TOTL.ZG", "log1p")], "+",
         "Annual private credit expansion is positively associated with contemporaneous GDP per capita growth.",
         [_sp("new_keynesian"), _sp("post_keynesian")]),
        ("credit_lag2_growth", "monetary", "wdi:NY.GDP.PCAP.KD.ZG", "level", "wdi:FS.AST.PRVT.GD.ZS", "lag2",
         [("infl", "wdi:FP.CPI.TOTL.ZG", "log1p")], "-",
         "High lagged private credit-to-GDP predicts slower subsequent GDP growth (credit overhang).",
         [_sp("austrian"), _sp("post_keynesian")]),
        ("inflation_gdppc_growth", "monetary", "wdi:NY.GDP.PCAP.KD.ZG", "level", "wdi:FP.CPI.TOTL.ZG", "log1p",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "-",
         "Higher inflation reduces real GDP per capita growth within countries.",
         [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal")]),
        ("inflation_investment", "monetary", "imf_weo:NID_NGDP", "level", "imf_weo:PCPIPCH", "log1p",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher inflation depresses the aggregate investment-to-GDP ratio.",
         [_sp("chicago_monetarism"), _sp("austrian")]),

        # --- FISCAL ---
        ("gov_spend_gdppc_growth", "fiscal", "wdi:NY.GDP.PCAP.KD.ZG", "level", "imf_weo:GGX_NGDP", "level",
         [("infl", "imf_weo:PCPIPCH", "log1p")], "-",
         "Higher general government spending (% GDP) is negatively associated with contemporaneous real GDP per capita growth.",
         [_sp("classical_liberal"), _sp("austrian"), _sp("post_keynesian", "refuted")]),
        ("gov_spend_lag1_growth", "fiscal", "wdi:NY.GDP.PCAP.KD.ZG", "level", "imf_weo:GGX_NGDP", "lag1",
         [("infl", "imf_weo:PCPIPCH", "log1p")], "-",
         "Higher lagged government spending (% GDP) slows real GDP per capita growth.",
         [_sp("classical_liberal"), _sp("austrian")]),
        ("gov_cons_gdppc", "fiscal", "wdi:NY.GDP.PCAP.KD", "log", "wdi:NE.CON.GOVT.ZS", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "-",
         "Higher government consumption share (% GDP) is negatively associated with log GDP per capita.",
         [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("debt_gdp_growth", "fiscal", "imf_weo:NGDP_RPCH", "level", "imf_weo:GGXWDG_NGDP", "level",
         [("infl", "imf_weo:PCPIPCH", "log1p")], "-",
         "Higher public debt-to-GDP is negatively associated with real GDP growth.",
         [_sp("ordoliberal"), _sp("chicago_monetarism"), _sp("mmt", "refuted")]),
        ("debt_lag1_invest", "fiscal", "imf_weo:NID_NGDP", "level", "imf_weo:GGXWDG_NGDP", "lag1",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "-",
         "Higher lagged public debt-to-GDP crowds out aggregate investment (% GDP).",
         [_sp("ordoliberal"), _sp("chicago_monetarism"), _sp("mmt", "refuted")]),
        ("fiscal_bal_ca_bal", "fiscal", "imf_weo:BCA_NGDPD", "level", "imf_weo:GGXCNL_NGDP", "level",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "+",
         "Fiscal balances co-move positively with current account balances (twin deficits).",
         [_sp("new_keynesian"), _sp("chicago_monetarism")]),
        ("fiscal_bal_inflation", "fiscal", "imf_weo:PCPIPCH", "log1p", "imf_weo:GGXCNL_NGDP", "level",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "-",
         "Larger fiscal deficits (more negative balance) are associated with higher CPI inflation.",
         [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal")]),
        ("tax_rev_gdppc_growth", "fiscal", "wdi:NY.GDP.PCAP.KD.ZG", "level", "wdi:GC.TAX.TOTL.GD.ZS", "level",
         [("infl", "wdi:FP.CPI.TOTL.ZG", "log1p")], "-",
         "Higher central-government tax share (% GDP) slows real GDP per capita growth.",
         [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("tax_rev_gini", "distribution", "wdi:SI.POV.GINI", "level", "wdi:GC.TAX.TOTL.GD.ZS", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher tax revenue share (% GDP) reduces income inequality (Gini) within countries.",
         [_sp("social_democratic"), _sp("democratic_socialist")]),
        ("gov_spend_gini", "distribution", "wdi:SI.POV.GINI", "level", "imf_weo:GGX_NGDP", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher general government spending (% GDP) reduces Gini inequality within countries.",
         [_sp("social_democratic"), _sp("democratic_socialist")]),
        ("gov_spend_unemp", "labour", "wdi:SL.UEM.TOTL.ZS", "level", "imf_weo:GGX_NGDP", "lag1",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "-",
         "Higher lagged public spending (% GDP) reduces unemployment.",
         [_sp("post_keynesian"), _sp("new_keynesian"), _sp("mmt")]),
        ("efw_govsize_growth", "fiscal", "wdi:NY.GDP.PCAP.KD.ZG", "level", "fraser_efw:size_of_government", "level",
         [("infl", "wdi:FP.CPI.TOTL.ZG", "log1p")], "+",
         "Smaller government footprint (higher Fraser Size-of-Government score) raises GDP per capita growth.",
         [_sp("classical_liberal"), _sp("austrian"), _sp("social_democratic", "refuted")]),

        # --- TRADE & OPENNESS ---
        ("trade_open_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wdi:NE.TRD.GNFS.ZS", "log",
         [("infl", "wdi:FP.CPI.TOTL.ZG", "log1p")], "+",
         "Higher trade openness increases log real GDP per capita within countries.",
         [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("trade_open_tfp", "trade", "pwt:rtfpna", "log", "wdi:NE.TRD.GNFS.ZS", "log",
         [("hc", "pwt:hc", "log")], "+",
         "Higher trade openness increases total factor productivity within countries.",
         [_sp("classical_liberal"), _sp("new_keynesian")]),
        ("tariff_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wits:weighted_mean_applied_tariff", "level",
         [("infl", "wdi:FP.CPI.TOTL.ZG", "log1p")], "-",
         "Higher applied tariff rates reduce log real GDP per capita within countries.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("developmentalism", "refuted")]),
        ("tariff_exports", "trade", "wdi:NE.EXP.GNFS.ZS", "level", "wits:weighted_mean_applied_tariff", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher applied tariffs reduce exports as a share of GDP.",
         [_sp("classical_liberal")]),
        ("tariff_manuf", "trade", "wdi:NV.IND.MANF.ZS", "level", "wits:weighted_mean_applied_tariff", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher applied tariffs protect domestic manufacturing share of GDP (infant-industry claim).",
         [_sp("developmentalism"), _sp("classical_liberal", "refuted")]),
        ("fdi_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wdi:BX.KLT.DINV.WD.GD.ZS", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Higher FDI inflows (% GDP) raise log real GDP per capita.",
         [_sp("classical_liberal"), _sp("developmentalism")]),
        ("kaopen_fdi", "trade", "wdi:BX.KLT.DINV.WD.GD.ZS", "level", "chinn_ito:kaopen", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Capital account liberalization raises net FDI inflows (% GDP).",
         [_sp("classical_liberal"), _sp("chicago_monetarism")]),
        ("kaopen_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "chinn_ito:kaopen", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Capital account openness raises real GDP per capita within countries.",
         [_sp("classical_liberal"), _sp("post_keynesian", "refuted")]),
        ("efw_trade_exports", "trade", "wdi:NE.EXP.GNFS.ZS", "level", "fraser_efw:freedom_to_trade_internationally", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher Fraser trade freedom increases exports (% GDP).",
         [_sp("classical_liberal")]),

        # --- INSTITUTIONAL QUALITY & REGULATORY ---
        ("efw_summary_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:summary_index", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Improvements in overall economic freedom raise log real GDP per capita within countries.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian")]),
        ("efw_proprights_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:legal_system_property_rights", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Stronger legal system and property rights raise log real GDP per capita.",
         [_sp("institutionalism"), _sp("classical_liberal"), _sp("austrian")]),
        ("efw_proprights_invest", "institutional_quality", "imf_weo:NID_NGDP", "level", "fraser_efw:legal_system_property_rights", "level",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "+",
         "Stronger property rights increase aggregate investment (% GDP).",
         [_sp("institutionalism"), _sp("classical_liberal")]),
        ("efw_reg_gdppc", "regulatory", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:regulation", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Lighter regulatory burden (higher Fraser regulation score) raises log real GDP per capita.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian")]),
        ("efw_reg_unemp", "labour", "wdi:SL.UEM.TOTL.ZS", "level", "fraser_efw:regulation", "level",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Lighter labour/business regulation (higher Fraser regulation score) reduces unemployment.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("ordoliberal")]),
        ("wgi_rol_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "wgi:RL.EST", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Improvements in WGI Rule of Law raise log real GDP per capita.",
         [_sp("institutionalism"), _sp("ordoliberal"), _sp("classical_liberal")]),
        ("wgi_cc_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "wgi:CC.EST", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Improvements in Control of Corruption raise log real GDP per capita.",
         [_sp("institutionalism"), _sp("ordoliberal")]),
        ("wgi_ge_hdi", "institutional_quality", "undp_hdi:hdi", "level", "wgi:GE.EST", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher Government Effectiveness raises Human Development Index beyond income.",
         [_sp("institutionalism"), _sp("developmentalism"), _sp("social_democratic")]),
        ("wgi_rq_fdi", "regulatory", "wdi:BX.KLT.DINV.WD.GD.ZS", "level", "wgi:GOV_WGI_RQ.EST", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher Regulatory Quality attracts higher net FDI inflows (% GDP).",
         [_sp("classical_liberal"), _sp("institutionalism")]),
        ("polity_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "polity5:polity2", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Improvements in democratic institutions raise log real GDP per capita.",
         [_sp("institutionalism"), _sp("social_democratic")]),
        ("polity_infant_mort", "healthcare", "wdi:SP.DYN.IMRT.IN", "log", "polity5:polity2", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Improvements in democratic accountability lower infant mortality.",
         [_sp("institutionalism"), _sp("social_democratic")]),

        # --- GROWTH, PRODUCTIVITY & HUMAN CAPITAL ---
        ("invest_share_growth", "growth", "imf_weo:NGDP_RPCH", "level", "imf_weo:NID_NGDP", "level",
         [("infl", "imf_weo:PCPIPCH", "log1p")], "+",
         "Higher aggregate investment (% GDP) raises real GDP growth.",
         [_sp("developmentalism"), _sp("new_keynesian"), _sp("classical_liberal")]),
        ("savings_share_growth", "growth", "imf_weo:NGDP_RPCH", "level", "imf_weo:NGSD_NGDP", "level",
         [("infl", "imf_weo:PCPIPCH", "log1p")], "+",
         "Higher national saving (% GDP) raises real GDP growth.",
         [_sp("austrian"), _sp("developmentalism")]),
        ("hc_to_tfp", "growth", "pwt:rtfpna", "log", "pwt:hc", "log",
         [("k", "pwt:csh_i", "level")], "+",
         "Human capital accumulation raises total factor productivity within countries.",
         [_sp("new_keynesian"), _sp("social_democratic")]),
        ("hc_to_gdppc", "growth", "pwt:rgdpe_per_capita", "log", "pwt:hc", "log",
         [("k", "pwt:csh_i", "level")], "+",
         "Human capital accumulation raises real GDP per capita within countries.",
         [_sp("new_keynesian"), _sp("social_democratic"), _sp("developmentalism")]),
        ("manuf_to_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "wdi:NV.IND.MANF.ZS", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Higher manufacturing share of GDP raises real GDP per capita (Kaldor growth law).",
         [_sp("developmentalism"), _sp("post_keynesian")]),
        ("internet_to_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "wdi:IT.NET.USER.ZS", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Digital connectivity (internet adoption) raises real GDP per capita.",
         [_sp("classical_liberal"), _sp("new_keynesian")]),
        ("elec_access_gdppc", "energy", "wdi:NY.GDP.PCAP.KD", "log", "wdi:EG.ELC.ACCS.ZS", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Expanding electricity access raises real GDP per capita.",
         [_sp("developmentalism"), _sp("classical_liberal")]),

        # --- HEALTH, DISTRIBUTION & LABOUR ---
        ("gdppc_to_life_exp", "healthcare", "wdi:SP.DYN.LE00.IN", "level", "wdi:NY.GDP.PCAP.KD", "log",
         [], "+",
         "Within-country income growth increases life expectancy.",
         [_sp("classical_liberal"), _sp("developmentalism"), _sp("degrowth", "refuted")]),
        ("gdppc_to_infant_mort", "healthcare", "wdi:SP.DYN.IMRT.IN", "log", "wdi:NY.GDP.PCAP.KD", "log",
         [], "-",
         "Within-country income growth reduces infant mortality.",
         [_sp("classical_liberal"), _sp("developmentalism")]),
        ("gdppc_to_poverty", "distribution", "wdi:SI.POV.DDAY", "level", "wdi:NY.GDP.PCAP.KD", "log",
         [], "-",
         "Within-country real GDP per capita growth reduces extreme poverty.",
         [_sp("classical_liberal"), _sp("developmentalism"), _sp("degrowth", "refuted")]),
        ("gdppc_to_gini", "distribution", "wdi:SI.POV.GINI", "level", "wdi:NY.GDP.PCAP.KD", "log",
         [], "+",
         "Within-country income growth increases income inequality (Kuznets/Piketty claim).",
         [_sp("marxian"), _sp("post_keynesian")]),
        ("trade_to_gini", "distribution", "wdi:SI.POV.GINI", "level", "wdi:NE.TRD.GNFS.ZS", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Rising trade openness increases within-country income inequality.",
         [_sp("marxian"), _sp("post_keynesian"), _sp("classical_liberal", "refuted")]),
        ("labsh_to_gini", "distribution", "wdi:SI.POV.GINI", "level", "pwt:labsh", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "A higher labour share of national income reduces Gini inequality.",
         [_sp("post_keynesian"), _sp("marxian"), _sp("social_democratic")]),
        ("gdp_growth_unemp_okun", "labour", "wdi:SL.UEM.TOTL.ZS", "diff", "wdi:NY.GDP.PCAP.KD.ZG", "level",
         [], "-",
         "Faster real GDP per capita growth reduces the unemployment rate (Okun's Law).",
         [_sp("new_keynesian"), _sp("post_keynesian"), _sp("chicago_monetarism")]),
        ("inflation_unemp_phillips", "labour", "wdi:FP.CPI.TOTL.ZG", "log1p", "wdi:SL.UEM.TOTL.ZS", "level",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Lower unemployment is associated with higher CPI inflation (Phillips Curve).",
         [_sp("new_keynesian"), _sp("post_keynesian")]),
        ("edu_spend_schooling", "healthcare", "undp_hdi:mean_years_schooling", "level", "wdi:SE.XPD.TOTL.GD.ZS", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher public education expenditure (% GDP) increases mean years of schooling.",
         [_sp("social_democratic"), _sp("new_keynesian")]),
        ("top1_wealth_gini", "distribution", "wdi:SI.POV.GINI", "level", "owid:top-1-share-of-total-wealth", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Rising top-1% wealth concentration tracks higher income inequality.",
         [_sp("marxian"), _sp("democratic_socialist")]),

        # --- ENERGY & CLIMATE ---
        ("gdppc_to_co2_pc", "energy", "wdi:EN.GHG.CO2.PC.CE.AR5", "log", "wdi:NY.GDP.PCAP.KD", "log",
         [], "+",
         "Within countries, real GDP per capita growth increases CO2 emissions per capita.",
         [_sp("degrowth"), _sp("eco_socialist")]),
        ("gdppc_to_co2_intensity", "energy", "owid:co2-intensity", "log", "wdi:NY.GDP.PCAP.KD", "log",
         [], "-",
         "Within countries, higher income reduces CO2 intensity per dollar of GDP (relative decoupling).",
         [_sp("classical_liberal"), _sp("new_keynesian"), _sp("degrowth", "refuted")]),
        ("renewables_to_co2_pc", "energy", "wdi:EN.GHG.CO2.PC.CE.AR5", "log", "owid:share-electricity-renewables", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher renewable electricity share lowers CO2 emissions per capita.",
         [_sp("eco_socialist"), _sp("social_democratic")]),
        ("nuclear_to_co2_pc", "energy", "wdi:EN.GHG.CO2.PC.CE.AR5", "log", "owid:share-electricity-nuclear", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher nuclear electricity share lowers CO2 emissions per capita.",
         [_sp("classical_liberal"), _sp("developmentalism")]),
        ("renewables_to_gdppc", "energy", "wdi:NY.GDP.PCAP.KD", "log", "owid:share-electricity-renewables", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "-",
         "Higher renewable electricity share acts as a drag on real GDP per capita.",
         [_sp("austrian"), _sp("eco_socialist", "refuted")]),
        ("fossil_to_co2_pc", "energy", "wdi:EN.GHG.CO2.PC.CE.AR5", "log", "owid:share-electricity-fossil-fuels", "level",
         [("gdp_pc", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher fossil-fuel electricity share increases CO2 emissions per capita.",
         [_sp("eco_socialist"), _sp("degrowth")]),
    ]

    sample_grids = [
        ("global", ["GLOBAL"], 1980, 2023),
        ("global_post2000", ["GLOBAL"], 2000, 2023),
        ("oecd", ["OECD"], 1980, 2023),
        ("oecd_post2000", ["OECD"], 2000, 2023),
        ("advanced", ["ADVANCED"], 1980, 2023),
        ("emerging", ["EMERGING"], 1985, 2023),
        ("latam", ["LATAM"], 1985, 2023),
        ("asia_em", ["ASIA_EM"], 1985, 2023),
        ("africa", ["AFRICA"], 1985, 2023),
        ("eu", ["EU"], 1995, 2023),
    ]

    for slug, topic, y_s, y_tr, x_s, x_tr, ctrls, direction, claim, schools in mechanisms:
        if y_s not in avail or x_s not in avail:
            continue
        valid_ctrls = [c for c in ctrls if c[1] in avail]
        for s_tag, ents, y0, y1 in sample_grids:
            # Skip mismatched region/series combos (e.g. poverty in OECD/EU where almost all 0)
            if "poverty" in slug and s_tag in ("oecd", "oecd_post2000", "advanced", "eu"):
                continue
            if "nuclear" in slug and s_tag in ("africa", "latam"):
                continue

            # Spec A: Controlled TWFE (entity + time FE + macro control)
            vars_ctrl = [
                {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
            ] + [{"name": cn, "role": "control", "series_id": cs, "transform": ct} for cn, cs, ct in valid_ctrls]

            specs.append(_spec(
                hid=f"twfe_{slug}_{s_tag}",
                topic=topic,
                family_id=f"twfe_{slug}",
                claim=f"[{s_tag.upper()} {y0}-{y1}] {claim}",
                claimed_tier="associational",
                estimator="panel_twfe",
                params={"entity_fe": True, "time_fe": True, "cluster": "entity"},
                entities=ents,
                start_year=y0,
                end_year=y1,
                variables=vars_ctrl,
                direction=direction,
                min_obs=35,
                min_entities=6,
                alpha=0.05,
                prior=0.58,
                tags=["panel_twfe", s_tag, "controlled" if valid_ctrls else "baseline"],
                schools=schools if s_tag == "global" else [],  # avoid multi-counting same family on scoreboard!
            ))

            # Spec B: On global & OECD, also emit a bivariate entity-FE-only sensitivity check
            if valid_ctrls and s_tag in ("global", "oecd"):
                specs.append(_spec(
                    hid=f"twfe_{slug}_{s_tag}_bivar",
                    topic=topic,
                    family_id=f"twfe_{slug}",
                    claim=f"[{s_tag.upper()} bivariate sensitivity] {claim}",
                    claimed_tier="associational",
                    estimator="panel_twfe",
                    params={"entity_fe": True, "time_fe": True, "cluster": "entity"},
                    entities=ents,
                    start_year=y0,
                    end_year=y1,
                    variables=[
                        {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                        {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
                    ],
                    direction=direction,
                    min_obs=35,
                    min_entities=6,
                    alpha=0.05,
                    prior=0.55,
                    tags=["panel_twfe", s_tag, "sensitivity_bivariate"],
                    schools=[],
                ))

    return specs


# ---------------------------------------------------------------------------
# Suite 7: JST Long-Run Macrohistory (1870-2020) Panel TWFE Matrix
# ---------------------------------------------------------------------------

def _build_jst_macrohistory(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    pairs = [
        ("jst_money_cpi", "monetary", "jst:cpi", "pct_change", "jst:money", "pct_change", "+",
         "Over 150 years of macrohistory, broad money growth drives CPI inflation.", [_sp("chicago_monetarism"), _sp("austrian")]),
        ("jst_narrowm_cpi", "monetary", "jst:cpi", "pct_change", "jst:narrowm", "pct_change", "+",
         "Narrow money growth drives CPI inflation across advanced economies.", [_sp("chicago_monetarism")]),
        ("jst_credit_hp", "housing_finance", "jst:hpnom", "pct_change", "jst:tloans", "pct_change", "+",
         "Total bank lending growth drives nominal house price appreciation.", [_sp("austrian"), _sp("post_keynesian")]),
        ("jst_mort_hp", "housing_finance", "jst:hpnom", "pct_change", "jst:tmort", "pct_change", "+",
         "Mortgage credit growth drives nominal house price appreciation.", [_sp("austrian"), _sp("post_keynesian")]),
        ("jst_stir_hp", "housing_finance", "jst:hpnom", "pct_change", "jst:stir", "diff", "-",
         "Short-term interest rate hikes slow nominal house price growth.", [_sp("austrian"), _sp("new_keynesian")]),
        ("jst_ltrate_hp", "housing_finance", "jst:hpnom", "pct_change", "jst:ltrate", "diff", "-",
         "Long-term interest rate rises cool house price growth.", [_sp("new_keynesian")]),
        ("jst_debt_growth", "fiscal", "jst:rgdpmad", "pct_change", "jst:debtgdp", "lag1", "-",
         "Higher lagged public debt-to-GDP predicts slower real GDP per capita growth over 150 years.", [_sp("ordoliberal"), _sp("chicago_monetarism"), _sp("mmt", "refuted")]),
        ("jst_debt_ltrate", "fiscal", "jst:ltrate", "level", "jst:debtgdp", "level", "+",
         "Higher public debt-to-GDP raises long-term sovereign bond yields.", [_sp("chicago_monetarism"), _sp("ordoliberal"), _sp("mmt", "refuted")]),
        ("jst_credit_crisis", "monetary", "jst:crisisjst", "level", "jst:tloans", "lag2", "+",
         "Rapid credit expansion predicts systemic financial crises (Schularick & Taylor).", [_sp("austrian"), _sp("post_keynesian")]),
        ("jst_crisis_gdp", "monetary", "jst:rgdpmad", "pct_change", "jst:crisisjst", "level", "-",
         "Financial crises sharply depress real GDP per capita growth.", [_sp("post_keynesian"), _sp("new_keynesian")]),
        ("jst_iy_growth", "growth", "jst:rgdpmad", "pct_change", "jst:iy", "level", "+",
         "Higher investment-to-GDP raises real GDP per capita growth.", [_sp("developmentalism"), _sp("new_keynesian")]),
        ("jst_cpi_wage", "labour", "jst:wage", "pct_change", "jst:cpi", "pct_change", "+",
         "CPI inflation passes through into nominal wage growth.", [_sp("new_keynesian"), _sp("post_keynesian")]),
        ("jst_unemp_wage", "labour", "jst:wage", "pct_change", "jst:unemp", "level", "-",
         "Higher unemployment suppresses nominal wage growth (wage Phillips curve).", [_sp("new_keynesian"), _sp("post_keynesian")]),
        ("jst_stir_eq", "monetary", "jst:eq_tr", "level", "jst:stir", "diff", "-",
         "Interest rate hikes depress real equity total returns.", [_sp("austrian"), _sp("chicago_monetarism")]),
        ("jst_peg_cpi", "monetary", "jst:cpi", "pct_change", "jst:peg", "level", "-",
         "Fixed exchange-rate pegs lower average CPI inflation.", [_sp("austrian"), _sp("chicago_monetarism")]),
    ]
    eras = [
        ("1870_2020", 1870, 2020),
        ("gold_1870_1913", 1870, 1913),
        ("bw_1946_1971", 1946, 1971),
        ("fiat_1972_2020", 1972, 2020),
    ]
    for slug, topic, y_s, y_tr, x_s, x_tr, direction, claim, schools in pairs:
        if y_s not in avail or x_s not in avail:
            continue
        for etag, y0, y1 in eras:
            specs.append(_spec(
                hid=f"twfe_{slug}_{etag}",
                topic=topic,
                family_id=slug,
                claim=f"[JST {etag}] {claim}",
                claimed_tier="associational",
                estimator="panel_twfe",
                params={"entity_fe": True, "time_fe": True, "cluster": "entity"},
                entities=["GLOBAL"],
                start_year=y0,
                end_year=y1,
                variables=[
                    {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                    {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
                ],
                direction=direction,
                min_obs=50,
                min_entities=8,
                alpha=0.05,
                prior=0.65,
                tags=["jst_macrohistory", "panel_twfe", etag],
                schools=schools if etag == "1870_2020" else [],
            ))
    return specs


# ---------------------------------------------------------------------------
# Suite 8: Strict Compiler for Salvageable Legacy v1 Hypotheses (Zero Prose Guessing)
# ---------------------------------------------------------------------------

def _map_legacy_source(raw: str, avail: set[str]) -> str | None:
    if not raw or ":" not in raw:
        return None
    pub, code = raw.split(":", 1)
    pub = pub.strip().lower()
    code = code.strip()
    aliases = {
        "world_bank_wdi": "wdi",
        "world_bank": "wdi",
        "wb": "wdi",
        "world_bank_wgi": "wgi",
        "imf": "imf_weo",
        "imf_weo_sdmx": "imf_weo",
    }
    canon_pub = aliases.get(pub, pub)
    cand = f"{canon_pub}:{code}"
    if cand in avail:
        return cand
    # Try common WGI/IMF variants
    if canon_pub == "wgi" and f"wgi:GOV_WGI_{code}" in avail:
        return f"wgi:GOV_WGI_{code}"
    return None


def _compile_legacy_v1(legacy_root: Path, avail: set[str]) -> list[dict[str, Any]]:
    """Deterministically compile legacy v1 panel_fe hypotheses that have EXPLICIT
    structured direction and verified canonical series in the v3 lake.
    """
    hyp_root = legacy_root / "hypotheses"
    if not hyp_root.exists():
        return []

    tr_map = {
        "level": "level",
        "log": "log",
        "ln": "log",
        "log1p": "log1p",
        "diff": "diff",
        "first_difference": "diff",
        "pct_change": "pct_change",
        "yoy_pct": "yoy_pct",
        "growth_rate": "pct_change",
        "lag1": "lag1",
        "lag_1": "lag1",
        "lag2": "lag2",
    }

    compiled: list[dict[str, Any]] = []
    for p in sorted(hyp_root.rglob("*.yaml")):
        if "conditional_taxonomy" in p.parts:
            continue
        try:
            d = yaml.safe_load(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        est = (d.get("estimator") or {}).get("template")
        if est not in ("panel_fe", "panel_fe_decomposition"):
            continue

        # STRICT RULE: Require explicit structured direction — NEVER parse English prose!
        explicit_dir = d.get("claim_direction")
        if explicit_dir is None:
            th = (d.get("falsification") or {}).get("threshold")
            if isinstance(th, dict):
                explicit_dir = th.get("expected_sign")
        if explicit_dir in ("+", "plus", "positive", "increase"):
            direction = "+"
        elif explicit_dir in ("-", "minus", "negative", "decrease"):
            direction = "-"
        else:
            continue

        vars_block = d.get("variables") or {}
        outs = vars_block.get("outcome") or []
        trts = vars_block.get("treatment") or []
        if not outs or not trts:
            continue

        y_item = outs[0] if isinstance(outs[0], dict) else None
        x_item = trts[0] if isinstance(trts[0], dict) else None
        if not y_item or not x_item:
            continue

        y_sid = _map_legacy_source(str(y_item.get("source", "")), avail)
        x_sid = _map_legacy_source(str(x_item.get("source", "")), avail)
        if not y_sid or not x_sid or y_sid == x_sid:
            continue

        y_tr = tr_map.get(str(y_item.get("transformation", "level")).lower(), "level")
        x_tr = tr_map.get(str(x_item.get("transformation", "level")).lower(), "level")

        sample = d.get("sample") or {}
        period = sample.get("period") or [1980, 2023]
        if not isinstance(period, list) or len(period) != 2:
            continue
        y0, y1 = int(period[0]), int(period[1])
        if y0 >= y1:
            continue
        raw_ents = sample.get("countries") or ["GLOBAL"]
        if isinstance(raw_ents, str):
            raw_ents = [raw_ents]
        ents = [str(e).upper() for e in raw_ents if e] or ["GLOBAL"]

        vars_out = [
            {"name": "y", "role": "outcome", "series_id": y_sid, "transform": y_tr},
            {"name": "x", "role": "treatment", "series_id": x_sid, "transform": x_tr},
        ]
        # Attach up to 2 valid controls
        seen_sids = {y_sid, x_sid}
        for idx, c_item in enumerate(vars_block.get("controls") or []):
            if len(vars_out) >= 4 or not isinstance(c_item, dict):
                break
            c_sid = _map_legacy_source(str(c_item.get("source", "")), avail)
            if c_sid and c_sid not in seen_sids:
                seen_sids.add(c_sid)
                c_tr = tr_map.get(str(c_item.get("transformation", "level")).lower(), "level")
                vars_out.append({"name": f"c{idx + 1}", "role": "control", "series_id": c_sid, "transform": c_tr})

        hid = f"v1_{d.get('hypothesis_id', p.stem)}"
        topic = str(d.get("topic") or p.parent.name)
        claim = str(d.get("claim") or hid).strip()
        prior = float(d.get("prior_confidence") or 0.5)
        prior = min(max(prior, 0.0), 1.0)

        compiled.append(_spec(
            hid=hid,
            topic=topic,
            family_id=hid,
            claim=claim,
            claimed_tier="associational",
            estimator="panel_twfe",
            params={"entity_fe": True, "time_fe": True, "cluster": "entity"},
            entities=ents,
            start_year=y0,
            end_year=y1,
            variables=vars_out,
            direction=direction,
            min_obs=30,
            min_entities=5,
            alpha=0.05,
            prior=prior,
            tags=["migrated_v1", "panel_twfe"],
            provenance={
                "origin": "migrated_from_ieset_v1",
                "source_yaml": str(p.relative_to(legacy_root)),
            },
        ))

    return compiled


# ---------------------------------------------------------------------------
# Public Entry Point
# ---------------------------------------------------------------------------

def generate_corpus_specs(
    lake: DataLake,
    out_dir: Path,
    *,
    legacy_root: Path | None = None,
) -> dict[str, int]:
    """Generate all typed v3 hypothesis YAML suites under out_dir."""
    avail = set(
        r[0] for r in lake.con.execute("SELECT series_id FROM series_catalog").fetchall()
    )
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    from .battery_balanced import build_balanced_school_mechanisms, build_expanded_causal_suites
    from .battery_expand import (
        build_expanded_legacy_v1,
        build_housing_credit_suite,
        build_regulatory_innovation_suite,
        build_robustness_replication_matrix,
        build_tax_welfare_labour_suite,
    )
    from .battery_regimes import build_real_regimes_and_axes

    suites: list[tuple[str, list[dict[str, Any]]]] = [
        ("01_natural_experiments.yaml", _build_natural_experiments(avail)),
        ("02_staggered_policy_waves.yaml", _build_staggered_waves(avail)),
        ("03_iv_2sls_causal.yaml", _build_iv_specs(avail)),
        ("04_local_projections.yaml", _build_local_projections(avail)),
        ("05_period_growth_laws.yaml", _build_period_growth(avail)),
        ("06_panel_twfe_matrix.yaml", _build_panel_twfe_matrix(avail)),
        ("07_jst_macrohistory.yaml", _build_jst_macrohistory(avail)),
        ("09_expanded_causal_waves.yaml", build_expanded_causal_suites(avail)),
        ("10_balanced_school_mechanisms.yaml", build_balanced_school_mechanisms(avail)),
        ("11_real_regimes_and_policy_axes.yaml", build_real_regimes_and_axes(avail)),
        ("12_housing_credit.yaml", build_housing_credit_suite(avail)),
        ("13_tax_welfare_labour.yaml", build_tax_welfare_labour_suite(avail)),
        ("14_regulatory_innovation.yaml", build_regulatory_innovation_suite(avail)),
        ("16_robustness_curves.yaml", build_robustness_replication_matrix(avail)),
    ]
    if legacy_root is not None:
        v1_core = _compile_legacy_v1(legacy_root, avail)
        seen_v1 = {d["hypothesis_id"] for d in v1_core}
        v1_extra = build_expanded_legacy_v1(legacy_root, avail, seen_v1)
        suites.append(("08_migrated_legacy_v1.yaml", v1_core))
        suites.append(("15_migrated_legacy_v1_expanded.yaml", v1_extra))

    counts: dict[str, int] = {}
    for fname, raw_specs in suites:
        counts[fname] = _write_yaml_suite(out_dir / fname, raw_specs)
    return counts
