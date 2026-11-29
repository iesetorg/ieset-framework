"""Single Source of Truth: Policy-to-School Doctrine Matrix (IESET v3).

Maps canonical economic policy mechanisms (derived strictly from canonical
policy axes and data/schools.yaml) to explicit school predictions
('supported' vs 'refuted').

Design invariants:
  1. Every scored mechanism is genuinely CONTESTED (>=1 supported, >=1 refuted)
     on an actual economic disagreement — NEVER on first-order accounting
     identities (e.g. 'cash transfers lower after-tax Gini') or consensus
     development facts ('better ports expand trade', 'R&D expands high-tech exports').
  2. Every school is represented strictly by its documented economic doctrine
     in data/schools.yaml (archived v1/v2 positions/*.yaml) with zero strawman `refuted` tags.
  3. Zero climate-physics / physical-emissions outcomes appear here.
"""
from __future__ import annotations


def _sp(school: str, expected: str) -> dict[str, str]:
    return {"school_id": school, "expected_verdict": expected, "polarity": "aligned"}


# Each entry: policy_key -> (list_of_supported_schools, list_of_refuted_schools)
POLICY_DOCTRINE_MATRIX: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    # 1. Private property rights, rule of law, anti-expropriation -> growth / investment / firm entry
    "property_rights_growth": (
        ("classical_liberal", "austrian", "chicago_monetarism", "ordoliberal", "institutionalism", "new_keynesian", "social_democratic", "developmentalism"),
        ("marxist_leninist", "eco_socialist", "marxian", "degrowth", "market_socialist"),
    ),
    # 2. Market liberalization / deregulation / privatization -> growth / productivity
    "market_liberalization_growth": (
        ("classical_liberal", "austrian", "chicago_monetarism", "ordoliberal", "institutionalism", "new_keynesian"),
        ("democratic_socialist", "marxist_leninist", "marxian", "eco_socialist", "degrowth", "post_keynesian", "market_socialist", "developmentalism"),
    ),
    # 3. Trade openness / WTO / lower tariffs -> GDP/cap, exports, real income
    "trade_openness_prosperity": (
        ("classical_liberal", "chicago_monetarism", "austrian", "ordoliberal", "new_keynesian", "institutionalism", "social_democratic", "market_socialist"),
        ("marxist_leninist", "eco_socialist", "degrowth", "marxian", "developmentalism"),
    ),
    # 4. Tariff protection / infant-industry protection -> manufacturing & industrial jobs
    "tariff_protection_industry": (
        ("developmentalism", "marxist_leninist", "democratic_socialist", "marxian", "post_keynesian", "market_socialist"),
        ("classical_liberal", "chicago_monetarism", "austrian", "ordoliberal", "new_keynesian", "institutionalism"),
    ),
    # 5. Money growth -> inflation; central bank independence & inflation targeting -> low inflation
    "money_growth_inflation": (
        ("chicago_monetarism", "austrian", "ordoliberal", "new_keynesian", "classical_liberal", "institutionalism", "social_democratic"),
        ("mmt", "post_keynesian", "democratic_socialist", "marxist_leninist"),
    ),
    # 6. Money/credit expansion -> real house price bubbles & medium-run crises/NPLs (h>=3)
    # Note: Classical/Austrian/Chicago do NOT deny money & credit inflate asset prices!
    "credit_boom_asset_bubble": (
        ("austrian", "classical_liberal", "chicago_monetarism", "ordoliberal", "post_keynesian", "marxian"),
        ("mmt", "new_keynesian"),
    ),
    # 7. Central bank policy rate hikes -> lower inflation & cooler house prices
    "rate_hike_cools_prices": (
        ("new_keynesian", "chicago_monetarism", "austrian", "ordoliberal", "classical_liberal", "institutionalism"),
        ("mmt", "post_keynesian"),
    ),
    # 8. Fiscal rules / lower public debt/GDP -> lower yields & faster growth/investment
    "debt_restraint_fiscal_rules": (
        ("ordoliberal", "austrian", "chicago_monetarism", "classical_liberal", "institutionalism"),
        ("mmt", "post_keynesian", "democratic_socialist", "marxian", "eco_socialist", "market_socialist"),
    ),
    # 9. Floating sovereign currency insulates debt yields vs pegged/Eurozone regimes
    "sovereign_fx_debt_insulation": (
        ("mmt", "post_keynesian", "democratic_socialist"),
        ("ordoliberal", "chicago_monetarism", "austrian", "classical_liberal"),
    ),
    # 10. Lower statutory corporate & capital-gains tax rates -> higher investment, FDI, firm entry, GDP
    "lower_corporate_capital_tax": (
        ("classical_liberal", "chicago_monetarism", "austrian", "ordoliberal", "new_keynesian"),
        ("democratic_socialist", "marxian", "eco_socialist", "social_democratic", "post_keynesian", "mmt", "market_socialist"),
    ),
    # 11. State-interventionist / nationalisation / price-FX-control regimes -> macro underperformance
    "state_intervention_drag": (
        ("classical_liberal", "austrian", "chicago_monetarism", "ordoliberal", "institutionalism", "new_keynesian"),
        ("democratic_socialist", "marxist_leninist", "marxian", "eco_socialist", "post_keynesian", "mmt", "market_socialist"),
    ),
    # 12. Central planning / command-economy retention -> GDP stagnation vs market comparators
    "central_planning_stagnation": (
        ("classical_liberal", "austrian", "chicago_monetarism", "ordoliberal", "institutionalism", "social_democratic", "new_keynesian", "market_socialist"),
        ("marxist_leninist", "eco_socialist"),
    ),
    # 13. Fiscal austerity / rapid shock therapy -> unemployment & output scarring
    "austerity_scarring": (
        ("post_keynesian", "mmt", "democratic_socialist", "new_keynesian", "social_democratic", "marxian", "market_socialist", "institutionalism", "developmentalism"),
        ("ordoliberal", "austrian", "chicago_monetarism", "classical_liberal"),
    ),
    # 14. Labour-market flexibility & lower entry barriers -> lower unemployment & youth unemp
    "labour_flexibility_employment": (
        ("classical_liberal", "chicago_monetarism", "austrian", "ordoliberal", "new_keynesian", "institutionalism"),
        ("democratic_socialist", "marxian", "post_keynesian", "marxist_leninist", "eco_socialist", "market_socialist"),
    ),
    # 15. First-order transfer arithmetic (taxes/transfers -> lower after-tax Gini):
    # Consensus accounting — NO school denies transfers mechanically compress post-transfer Gini!
    # Left uncontested so Contested Gate keeps these as calibration facts rather than strawman losses.
    "redistribution_lowers_inequality": (
        ("social_democratic", "democratic_socialist", "post_keynesian", "new_keynesian"),
        (),
    ),
    # 16. Capital/profit share & financial deregulation -> higher top-1% wealth/income & lower labour share
    "financialization_inequality": (
        ("marxian", "democratic_socialist", "post_keynesian", "eco_socialist", "social_democratic", "marxist_leninist", "market_socialist", "institutionalism"),
        ("classical_liberal", "chicago_monetarism", "austrian", "new_keynesian"),
    ),
    # 17. Economic growth & market income gains -> lower extreme poverty, higher life expectancy & happiness
    "growth_living_standards": (
        ("classical_liberal", "chicago_monetarism", "austrian", "ordoliberal", "institutionalism", "new_keynesian", "developmentalism", "social_democratic", "market_socialist"),
        ("degrowth", "eco_socialist", "marxian"),
    ),
    # 18. State-guided industrial subsidies / directed capital formation -> industrial catch-up
    "industrial_policy_upgrading": (
        ("developmentalism", "market_socialist", "marxist_leninist", "social_democratic"),
        ("austrian", "classical_liberal", "chicago_monetarism", "degrowth", "eco_socialist"),
    ),
    # 19. Energy mandates / renewable share / environmental stringency -> economic drag on GDP/manuf
    "energy_mandate_economic_drag": (
        ("austrian", "chicago_monetarism", "classical_liberal", "ordoliberal"),
        ("eco_socialist", "degrowth", "social_democratic", "democratic_socialist"),
    ),
    # 20. Shorter annual working hours -> higher wellbeing/life expectancy holding income fixed
    "working_hours_wellbeing": (
        ("degrowth", "eco_socialist", "democratic_socialist", "social_democratic", "marxian"),
        ("classical_liberal", "chicago_monetarism", "austrian"),
    ),
    # 21. Wealth / inheritance taxation -> reduces top-1% wealth concentration
    "wealth_tax_redistribution": (
        ("democratic_socialist", "social_democratic", "marxian", "eco_socialist", "post_keynesian", "market_socialist"),
        ("classical_liberal", "austrian", "chicago_monetarism", "ordoliberal"),
    ),
    # 22. Banking crisis scarring -> deep persistent output/employment/investment losses
    "banking_crisis_scarring": (
        ("post_keynesian", "new_keynesian", "austrian", "marxian", "democratic_socialist", "institutionalism"),
        ("chicago_monetarism", "classical_liberal"),
    ),
}


def schools_for(policy_key: str, *, invert: bool = False) -> list[dict[str, str]]:
    """Return canonical list of school_predictions dicts for a policy mechanism."""
    sup, ref = POLICY_DOCTRINE_MATRIX[policy_key]
    if invert:
        sup, ref = ref, sup
    return [_sp(s, "supported") for s in sup] + [_sp(s, "refuted") for s in ref]
