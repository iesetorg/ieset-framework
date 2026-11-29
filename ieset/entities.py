"""Canonical entity (ISO3 country / territory / aggregate) registry and group definitions."""
from __future__ import annotations

import re

# Valid ISO 3166-1 alpha-3 country/territory codes + common macro aggregates
ISO2_TO_ISO3: dict[str, str] = {
    "AD": "AND", "AE": "ARE", "AF": "AFG", "AG": "ATG", "AL": "ALB", "AM": "ARM",
    "AO": "AGO", "AR": "ARG", "AT": "AUT", "AU": "AUS", "AZ": "AZE", "BA": "BIH",
    "BB": "BRB", "BD": "BGD", "BE": "BEL", "BF": "BFA", "BG": "BGR", "BH": "BHR",
    "BI": "BDI", "BJ": "BEN", "BN": "BRN", "BO": "BOL", "BR": "BRA", "BS": "BHS",
    "BT": "BTN", "BW": "BWA", "BY": "BLR", "BZ": "BLZ", "CA": "CAN", "CD": "COD",
    "CF": "CAF", "CG": "COG", "CH": "CHE", "CI": "CIV", "CL": "CHL", "CM": "CMR",
    "CN": "CHN", "CO": "COL", "CR": "CRI", "CU": "CUB", "CV": "CPV", "CY": "CYP",
    "CZ": "CZE", "DE": "DEU", "DJ": "DJI", "DK": "DNK", "DM": "DMA", "DO": "DOM",
    "DZ": "DZA", "EC": "ECU", "EE": "EST", "EG": "EGY", "EL": "GRC", "ER": "ERI",
    "ES": "ESP", "ET": "ETH", "FI": "FIN", "FJ": "FJI", "FR": "FRA", "GA": "GAB",
    "GB": "GBR", "GD": "GRD", "GE": "GEO", "GH": "GHA", "GM": "GMB", "GN": "GIN",
    "GQ": "GNQ", "GR": "GRC", "GT": "GTM", "GW": "GNB", "GY": "GUY", "HK": "HKG",
    "HN": "HND", "HR": "HRV", "HT": "HTI", "HU": "HUN", "ID": "IDN", "IE": "IRL",
    "IL": "ISR", "IN": "IND", "IQ": "IRQ", "IR": "IRN", "IS": "ISL", "IT": "ITA",
    "JM": "JAM", "JO": "JOR", "JP": "JPN", "KE": "KEN", "KG": "KGZ", "KH": "KHM",
    "KI": "KIR", "KM": "COM", "KN": "KNA", "KP": "PRK", "KR": "KOR", "KW": "KWT",
    "KZ": "KAZ", "LA": "LAO", "LB": "LBN", "LC": "LCA", "LI": "LIE", "LK": "LKA",
    "LR": "LBR", "LS": "LSO", "LT": "LTU", "LU": "LUX", "LV": "LVA", "LY": "LBY",
    "MA": "MAR", "MC": "MCO", "MD": "MDA", "ME": "MNE", "MG": "MDG", "MK": "MKD",
    "ML": "MLI", "MM": "MMR", "MN": "MNG", "MO": "MAC", "MR": "MRT", "MT": "MLT",
    "MU": "MUS", "MV": "MDV", "MW": "MWI", "MX": "MEX", "MY": "MYS", "MZ": "MOZ",
    "NA": "NAM", "NE": "NER", "NG": "NGA", "NI": "NIC", "NL": "NLD", "NO": "NOR",
    "NP": "NPL", "NR": "NRU", "NZ": "NZL", "OM": "OMN", "PA": "PAN", "PE": "PER",
    "PG": "PNG", "PH": "PHL", "PK": "PAK", "PL": "POL", "PR": "PRI", "PS": "PSE",
    "PT": "PRT", "PW": "PLW", "PY": "PRY", "QA": "QAT", "RO": "ROU", "RS": "SRB",
    "RU": "RUS", "RW": "RWA", "SA": "SAU", "SB": "SLB", "SC": "SYC", "SD": "SDN",
    "SE": "SWE", "SG": "SGP", "SI": "SVN", "SK": "SVK", "SL": "SLE", "SM": "SMR",
    "SN": "SEN", "SO": "SOM", "SR": "SUR", "SS": "SSD", "ST": "STP", "SV": "SLV",
    "SY": "SYR", "SZ": "SWZ", "TD": "TCD", "TG": "TGO", "TH": "THA", "TJ": "TJK",
    "TL": "TLS", "TM": "TKM", "TN": "TUN", "TO": "TON", "TR": "TUR", "TT": "TTO",
    "TV": "TUV", "TW": "TWN", "TZ": "TZA", "UA": "UKR", "UG": "UGA", "UK": "GBR",
    "US": "USA", "UY": "URY", "UZ": "UZB", "VC": "VCT", "VE": "VEN", "VN": "VNM",
    "VU": "VUT", "WS": "WSM", "XK": "XKX", "XM": "EA20", "YE": "YEM", "ZA": "ZAF",
    "ZM": "ZMB", "ZW": "ZWE",
}

