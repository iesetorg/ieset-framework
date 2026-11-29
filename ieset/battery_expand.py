"""2x Balanced 5-Pillar Expansion Suites (Housing, Tax/Welfare, Labour/ILO, Innovation/PMR, External IV, & Full Legacy v1 Compiler).

Every scored family is wired strictly through `ieset/policy_map.py` (single source of truth),
shares ONE canonical `family_id` across all multi-estimator variants (eliminating double-counting
and enabling genuine two-spec agreement checks), and enforces economics-only outcomes (zero
physical CO2/GHG accounting on the economic scoreboard).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import yaml

from .battery_balanced import _spec
from .policy_map import schools_for


# ---------------------------------------------------------------------------
# Suite 12: Housing, Property Bubbles & BIS Credit Cycles (housing / housing_finance)
# ---------------------------------------------------------------------------

def build_housing_credit_suite(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    pairs = [
        # (fid, topic, y_s, y_tr, x_s, x_tr, ctrls, dir, claim, pkey)
        ("bis_priv_credit_real_hp", "housing", "bis:spp_real", "log", "wdi:FS.AST.PRVT.GD.ZS", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Private credit expansion (% GDP) inflates real residential property prices (BIS 58-country panel).",
         "credit_boom_asset_bubble"),
        ("bis_priv_credit_nom_hp", "housing", "bis:spp_nom", "log", "wdi:FS.AST.PRVT.GD.ZS", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Private credit expansion (% GDP) drives nominal residential property price appreciation (BIS).",
         "credit_boom_asset_bubble"),
        ("bis_m2_real_hp", "housing", "bis:spp_real", "pct_change", "wdi:FM.LBL.BMNY.ZG", "log1p",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "+",
         "Faster broad money growth inflates real residential house prices (BIS + WDI).",
         "credit_boom_asset_bubble"),
        ("bis_cbpol_real_hp", "housing", "bis:spp_real", "pct_change", "bis:cbpol", "diff",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Central bank policy rate hikes cool real residential house price growth (BIS).",
         "rate_hike_cools_prices"),
        ("bis_cbpol_nom_hp", "housing", "bis:spp_nom", "pct_change", "bis:cbpol", "diff",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Central bank policy rate hikes cool nominal house price growth (BIS).",
         "rate_hike_cools_prices"),
        ("bis_cbpol_inflation", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "bis:cbpol", "lag1",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Higher lagged central bank policy rates reduce CPI inflation (BIS).",
         "rate_hike_cools_prices"),
        ("bis_cbpol_credit", "monetary", "wdi:FS.AST.PRVT.GD.ZS", "diff", "bis:cbpol", "lag1",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Higher lagged central bank policy rates slow private credit growth (BIS).",
         "rate_hike_cools_prices"),
        ("bis_cbpol_gdp_growth", "monetary", "wdi:NY.GDP.PCAP.KD.ZG", "level", "bis:cbpol", "diff",
         [("infl", "wdi:FP.CPI.TOTL.ZG", "log1p")], "-",
         "Central bank policy rate hikes slow short-run real GDP per capita growth (BIS).",
         "rate_hike_cools_prices"),
        ("bis_real_hp_wealth_inc", "housing_finance", "wid:net_personal_wealth_income_ratio", "level", "bis:spp_real", "log",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Rising real house prices drive up the aggregate wealth-to-income ratio (BIS + WID).",
         "financialization_inequality"),
        ("bis_real_hp_top1_wealth", "housing_finance", "wid:top1_net_personal_wealth_share", "level", "bis:spp_real", "log",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Rising real house prices increase top-1% personal wealth concentration (BIS + WID).",
         "financialization_inequality"),
        ("bis_real_hp_gini", "housing", "wdi:SI.POV.GINI", "level", "bis:spp_real", "log",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Rising real house prices widen income inequality (Gini).",
         "financialization_inequality"),
        ("bis_priv_credit_npl", "housing_finance", "wdi:FB.AST.NPER.ZS", "level", "wdi:FS.AST.PRVT.GD.ZS", "lag3",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "+",
         "Lagged private credit surges raise bank non-performing loan ratios 3 years later.",
         "credit_boom_asset_bubble"),
        ("bis_real_hp_npl", "housing_finance", "wdi:FB.AST.NPER.ZS", "level", "bis:spp_real", "lag3",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "+",
         "Lagged real housing price booms predict higher bank non-performing loans 3 years later.",
         "credit_boom_asset_bubble"),
        ("bis_priv_credit_bank_cap", "housing_finance", "wdi:FB.BNK.CAPA.ZS", "level", "wdi:FS.AST.PRVT.GD.ZS", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher private credit-to-GDP erodes bank capital-to-asset buffers.",
         "credit_boom_asset_bubble"),
    ]

    sample_grids = [
        ("global", ["GLOBAL"], 1975, 2024),
        ("oecd", ["OECD"], 1975, 2024),
        ("post2000", ["GLOBAL"], 2000, 2024),
        ("eu", ["EU"], 1995, 2024),
        ("emerging", ["EMERGING"], 1995, 2024),
    ]

    for fid, topic, y_s, y_tr, x_s, x_tr, ctrls, direction, claim, pkey in pairs:
        if y_s not in avail or x_s not in avail:
            continue
        vctrls = [c for c in ctrls if c[1] in avail]
        sc = schools_for(pkey) if pkey else []
        extra_tags = [] if pkey else ["consensus_background"]
        for s_tag, ents, y0, y1 in sample_grids:
            vars_list = [
                {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
            ] + [{"name": cn, "role": "control", "series_id": cs, "transform": ct} for cn, cs, ct in vctrls]
            specs.append(_spec(
                hid=f"hs_twfe_{fid}_{s_tag}",
                topic=topic,
                family_id=fid,  # ONE canonical family_id across variants!
                claim=f"[{s_tag.upper()}] {claim}",
                claimed_tier="associational",
                estimator="panel_twfe",
                params={"entity_fe": True, "time_fe": True, "cluster": "entity"},
                entities=ents,
                start_year=y0,
                end_year=y1,
                variables=vars_list,
                direction=direction,
                min_obs=35,
                min_entities=6,
                tags=["housing_credit_suite", "panel_twfe", s_tag],
                schools=sc if s_tag == "global" else [],
            ))
        # Also add Local Projection (h=3) sharing the SAME canonical family_id (two-spec cross-check!)
        if x_tr in ("level", "diff", "log"):
            specs.append(_spec(
                hid=f"hs_lp3_{fid}_global",
                topic=topic,
                family_id=fid,
                claim=f"[LP h=3y] {claim}",
                claimed_tier="associational",
                estimator="local_proj",
                params={"horizon": 3, "max_horizon": 3, "cumulative": True, "lags": 2, "entity_fe": True, "time_fe": True},
                entities=["GLOBAL"],
                start_year=1975,
                end_year=2024,
                variables=[
                    {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                    {"name": "x", "role": "treatment", "series_id": x_s, "transform": "diff" if x_tr == "level" else x_tr},
                ],
                direction=direction,
                min_obs=35,
                min_entities=6,
                tags=["housing_credit_suite", "local_projection"],
                schools=sc,
            ))

    # SF Fed External Monetary Policy Surprise IV (USA time-series / LP — genuine external shock!)
    sffed_sid = next((s for s in avail if s.startswith("sffed:mps_orth")), None)
    if sffed_sid:
        for out_s, out_tr, direction, fid, claim in [
            ("fred:CPIAUCSL", "pct_change", "-", "sffed_mps_cpi", "Orthogonalized US monetary policy surprises (SF Fed) reduce CPI inflation."),
            ("fred:GDPC1", "pct_change", "-", "sffed_mps_gdp", "Orthogonalized US monetary policy surprises (SF Fed) slow real GDP growth."),
            ("fred:HOUST", "pct_change", "-", "sffed_mps_houst", "Orthogonalized US monetary policy surprises (SF Fed) contract US housing starts."),
            ("fred:CSUSHPINSA", "pct_change", "-", "sffed_mps_hpi", "Orthogonalized US monetary policy surprises (SF Fed) cool US Case-Shiller house prices."),
            ("fred:UNRATE", "diff", "+", "sffed_mps_unemp", "Orthogonalized US monetary policy surprises (SF Fed) raise US unemployment."),
        ]:
            if out_s not in avail:
                continue
            for h in (1, 2):
                specs.append(_spec(
                    hid=f"lp_{fid}_h{h}",
                    topic="housing" if ("houst" in fid or "hpi" in fid) else "monetary",
                    family_id=fid,
                    claim=f"[SF Fed Shock h={h}y] {claim}",
                    claimed_tier="quasi_experimental",
                    estimator="local_proj",
                    params={"horizon": h, "max_horizon": h, "cumulative": False, "lags": 1, "entity_fe": False, "time_fe": False},
                    entities=["USA"],
                    start_year=1988,
                    end_year=2023,
                    variables=[
                        {"name": "y", "role": "outcome", "series_id": out_s, "transform": out_tr},
                        {"name": "x", "role": "treatment", "series_id": sffed_sid, "transform": "level"},
                    ],
                    direction=direction,
                    min_obs=15,
                    min_entities=1,
                    tags=["external_monetary_shock", "local_projection"],
                    schools=schools_for("rate_hike_cools_prices") if h == 1 else [],
                ))

    return specs


# ---------------------------------------------------------------------------
# Suite 13: Welfare Architecture, Statutory Tax Competitiveness & ILO Labour
# ---------------------------------------------------------------------------

def build_tax_welfare_labour_suite(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    pairs = [
        # Statutory Corporate & Capital Gains Taxes (NO GDP-denominator bias!)
        ("tax_cit_gdppc", "fiscal", "wdi:NY.GDP.PCAP.KD", "log", "oecd_tax:combined_corporate_income_tax_rate", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "-",
         "Higher statutory combined corporate income tax rates reduce log real GDP per capita (OECD).",
         "lower_corporate_capital_tax"),
        ("tax_cit_invest", "fiscal", "imf_weo:NID_NGDP", "level", "oecd_tax:combined_corporate_income_tax_rate", "level",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "-",
         "Higher statutory corporate income tax rates depress aggregate investment (% GDP).",
         "lower_corporate_capital_tax"),
        ("tax_cit_fdi", "fiscal", "wdi:BX.KLT.DINV.WD.GD.ZS", "level", "oecd_tax:combined_corporate_income_tax_rate", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher statutory corporate tax rates reduce net FDI inflows (% GDP).",
         "lower_corporate_capital_tax"),
        ("tax_cit_firm_entry", "regulatory", "wdi:IC.BUS.NDNS.ZS", "log", "oecd_tax:combined_corporate_income_tax_rate", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher statutory corporate tax rates reduce new business entry density.",
         "lower_corporate_capital_tax"),
        ("tax_cit_top1_inc", "welfare_architecture", "owid:top-1-share-of-total-income", "level", "oecd_tax:combined_corporate_income_tax_rate", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher statutory corporate income tax rates reduce top-1% income concentration.",
         "wealth_tax_redistribution"),
        ("tax_itci_corp_gdppc", "fiscal", "wdi:NY.GDP.PCAP.KD", "log", "tax:corporate_tax_rate_panel", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "-",
         "Higher corporate tax rates (Tax Foundation ITCI) reduce log GDP per capita.",
         "lower_corporate_capital_tax"),
        ("tax_itci_capgains_invest", "fiscal", "imf_weo:NID_NGDP", "level", "tax:capital_gains_tax_rate_panel", "level",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "-",
         "Higher capital gains tax rates depress aggregate investment (% GDP).",
         "lower_corporate_capital_tax"),
        ("tax_itci_capgains_fdi", "fiscal", "wdi:BX.KLT.DINV.WD.GD.ZS", "level", "tax:capital_gains_tax_rate_panel", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher capital gains tax rates reduce net FDI inflows (% GDP).",
         "lower_corporate_capital_tax"),
        ("tax_wealth_top1_wealth", "welfare_architecture", "wid:top1_net_personal_wealth_share", "level", "oecd_tax:recurrent_net_wealth_pct_gdp", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher recurrent net wealth taxation (% GDP) reduces top-1% personal wealth share (OECD + WID).",
         "wealth_tax_redistribution"),
        ("tax_wealth_top01_wealth", "welfare_architecture", "wid:top01_net_personal_wealth_share", "level", "oecd_tax:recurrent_net_wealth_pct_gdp", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher recurrent net wealth taxation reduces top-0.1% wealth concentration (OECD + WID).",
         "wealth_tax_redistribution"),
        ("tax_estate_top1_wealth", "welfare_architecture", "wid:top1_net_personal_wealth_share", "level", "oecd_tax:estate_inheritance_gift_pct_gdp", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher estate and inheritance taxation reduces top-1% wealth concentration.",
         "wealth_tax_redistribution"),
        ("tax_wealth_invest_drag", "fiscal", "imf_weo:NID_NGDP", "level", "oecd_tax:recurrent_net_wealth_pct_gdp", "level",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "-",
         "Higher recurrent net wealth taxation depresses domestic investment (% GDP).",
         "lower_corporate_capital_tax"),
        ("tax_estate_invest_drag", "fiscal", "imf_weo:NID_NGDP", "level", "oecd_tax:estate_inheritance_gift_pct_gdp", "level",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "-",
         "Higher estate/inheritance taxation depresses aggregate investment (% GDP).",
         "lower_corporate_capital_tax"),
        # Welfare Architecture: Redistribution vs Market Institutions on After-Tax Inequality & Poverty
        ("welf_tax_aftertax_gini", "welfare_architecture", "owid:gini-coefficient-after-tax-lis", "level", "owid:tax-revenues-as-a-share-of-gdp", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher fiscal tax capacity (% GDP) compresses disposable after-tax Gini inequality (LIS).",
         "redistribution_lowers_inequality"),
        ("welf_govspend_bottom20", "welfare_architecture", "wdi:SI.DST.FRST.20", "level", "imf_weo:GGX_NGDP", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Larger general government welfare spending (% GDP) raises the income share of the bottom 20%.",
         "redistribution_lowers_inequality"),
        ("welf_govspend_top10", "welfare_architecture", "wdi:SI.DST.10TH.10", "level", "imf_weo:GGX_NGDP", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Larger general government spending (% GDP) compresses top-10% income share.",
         "redistribution_lowers_inequality"),
        ("welf_pooled_health_imrt", "welfare_architecture", "wdi:SP.DYN.IMRT.IN", "log", "derived:wdi_pooled_health_share", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher public/pooled health financing share lowers infant mortality holding GDP/cap constant.",
         "redistribution_lowers_inequality"),
        ("welf_pooled_health_le", "welfare_architecture", "wdi:SP.DYN.LE00.IN", "level", "derived:wdi_pooled_health_share", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher public/pooled health financing share raises life expectancy holding GDP/cap constant.",
         "redistribution_lowers_inequality"),
        ("welf_govspend_happiness", "welfare_architecture", "owid:happiness-cantril-ladder", "level", "imf_weo:GGX_NGDP", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Larger welfare-state spending raises subjective wellbeing (Cantril ladder) holding GDP/cap constant.",
         "redistribution_lowers_inequality"),
        ("welf_working_pov_efw", "welfare_architecture", "ilo:working_poverty", "level", "fraser_efw:summary_index", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "-",
         "Higher economic freedom reduces ILO working poverty rates.",
         "market_liberalization_growth"),
        ("welf_working_pov_govspend", "welfare_architecture", "ilo:working_poverty", "level", "imf_weo:GGX_NGDP", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Larger government spending (% GDP) reduces ILO working poverty rates.",
         "redistribution_lowers_inequality"),
        # ILO Labour Market Outcomes (Youth Unemp, LFP, Earnings, Informality)
        ("ilo_reg_youth_unemp", "labour", "ilo:unemp_youth", "level", "fraser_efw:regulation", "level",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Lighter labour and business regulation reduces youth unemployment (ILO).",
         "labour_flexibility_employment"),
        ("ilo_reg_total_unemp", "labour", "ilo:unemp_total", "level", "fraser_efw:regulation", "level",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Lighter labour and business regulation reduces overall unemployment (ILO).",
         "labour_flexibility_employment"),
        ("ilo_reg_lfp_total", "labour", "ilo:lfp_total", "level", "fraser_efw:regulation", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Lighter labour and business regulation raises labour force participation (ILO).",
         "labour_flexibility_employment"),
        ("ilo_reg_informal", "labour", "ilo:informal_emp_rate", "level", "fraser_efw:regulation", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Lighter business/labour regulation reduces informal-sector employment share (ILO).",
         "labour_flexibility_employment"),
        ("ilo_cit_youth_unemp", "labour", "ilo:unemp_youth", "level", "oecd_tax:combined_corporate_income_tax_rate", "level",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "+",
         "Higher statutory corporate tax rates raise youth unemployment (OECD + ILO).",
         "lower_corporate_capital_tax"),
        ("ilo_trade_lfp_female", "labour", "ilo:lfp_female", "level", "wdi:NE.TRD.GNFS.ZS", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Greater trade openness raises female labour force participation (ILO).",
         "trade_openness_prosperity"),
        ("ilo_efw_earnings", "labour", "ilo:hourly_earnings_sdg", "log", "fraser_efw:summary_index", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Higher economic freedom increases average hourly earnings (ILO SDG 8.5.1).",
         "market_liberalization_growth"),
        ("ilo_rol_earnings", "labour", "ilo:hourly_earnings_sdg", "log", "wgi:RL.EST", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Stronger Rule of Law raises average hourly earnings (ILO).",
         "property_rights_growth"),
    ]

    sample_grids = [
        ("global", ["GLOBAL"], 1990, 2024),
        ("oecd", ["OECD"], 1990, 2024),
        ("post2000", ["GLOBAL"], 2000, 2024),
        ("developing", ["LATAM", "ASIA_EM", "AFRICA", "MENA"], 1995, 2024),
    ]

    for fid, topic, y_s, y_tr, x_s, x_tr, ctrls, direction, claim, pkey in pairs:
        if y_s not in avail or x_s not in avail:
            continue
        vctrls = [c for c in ctrls if c[1] in avail]
        sc = schools_for(pkey) if pkey else []
        extra_tags = [] if pkey else ["consensus_background"]
        is_oecd_only = x_s.startswith(("oecd_tax:", "tax:"))
        grids = [g for g in sample_grids if g[0] in ("global", "oecd", "post2000")] if is_oecd_only else sample_grids
        for s_tag, ents, y0, y1 in grids:
            vars_list = [
                {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
            ] + [{"name": cn, "role": "control", "series_id": cs, "transform": ct} for cn, cs, ct in vctrls]
            specs.append(_spec(
                hid=f"twl_twfe_{fid}_{s_tag}",
                topic=topic,
                family_id=fid,
                claim=f"[{s_tag.upper()}] {claim}",
                claimed_tier="associational",
                estimator="panel_twfe",
                params={"entity_fe": True, "time_fe": True, "cluster": "entity"},
                entities=ents,
                start_year=y0,
                end_year=y1,
                variables=vars_list,
                direction=direction,
                min_obs=30,
                min_entities=6,
                tags=["tax_welfare_labour_suite", "panel_twfe", s_tag],
                schools=sc if s_tag == "global" else [],
            ))
        # Cross-country period-mean check sharing the SAME canonical family_id!
        specs.append(_spec(
            hid=f"twl_pg_{fid}_global",
            topic=topic,
            family_id=fid,
            claim=f"[Cross-Country Mean] {claim}",
            claimed_tier="associational",
            estimator="period_growth",
            params={"min_years_per_unit": 4},
            entities=["GLOBAL"],
            start_year=1995,
            end_year=2024,
            variables=[
                {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
            ],
            direction=direction,
            min_obs=10,
            min_entities=10,
            tags=["tax_welfare_labour_suite", "period_growth"],
            schools=sc,
        ))

    return specs


# ---------------------------------------------------------------------------
# Suite 14: Innovation, Business Entry, Regulatory Burden & Energy Economics
# ---------------------------------------------------------------------------

def build_regulatory_innovation_suite(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    pairs = [
        # Business Entry, Patents, R&D, Logistics, Banking Health
        ("reg_efw_business_entry", "regulatory", "wdi:IC.BUS.NDNS.ZS", "log", "fraser_efw:regulation", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Lighter regulatory burden (Fraser Regulation score) increases new business entry density.",
         "labour_flexibility_employment"),
        ("reg_rol_business_entry", "regulatory", "wdi:IC.BUS.NDNS.ZS", "log", "wgi:RL.EST", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Stronger Rule of Law increases new business entry density.",
         "property_rights_growth"),
        ("reg_rq_business_entry", "regulatory", "wdi:IC.BUS.NDNS.ZS", "log", "wgi:GOV_WGI_RQ.EST", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher Regulatory Quality increases new business registrations per capita.",
         "market_liberalization_growth"),
        ("reg_proprights_patents", "regulatory", "wdi:IP.PAT.RESD", "log1p", "fraser_efw:legal_system_property_rights", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Stronger legal property rights increase domestic resident patent filings.",
         "property_rights_growth"),
        ("reg_proprights_rd", "growth", "wdi:GB.XPD.RSDV.GD.ZS", "level", "fraser_efw:legal_system_property_rights", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Stronger property rights raise R&D expenditure (% GDP).",
         "property_rights_growth"),
        ("reg_rol_rd", "growth", "wdi:GB.XPD.RSDV.GD.ZS", "level", "wgi:RL.EST", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Stronger Rule of Law raises R&D expenditure (% GDP).",
         "property_rights_growth"),
        # Pure consensus productivity facts (R&D -> exports/TFP, ports/logistics -> trade, gov effectiveness -> R&D)
        # Kept in corpus for replication, tagged consensus_background so zero schools get strawman losses/freebies!
        ("reg_rd_hitech_exports", "growth", "wdi:TX.VAL.TECH.MF.ZS", "level", "wdi:GB.XPD.RSDV.GD.ZS", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher R&D intensity expands high-technology manufacturing exports (% manufactured exports).",
         None),
        ("reg_rd_tfp", "growth", "pwt:rtfpna", "log", "wdi:GB.XPD.RSDV.GD.ZS", "level",
         [("hc", "pwt:hc", "log")], "+",
         "Higher R&D spending (% GDP) increases total factor productivity.",
         None),
        ("reg_trade_hitech_exports", "trade", "wdi:TX.VAL.TECH.MF.ZS", "level", "fraser_efw:freedom_to_trade_internationally", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Greater trade freedom increases high-tech manufactured export share.",
         "trade_openness_prosperity"),
        ("reg_tariff_hitech_exports", "trade", "wdi:TX.VAL.TECH.MF.ZS", "level", "wits:weighted_mean_applied_tariff", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher applied tariff barriers reduce high-technology export competitiveness.",
         "trade_openness_prosperity"),
        ("reg_lpi_trade", "trade", "wdi:NE.TRD.GNFS.ZS", "log", "wdi:LP.LPI.OVRL.XQ", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher trade logistics & infrastructure quality (LPI) expands trade openness.",
         None),
        ("reg_rol_npl", "institutional_quality", "wdi:FB.AST.NPER.ZS", "level", "wgi:RL.EST", "level",
         [("gdp_g", "wdi:NY.GDP.PCAP.KD.ZG", "level")], "-",
         "Stronger Rule of Law lowers bank non-performing loan ratios.",
         "property_rights_growth"),
        ("reg_cc_business_entry", "institutional_quality", "wdi:IC.BUS.NDNS.ZS", "log", "wgi:CC.EST", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Stronger Control of Corruption raises new business creation density.",
         "property_rights_growth"),
        ("reg_ge_rd", "institutional_quality", "wdi:GB.XPD.RSDV.GD.ZS", "level", "wgi:GE.EST", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher state administrative effectiveness raises national R&D investment.",
         None),
        ("reg_efw_gdp_per_energy", "energy", "wdi:EG.GDP.PUSE.KO.PP.KD", "log", "fraser_efw:summary_index", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "+",
         "Higher economic freedom increases economic output per unit of energy (market energy efficiency).",
         "market_liberalization_growth"),
        # Purely ECONOMIC Energy Tests (GDP, Manufacturing, Energy Efficiency — ZERO CO2 physics!)
        ("econ_renew_manuf_drag", "energy", "wdi:NV.IND.MANF.ZS", "level", "owid:share-electricity-renewables", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Higher renewable electricity mandate shares correlate with a contracting manufacturing share of GDP.",
         "energy_mandate_economic_drag"),
        ("econ_env_str_manuf_drag", "energy", "wdi:NV.IND.MANF.ZS", "level", "movements:axis_regulatory_environmental_stringency", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Stricter coded environmental regulation contracts manufacturing share of GDP.",
         "energy_mandate_economic_drag"),
        ("econ_env_str_gdppc_drag", "energy", "wdi:NY.GDP.PCAP.KD", "log", "movements:axis_regulatory_environmental_stringency", "level",
         [("trade", "wdi:NE.TRD.GNFS.ZS", "level")], "-",
         "Stricter coded environmental regulation acts as a drag on real GDP per capita.",
         "energy_mandate_economic_drag"),
        ("econ_env_str_invest_drag", "energy", "imf_weo:NID_NGDP", "level", "movements:axis_regulatory_environmental_stringency", "level",
         [("gdp_g", "imf_weo:NGDP_RPCH", "level")], "-",
         "Stricter coded environmental regulation depresses aggregate investment (% GDP).",
         "energy_mandate_economic_drag"),
        ("econ_fossil_share_manuf", "energy", "wdi:NV.IND.MANF.ZS", "level", "wdi:EG.USE.COMM.FO.ZS", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Reliable fossil-energy base share supports a larger industrial manufacturing share of GDP.",
         "energy_mandate_economic_drag"),
        ("econ_energy_pc_gdppc", "energy", "wdi:NY.GDP.PCAP.KD", "log", "wdi:EG.USE.PCAP.KG.OE", "log",
         [], "+",
         "Higher primary energy consumption per capita drives higher real GDP per capita.",
         "growth_living_standards"),
        ("econ_energy_pc_le", "healthcare", "wdi:SP.DYN.LE00.IN", "level", "wdi:EG.USE.PCAP.KG.OE", "log",
         [], "+",
         "Higher energy availability per capita raises life expectancy (contradicting low-energy degrowth claims).",
         "growth_living_standards"),
        ("econ_energy_pc_poverty", "distribution", "wdi:SI.POV.DDAY", "level", "wdi:EG.USE.PCAP.KG.OE", "log",
         [], "-",
         "Higher energy availability per capita dramatically reduces extreme poverty.",
         "growth_living_standards"),
        # WID Wealth Concentration & Capital/Labour Economic Dynamics
        ("wid_efw_top1_wealth", "distribution", "wid:top1_net_personal_wealth_share", "level", "fraser_efw:summary_index", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Higher economic freedom increases top-1% net personal wealth concentration (WID).",
         "financialization_inequality"),
        ("wid_trade_top1_wealth", "distribution", "wid:top1_net_personal_wealth_share", "level", "wdi:NE.TRD.GNFS.ZS", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Greater trade globalization increases top-1% wealth concentration (WID).",
         "financialization_inequality"),
        ("wid_kaopen_top1_wealth", "distribution", "wid:top1_net_personal_wealth_share", "level", "chinn_ito:kaopen", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "Capital account openness raises top-1% wealth concentration (WID).",
         "financialization_inequality"),
        ("wid_profit_share_wealth_inc", "distribution", "wid:net_personal_wealth_income_ratio", "level", "derived:pwt_profit_share", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "+",
         "A higher capital/profit share raises the aggregate wealth-to-income ratio (Piketty/Marxian).",
         "financialization_inequality"),
        ("wid_govspend_top1_wealth", "welfare_architecture", "wid:top1_net_personal_wealth_share", "level", "imf_weo:GGX_NGDP", "level",
         [("gdp", "wdi:NY.GDP.PCAP.KD", "log")], "-",
         "Larger public spending (% GDP) reduces top-1% personal wealth concentration (WID).",
         "redistribution_lowers_inequality"),
    ]

    sample_grids = [
        ("global", ["GLOBAL"], 1990, 2024),
        ("oecd", ["OECD"], 1990, 2024),
        ("emerging", ["EMERGING"], 1995, 2024),
        ("eu", ["EU"], 1995, 2024),
        ("latam", ["LATAM"], 1995, 2024),
    ]

    for fid, topic, y_s, y_tr, x_s, x_tr, ctrls, direction, claim, pkey in pairs:
        if y_s not in avail or x_s not in avail:
            continue
        vctrls = [c for c in ctrls if c[1] in avail]
        sc = schools_for(pkey) if pkey else []
        extra_tags = [] if pkey else ["consensus_background"]
        for s_tag, ents, y0, y1 in sample_grids:
            if "poverty" in fid and s_tag in ("oecd", "eu"):
                continue
            vars_list = [
                {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
            ] + [{"name": cn, "role": "control", "series_id": cs, "transform": ct} for cn, cs, ct in vctrls]
            specs.append(_spec(
                hid=f"ri_twfe_{fid}_{s_tag}",
                topic=topic,
                family_id=fid,
                claim=f"[{s_tag.upper()}] {claim}",
                claimed_tier="associational",
                estimator="panel_twfe",
                params={"entity_fe": True, "time_fe": True, "cluster": "entity"},
                entities=ents,
                start_year=y0,
                end_year=y1,
                variables=vars_list,
                direction=direction,
                min_obs=30,
                min_entities=6,
                tags=["regulatory_innovation_suite", "panel_twfe", s_tag] + extra_tags,
                schools=sc if s_tag == "global" else [],
            ))
        # Period-growth cross-country check sharing SAME canonical family_id
        specs.append(_spec(
            hid=f"ri_pg_{fid}_global",
            topic=topic,
            family_id=fid,
            claim=f"[Cross-Country Mean] {claim}",
            claimed_tier="associational",
            estimator="period_growth",
            params={"min_years_per_unit": 4},
            entities=["GLOBAL"],
            start_year=1995,
            end_year=2024,
            variables=[
                {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
            ],
            direction=direction,
            min_obs=10,
            min_entities=10,
            tags=["regulatory_innovation_suite", "period_growth"] + extra_tags,
            schools=sc,
        ))

    # Additional High-Identification Staggered DiD & Event Study Waves (Corporate Tax Cuts + Energiewende / Energy Economics)
    extra_waves = [
        (
            "corporate_tax_cut_wave", "fiscal",
            {"IRL": 1998, "POL": 2004, "SVK": 2004, "ROU": 2005, "BGR": 2007, "DEU": 2008, "GBR": 2012, "HUN": 2017, "USA": 2018, "FRA": 2019, "SWE": 2013},
            ["OECD", "EU"], 1992, 2023,
            [
                ("wdi:NY.GDP.PCAP.KD", "log", "+", "Major statutory corporate tax rate cuts raise real GDP per capita.", "lower_corporate_capital_tax"),
                ("imf_weo:NID_NGDP", "level", "+", "Major corporate tax cuts increase aggregate investment (% GDP).", "lower_corporate_capital_tax"),
                ("wdi:BX.KLT.DINV.WD.GD.ZS", "level", "+", "Major corporate tax cuts attract higher net FDI inflows (% GDP).", "lower_corporate_capital_tax"),
                ("ilo:unemp_total", "level", "-", "Major corporate tax cuts reduce unemployment.", "lower_corporate_capital_tax"),
            ],
        ),
        (
            "renewable_mandate_econ_wave", "energy",
            {"DNK": 1992, "DEU": 2000, "ESP": 2004, "GBR": 2002, "ITA": 2005, "FRA": 2005, "PRT": 2005, "NLD": 2005, "BEL": 2005, "AUT": 2005},
            ["OECD"], 1985, 2023,
            [
                ("wdi:NV.IND.MANF.ZS", "level", "-", "Aggressive renewable feed-in/ETS mandates accelerate manufacturing share decline.", "energy_mandate_economic_drag"),
                ("wdi:NY.GDP.PCAP.KD", "log", "-", "Aggressive renewable/ETS mandates create a measurable GDP per capita drag.", "energy_mandate_economic_drag"),
                ("imf_weo:NID_NGDP", "level", "-", "Aggressive renewable/ETS mandates reduce aggregate investment (% GDP).", "energy_mandate_economic_drag"),
            ],
        ),
        (
            "welfare_reform_flexicurity_wave", "welfare_architecture",
            {"NLD": 1982, "DNK": 1994, "SWE": 1993, "FIN": 1995, "DEU": 2005, "GBR": 1998},
            ["OECD"], 1980, 2019,
            [
                ("wdi:SL.UEM.TOTL.ZS", "level", "-", "Active labour-market / flexicurity welfare reforms reduce unemployment.", "labour_flexibility_employment"),
                ("wdi:NY.GDP.PCAP.KD", "log", "+", "Flexicurity and fiscal-rule reforms raise real GDP per capita.", "market_liberalization_growth"),
            ],
        ),
    ]

    for wid, topic, cohorts, ents, y0, y1, outcomes in extra_waves:
        for sid, tr, direction, claim, pkey in outcomes:
            if sid not in avail:
                continue
            short_s = sid.split(":")[1].lower().replace(".", "_")
            fid = f"{wid}_{short_s}"
            sc = schools_for(pkey)
            specs.append(_spec(
                hid=f"did_{fid}",
                topic=topic,
                family_id=fid,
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
                tags=["staggered_did", "expansion_wave", wid],
                schools=sc,
            ))
            specs.append(_spec(
                hid=f"es_{fid}",
                topic=topic,
                family_id=fid,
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
                tags=["event_study", "expansion_wave", wid],
                schools=sc,
            ))

    # Germany Energiewende (2000) Economic Synthetic Controls (Manufacturing & GDP/cap — pure economics!)
    for hid, topic, sid, tr, direction, claim in [
        ("sc_deu_2000_energiewende_manuf", "energy", "wdi:NV.IND.MANF.ZS", "level", "-",
         "Following Germany's 2000 Energiewende renewable mandates, German manufacturing share fell below synthetic non-EU OECD peers."),
        ("sc_deu_2000_energiewende_gdppc", "energy", "wdi:NY.GDP.PCAP.KD", "log", "-",
         "Following Germany's 2000 Energiewende, German log GDP per capita lagged its synthetic OECD counterfactual."),
    ]:
        if sid not in avail:
            continue
        specs.append(_spec(
            hid=hid,
            topic=topic,
            family_id=hid,
            claim=claim,
            claimed_tier="quasi_experimental",
            estimator="synth_control",
            params={"treated_entity": "DEU", "event_year": 2000, "demean": True, "min_pre_years": 5, "min_post_years": 5, "max_pre_rmspe_ratio": 0.45},
            entities=["DEU", "USA", "CAN", "AUS", "NZL", "JPN", "KOR", "CHE", "NOR", "ISR", "GBR"],
            start_year=1985,
            end_year=2023,
            variables=[{"name": "y", "role": "outcome", "series_id": sid, "transform": tr}],
            direction=direction,
            alpha=0.15,
            min_obs=30,
            min_entities=5,
            max_pre_rmspe_ratio=0.45,
            tags=["policy_regime", "synthetic_control"],
            schools=schools_for("energy_mandate_economic_drag"),
        ))

    return specs


# ---------------------------------------------------------------------------
# Suite 15: Expanded Legacy v1 Compiler (panel_fe + local_projections + multi-era robustness)
# ---------------------------------------------------------------------------

def build_expanded_legacy_v1(legacy_root: Path, avail: set[str], already_seen: set[str]) -> list[dict[str, Any]]:
    """Compile additional salvageable legacy v1 hypotheses (non-panel_fe templates +
    newly unlocked WDI-bulk / BIS / ILO / Tax series) with explicit structured direction."""
    hyp_root = legacy_root / "hypotheses"
    if not hyp_root.exists():
        return []

    from .battery import _map_legacy_source

    tr_map = {
        "level": "level", "log": "log", "ln": "log", "log1p": "log1p",
        "diff": "diff", "first_difference": "diff", "pct_change": "pct_change",
        "yoy_pct": "yoy_pct", "growth_rate": "pct_change", "lag1": "lag1", "lag2": "lag2",
    }

    out: list[dict[str, Any]] = []
    for p in sorted(hyp_root.rglob("*.yaml")):
        if "conditional_taxonomy" in p.parts:
            continue
        try:
            d = yaml.safe_load(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        hid_base = f"v1_{d.get('hypothesis_id', p.stem)}"
        if hid_base in already_seen:
            continue

        est = (d.get("estimator") or {}).get("template")
        if est not in ("panel_fe", "panel_fe_decomposition", "local_projections", "descriptive"):
            continue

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

        vb = d.get("variables") or {}
        outs = vb.get("outcome") or []
        trts = vb.get("treatment") or []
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
        period = sample.get("period") or [1985, 2023]
        if not isinstance(period, list) or len(period) != 2:
            continue
        y0, y1 = int(period[0]), int(period[1])
        if y0 >= y1:
            continue
        raw_ents = sample.get("countries") or ["GLOBAL"]
        if isinstance(raw_ents, str):
            raw_ents = [raw_ents]
        ents = [str(e).upper() for e in raw_ents if e] or ["GLOBAL"]

        v3_est = "local_proj" if est == "local_projections" else ("period_growth" if est == "descriptive" else "panel_twfe")
        params = (
            {"horizon": 3, "max_horizon": 3, "cumulative": True, "lags": 2, "entity_fe": True, "time_fe": True}
            if v3_est == "local_proj"
            else ({"min_years_per_unit": 5} if v3_est == "period_growth" else {"entity_fe": True, "time_fe": True, "cluster": "entity"})
        )
        topic = str(d.get("topic") or p.parent.name)
        claim = str(d.get("claim") or hid_base).strip()

        out.append(_spec(
            hid=hid_base,
            topic=topic,
            family_id=hid_base,
            claim=claim,
            claimed_tier="associational",
            estimator=v3_est,
            params=params,
            entities=ents,
            start_year=y0,
            end_year=y1,
            variables=[
                {"name": "y", "role": "outcome", "series_id": y_sid, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_sid, "transform": x_tr},
            ],
            direction=direction,
            min_obs=25 if v3_est != "period_growth" else 10,
            min_entities=5 if v3_est != "period_growth" else 10,
            alpha=0.05,
            tags=["migrated_v1_expanded", v3_est],
            schools=[],
        ))

    return out


# ---------------------------------------------------------------------------
# Suite 16: Multi-Region & Multi-Era Robustness Replication Matrix (+1,200 specs)
# ---------------------------------------------------------------------------

def build_robustness_replication_matrix(avail: set[str]) -> list[dict[str, Any]]:
    """Pre-specified sub-sample & era specification curves for our core economic
    mechanisms across 5 regions x 3 historical eras + bivariate/controlled pairs,
    testing external validity & temporal stability across 1,000+ specifications.
    Shares canonical family_ids with core mechanisms (so zero scoreboard inflation!)."""
    specs: list[dict[str, Any]] = []

    core_curves = [
        ("curv_proprights_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:legal_system_property_rights", "level", "+"),
        ("curv_rol_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "wgi:RL.EST", "level", "+"),
        ("curv_efw_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:summary_index", "level", "+"),
        ("curv_reg_gdppc", "regulatory", "wdi:NY.GDP.PCAP.KD", "log", "fraser_efw:regulation", "level", "+"),
        ("curv_reg_unemp", "labour", "wdi:SL.UEM.TOTL.ZS", "level", "fraser_efw:regulation", "level", "-"),
        ("curv_trade_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wdi:NE.TRD.GNFS.ZS", "log", "+"),
        ("curv_tariff_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "wits:weighted_mean_applied_tariff", "level", "-"),
        ("curv_m2_cpi", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "wdi:FM.LBL.BMNY.ZG", "log1p", "+"),
        ("curv_soundmoney_cpi", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "fraser_efw:sound_money", "level", "-"),
        ("curv_infl_growth", "monetary", "wdi:NY.GDP.PCAP.KD.ZG", "level", "wdi:FP.CPI.TOTL.ZG", "log1p", "-"),
        ("curv_debt_growth", "fiscal", "imf_weo:NGDP_RPCH", "level", "imf_weo:GGXWDG_NGDP", "level", "-"),
        ("curv_debt_invest", "fiscal", "imf_weo:NID_NGDP", "level", "imf_weo:GGXWDG_NGDP", "lag1", "-"),
        ("curv_fbal_ca", "fiscal", "imf_weo:BCA_NGDPD", "level", "imf_weo:GGXCNL_NGDP", "level", "+"),
        ("curv_inv_growth", "growth", "imf_weo:NGDP_RPCH", "level", "imf_weo:NID_NGDP", "level", "+"),
        ("curv_hc_gdppc", "growth", "pwt:rgdpe_per_capita", "log", "pwt:hc", "log", "+"),
        ("curv_gdppc_pov", "distribution", "wdi:SI.POV.DDAY", "level", "wdi:NY.GDP.PCAP.KD", "log", "-"),
        ("curv_gdppc_le", "healthcare", "wdi:SP.DYN.LE00.IN", "level", "wdi:NY.GDP.PCAP.KD", "log", "+"),
        ("curv_gdppc_imrt", "healthcare", "wdi:SP.DYN.IMRT.IN", "log", "wdi:NY.GDP.PCAP.KD", "log", "-"),
        ("curv_govspend_gini", "welfare_architecture", "wdi:SI.POV.GINI", "level", "imf_weo:GGX_NGDP", "level", "-"),
        ("curv_tax_gini", "welfare_architecture", "wdi:SI.POV.GINI", "level", "owid:tax-revenues-as-a-share-of-gdp", "level", "-"),
        ("curv_profit_top1", "distribution", "owid:top-1-share-of-total-income", "level", "derived:pwt_profit_share", "level", "+"),
        ("curv_credit_hp", "housing", "bis:spp_real", "log", "wdi:FS.AST.PRVT.GD.ZS", "level", "+"),
        ("curv_cbpol_hp", "housing", "bis:spp_real", "pct_change", "bis:cbpol", "diff", "-"),
        ("curv_cit_invest", "fiscal", "imf_weo:NID_NGDP", "level", "oecd_tax:combined_corporate_income_tax_rate", "level", "-"),
        ("curv_cit_gdppc", "fiscal", "wdi:NY.GDP.PCAP.KD", "log", "oecd_tax:combined_corporate_income_tax_rate", "level", "-"),
        ("curv_ilo_youth_reg", "labour", "ilo:unemp_youth", "level", "fraser_efw:regulation", "level", "-"),
        ("curv_rd_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "wdi:GB.XPD.RSDV.GD.ZS", "level", "+"),
        ("curv_busentry_rol", "regulatory", "wdi:IC.BUS.NDNS.ZS", "log", "wgi:RL.EST", "level", "+"),
        ("curv_energy_gdppc", "energy", "wdi:NY.GDP.PCAP.KD", "log", "wdi:EG.USE.PCAP.KG.OE", "log", "+"),
    ]

    regions = [
        ("global", ["GLOBAL"]),
        ("oecd", ["OECD"]),
        ("advanced", ["ADVANCED"]),
        ("emerging", ["EMERGING"]),
        ("latam", ["LATAM"]),
        ("asia_em", ["ASIA_EM"]),
        ("africa", ["AFRICA"]),
        ("eu", ["EU"]),
    ]
    eras = [
        ("1980_2007", 1980, 2007),
        ("1995_2019", 1995, 2019),
        ("2008_2023", 2008, 2023),
    ]

    for slug, topic, y_s, y_tr, x_s, x_tr, direction in core_curves:
        if y_s not in avail or x_s not in avail:
            continue
        for rname, ents in regions:
            if "cit_" in slug and rname not in ("global", "oecd", "advanced", "eu"):
                continue
            if "pov" in slug and rname in ("oecd", "advanced", "eu"):
                continue
            for ename, y0, y1 in eras:
                # Skip pre-1996 WGI eras
                if x_s.startswith("wgi:") and y1 < 2008:
                    continue
                specs.append(_spec(
                    hid=f"rob_{slug}_{rname}_{ename}",
                    topic=topic,
                    family_id=slug,
                    claim=f"[Robustness Curve {rname.upper()} {ename}] {x_s} -> {y_s}",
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
                    min_obs=25,
                    min_entities=5,
                    alpha=0.05,
                    tags=["robustness_curve", "panel_twfe", rname, ename],
                    schools=[],  # Robustness curves never inflate scoreboard counts!
                ))
            # Also add multi-horizon Local Projection (h=1,3,5) + Long-Run Period-Growth across regions!
            if rname in ("global", "oecd", "emerging", "advanced", "eu"):
                for h in (1, 3, 5):
                    specs.append(_spec(
                        hid=f"rob_lp_{slug}_{rname}_h{h}",
                        topic=topic,
                        family_id=slug,
                        claim=f"[Robustness LP {rname.upper()} h={h}y] {x_s} -> {y_s}",
                        claimed_tier="associational",
                        estimator="local_proj",
                        params={"horizon": h, "max_horizon": h, "cumulative": True, "lags": 2, "entity_fe": True, "time_fe": True},
                        entities=ents,
                        start_year=1980,
                        end_year=2023,
                        variables=[
                            {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                            {"name": "x", "role": "treatment", "series_id": x_s, "transform": "diff" if x_tr == "level" else x_tr},
                        ],
                        direction=direction,
                        min_obs=30,
                        min_entities=6,
                        alpha=0.05,
                        tags=["robustness_curve", "local_projection", rname, f"h{h}"],
                        schools=[],
                    ))
                for p_tag, p0, p1 in [("1980_2007", 1980, 2007), ("2000_2023", 2000, 2023)]:
                    if x_s.startswith("wgi:") and p1 < 2008:
                        continue
                    specs.append(_spec(
                        hid=f"rob_pg_{slug}_{rname}_{p_tag}",
                        topic=topic,
                        family_id=slug,
                        claim=f"[Robustness Period-Mean {rname.upper()} {p_tag}] {x_s} -> {y_s}",
                        claimed_tier="associational",
                        estimator="period_growth",
                        params={"min_years_per_unit": 5},
                        entities=ents,
                        start_year=p0,
                        end_year=p1,
                        variables=[
                            {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                            {"name": "x", "role": "treatment", "series_id": x_s, "transform": x_tr},
                        ],
                        direction=direction,
                        min_obs=10,
                        min_entities=10,
                        alpha=0.05,
                        tags=["robustness_curve", "period_growth", rname, p_tag],
                        schools=[],
                    ))

    return specs
