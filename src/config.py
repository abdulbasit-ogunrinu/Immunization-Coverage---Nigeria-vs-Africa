"""Project configuration: paths, country groups, indicators and analysis settings.

All analysis parameters that a reader might want to change live here so that the
pipeline stays reproducible and auditable.
"""

from pathlib import Path

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "outputs" / "figures"
TABLES = ROOT / "outputs" / "tables"
REPORTS = ROOT / "reports"

for _p in (RAW, PROCESSED, FIGURES, TABLES, REPORTS):
    _p.mkdir(parents=True, exist_ok=True)

# Bundled Montserrat faces (static instances cut from the Google Fonts
# variable font). Keeping them in-repo makes figures and HTML reproducible
# offline; OFL licence is in assets/fonts/OFL.txt.
FONT_FAMILY = "Montserrat"
FONT_DIR = ROOT / "assets" / "fonts"
FONT_FILES = {
    400: FONT_DIR / "Montserrat-400.ttf",
    600: FONT_DIR / "Montserrat-600.ttf",
    700: FONT_DIR / "Montserrat-700.ttf",
}

# --------------------------------------------------------------------------
# Analysis window
# --------------------------------------------------------------------------
START_YEAR = 2000
END_YEAR = 2025          # latest year in the WUENIC series used here
BASELINE_YEAR = 2000
PRE_PANDEMIC_YEAR = 2019  # last "normal" year before COVID-19 disruption
TARGET_COVERAGE = 90.0    # IA2030 / Gavi proxy target used only for flagging

# Expected dimensions used by the QA stage, so "PASS" means a real comparison.
EXPECTED_AFRICA_COUNTRIES = 47
EXPECTED_YEARS = END_YEAR - START_YEAR + 1
EXPECTED_PEERS = 8
EXPECTED_DHS_ROUNDS = 5          # MIS rounds return no vaccination data via the API
EXPECTED_STATES = 37             # 36 states + FCT
EXPECTED_WEALTH_GROUPS = 5
EXPECTED_RESIDENCE_GROUPS = 2
EXPECTED_EDUCATION_GROUPS = 4

# --------------------------------------------------------------------------
# Country groups
# --------------------------------------------------------------------------
NIGERIA = "NGA"

# Peer group fixed a priori (excludes Nigeria from the median).
PEERS = {
    "GHA": "Ghana",
    "KEN": "Kenya",
    "ZAF": "South Africa",
    "ETH": "Ethiopia",
    "SEN": "Senegal",
    "RWA": "Rwanda",
    "UGA": "Uganda",
    "CIV": "Côte d'Ivoire",
}
PEER_ORDER = ["NGA"] + list(PEERS)

# Display names for countries returned by the WHO AFR query. The country
# universe comes from the API, so extra names here have no analytical effect.
AFRICA_NAMES = {
    "AGO": "Angola", "BDI": "Burundi", "BEN": "Benin", "BFA": "Burkina Faso",
    "BWA": "Botswana", "CAF": "Central African Republic", "CIV": "Côte d'Ivoire",
    "CMR": "Cameroon", "COD": "DR Congo", "COG": "Congo", "COM": "Comoros",
    "CPV": "Cabo Verde", "DZA": "Algeria",
    "ERI": "Eritrea", "ETH": "Ethiopia", "GAB": "Gabon", "GHA": "Ghana",
    "GIN": "Guinea", "GMB": "Gambia", "GNB": "Guinea-Bissau",
    "GNQ": "Equatorial Guinea", "KEN": "Kenya", "LBR": "Liberia",
    "LSO": "Lesotho", "MDG": "Madagascar", "MLI": "Mali", "MOZ": "Mozambique",
    "MRT": "Mauritania", "MUS": "Mauritius", "MWI": "Malawi",
    "NAM": "Namibia", "NER": "Niger", "NGA": "Nigeria", "RWA": "Rwanda",
    "SEN": "Senegal", "SLE": "Sierra Leone", "STP": "São Tomé and Príncipe",
    "SSD": "South Sudan", "SWZ": "Eswatini", "SYC": "Seychelles", "TCD": "Chad",
    "TGO": "Togo", "TZA": "Tanzania", "UGA": "Uganda", "ZAF": "South Africa",
    "ZMB": "Zambia", "ZWE": "Zimbabwe",
}

