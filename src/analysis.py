"""Step 3 - analysis.

Builds every table used in the report:

    outputs/tables/peer_benchmark.csv       Nigeria vs peer median, by year
    outputs/tables/country_progress.csv     2000/2010/2019/2025 change + status
    outputs/tables/africa_status_summary.csv
    outputs/tables/state_ranking.csv        state coverage with approx. 95% CI
    outputs/tables/zone_summary.csv
    outputs/tables/equity_metrics.csv       wealth, residence, education
    outputs/tables/source_comparison.csv    WUENIC vs DHS survey
    outputs/tables/dropout_2025.csv         DTP1->DTP3 and DTP3->MCV1 gaps
    outputs/tables/headline_metrics.json    numbers quoted in the report

Methods that involve judgement are flagged in comments and in the report:
* peer median excludes Nigeria and uses available observations only;
* confidence intervals are approximate (Wilson, design effect = 1.5) because
  the DHS API does not publish survey CIs;
* progress status uses analyst-defined +/-5 pp thresholds for 2019-2025.
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config as C

Z = 1.959963984540054


# --------------------------------------------------------------------------
# Statistical helpers
# --------------------------------------------------------------------------
def wilson_ci(pct: float, n: float, deff: float = C.DESIGN_EFFECT) -> tuple[float, float]:
    """Approximate 95% Wilson interval with a design-effect adjustment."""
    if not np.isfinite(pct) or not np.isfinite(n) or n <= 0:
        return (np.nan, np.nan)
    p = np.clip(pct / 100.0, 1e-9, 1 - 1e-9)
    n_eff = n / deff
    denom = 1 + Z**2 / n_eff
    centre = (p + Z**2 / (2 * n_eff)) / denom
    half = Z * np.sqrt(p * (1 - p) / n_eff + Z**2 / (4 * n_eff**2)) / denom
    return (max(0.0, centre - half) * 100, min(100.0, centre + half) * 100)


def slope_index(values: list[float]) -> float:
    """Slope index of inequality from five ordered group means.

    Regresses coverage on the midpoints of the cumulative population
    distribution (0.1 ... 0.9). The slope is the modelled gap in percentage
    points between the bottom and top of the wealth distribution.
    """
    y = np.asarray(values, dtype=float)
    if np.isnan(y).any():
        return np.nan
    x = (np.arange(len(y)) + 0.5) / len(y)
    return float(np.polyfit(x, y, 1)[0])


def concentration_index(values: list[float]) -> float:
    """Concentration index for grouped, equally sized groups.

    Positive values indicate coverage concentrated among the better-off;
    negative values indicate coverage concentrated among the worse-off.
    """
    y = np.asarray(values, dtype=float)
    if np.isnan(y).any() or y.mean() <= 0:
        return np.nan
    mu = y.mean()
    r = (np.arange(len(y)) + 0.5) / len(y)
    cov = np.mean((y - mu) * (r - 0.5))
    return float(2 * cov / mu)


# --------------------------------------------------------------------------
# 1. Peer benchmark
# --------------------------------------------------------------------------
def peer_benchmark(w: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for ind in ("dtp1", "dtp3", "mcv1"):
        for year, g in w.groupby("year"):
            g = g.dropna(subset=[ind])
            if g.empty:
                continue
            nga_rows = g[g["iso3"].eq(C.NIGERIA)]
            if nga_rows.empty:
                continue
            nga = float(nga_rows[ind].iloc[0])
            peers = g[g["iso3"].isin(C.PEERS)][ind]
            peer_group = g[g["iso3"].isin(C.PEER_ORDER)][ind]
            africa = g[ind]
            # 1 = highest coverage among the nine peer-group countries.
            rank = int(peer_group.rank(ascending=False, method="min")
                       [nga_rows.index[0]])
            valid = africa.dropna()
            # Competition rank (1 = highest) and mid-rank percentile avoid the
            # fractional ranks produced by average ranking when values tie.
            africa_rank = int((valid > nga).sum() + 1)
            below = int((valid < nga).sum())
            tied = int((valid == nga).sum())
            percentile = float((below + 0.5 * tied) / len(valid) * 100) if len(valid) else np.nan
            rows.append({
                "indicator": ind,
                "year": int(year),
                "nigeria": nga,
                "peer_median": float(peers.median()),
                "peer_q1": float(peers.quantile(0.25)),
                "peer_q3": float(peers.quantile(0.75)),
                "peer_min": float(peers.min()),
                "peer_max": float(peers.max()),
                "n_peers": int(peers.notna().sum()),
                "africa_median": float(africa.median()),
                "africa_n": int(africa.notna().sum()),
                "gap_to_peer_median": nga - float(peers.median()),
                "gap_to_africa_median": nga - float(africa.median()),
                "rank_among_peers": rank,
                "rank_in_africa": africa_rank,
                "nigeria_africa_percentile": percentile,
            })
    out = pd.DataFrame(rows).sort_values(["indicator", "year"]).reset_index(drop=True)
    out.to_csv(C.TABLES / "peer_benchmark.csv", index=False)
    return out


# --------------------------------------------------------------------------
# 2. Country progress and stagnation
# --------------------------------------------------------------------------
def country_progress(w: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for iso3, g in w.groupby("iso3"):
        g = g.set_index("year").sort_index()
        for ind in ("dtp3", "mcv1"):
            if ind not in g:
                continue

            def val(year):
                if year in g.index and pd.notna(g.loc[year, ind]):
                    v = g.loc[year, ind]
                    return float(v) if np.isscalar(v) else float(v.iloc[0])
                return np.nan

            v2000, v2010 = val(C.BASELINE_YEAR), val(2010)
            v2019, v2025 = val(C.PRE_PANDEMIC_YEAR), val(C.END_YEAR)
            ch_long = v2025 - v2000 if np.isfinite(v2000) and np.isfinite(v2025) else np.nan
            ch_covid = v2025 - v2019 if np.isfinite(v2019) and np.isfinite(v2025) else np.nan
            ch_pre = v2019 - v2010 if np.isfinite(v2010) and np.isfinite(v2019) else np.nan

            if not np.isfinite(ch_covid):
                status = "No data"
            elif ch_covid >= C.IMPROVING_PP:
                status = "Improving"
            elif ch_covid <= C.DECLINING_PP:
                status = "Declining"
            else:
                status = "Stagnant"

            rows.append({
                "iso3": iso3,
                "country": C.AFRICA_NAMES.get(iso3, iso3),
                "indicator": ind,
                "value_2000": v2000,
                "value_2010": v2010,
                "value_2019": v2019,
                "value_2025": v2025,
                "change_2000_2025": ch_long,
                "change_2010_2019": ch_pre,
                "change_2019_2025": ch_covid,
                "annual_change_2019_2025": ch_covid / (C.END_YEAR - C.PRE_PANDEMIC_YEAR)
                if np.isfinite(ch_covid) else np.nan,
                "status_2019_2025": status,
                "meets_90_target_2025": bool(np.isfinite(v2025) and v2025 >= C.TARGET_COVERAGE),
                "is_peer": iso3 in C.PEERS,
                "is_nigeria": iso3 == C.NIGERIA,
            })

    out = pd.DataFrame(rows).sort_values(["indicator", "change_2019_2025"],
                                         ascending=[True, False])
    out.to_csv(C.TABLES / "country_progress.csv", index=False)

    summary = (
        out.groupby(["indicator", "status_2019_2025"])
        .size().rename("n_countries").reset_index()
    )
    med = (
        out.groupby(["indicator", "status_2019_2025"])
        [["change_2000_2025", "change_2019_2025"]]
        .median()
        .rename(columns={"change_2000_2025": "median_change_2000_2025",
                         "change_2019_2025": "median_change_2019_2025"})
        .reset_index()
    )
    summary = summary.merge(med, on=["indicator", "status_2019_2025"], how="left")
    summary.to_csv(C.TABLES / "africa_status_summary.csv", index=False)
    return out


# --------------------------------------------------------------------------
# 3. Nigerian state analysis
# --------------------------------------------------------------------------
def state_analysis(states: pd.DataFrame, national_dtp3: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = states.copy()
    for ind, ncol in (("dtp3", "n_dtp3"), ("mcv1", "n_mcv1"),
                      ("dtp1", "n_dtp1"), ("basic", "n_basic"), ("none", "n_none")):
        lo, hi = [], []
        for pct, n in zip(df[ind], df[ncol]):
            a, b = wilson_ci(float(pct), float(n))
            lo.append(a)
            hi.append(b)
        df[f"{ind}_ci_low"] = lo
        df[f"{ind}_ci_high"] = hi
        df[f"{ind}_ci_width"] = df[f"{ind}_ci_high"] - df[f"{ind}_ci_low"]

    df["rank_dtp3"] = df["dtp3"].rank(ascending=False, method="min").astype(int)
    df["rank_mcv1"] = df["mcv1"].rank(ascending=False, method="min").astype(int)
    # 1 = worst (highest zero-dose share), unlike the coverage ranks above.
    df["zero_dose_rank_worst_first"] = df["none"].rank(ascending=False, method="min").astype(int)
    df["gap_vs_national"] = df["dtp3"] - national_dtp3
    df["ci_overlaps_national"] = (
        (df["dtp3_ci_low"] <= national_dtp3) & (df["dtp3_ci_high"] >= national_dtp3)
    )

    def precision(row):
        if row["n_dtp3"] < 100 or row["dtp3_ci_width"] > 20:
            return "Low"
        if row["dtp3_ci_width"] > 10:
            return "Moderate"
        return "Higher"

    df["precision"] = df.apply(precision, axis=1)
    df["zone_rank_dtp3"] = df.groupby("zone")["dtp3"].rank(ascending=False, method="min").astype(int)
    df = df.sort_values("dtp3", ascending=False).reset_index(drop=True)
    df.to_csv(C.TABLES / "state_ranking.csv", index=False)

    zone = (
        df.groupby("zone")
        .agg(n_states=("state", "size"),
             dtp3_mean=("dtp3", "mean"), dtp3_median=("dtp3", "median"),
             dtp3_min=("dtp3", "min"), dtp3_max=("dtp3", "max"),
             mcv1_mean=("mcv1", "mean"),
             basic_mean=("basic", "mean"), none_mean=("none", "mean"))
        .reset_index()
        .sort_values("dtp3_mean", ascending=False)
    )
    zone.to_csv(C.TABLES / "zone_summary.csv", index=False)
    return df, zone


# --------------------------------------------------------------------------
# 4. Equity metrics
# --------------------------------------------------------------------------
def equity_metrics(wealth: pd.DataFrame, residence: pd.DataFrame,
                   education: pd.DataFrame) -> pd.DataFrame:
    rows = []
    indicators = ["dtp1", "dtp3", "mcv1", "basic", "none"]

    w = wealth.set_index("group")
    for ind in indicators:
        y = [float(w.loc[q, ind]) for q in ("Lowest", "Second", "Middle", "Fourth", "Highest")]
        rows += [
            {"dimension": "Wealth quintile", "indicator": ind, "metric": "Q1 (poorest)", "value": y[0], "unit": "%"},
            {"dimension": "Wealth quintile", "indicator": ind, "metric": "Q5 (richest)", "value": y[-1], "unit": "%"},
            {"dimension": "Wealth quintile", "indicator": ind, "metric": "Q5-Q1 gap", "value": y[-1] - y[0], "unit": "pp"},
            {"dimension": "Wealth quintile", "indicator": ind, "metric": "Q5/Q1 ratio", "value": y[-1] / y[0] if y[0] else np.nan, "unit": "ratio"},
            {"dimension": "Wealth quintile", "indicator": ind, "metric": "Slope index of inequality", "value": slope_index(y), "unit": "pp"},
            {"dimension": "Wealth quintile", "indicator": ind, "metric": "Concentration index", "value": concentration_index(y), "unit": "index"},
        ]

    r = residence.set_index("group")
    for ind in indicators:
        urban, rural = float(r.loc["Urban", ind]), float(r.loc["Rural", ind])
        rows += [
            {"dimension": "Residence", "indicator": ind, "metric": "Urban", "value": urban, "unit": "%"},
            {"dimension": "Residence", "indicator": ind, "metric": "Rural", "value": rural, "unit": "%"},
            {"dimension": "Residence", "indicator": ind, "metric": "Urban-rural gap", "value": urban - rural, "unit": "pp"},
            {"dimension": "Residence", "indicator": ind, "metric": "Urban/rural ratio", "value": urban / rural if rural else np.nan, "unit": "ratio"},
        ]

    e = education.set_index("group")
    for ind in indicators:
        none, higher = float(e.loc["No education", ind]), float(e.loc["Higher", ind])
        rows += [
            {"dimension": "Maternal education", "indicator": ind, "metric": "No education", "value": none, "unit": "%"},
            {"dimension": "Maternal education", "indicator": ind, "metric": "Higher education", "value": higher, "unit": "%"},
            {"dimension": "Maternal education", "indicator": ind, "metric": "Higher-no education gap", "value": higher - none, "unit": "pp"},
        ]

    out = pd.DataFrame(rows)
    out.to_csv(C.TABLES / "equity_metrics.csv", index=False)
    return out


# --------------------------------------------------------------------------
# 5. WUENIC vs survey
# --------------------------------------------------------------------------
def source_comparison(dhs: pd.DataFrame, w: pd.DataFrame) -> pd.DataFrame:
    """Match each DHS round to WUENIC for its DHS `SurveyYear`.

    NG2024DHS fieldwork ran Dec 2023–May 2024 but its DHS SurveyYear is 2024,
    so the matched WUENIC estimate is 2024. The "2023–24" label describes the
    fieldwork period, not the model year; do not read it as WUENIC 2023–24.
    """
    w = w.set_index(["iso3", "year"])
    rows = []
    for _, s in dhs.iterrows():
        year = int(s["year"])
        for ind in ("dtp3", "mcv1", "basic"):
            if ind not in s or pd.isna(s[ind]):
                continue
            survey_val = float(s[ind])
            est = np.nan
            est_prev = np.nan
            if (C.NIGERIA, year) in w.index and ind in w.columns:
                est = w.loc[(C.NIGERIA, year), ind]
                est = float(est) if pd.notna(est) else np.nan
            if (C.NIGERIA, year - 1) in w.index and ind in w.columns:
                est_prev = w.loc[(C.NIGERIA, year - 1), ind]
                est_prev = float(est_prev) if pd.notna(est_prev) else np.nan
            rows.append({
                "survey": s["SurveyId"],
                "survey_label": s["survey_label"],
                "survey_year_used": year,
                "indicator": ind,
                "survey_estimate": survey_val,
                "wuenic_same_year": est,
                "wuenic_year_before": est_prev,
                "gap_wuenic_minus_survey": est - survey_val if np.isfinite(est) else np.nan,
                "gap_year_before": est_prev - survey_val if np.isfinite(est_prev) else np.nan,
                "survey_n": s.get(f"n_{ind}", np.nan),
            })
    out = pd.DataFrame(rows)
    out.to_csv(C.TABLES / "source_comparison.csv", index=False)
    return out


# --------------------------------------------------------------------------
# 6. Dropout
# --------------------------------------------------------------------------
def dropout(w: pd.DataFrame) -> pd.DataFrame:
    latest = w[w["year"].eq(C.END_YEAR)].copy()
    latest["dtp1_dtp3_dropout"] = np.where(
        latest["dtp1"] > 0, (latest["dtp1"] - latest["dtp3"]) / latest["dtp1"] * 100, np.nan
    )
    latest["dtp3_mcv1_gap"] = latest["dtp3"] - latest["mcv1"]
    latest["dropout_rank"] = latest["dtp1_dtp3_dropout"].rank(ascending=False, method="min")
    latest = latest.sort_values("dtp1_dtp3_dropout", ascending=False)
    latest.to_csv(C.TABLES / "dropout_2025.csv", index=False)
    return latest


# --------------------------------------------------------------------------
# 7. Headline metrics
# --------------------------------------------------------------------------
def headline(bench: pd.DataFrame, progress: pd.DataFrame, states: pd.DataFrame,
             zone: pd.DataFrame, eq: pd.DataFrame, src: pd.DataFrame,
             drop: pd.DataFrame, national: dict) -> dict:
    def bench_row(ind, year=C.END_YEAR):
        return bench[(bench["indicator"] == ind) & (bench["year"] == year)].iloc[0]

    def prog_row(ind, iso3=C.NIGERIA):
        return progress[(progress["indicator"] == ind) & (progress["iso3"] == iso3)].iloc[0]

    def eq_val(ind, dim, metric):
        r = eq[(eq["indicator"] == ind) & (eq["dimension"] == dim) & (eq["metric"] == metric)]
        return float(r["value"].iloc[0]) if len(r) else np.nan

    d3, m1 = bench_row("dtp3"), bench_row("mcv1")
    p3, p1 = prog_row("dtp3"), prog_row("mcv1")
    top, bottom = states.iloc[0], states.iloc[-1]
    latest_src = src[src["survey"].eq(C.PRIMARY_SURVEY)]
    nga_drop = drop[drop["iso3"].eq(C.NIGERIA)].iloc[0]

    return {
        "latest_wuenic_year": C.END_YEAR,
        "nigeria_dtp3_2025": round(float(d3["nigeria"]), 1),
        "nigeria_mcv1_2025": round(float(m1["nigeria"]), 1),
        "peer_median_dtp3_2025": round(float(d3["peer_median"]), 1),
        "peer_median_mcv1_2025": round(float(m1["peer_median"]), 1),
        "gap_dtp3_2025": round(float(d3["gap_to_peer_median"]), 1),
        "gap_mcv1_2025": round(float(m1["gap_to_peer_median"]), 1),
        "nigeria_rank_dtp3_2025": int(d3["rank_among_peers"]),
        "nigeria_rank_mcv1_2025": int(m1["rank_among_peers"]),
        "nigeria_africa_rank_dtp3": int(round(float(d3["rank_in_africa"]))),
        "nigeria_africa_rank_mcv1": int(round(float(m1["rank_in_africa"]))),
        "n_africa": int(d3["africa_n"]),
        "nigeria_africa_percentile_dtp3": round(float(d3["nigeria_africa_percentile"]), 1),
        "nigeria_change_dtp3_2000_2025": round(float(p3["change_2000_2025"]), 1),
        "nigeria_change_dtp3_2019_2025": round(float(p3["change_2019_2025"]), 1),
        "nigeria_change_mcv1_2000_2025": round(float(p1["change_2000_2025"]), 1),
        "nigeria_change_mcv1_2019_2025": round(float(p1["change_2019_2025"]), 1),
        "nigeria_status_dtp3": p3["status_2019_2025"],
        "nigeria_status_mcv1": p1["status_2019_2025"],
        "state_best": top["state"], "state_best_dtp3": round(float(top["dtp3"]), 1),
        "state_worst": bottom["state"], "state_worst_dtp3": round(float(bottom["dtp3"]), 1),
        "state_range_pp": round(float(top["dtp3"] - bottom["dtp3"]), 1),
        "state_median_dtp3": round(float(states["dtp3"].median()), 1),
        "zone_best": zone.iloc[0]["zone"], "zone_best_dtp3": round(float(zone.iloc[0]["dtp3_mean"]), 1),
        "zone_worst": zone.iloc[-1]["zone"], "zone_worst_dtp3": round(float(zone.iloc[-1]["dtp3_mean"]), 1),
        "wealth_gap_dtp3": round(eq_val("dtp3", "Wealth quintile", "Q5-Q1 gap"), 1),
        "wealth_sii_dtp3": round(eq_val("dtp3", "Wealth quintile", "Slope index of inequality"), 1),
        "wealth_ci_dtp3": round(eq_val("dtp3", "Wealth quintile", "Concentration index"), 3),
        "urban_rural_gap_dtp3": round(eq_val("dtp3", "Residence", "Urban-rural gap"), 1),
        "poorest_quintile_dtp3": round(eq_val("dtp3", "Wealth quintile", "Q1 (poorest)"), 1),
        "richest_quintile_dtp3": round(eq_val("dtp3", "Wealth quintile", "Q5 (richest)"), 1),
        "zero_dose_national": round(float(national["none"]), 1),
        "survey_dtp3_2023_24": round(float(latest_src[latest_src["indicator"] == "dtp3"]["survey_estimate"].iloc[0]), 1),
        "survey_mcv1_2023_24": round(float(latest_src[latest_src["indicator"] == "mcv1"]["survey_estimate"].iloc[0]), 1),
        "source_gap_dtp3_2023_24": round(float(latest_src[latest_src["indicator"] == "dtp3"]["gap_wuenic_minus_survey"].iloc[0]), 1),
        "source_gap_mcv1_2023_24": round(float(latest_src[latest_src["indicator"] == "mcv1"]["gap_wuenic_minus_survey"].iloc[0]), 1),
        "nigeria_dtp1_dtp3_dropout": round(float(nga_drop["dtp1_dtp3_dropout"]), 1),
        "nigeria_dtp3_mcv1_gap": round(float(nga_drop["dtp3_mcv1_gap"]), 1),
        "n_countries_declining_dtp3": int((progress[(progress["indicator"] == "dtp3") &
                                                   (progress["status_2019_2025"] == "Declining")]).shape[0]),
        "n_countries_improving_dtp3": int((progress[(progress["indicator"] == "dtp3") &
                                                    (progress["status_2019_2025"] == "Improving")]).shape[0]),
    }


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
def main() -> dict:
    w = pd.read_csv(C.PROCESSED / "wuenic_africa_wide.csv")
    states = pd.read_csv(C.PROCESSED / "state_coverage.csv")
    wealth = pd.read_csv(C.PROCESSED / "equity_wealth.csv")
    residence = pd.read_csv(C.PROCESSED / "equity_residence.csv")
    education = pd.read_csv(C.PROCESSED / "equity_education.csv")
    dhs = pd.read_csv(C.PROCESSED / "dhs_national_trend.csv")
    nat = pd.read_csv(C.PROCESSED / "dhs_national_estimates.csv").iloc[0]
    national = {
        "dtp1": float(nat["value_dtp1"]), "dtp3": float(nat["value_dtp3"]),
        "mcv1": float(nat["value_mcv1"]), "basic": float(nat["value_basic"]),
        "none": float(nat["value_none"]),
    }

    print("Peer benchmark...")
    bench = peer_benchmark(w)
    print("Country progress...")
    prog = country_progress(w)
    print("State analysis...")
    states_r, zone = state_analysis(states, national["dtp3"])
    print("Equity metrics...")
    eq = equity_metrics(wealth, residence, education)
    print("Source comparison...")
    src = source_comparison(dhs, w)
    print("Dropout...")
    drop = dropout(w)
    print("Headline metrics...")
    head = headline(bench, prog, states_r, zone, eq, src, drop, national)
    (C.TABLES / "headline_metrics.json").write_text(
        json.dumps(head, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print("\nNigeria vs peer median (DTP3):")
    print(bench[bench["indicator"] == "dtp3"].tail(3)[
        ["year", "nigeria", "peer_median", "gap_to_peer_median", "rank_among_peers"]
    ].to_string(index=False))
    print("\nHeadline metrics:")
    for k, v in head.items():
        print(f"  {k}: {v}")

    return {"bench": bench, "progress": prog, "states": states_r, "zone": zone,
            "equity": eq, "source": src, "dropout": drop, "headline": head}


if __name__ == "__main__":
    main()