VALID_ISO3: frozenset[str] = frozenset(ISO2_TO_ISO3.values()) | frozenset({
    "WLD", "EU27", "EA20", "EA19", "OECD", "SUN", "CSK", "YUG", "DDR", "DEU_W", "DEU_E",
})

# Non-country World Bank / IMF regional aggregate codes to exclude from country panels
WDI_AGGREGATE_CODES: frozenset[str] = frozenset({
    "AFE", "AFW", "ARB", "CEB", "CSS", "EAP", "EAR", "EAS", "ECA", "ECS", "EMU",
    "EUU", "FCS", "HIC", "HPC", "IBD", "IBT", "IDA", "IDB", "IDX", "INX", "LAC",
    "LCN", "LDC", "LIC", "LMC", "LMY", "LTE", "MEA", "MIC", "MNA", "NAC", "OED",
    "OSS", "PRE", "PSS", "PST", "SAS", "SSA", "SSF", "SST", "TEA", "TEC", "TLA",
    "TMN", "TSA", "TSS", "UMC", "WLD",
})

ENTITY_GROUPS: dict[str, tuple[str, ...]] = {
    "OECD": (
        "AUS", "AUT", "BEL", "CAN", "CHE", "CHL", "COL", "CRI", "CZE", "DEU",
        "DNK", "ESP", "EST", "FIN", "FRA", "GBR", "GRC", "HUN", "IRL", "ISL",
        "ISR", "ITA", "JPN", "KOR", "LTU", "LUX", "LVA", "MEX", "NLD", "NOR",
        "NZL", "POL", "PRT", "SVK", "SVN", "SWE", "TUR", "USA",
    ),
    "G7": ("CAN", "DEU", "FRA", "GBR", "ITA", "JPN", "USA"),
    "G20": (
        "ARG", "AUS", "BRA", "CAN", "CHN", "DEU", "FRA", "GBR", "IDN", "IND",
        "ITA", "JPN", "KOR", "MEX", "RUS", "SAU", "TUR", "USA", "ZAF",
    ),
    "EU": (
        "AUT", "BEL", "BGR", "HRV", "CYP", "CZE", "DNK", "EST", "FIN", "FRA",
        "DEU", "GRC", "HUN", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT", "NLD",
        "POL", "PRT", "ROU", "SVK", "SVN", "ESP", "SWE",
    ),
    "EUROZONE": (
        "AUT", "BEL", "HRV", "CYP", "EST", "FIN", "FRA", "DEU", "GRC", "IRL",
        "ITA", "LVA", "LTU", "LUX", "MLT", "NLD", "PRT", "SVK", "SVN", "ESP",
    ),
    "NORDIC": ("DNK", "FIN", "ISL", "NOR", "SWE"),
    "ANGLO": ("AUS", "CAN", "GBR", "IRL", "NZL", "USA"),
    "LATAM": (
        "ARG", "BOL", "BRA", "CHL", "COL", "CRI", "DOM", "ECU", "SLV", "GTM",
        "HND", "JAM", "MEX", "NIC", "PAN", "PER", "PRY", "URY", "VEN",
    ),
    "ASIA_EM": (
        "BGD", "CHN", "IDN", "IND", "KHM", "LAO", "LKA", "MYS", "PAK", "PHL",
        "THA", "VNM",
    ),
    "EAST_ASIA": ("CHN", "HKG", "JPN", "KOR", "SGP", "TWN"),
    "AFRICA": (
        "AGO", "BEN", "BFA", "BWA", "CIV", "CMR", "DZA", "EGY", "ETH", "GHA",
        "KEN", "MAR", "MOZ", "MUS", "NAM", "NGA", "RWA", "SEN", "TUN", "TZA",
        "UGA", "ZAF", "ZMB", "ZWE",
    ),
    "MENA": (
        "ARE", "BHR", "DZA", "EGY", "IRN", "IRQ", "ISR", "JOR", "KWT", "LBN",
        "MAR", "OMN", "QAT", "SAU", "TUN", "TUR",
    ),
    "POST_SOVIET": (
        "ARM", "AZE", "BLR", "EST", "GEO", "KAZ", "KGZ", "LTU", "LVA", "MDA",
        "RUS", "TJK", "TKM", "UKR", "UZB",
    ),
    "CEE": (
        "BGR", "CZE", "EST", "HRV", "HUN", "LTU", "LVA", "POL", "ROU", "SVK", "SVN",
    ),
    "ADVANCED": (
        "AUS", "AUT", "BEL", "CAN", "CHE", "DEU", "DNK", "ESP", "FIN", "FRA",
        "GBR", "GRC", "HKG", "IRL", "ISL", "ISR", "ITA", "JPN", "KOR", "LUX",
        "NLD", "NOR", "NZL", "PRT", "SGP", "SWE", "TWN", "USA",
    ),
    "EMERGING": (
        "ARG", "BGD", "BRA", "CHL", "CHN", "COL", "EGY", "IDN", "IND", "MAR",
        "MEX", "MYS", "NGA", "PAK", "PER", "PHL", "POL", "ROU", "RUS", "THA",
        "TUR", "UKR", "VNM", "ZAF",
    ),
}

