"""Step 2 - cleaning and harmonisation.

Turns the raw API payloads into tidy, documented analysis tables:

    data/processed/wuenic_africa_long.csv     country-year-indicator panel
    data/processed/wuenic_africa_wide.csv     country-year panel (DTP1/DTP3/MCV1)
    data/processed/wuenic_peers.csv           Nigeria + 8 peer countries
    data/processed/dhs_national_trend.csv     Nigerian DHS rounds, national
    data/processed/state_coverage.csv         37 states x indicators + zone
    data/processed/equity_wealth.csv          coverage by wealth quintile
    data/processed/equity_residence.csv       coverage by urban/rural
    data/processed/equity_education.csv       coverage by maternal education
    data/processed/dhs_national_estimates.csv NDHS 2023-24 national totals
    outputs/tables/data_quality_report.csv    automated QA checks

Design rules
------------
* Survey and WUENIC estimates are kept in separate tables and are never pooled.
* MCV1 and MCV2 are never combined (MCV2 is not used in this analysis).
* `survey_label` uses the fieldwork reference (e.g. "2023–24"); `year` is the
  DHS SurveyYear (2024) used to match a WUENIC calendar-year estimate.
"""

from __future__ import annotations

import json
import re

import geopandas as gpd
import numpy as np
import pandas as pd

