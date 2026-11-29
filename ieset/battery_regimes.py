"""Real-World Governing Regimes & Coded Policy-Axis Suites (IESET v3).

Tests actual historical governing regimes (Brazil PT, South Africa ANC,
Argentina Kirchnerism, Venezuela Chavismo, France Mitterrand, UK 1970s vs 1980s,
India License Raj vs 1991, Greece PASOK, Bolivia MAS, Switzerland, Singapore,
Hong Kong, Estonia, Poland, Ireland, Chile, Botswana, Sweden 1970s vs 1993+,
China 1978, Vietnam 1986, Cuba) AND the 19 coded `movements:axis_*` policy-content
panels from `axes.yaml` symmetrically across growth, investment, inflation,
unemployment, debt, poverty, inequality, and life expectancy.
"""
from __future__ import annotations

from typing import Any

from .battery_balanced import _sp, _spec


def build_real_regimes_and_axes(avail: set[str]) -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    # -----------------------------------------------------------------------
    # A. Symmetric Real-World Governing Regimes — Bilateral Multi-Outcome Tests
    # -----------------------------------------------------------------------
    regime_bilateral = [
        # --- Democratic Socialist / State-Interventionist Governing Regimes ---
        (
            "reg_zaf_anc_vs_bwa_mus_gdppc", "institutional_quality",
            "Under ANC state-enterprise and interventionist governance (1994-2023), South Africa underperformed market-oriented African peers (Botswana, Mauritius) in log real GDP per capita.",
            ["ZAF"], ["BWA", "MUS"], "wdi:NY.GDP.PCAP.KD", "log", 1994, 2023, "-", "cumulative_diff",
            [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"), _sp("institutionalism"),
             _sp("democratic_socialist", "refuted"), _sp("marxist_leninist", "refuted")],
        ),
        (
            "reg_zaf_anc_vs_bwa_mus_unemp", "labour",
            "South Africa (1994-2023) suffered structurally higher unemployment than Botswana and Mauritius.",
            ["ZAF"], ["BWA", "MUS"], "wdi:SL.UEM.TOTL.ZS", "level", 1994, 2023, "+", "mean_diff",
            [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"), _sp("ordoliberal"),
             _sp("democratic_socialist", "refuted")],
        ),
        (
            "reg_zaf_anc_vs_bwa_mus_rol", "institutional_quality",
            "South Africa's WGI Rule of Law deteriorated relative to Botswana and Mauritius over 1996-2023.",
            ["ZAF"], ["BWA", "MUS"], "wgi:RL.EST", "level", 1996, 2023, "-", "cumulative_diff",
            [_sp("institutionalism"), _sp("classical_liberal"), _sp("austrian"),
             _sp("democratic_socialist", "refuted")],
        ),
        (
            "reg_zaf_anc_vs_em_invest", "growth",
            "South Africa's investment share (% GDP) lagged emerging-market peers over 2008-2023.",
            ["ZAF"], ["IND", "IDN", "VNM", "MYS", "CHL", "PER", "MAR", "BWA"], "imf_weo:NID_NGDP", "level", 2008, 2023, "-", "mean_diff",
            [_sp("classical_liberal"), _sp("austrian"), _sp("developmentalism"),
             _sp("democratic_socialist", "refuted")],
        ),
        (
            "reg_bra_pt_vs_chl_per_col_gdppc", "growth",
            "Under PT state-credit and fiscal expansion (2003-2016), Brazil underperformed market-oriented Latin American peers (Chile, Peru, Colombia) in cumulative log GDP per capita.",
            ["BRA"], ["CHL", "PER", "COL"], "wdi:NY.GDP.PCAP.KD", "log", 2003, 2016, "-", "cumulative_diff",
            [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"),
             _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted")],
        ),
        (
            "reg_bra_dilma_vs_latam_gdppc", "fiscal",
            "Under Dilma's New Economic Matrix (2011-2016: BNDES directed credit, price controls, fiscal expansion), Brazil collapsed relative to Chile, Peru, Colombia, and Mexico in log GDP per capita.",
            ["BRA"], ["CHL", "PER", "COL", "MEX"], "wdi:NY.GDP.PCAP.KD", "log", 2011, 2017, "-", "cumulative_diff",
            [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"),
             _sp("democratic_socialist", "refuted"), _sp("developmentalism", "refuted"), _sp("post_keynesian", "refuted")],
        ),
        (
            "reg_bra_pt_vs_peers_debt", "fiscal",
            "Brazil's public debt-to-GDP rose sharply relative to Chile, Peru, and Colombia over 2003-2016.",
            ["BRA"], ["CHL", "PER", "COL"], "imf_weo:GGXWDG_NGDP", "level", 2003, 2016, "+", "cumulative_diff",
            [_sp("ordoliberal"), _sp("chicago_monetarism"), _sp("austrian"),
             _sp("democratic_socialist", "refuted"), _sp("mmt", "refuted")],
        ),
        (
            "reg_bra_pt_vs_peers_gini", "distribution",
            "Under PT transfers (Bolsa Familia, 2003-2015), Brazil reduced Gini inequality faster than market peers (Chile, Colombia, Mexico).",
            ["BRA"], ["CHL", "COL", "MEX"], "wdi:SI.POV.GINI", "level", 2003, 2015, "-", "cumulative_diff",
            [_sp("democratic_socialist"), _sp("social_democratic")],  # mechanical transfer effect — calibration only
        ),
        (
            "reg_arg_kirchner_vs_chl_ury_inflation", "monetary",
            "Under Kirchnerist price/FX controls and monetary financing (2003-2015), Argentina suffered far higher inflation than Chile and Uruguay.",
            ["ARG"], ["CHL", "URY"], "imf_weo:PCPIPCH", "log1p", 2003, 2015, "+", "mean_diff",
            [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"), _sp("new_keynesian"),
             _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted"), _sp("mmt", "refuted")],
        ),
        (
            "reg_arg_vs_chl_longrun_gdppc", "institutional_quality",
            "Over 1975-2023, market-reforming Chile dramatically outperformed interventionist/Peronist Argentina in cumulative log real GDP per capita.",
            ["CHL"], ["ARG"], "wdi:NY.GDP.PCAP.KD", "log", 1975, 2023, "+", "cumulative_diff",
            [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian"),
             _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted")],
        ),
        (
            "reg_ind_license_raj_vs_east_asia", "growth",
            "Under India's socialist License Raj (1960-1990), India fell dramatically behind market-oriented East Asian peers (South Korea, Singapore, Hong Kong, Thailand) in log GDP per capita.",
            ["IND"], ["KOR", "SGP", "HKG", "THA"], "wdi:NY.GDP.PCAP.KD", "log", 1961, 1990, "-", "cumulative_diff",
            [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"),
             _sp("democratic_socialist", "refuted"), _sp("marxist_leninist", "refuted")],
        ),
        (
            "reg_fra_mitterrand_vs_oecd_unemp", "labour",
            "Following Mitterrand's 1981 nationalisations and fiscal expansion (1981-1988), France's unemployment rose relative to non-socialist G7 peers (USA, JPN, DEU, GBR).",
            ["FRA"], ["USA", "JPN", "DEU", "GBR"], "imf_weo:LUR", "level", 1980, 1988, "+", "cumulative_diff",
            [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("ordoliberal"), _sp("austrian"),
             _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted")],
        ),
        (
            "reg_grc_pasok_vs_oecd_debt", "fiscal",
            "Under prolonged public-sector expansion (1981-2009), Greece accumulated far higher public debt-to-GDP than OECD peers.",
            ["GRC"], ["DEU", "NLD", "AUT", "SWE", "DNK", "CHE", "AUS", "CAN"], "imf_weo:GGXWDG_NGDP", "level", 1981, 2009, "+", "cumulative_diff",
            [_sp("ordoliberal"), _sp("austrian"), _sp("chicago_monetarism"),
             _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted")],
        ),
        (
            "reg_ven_chavismo_vs_latam_inflation", "monetary",
            "Under Chavismo monetary-fiscal fusion and price controls (1999-2022), Venezuela suffered catastrophic inflation relative to Latin American peers.",
            ["VEN"], ["CHL", "COL", "PER", "MEX", "BRA", "URY"], "imf_weo:PCPIPCH", "log1p", 1999, 2022, "+", "mean_diff",
            [_sp("chicago_monetarism"), _sp("austrian"), _sp("classical_liberal"), _sp("ordoliberal"),
             _sp("democratic_socialist", "refuted"), _sp("marxist_leninist", "refuted"), _sp("mmt", "refuted")],
        ),
        (
            "reg_bol_mas_vs_latam_gdppc", "growth",
            "Under MAS resource nationalisation (2006-2019), Bolivia outperformed regional Latin American peers in cumulative log GDP per capita.",
            ["BOL"], ["CHL", "COL", "MEX", "BRA", "ARG", "ECU"], "wdi:NY.GDP.PCAP.KD", "log", 2006, 2019, "+", "cumulative_diff",
            [_sp("democratic_socialist"), _sp("marxist_leninist"), _sp("classical_liberal", "refuted")],
        ),
        # --- Market-Liberal / Austrian / Ordoliberal Benchmark Regimes ---
        (
            "reg_che_vs_eurozone_gdppc", "institutional_quality",
            "Sound-money, low-debt, decentralized Switzerland maintained structurally higher log real GDP per capita than major Eurozone economies (FRA, ITA, ESP, DEU) over 1980-2023.",
            ["CHE"], ["FRA", "ITA", "ESP", "DEU"], "wdi:NY.GDP.PCAP.KD", "log", 1980, 2023, "+", "mean_diff",
            [_sp("austrian"), _sp("classical_liberal"), _sp("ordoliberal"), _sp("chicago_monetarism"),
             _sp("democratic_socialist", "refuted")],
        ),
        (
            "reg_che_vs_eurozone_inflation", "monetary",
            "Sound-money Switzerland maintained lower average CPI inflation than major Eurozone economies over 1970-2023.",
            ["CHE"], ["FRA", "ITA", "ESP", "GBR"], "wdi:FP.CPI.TOTL.ZG", "level", 1970, 2023, "-", "mean_diff",
            [_sp("austrian"), _sp("chicago_monetarism"), _sp("ordoliberal"),
             _sp("mmt", "refuted")],
        ),
        (
            "reg_che_vs_eurozone_debt", "fiscal",
            "Switzerland's constitutional debt brake kept public debt-to-GDP far lower than France, Italy, Spain, and Belgium over 2003-2023.",
            ["CHE"], ["FRA", "ITA", "ESP", "BEL"], "imf_weo:GGXWDG_NGDP", "level", 2003, 2023, "-", "mean_diff",
            [_sp("austrian"), _sp("ordoliberal"), _sp("chicago_monetarism"),
             _sp("mmt", "refuted"), _sp("post_keynesian", "refuted")],
        ),
        (
            "reg_hkg_sgp_vs_region_gdppc", "trade",
            "Free-trade, low-tax city-states (Hong Kong, Singapore) dramatically outperformed interventionist regional peers (Philippines, Indonesia, India, Pakistan) in log GDP per capita over 1965-2023.",
            ["HKG", "SGP"], ["PHL", "IDN", "IND", "PAK"], "wdi:NY.GDP.PCAP.KD", "log", 1965, 2023, "+", "cumulative_diff",
            [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"),
             _sp("democratic_socialist", "refuted"), _sp("marxist_leninist", "refuted")],
        ),
        (
            "reg_swe_1970_1992_vs_oecd_growth", "fiscal",
            "During Sweden's peak public-spending / Wage-Earner-Fund expansion era (1970-1992), Sweden underperformed market-oriented OECD peers (USA, CHE, AUS, JPN) in cumulative log GDP per capita.",
            ["SWE"], ["USA", "CHE", "AUS", "JPN"], "wdi:NY.GDP.PCAP.KD", "log", 1970, 1992, "-", "cumulative_diff",
            [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"),
             _sp("democratic_socialist", "refuted"), _sp("social_democratic", "refuted")],
        ),
        (
            "reg_swe_post1993_vs_eurozone_gdppc", "fiscal",
            "After Sweden's 1993 market deregulation, pension reform, and fiscal surplus rules (1993-2023), Sweden outperformed France and Italy in cumulative log GDP per capita.",
            ["SWE"], ["FRA", "ITA"], "wdi:NY.GDP.PCAP.KD", "log", 1993, 2023, "+", "cumulative_diff",
            [_sp("ordoliberal"), _sp("classical_liberal"), _sp("social_democratic")],
        ),
        (
            "reg_est_pol_vs_blr_ukr_inflation", "monetary",
            "Market-reforming Estonia and Poland achieved far lower inflation than state-dominated Belarus and Ukraine over 1995-2023.",
            ["EST", "POL"], ["BLR", "UKR"], "imf_weo:PCPIPCH", "log1p", 1995, 2023, "-", "mean_diff",
            [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"),
             _sp("marxist_leninist", "refuted")],
        ),
    ]

    for hid, topic, claim, trt, cmp_e, sid, tr, y0, y1, direction, mode, schools in regime_bilateral:
        if sid not in avail:
            continue
        specs.append(_spec(
            hid=hid,
            topic=topic,
            family_id=hid,
            claim=claim,
            claimed_tier="descriptive",
            estimator="bilateral",
            params={"treated_entities": trt, "comparator_entities": cmp_e, "mode": mode, "window_years": 3},
            entities=sorted(set(trt + cmp_e)),
            start_year=y0,
            end_year=y1,
            variables=[{"name": "y", "role": "outcome", "series_id": sid, "transform": tr}],
            direction=direction,
            min_obs=8,
            min_entities=2,
            alpha=0.05,
            prior=0.70,
            tags=["policy_regime", "bilateral"],
            schools=schools,
        ))

    # -----------------------------------------------------------------------
    # B. Real-World Regime Synthetic Controls (Brazil PT, South Africa ANC, Argentina, France, India)
    # -----------------------------------------------------------------------
    regime_sc = [
        (
            "sc_zaf_2008_soe_capture_gdppc", "institutional_quality",
            "Following post-2008 ANC state-enterprise expansion and governance decline, South Africa's log real GDP per capita fell below its synthetic African/emerging counterfactual.",
            "ZAF", 2008, ["AFRICA", "EMERGING"], "wdi:NY.GDP.PCAP.KD", "log", 1990, 2023, "-", False,
            [_sp("classical_liberal"), _sp("austrian"), _sp("institutionalism"), _sp("chicago_monetarism"),
             _sp("democratic_socialist", "refuted")],
        ),
        (
            "sc_bra_2011_dilma_intervention_gdppc", "fiscal",
            "Following Brazil's 2011 New Economic Matrix (directed credit, price controls, fiscal expansion), Brazil's log GDP per capita fell below its synthetic Latin American counterfactual.",
            "BRA", 2011, ["LATAM", "EMERGING"], "wdi:NY.GDP.PCAP.KD", "log", 1994, 2022, "-", True,
            [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"), _sp("ordoliberal"),
             _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted")],
        ),
        (
            "sc_arg_2003_kirchner_inflation", "monetary",
            "Following 2003 Kirchnerist price/FX controls and monetary expansion, Argentina's inflation rose above its synthetic Latin American counterfactual.",
            "ARG", 2007, ["LATAM"], "imf_weo:PCPIPCH", "log1p", 1992, 2022, "+", True,
            [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"),
             _sp("democratic_socialist", "refuted"), _sp("mmt", "refuted")],
        ),
        (
            "sc_fra_1981_mitterrand_unemp", "labour",
            "Following Mitterrand's 1981 nationalisations and labour-market intervention, France's unemployment rose above its synthetic OECD counterfactual.",
            "FRA", 1981, ["OECD"], "imf_weo:LUR", "level", 1970, 1995, "+", True,
            [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("ordoliberal"),
             _sp("democratic_socialist", "refuted")],
        ),
        (
            "sc_che_2003_debt_brake_debt", "fiscal",
            "Following Switzerland's 2003 constitutional debt brake, Swiss public debt-to-GDP fell below its synthetic OECD counterfactual.",
            "CHE", 2003, ["OECD"], "imf_weo:GGXWDG_NGDP", "level", 1985, 2022, "-", False,
            [_sp("austrian"), _sp("ordoliberal"), _sp("chicago_monetarism"),
             _sp("mmt", "refuted"), _sp("post_keynesian", "refuted")],
        ),
        (
            "sc_swe_1970_welfare_expansion_gdppc", "fiscal",
            "Following Sweden's 1970s rapid tax-and-spending expansion, Sweden's log GDP per capita lagged its synthetic OECD counterfactual through 1992.",
            "SWE", 1973, ["OECD"], "wdi:NY.GDP.PCAP.KD", "log", 1960, 1993, "-", False,
            [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"),
             _sp("democratic_socialist", "refuted"), _sp("social_democratic", "refuted")],
        ),
    ]
    for hid, topic, claim, trt, eyr, grp, sid, tr, y0, y1, direction, demean, schools in regime_sc:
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
                "treated_entity": trt, "event_year": eyr, "demean": demean,
                "min_pre_years": 5, "min_post_years": 5, "max_pre_rmspe_ratio": 0.45,
            },
            entities=ents,
            start_year=y0,
            end_year=y1,
            variables=[{"name": "y", "role": "outcome", "series_id": sid, "transform": tr}],
            direction=direction,
            alpha=0.15,
            min_obs=30,
            min_entities=5,
            max_pre_rmspe_ratio=0.45,
            prior=0.65,
            tags=["policy_regime", "synthetic_control"],
            schools=schools,
        ))

    # -----------------------------------------------------------------------
    # C. Symmetric Staggered DiD + Event Study: Market-Reform Wave vs State-Intervention Wave
    # -----------------------------------------------------------------------
    regime_waves = [
        (
            "market_reform_wave", "growth",
            {"CHL": 1975, "CHN": 1978, "GBR": 1979, "AUS": 1983, "NZL": 1984, "VNM": 1986, "IRL": 1987, "POL": 1990, "IND": 1991, "EST": 1992, "SWE": 1993},
            ["GLOBAL"], 1968, 2019,
            [
                ("wdi:NY.GDP.PCAP.KD", "log", "+", "Major market-liberalization reform packages raise real GDP per capita.",
                 [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"),
                  _sp("democratic_socialist", "refuted"), _sp("marxist_leninist", "refuted"), _sp("marxian", "refuted")]),
                ("wdi:NE.TRD.GNFS.ZS", "level", "+", "Major market-liberalization reforms expand trade openness (% GDP).",
                 [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian"),
                  _sp("marxist_leninist", "refuted")]),
                ("wdi:FP.CPI.TOTL.ZG", "log1p", "-", "Major market-liberalization and monetary stabilization reforms lower CPI inflation.",
                 [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"), _sp("new_keynesian")]),
                ("wdi:SP.DYN.LE00.IN", "level", "+", "Major market-liberalization reforms are followed by higher life expectancy.",
                 [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("degrowth", "refuted")]),
            ],
        ),
        (
            "state_intervention_wave", "institutional_quality",
            {"FRA": 1981, "GRC": 1981, "VEN": 1999, "ZWE": 2000, "ARG": 2003, "BOL": 2006, "ZAF": 2008, "BRA": 2011},
            ["GLOBAL"], 1972, 2022,
            [
                ("wdi:NY.GDP.PCAP.KD", "log", "-", "Episodes of state-led nationalisation, price/FX controls, and heavy fiscal intervention reduce real GDP per capita relative to peers.",
                 [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"), _sp("ordoliberal"),
                  _sp("democratic_socialist", "refuted"), _sp("marxist_leninist", "refuted"), _sp("post_keynesian", "refuted")]),
                ("imf_weo:PCPIPCH", "log1p", "+", "Episodes of state-interventionist fiscal-monetary expansion increase CPI inflation.",
                 [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"),
                  _sp("democratic_socialist", "refuted"), _sp("mmt", "refuted")]),
                ("imf_weo:NID_NGDP", "level", "-", "Episodes of state intervention and nationalisation depress aggregate investment (% GDP).",
                 [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"),
                  _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted")]),
                ("wdi:SL.UEM.TOTL.ZS", "level", "+", "State-interventionist episodes raise unemployment relative to peer countries.",
                 [_sp("classical_liberal"), _sp("austrian"), _sp("ordoliberal"),
                  _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted")]),
                ("wdi:SI.POV.GINI", "level", "-", "State-interventionist democratic-socialist episodes reduce Gini inequality.",
                 [_sp("democratic_socialist"), _sp("social_democratic"), _sp("classical_liberal", "refuted")]),
            ],
        ),
    ]
    for wid, topic, cohorts, ents, y0, y1, outcomes in regime_waves:
        for sid, tr, direction, claim, schools in outcomes:
            if sid not in avail:
                continue
            short_s = sid.split(":")[1].lower().replace(".", "_")
            specs.append(_spec(
                hid=f"did_{wid}_{short_s}",
                topic=topic,
                family_id=f"{wid}_{short_s}",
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
                tags=["policy_regime", "staggered_did", wid],
                schools=schools,
            ))
            specs.append(_spec(
                hid=f"es_{wid}_{short_s}",
                topic=topic,
                family_id=f"{wid}_{short_s}",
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
                tags=["policy_regime", "event_study", wid],
                schools=schools,
            ))

    # -----------------------------------------------------------------------
    # D. Coded Policy-Axis Panel Suite (Using IESET's `movements:axis_*` Panels!)
    # -----------------------------------------------------------------------
    axis_tests = [
        ("axis_prop_rights_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "movements:axis_institutional_property_rights", "+",
         "Coded policy shifts strengthening property rights raise real GDP per capita.",
         [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"), _sp("institutionalism"), _sp("ordoliberal"),
          _sp("marxist_leninist", "refuted"), _sp("democratic_socialist", "refuted")]),
        ("axis_prop_rights_invest", "institutional_quality", "imf_weo:NID_NGDP", "level", "movements:axis_institutional_property_rights", "+",
         "Coded policy shifts strengthening property rights raise aggregate investment (% GDP).",
         [_sp("classical_liberal"), _sp("austrian"), _sp("institutionalism"), _sp("marxist_leninist", "refuted")]),
        ("axis_rol_gdppc", "institutional_quality", "wdi:NY.GDP.PCAP.KD", "log", "movements:axis_institutional_rule_of_law", "+",
         "Coded policy shifts strengthening rule of law raise real GDP per capita.",
         [_sp("institutionalism"), _sp("ordoliberal"), _sp("classical_liberal"), _sp("austrian")]),
        ("axis_cbi_inflation", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "movements:axis_monetary_central_bank_independence", "-",
         "Coded shifts toward central bank independence reduce CPI inflation.",
         [_sp("chicago_monetarism"), _sp("new_keynesian"), _sp("ordoliberal"), _sp("austrian"),
          _sp("mmt", "refuted"), _sp("post_keynesian", "refuted")]),
        ("axis_mon_exp_inflation", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "movements:axis_monetary_monetary_expansion_direction", "+",
         "Coded monetary-expansion policy stances increase CPI inflation.",
         [_sp("chicago_monetarism"), _sp("austrian"), _sp("ordoliberal"), _sp("mmt", "refuted")]),
        ("axis_trade_open_gdppc", "trade", "wdi:NY.GDP.PCAP.KD", "log", "movements:axis_regulatory_trade_openness", "+",
         "Coded policy shifts toward trade openness raise real GDP per capita.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian"),
          _sp("marxist_leninist", "refuted"), _sp("degrowth", "refuted")]),
        ("axis_trade_open_exports", "trade", "wdi:NE.EXP.GNFS.ZS", "level", "movements:axis_regulatory_trade_openness", "+",
         "Coded trade-openness policy shifts increase exports as a share of GDP.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("developmentalism")]),
        ("axis_prod_comp_gdppc", "regulatory", "wdi:NY.GDP.PCAP.KD", "log", "movements:axis_regulatory_product_market_competition", "+",
         "Coded shifts toward product-market competition (privatisation / anti-monopoly opening) raise real GDP per capita.",
         [_sp("classical_liberal"), _sp("ordoliberal"), _sp("austrian"), _sp("chicago_monetarism"),
          _sp("democratic_socialist", "refuted"), _sp("marxist_leninist", "refuted")]),
        ("axis_prod_comp_tfp", "growth", "pwt:rtfpna", "log", "movements:axis_regulatory_product_market_competition", "+",
         "Coded product-market competition reforms increase total factor productivity.",
         [_sp("classical_liberal"), _sp("ordoliberal"), _sp("austrian"), _sp("democratic_socialist", "refuted")]),
        ("axis_labour_flex_unemp", "labour", "wdi:SL.UEM.TOTL.ZS", "level", "movements:axis_regulatory_labour_market_flexibility", "-",
         "Coded labour-market flexibility reforms lower unemployment.",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("ordoliberal"), _sp("austrian"),
          _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted")]),
        ("axis_spending_gdppc", "fiscal", "wdi:NY.GDP.PCAP.KD", "log", "movements:axis_fiscal_spending_level", "-",
         "Coded increases in government spending stance are negatively associated with real GDP per capita.",
         [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"),
          _sp("democratic_socialist", "refuted"), _sp("post_keynesian", "refuted"), _sp("mmt", "refuted")]),
        ("axis_spending_inflation", "fiscal", "wdi:FP.CPI.TOTL.ZG", "log1p", "movements:axis_fiscal_spending_level", "+",
         "Coded fiscal spending expansion raises CPI inflation.",
         [_sp("austrian"), _sp("chicago_monetarism"), _sp("ordoliberal"), _sp("mmt", "refuted")]),
        ("axis_spending_debt", "fiscal", "imf_weo:GGXWDG_NGDP", "level", "movements:axis_fiscal_spending_level", "+",
         "Coded fiscal spending expansion raises public debt-to-GDP.",
         [_sp("ordoliberal"), _sp("austrian"), _sp("chicago_monetarism")]),
        ("axis_transfer_gini", "distribution", "wdi:SI.POV.GINI", "level", "movements:axis_fiscal_transfer_expansion", "-",
         "Coded transfer-state expansion reduces Gini income inequality.",
         [_sp("social_democratic"), _sp("democratic_socialist"), _sp("classical_liberal", "refuted")]),
        ("axis_tax_prog_gini", "distribution", "wdi:SI.POV.GINI", "level", "movements:axis_fiscal_tax_progressivity", "-",
         "Coded increases in tax progressivity reduce Gini income inequality.",
         [_sp("social_democratic"), _sp("democratic_socialist"), _sp("marxian"), _sp("classical_liberal", "refuted")]),
        ("axis_tax_corp_invest", "fiscal", "imf_weo:NID_NGDP", "level", "movements:axis_fiscal_tax_corporate", "-",
         "Coded increases in corporate taxation reduce aggregate investment (% GDP).",
         [_sp("classical_liberal"), _sp("chicago_monetarism"), _sp("austrian"),
          _sp("democratic_socialist", "refuted"), _sp("marxian", "refuted")]),
        ("axis_subsidy_manuf", "fiscal", "wdi:NV.IND.MANF.ZS", "level", "movements:axis_fiscal_sectoral_subsidy", "+",
         "Coded sectoral industrial subsidies expand domestic manufacturing share.",
         [_sp("developmentalism"), _sp("market_socialist"), _sp("marxist_leninist"),
          _sp("classical_liberal", "refuted"), _sp("austrian", "refuted")]),
        ("axis_findereg_credit", "monetary", "wdi:FS.AST.PRVT.GD.ZS", "level", "movements:axis_regulatory_financial_deregulation", "+",
         "Coded financial deregulation expands private credit-to-GDP.",
         [_sp("post_keynesian"), _sp("austrian"), _sp("classical_liberal")]),
        ("axis_env_str_co2", "energy", "wdi:EN.GHG.CO2.PC.CE.AR5", "log", "movements:axis_regulatory_environmental_stringency", "-",
         "Coded environmental stringency lowers CO2 emissions per capita.",
         [_sp("eco_socialist"), _sp("social_democratic"), _sp("degrowth", "refuted")]),
        # Direct school-alignment trajectory tests using IESET's own coded movement alignment panels!
        ("align_classical_liberal_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "movements:classical_liberal_alignment", "+",
         "Governing movements aligned with Classical Liberalism raise log real GDP per capita.",
         [_sp("classical_liberal"), _sp("austrian"), _sp("chicago_monetarism"), _sp("democratic_socialist", "refuted"), _sp("marxist_leninist", "refuted")]),
        ("align_austrian_inflation", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "movements:austrian_alignment", "-",
         "Governing movements aligned with Austrian sound-money principles achieve lower CPI inflation.",
         [_sp("austrian"), _sp("chicago_monetarism"), _sp("ordoliberal"), _sp("mmt", "refuted")]),
        ("align_ordoliberal_debt", "fiscal", "imf_weo:GGXWDG_NGDP", "level", "movements:ordoliberal_alignment", "-",
         "Governing movements aligned with Ordoliberalism keep public debt-to-GDP lower.",
         [_sp("ordoliberal"), _sp("austrian"), _sp("mmt", "refuted")]),
        ("align_democratic_socialist_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "movements:democratic_socialist_alignment", "+",
         "Governing movements aligned with Democratic Socialism raise log real GDP per capita.",
         [_sp("democratic_socialist"), _sp("classical_liberal", "refuted"), _sp("austrian", "refuted"), _sp("chicago_monetarism", "refuted")]),
        ("align_democratic_socialist_inflation", "monetary", "wdi:FP.CPI.TOTL.ZG", "log1p", "movements:democratic_socialist_alignment", "-",
         "Governing movements aligned with Democratic Socialism maintain lower CPI inflation.",
         [_sp("democratic_socialist"), _sp("chicago_monetarism", "refuted"), _sp("austrian", "refuted")]),
        ("align_marxist_leninist_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "movements:marxist_leninist_alignment", "+",
         "Governing movements aligned with Marxism-Leninism raise log real GDP per capita.",
         [_sp("marxist_leninist"), _sp("classical_liberal", "refuted"), _sp("austrian", "refuted"), _sp("chicago_monetarism", "refuted")]),
        ("align_market_socialist_gdppc", "growth", "wdi:NY.GDP.PCAP.KD", "log", "movements:market_socialist_alignment", "+",
         "Governing movements aligned with Market Socialism raise log real GDP per capita.",
         [_sp("market_socialist"), _sp("developmentalism"), _sp("austrian", "refuted")]),
        ("align_social_democratic_gini", "distribution", "wdi:SI.POV.GINI", "level", "movements:social_democratic_alignment", "-",
         "Governing movements aligned with Social Democracy reduce Gini inequality.",
         [_sp("social_democratic"), _sp("classical_liberal", "refuted")]),
        ("align_developmentalism_manuf", "growth", "wdi:NV.IND.MANF.ZS", "level", "movements:developmentalism_alignment", "+",
         "Governing movements aligned with Developmentalism expand manufacturing share of GDP.",
         [_sp("developmentalism"), _sp("classical_liberal", "refuted")]),
    ]

    for slug, topic, y_s, y_tr, x_s, direction, claim, schools in axis_tests:
        if y_s not in avail or x_s not in avail:
            continue
        # 1) Panel TWFE (Global 1970-2023)
        specs.append(_spec(
            hid=f"pax_twfe_{slug}",
            topic=topic,
            family_id=f"pax_{slug}",
            claim=f"[Policy-Axis TWFE] {claim}",
            claimed_tier="associational",
            estimator="panel_twfe",
            params={"entity_fe": True, "time_fe": True, "cluster": "entity"},
            entities=["GLOBAL"],
            start_year=1970,
            end_year=2023,
            variables=[
                {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_s, "transform": "level"},
            ],
            direction=direction,
            min_obs=50,
            min_entities=10,
            alpha=0.05,
            prior=0.58,
            tags=["policy_axis", "panel_twfe"],
            schools=schools,
        ))
        # 2) Local Projection (h=3y cumulative response) — shares SAME canonical family_id `pax_{slug}`!
        specs.append(_spec(
            hid=f"pax_lp3_{slug}",
            topic=topic,
            family_id=f"pax_{slug}",
            claim=f"[Policy-Axis LP h=3y] {claim}",
            claimed_tier="associational",
            estimator="local_proj",
            params={"horizon": 3, "max_horizon": 3, "cumulative": True, "lags": 2, "entity_fe": True, "time_fe": True},
            entities=["GLOBAL"],
            start_year=1970,
            end_year=2023,
            variables=[
                {"name": "y", "role": "outcome", "series_id": y_s, "transform": y_tr},
                {"name": "x", "role": "treatment", "series_id": x_s, "transform": "diff"},
            ],
            direction=direction,
            min_obs=50,
            min_entities=10,
            alpha=0.05,
            prior=0.55,
            tags=["policy_axis", "local_projection"],
            schools=schools,
        ))

    return specs