# --------------------------------------------------------------------------
# Indicators
# --------------------------------------------------------------------------
INDICATORS = {
    "dtp3": {
        "who_code": "WHS4_100",
        "dhs_code": "CH_VACC_C_DP3",
        "label": "DTP3",
        "long_label": "DTP3 vaccine (3rd dose)",
        "short": "DTP3",
    },
    "mcv1": {
        "who_code": "WHS8_110",
        "dhs_code": "CH_VACC_C_MSL",
        "label": "MCV1",
        "long_label": "Measles vaccine (1st dose, MCV1)",
        "short": "MCV1",
    },
    "dtp1": {
        "who_code": "VACCINECOVERAGE_DTP1",
        "dhs_code": "CH_VACC_C_DP1",
        "label": "DTP1",
        "long_label": "DTP1 vaccine (1st dose)",
        "short": "DTP1",
    },
    "basic": {
        "dhs_code": "CH_VACC_C_BAS",
        "label": "Basic",
        "long_label": "All eight basic antigens",
        "short": "Basic",
    },
    "none": {
        "dhs_code": "CH_VACC_C_NON",
        "label": "Zero-dose",
        "long_label": "No vaccinations received",
        "short": "None",
    },
}

PRIMARY_INDICATORS = ["dtp3", "mcv1"]

# --------------------------------------------------------------------------
# DHS settings
# --------------------------------------------------------------------------
# `year` is the DHS SurveyYear (2024) used to match WUENIC's calendar-year
# estimate; the "2023–24" label describes the fieldwork period (Dec 2023–May
# 2024). NG2025DHS is present in the cached survey list but is deliberately not
# used, so the analysis vintage stays fixed at NDHS 2023–24.
PRIMARY_SURVEY = "NG2024DHS"
SURVEY_TREND = [
    ("NG2003DHS", "2003"),
    ("NG2008DHS", "2008"),
    ("NG2010MIS", "2010"),
    ("NG2013DHS", "2013"),
    ("NG2015MIS", "2015"),
    ("NG2018DHS", "2018"),
    ("NG2021MIS", "2021"),
    ("NG2024DHS", "2023–24"),
]

# DHS region labels are hierarchical ("..Kano"). Map to geoBoundaries names.
STATE_NAME_MAP = {
    "FCT Abuja": "Abuja Federal Capital Territory",
    "Abuja": "Abuja Federal Capital Territory",
    "Nassarawa": "Nasarawa",
    "Cross River": "Cross River",
    "Akwa Ibom": "Akwa Ibom",
}

ZONES = [
    "North Central", "North East", "North West",
    "South East", "South West", "South South",
]

# --------------------------------------------------------------------------
# Analysis settings
# --------------------------------------------------------------------------
# Approximate design effect for DHS vaccination indicators. The DHS API does
# not expose confidence intervals, so we derive Wilson intervals using the
# unweighted denominator divided by this design effect. Documented as an
# approximation, not an official DHS interval.
DESIGN_EFFECT = 1.5

# Analyst-defined thresholds for classifying 2019-2025 change.
IMPROVING_PP = 5.0
DECLINING_PP = -5.0

# --------------------------------------------------------------------------
# Visual identity
# --------------------------------------------------------------------------
# Project dashboard palette (fixed by the brief). All other colours are
# derived from these three anchors so figures and reports stay consistent.
PALETTE = {
    "primary": "#454F82",
    "secondary": "#9AA5C5",
    "background": "#F6F7FA",
}

COLORS = {
    # Brand anchors
    "primary": PALETTE["primary"],
    "secondary": PALETTE["secondary"],
    "background": PALETTE["background"],
    # Series: Nigeria in primary, peers in a darker secondary for contrast
    "nigeria": PALETTE["primary"],
    "nigeria_light": "#C3CAE0",
    "peer": "#6F7EAC",
    "peer_light": "#C9D0E4",
    # Benchmarks and supporting series
    "median": "#C08A4E",
    "africa": "#8792A8",
    # Structure
    "grid": "#E0E5F0",
    "text": "#2C3357",
    "muted": "#6C769A",
    # Semantic (harmonised with the palette)
    "teal": "#3F8F83",
    "sand": "#D9B36A",
    "coral": "#C4654F",
    "ink": PALETTE["primary"],
}

ZONE_COLORS = {
    "North Central": "#454F82",
    "North East": "#6F7EAC",
    "North West": "#C4654F",
    "South East": "#3F8F83",
    "South West": "#8C7BB5",
    "South South": "#A8894E",
}

SOURCE_NOTE = (
    "Sources: WHO/UNICEF WUENIC estimates (WHO Global Health Observatory, "
    "retrieved 2026); Nigeria DHS 2023–24 via The DHS Program API; "
    "boundaries from geoBoundaries (gbOpen)."
)