from . import config as C


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def _read_json(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _clean_label(label: str) -> str:
    """DHS hierarchical labels are prefixed with '..'; strip and normalise."""
    return re.sub(r"^\.+\s*", "", str(label)).strip()


def _state_name(label: str) -> str:
    raw = _clean_label(label)
    return C.STATE_NAME_MAP.get(raw, raw)


# --------------------------------------------------------------------------
# WUENIC
# --------------------------------------------------------------------------
def build_wuenic() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    frames = []
    for key, meta in C.INDICATORS.items():
        code = meta.get("who_code")
        if not code:
            continue
        payload = _read_json(C.RAW / "who" / f"{code}.json")
        rows = payload.get("value", [])
        df = pd.DataFrame(
            {
                "iso3": [r["SpatialDim"] for r in rows],
                "year": [r["TimeDim"] for r in rows],
                "value": [r["NumericValue"] for r in rows],
            }
        )
        df["indicator"] = key
        frames.append(df)

    long = pd.concat(frames, ignore_index=True)
    raw_rows = len(long)
    raw_missing = int(long["value"].isna().sum())
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    non_numeric = int(long["value"].isna().sum() - raw_missing)
    long = long.dropna(subset=["value"])
    long = long[long["year"].between(C.START_YEAR, C.END_YEAR)]
    long["country"] = long["iso3"].map(C.AFRICA_NAMES).fillna(long["iso3"])
    long["is_nigeria"] = long["iso3"].eq(C.NIGERIA)
    long["is_peer"] = long["iso3"].isin(C.PEERS)
    long = (
        long[["iso3", "country", "year", "indicator", "value", "is_nigeria", "is_peer"]]
        .sort_values(["indicator", "iso3", "year"])
        .reset_index(drop=True)
    )
    long.to_csv(C.PROCESSED / "wuenic_africa_long.csv", index=False)

    wide = (
        long.pivot_table(index=["iso3", "country", "year"], columns="indicator",
                         values="value", aggfunc="first")
        .reset_index()
    )
    wide.columns.name = None
    wide = wide.sort_values(["iso3", "year"]).reset_index(drop=True)
    wide.to_csv(C.PROCESSED / "wuenic_africa_wide.csv", index=False)

    peers = wide[wide["iso3"].isin(C.PEER_ORDER)].copy()
    peers["is_nigeria"] = peers["iso3"].eq(C.NIGERIA)
    peers = peers.sort_values(["iso3", "year"]).reset_index(drop=True)
    peers.to_csv(C.PROCESSED / "wuenic_peers.csv", index=False)
    qa_info = {"raw_rows": raw_rows, "raw_missing": raw_missing,
               "non_numeric": non_numeric}
    return long, wide, qa_info


# --------------------------------------------------------------------------
# DHS - national trend
# --------------------------------------------------------------------------
def build_dhs_national() -> tuple[pd.DataFrame, dict]:
    payload = _read_json(C.RAW / "dhs" / "ng_national_trend.json")
    df = pd.DataFrame(payload["Data"])
    if df.empty:
        raise ValueError("National DHS trend payload is empty")

    label_map = dict(C.SURVEY_TREND)
    df["survey_label"] = df["SurveyId"].map(label_map).fillna(df["SurveyYear"].astype(str))
    df["indicator"] = df["IndicatorId"].map(
        {v["dhs_code"]: k for k, v in C.INDICATORS.items() if "dhs_code" in v}
    )
    unmapped = int(df["indicator"].isna().sum())
    df["value"] = pd.to_numeric(df["Value"], errors="coerce")
    df["n_unweighted"] = pd.to_numeric(df["DenominatorUnweighted"], errors="coerce")

    wide = (
        df.pivot_table(index=["SurveyId", "survey_label", "SurveyYear", "SurveyType"],
                       columns="indicator", values="value", aggfunc="first")
        .reset_index()
    )
    n = (
        df.pivot_table(index=["SurveyId"], columns="indicator",
                       values="n_unweighted", aggfunc="first")
        .add_prefix("n_")
        .reset_index()
    )
    out = wide.merge(n, on="SurveyId", how="left")
    out = out.rename(columns={"SurveyYear": "year", "SurveyType": "survey_type"})
    out = out.sort_values("year").reset_index(drop=True)

    cols = ["SurveyId", "survey_label", "year", "survey_type", "dtp1", "dtp3",
            "mcv1", "basic", "none"] + [c for c in out.columns if c.startswith("n_")]
    out = out[[c for c in cols if c in out.columns]]
    out.to_csv(C.PROCESSED / "dhs_national_trend.csv", index=False)
    return out, {"unmapped_indicators": unmapped, "payload_rows": len(df)}


# --------------------------------------------------------------------------
# DHS - NDHS 2023-24 breakdowns
# --------------------------------------------------------------------------
def _load_dhs_indicator(key: str) -> pd.DataFrame:
    code = C.INDICATORS[key]["dhs_code"]
    payload = _read_json(C.RAW / "dhs" / f"{C.PRIMARY_SURVEY}_{code}_all.json")
    df = pd.DataFrame(payload["Data"])
    df["indicator"] = key
    df["value"] = pd.to_numeric(df["Value"], errors="coerce")
    df["n"] = pd.to_numeric(df["DenominatorUnweighted"], errors="coerce")
    df["category"] = df["CharacteristicCategory"].str.strip()
    df["label"] = df["CharacteristicLabel"].map(_clean_label)
    return df[["indicator", "category", "label", "value", "n", "RegionId"]]


def build_dhs_breakdowns() -> dict[str, pd.DataFrame]:
    frames = [_load_dhs_indicator(k) for k in ("dtp1", "dtp3", "mcv1", "basic", "none")]
    raw = pd.concat(frames, ignore_index=True)

    # ---- national totals -------------------------------------------------
    total_rows = raw[raw["category"].eq("Total")]
    record = {}
    for _, row in total_rows.iterrows():
        record[f"value_{row['indicator']}"] = row["value"]
        record[f"n_{row['indicator']}"] = row["n"]
    national = pd.DataFrame([record])
    national.insert(0, "survey", C.PRIMARY_SURVEY)
    national.to_csv(C.PROCESSED / "dhs_national_estimates.csv", index=False)

    # ---- state table (with zone assignment from hierarchical order) ------
    region_rows = raw[raw["category"].eq("Region")].copy()
    # Recover the original sequence from the raw payload because pivot-free
    # concatenation may have reordered rows.
    seq = []
    for key in ("dtp1", "dtp3", "mcv1", "basic", "none"):
        payload = _read_json(C.RAW / "dhs" / f"{C.PRIMARY_SURVEY}_{C.INDICATORS[key]['dhs_code']}_all.json")
        for r in payload["Data"]:
            if r["CharacteristicCategory"].strip() == "Region":
                seq.append(r["CharacteristicLabel"])
    zone_map, current_zone = {}, None
    for label in seq:
        if label.startswith(".."):
            if current_zone is None:
                raise ValueError(f"State {label} appears before any zone")
            zone_map[_clean_label(label)] = current_zone
        else:
            current_zone = _clean_label(label)

    states = region_rows[region_rows["label"].isin(zone_map)].copy()
    states["state"] = states["label"].map(lambda x: C.STATE_NAME_MAP.get(x, x))
    states["zone"] = states["label"].map(zone_map)

    wide = (
        states.pivot_table(index=["state", "zone"], columns="indicator",
                           values="value", aggfunc="first")
        .reset_index()
    )
    ns = (
        states.pivot_table(index=["state"], columns="indicator", values="n", aggfunc="first")
        .add_prefix("n_")
        .reset_index()
    )
    state_cov = wide.merge(ns, on="state", how="left")
    state_cov["dropout_dtp1_dtp3"] = np.where(
        state_cov["dtp1"] > 0,
        (state_cov["dtp1"] - state_cov["dtp3"]) / state_cov["dtp1"] * 100,
        np.nan,
    )
    state_cov["gap_dtp3_mcv1"] = state_cov["dtp3"] - state_cov["mcv1"]
    state_cov = state_cov.sort_values("dtp3", ascending=False).reset_index(drop=True)
    state_cov.to_csv(C.PROCESSED / "state_coverage.csv", index=False)

    # ---- equity tables ---------------------------------------------------
    def _equity(category: str, order_labels: list[str] | None = None) -> pd.DataFrame:
        sub = raw[raw["category"].eq(category)].copy()
        wide = (
            sub.pivot_table(index="label", columns="indicator", values="value", aggfunc="first")
            .reindex(order_labels) if order_labels else
            sub.pivot_table(index="label", columns="indicator", values="value", aggfunc="first")
        )
        wide = wide.reset_index().rename(columns={"label": "group"})
        wide["survey"] = C.PRIMARY_SURVEY
        return wide

    wealth = _equity("Wealth quintile",
                     ["Lowest", "Second", "Middle", "Fourth", "Highest"])
    wealth["quintile"] = range(1, len(wealth) + 1)
    wealth.to_csv(C.PROCESSED / "equity_wealth.csv", index=False)

    residence = _equity("Residence", ["Urban", "Rural"])
    residence.to_csv(C.PROCESSED / "equity_residence.csv", index=False)

    education = _equity("Education",
                        ["No education", "Primary", "Secondary", "Higher"])
    education.to_csv(C.PROCESSED / "equity_education.csv", index=False)

    return {"national": national, "states": state_cov, "wealth": wealth,
            "residence": residence, "education": education}


# --------------------------------------------------------------------------
# Boundaries
# --------------------------------------------------------------------------
def build_geo(state_cov: pd.DataFrame) -> gpd.GeoDataFrame:
    path = C.RAW / "geoBoundaries-NGA-ADM1_simplified.geojson"
    geo = gpd.read_file(path)
    geo = geo.rename(columns={"shapeName": "state"})
    geo = geo[["state", "geometry"]]
    unmatched = set(state_cov["state"]) - set(geo["state"])
    extra = set(geo["state"]) - set(state_cov["state"])
    if unmatched or extra:
        raise ValueError(f"State name mismatch. DHS-only={unmatched}; geo-only={extra}")
    merged = geo.merge(state_cov, on="state", how="left")
    if merged["dtp3"].isna().any():
        raise ValueError("Some states have no DTP3 estimate after the merge")
    merged.to_file(C.PROCESSED / "nga_states.geojson", driver="GeoJSON")
    return merged


# --------------------------------------------------------------------------
# QA
# --------------------------------------------------------------------------
def build_quality_report(wuenic_long: pd.DataFrame, wuenic_wide: pd.DataFrame,
                         wuenic_qa: dict, dhs_trend: pd.DataFrame, dhs_qa: dict,
                         state_cov: pd.DataFrame,
                         equity: dict[str, pd.DataFrame]) -> pd.DataFrame:
    checks = []

    def add(check, dataset, result, status, detail=""):
        checks.append({"check": check, "dataset": dataset, "result": result,
                       "status": status, "detail": detail})

    # WUENIC — checks compare against declared expectations rather than PASS by default.
    n_countries = int(wuenic_long["iso3"].nunique())
    add("Countries in panel", "WUENIC", n_countries,
        "PASS" if n_countries == C.EXPECTED_AFRICA_COUNTRIES else "FAIL",
        f"expected {C.EXPECTED_AFRICA_COUNTRIES}; WHO African Region")
    years = sorted(wuenic_long["year"].unique())
    add("Years in panel", "WUENIC", len(years),
        "PASS" if len(years) == C.EXPECTED_YEARS else "FAIL",
        f"{int(years[0])}-{int(years[-1])}; expected {C.EXPECTED_YEARS}")
    dup = wuenic_long.duplicated(["iso3", "year", "indicator"]).sum()
    add("Duplicate country-year-indicator rows", "WUENIC", int(dup),
        "PASS" if dup == 0 else "FAIL")
    add("Missing source coverage values", "WUENIC", wuenic_qa["raw_missing"],
        "PASS" if wuenic_qa["raw_missing"] == 0 else "WARN",
        f"of {wuenic_qa['raw_rows']} raw rows; counted before dropping")
    add("Non-numeric coverage values", "WUENIC", wuenic_qa["non_numeric"],
        "PASS" if wuenic_qa["non_numeric"] == 0 else "FAIL",
        "coerced to NaN then dropped")
    out_of_range = ((wuenic_long["value"] < 0) | (wuenic_long["value"] > 100)).sum()
    add("Values outside 0-100", "WUENIC", int(out_of_range),
        "PASS" if out_of_range == 0 else "FAIL")
    peer_years = wuenic_wide[wuenic_wide["iso3"].isin(C.PEER_ORDER)]["year"].nunique()
    add("Years with peer data", "WUENIC", int(peer_years),
        "PASS" if peer_years == C.EXPECTED_YEARS else "FAIL",
        f"expected {C.EXPECTED_YEARS}")
    n_who = sum(1 for meta in C.INDICATORS.values() if meta.get("who_code"))
    expected_cells = n_countries * C.EXPECTED_YEARS * n_who
    add("Country-year-indicator cells", "WUENIC", len(wuenic_long), "INFO",
        f"{expected_cells - len(wuenic_long)} source cells absent "
        "(e.g. South Sudan 2000–2010)")

    # DHS national
    add("DHS rounds in trend", "DHS", len(dhs_trend),
        "PASS" if len(dhs_trend) == C.EXPECTED_DHS_ROUNDS else "FAIL",
        f"expected {C.EXPECTED_DHS_ROUNDS}; "
        + ", ".join(dhs_trend["survey_label"].astype(str)))
    latest = dhs_trend["dtp3"].iloc[-1] if len(dhs_trend) else np.nan
    add("DHS national DTP3 latest", "DHS",
        round(float(latest), 1) if pd.notna(latest) else "NaN",
        "PASS" if pd.notna(latest) else "FAIL",
        str(dhs_trend["survey_label"].iloc[-1]) if len(dhs_trend) else "no rounds")
    add("Unmapped DHS indicator codes", "DHS", dhs_qa["unmapped_indicators"],
        "PASS" if dhs_qa["unmapped_indicators"] == 0 else "FAIL",
        f"of {dhs_qa['payload_rows']} rows")

    # DHS states
    add("States in NDHS 2023-24 table", "DHS", len(state_cov),
        "PASS" if len(state_cov) == C.EXPECTED_STATES else "FAIL",
        f"expected {C.EXPECTED_STATES} (36 states + FCT)")
    add("States with DTP3 estimate", "DHS", int(state_cov["dtp3"].notna().sum()),
        "PASS" if state_cov["dtp3"].notna().all() else "FAIL")
    small = int((state_cov["n_dtp3"] < 100).sum())
    add("States with <100 children (DTP3 denominator)", "DHS", small,
        "WARN" if small else "PASS", "wide confidence intervals expected")
    add("Minimum state denominator (DTP3)", "DHS", int(state_cov["n_dtp3"].min()),
        "INFO", "interpret small-state ranks with caution")
    add("State coverage range (DTP3)", "DHS",
        f"{state_cov['dtp3'].min():.1f}-{state_cov['dtp3'].max():.1f}", "INFO")

    # Equity — verify group counts and that reindexing did not create empty rows.
    expected_groups = {
        "wealth": C.EXPECTED_WEALTH_GROUPS,
        "residence": C.EXPECTED_RESIDENCE_GROUPS,
        "education": C.EXPECTED_EDUCATION_GROUPS,
    }
    for name, df in equity.items():
        if "group" not in df.columns:
            continue
        exp = expected_groups.get(name)
        value_cols = [c for c in df.columns if c != "group"]
        empty = int(df[value_cols].isna().all(axis=1).sum()) if value_cols else 0
        ok = (exp is None or len(df) == exp) and empty == 0
        detail = ", ".join(df["group"].astype(str))
        if exp is not None:
            detail = f"expected {exp}; " + detail
        if empty:
            detail += f"; {empty} all-NaN rows"
        add(f"{name.title()} groups", "DHS", len(df), "PASS" if ok else "FAIL", detail)
    w = equity["wealth"].set_index("group")
    add("Wealth gradient (DTP3, Q5-Q1)", "DHS",
        round(float(w.loc["Highest", "dtp3"] - w.loc["Lowest", "dtp3"]), 1),
        "INFO", "percentage points")

    return pd.DataFrame(checks)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
def main() -> dict:
    print("Cleaning WUENIC...")
    wuenic_long, wuenic_wide, wuenic_qa = build_wuenic()
    print(f"  {len(wuenic_long):,} country-year-indicator rows")

    print("Cleaning DHS national trend...")
    dhs_trend, dhs_qa = build_dhs_national()
    print(f"  {len(dhs_trend)} survey rounds")

    print("Cleaning NDHS 2023-24 breakdowns...")
    equity = build_dhs_breakdowns()
    state_cov = equity["states"]
    print(f"  {len(state_cov)} states; wealth groups={len(equity['wealth'])}")

    print("Merging boundaries...")
    build_geo(state_cov)

    print("Running QA checks...")
    qa = build_quality_report(wuenic_long, wuenic_wide, wuenic_qa,
                              dhs_trend, dhs_qa, state_cov, equity)
    qa.to_csv(C.TABLES / "data_quality_report.csv", index=False)
    print(qa.to_string(index=False))

    return {"wuenic": wuenic_wide, "dhs_trend": dhs_trend,
            "states": state_cov, "equity": equity}


if __name__ == "__main__":
    main()