_ISO3_RE = re.compile(r"^[A-Z]{3}$")


def normalise_entity(raw: str | None) -> str | None:
    """Convert raw entity string (ISO2 or ISO3) into canonical uppercase ISO3, or None."""
    if not raw or not isinstance(raw, str):
        return None
    token = raw.strip().upper()
    if token in ("WORLD", "GLOBAL", "WLD"):
        return "WLD"
    if token in ("EA", "EA20", "EA19", "EA21", "U2", "EUROAREA"):
        return "EA20"
    if token in ("EU", "EU27", "EU27_2020"):
        return "EU27"
    if len(token) == 2 and token in ISO2_TO_ISO3:
        return ISO2_TO_ISO3[token]
    if _ISO3_RE.match(token) and token not in WDI_AGGREGATE_CODES:
        return token
    return None


def expand_entities(tokens: list[str] | tuple[str, ...]) -> list[str] | None:
    """Expand group tokens (OECD, LATAM, etc.) into sorted unique ISO3 list.

    Returns None if 'GLOBAL' / 'ALL' is present (meaning all real countries, excluding WDI aggregates).
    """
    out: set[str] = set()
    for t in tokens:
        u = str(t).strip().upper()
        if u in ("GLOBAL", "ALL", "*"):
            return None
        if u in ENTITY_GROUPS:
            out.update(ENTITY_GROUPS[u])
        else:
            norm = normalise_entity(u)
            if norm:
                out.add(norm)
    return sorted(out)
