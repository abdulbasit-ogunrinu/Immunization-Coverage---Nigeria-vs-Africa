"""Step 4 - visualisations.

Produces the figures used in the report. Each figure is written to
outputs/figures as a 220 dpi PNG. The style is intentionally restrained:
one message per panel, direct labels, no chart junk, and a source note.

Figures
-------
01  Nigeria vs peer and Africa benchmarks, 2000-2025
02  Nigeria's gap to the peer median over time
03  Peer dumbbell: coverage in 2000 vs 2025
04  African momentum: change in DTP3, 2019-2025
05  DTP1-DTP3 dropout across Africa
06  State choropleths: DTP3 and MCV1
07  State choropleth: zero-dose children
08  State ranking with approximate 95% confidence intervals
09  Wealth gradient in coverage
10  Urban vs rural coverage
11  WUENIC vs DHS survey estimates
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import geopandas as gpd
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from . import config as C

C_ = C.COLORS

# Sequential maps built from the project palette: pale background -> secondary
# -> primary for coverage, and pale background -> coral for risk (zero-dose).
CMAP_COVERAGE = LinearSegmentedColormap.from_list(
    "coverage", ["#EEF1F8", "#C9D0E4", "#9AA5C5", "#6F7EAC", "#454F82"])
CMAP_RISK = LinearSegmentedColormap.from_list(
    "risk", ["#EEF1F8", "#E4D6D1", "#D8A79A", "#C4654F"])

DHS_NOTE = ("Source: Nigeria Demographic and Health Survey 2023–24, children aged 12–23 months "
            "(The DHS Program). Boundaries: geoBoundaries (gbOpen).")
WUENIC_NOTE = ("Source: WHO/UNICEF WUENIC estimates, 2026 release "
               "(WHO Global Health Observatory).")


# --------------------------------------------------------------------------
# Style helpers
# --------------------------------------------------------------------------
def setup_style() -> None:
    for path in C.FONT_FILES.values():
        if path.exists():
            font_manager.fontManager.addfont(str(path))
    plt.rcParams.update({
        "font.family": C.FONT_FAMILY,
        "font.size": 9,
        "axes.titlesize": 11.5,
        "axes.titleweight": "bold",
        "axes.titlecolor": C_["text"],
        "axes.labelsize": 9.5,
        "axes.labelcolor": C_["text"],
        "axes.edgecolor": "#C5CDDF",
        "axes.linewidth": 0.8,
        "axes.grid": False,
        "grid.color": C_["grid"],
        "grid.linewidth": 0.7,
        "xtick.color": C_["muted"],
        "ytick.color": C_["muted"],
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.frameon": False,
        "legend.fontsize": 8.5,
        "figure.facecolor": C_["background"],
        "axes.facecolor": C_["background"],
        "savefig.facecolor": C_["background"],
        "axes.unicode_minus": False,
    })


def titles(fig, title: str, subtitle: str | None = None,
           y: float = 0.975, x: float = 0.012) -> None:
    fig.text(x, y, title, fontsize=15, fontweight="bold", color=C_["text"],
             va="top", ha="left")
    if subtitle:
        fig.text(x, y - 0.048, subtitle, fontsize=9.2, color=C_["muted"],
                 va="top", ha="left")


def source(fig, note: str = C.SOURCE_NOTE, y: float = 0.012) -> None:
    fig.text(0.012, y, note, fontsize=6.8, color=C_["muted"], va="bottom")


def save(fig, name: str) -> None:
    path = C.FIGURES / name
    fig.savefig(path, dpi=220, bbox_inches="tight", pad_inches=0.28)
    plt.close(fig)
    print(f"  {name}")


def _clean_axes(ax, grid_axis: str = "y") -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis=grid_axis, color=C_["grid"], linewidth=0.7, alpha=0.9)
    ax.set_axisbelow(True)


def _shade_covid(ax, ymax: float = 100) -> None:
    ax.axvspan(2020, 2021.55, color="#E8EBF5", zorder=0, lw=0)
    ax.text(2020.78, ymax * 0.965, "COVID-19", fontsize=7, color=C_["muted"],
            ha="center", va="top")


def _endpoint(ax, x: float, y: float, text: str, color: str,
              dx: float = 7, fontsize: float = 8.2, weight: str = "bold") -> None:
    ax.annotate(text, (x, y), xytext=(dx, 0), textcoords="offset points",
                color=color, fontsize=fontsize, fontweight=weight,
                va="center", ha="left")


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------
def load_data() -> dict:
    d = {
        "bench": pd.read_csv(C.TABLES / "peer_benchmark.csv"),
        "progress": pd.read_csv(C.TABLES / "country_progress.csv"),
        "states": pd.read_csv(C.TABLES / "state_ranking.csv"),
        "zone": pd.read_csv(C.TABLES / "zone_summary.csv"),
        "wealth": pd.read_csv(C.PROCESSED / "equity_wealth.csv"),
        "residence": pd.read_csv(C.PROCESSED / "equity_residence.csv"),
        "education": pd.read_csv(C.PROCESSED / "equity_education.csv"),
        "source": pd.read_csv(C.TABLES / "source_comparison.csv"),
        "dhs_national": pd.read_csv(C.PROCESSED / "dhs_national_estimates.csv"),
        "dropout": pd.read_csv(C.TABLES / "dropout_2025.csv"),
        "dhs": pd.read_csv(C.PROCESSED / "dhs_national_trend.csv"),
        "w": pd.read_csv(C.PROCESSED / "wuenic_africa_wide.csv"),
        "geo": gpd.read_file(C.PROCESSED / "nga_states.geojson"),
    }
    return d


# --------------------------------------------------------------------------
# Figure 1 - trends against benchmarks
# --------------------------------------------------------------------------
def fig01_benchmarks(d: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 6.3), sharey=True)
    panels = [("dtp3", "DTP3 (third dose)"), ("mcv1", "Measles (MCV1)")]

    for ax, (ind, label) in zip(axes, panels):
        b = d["bench"][d["bench"]["indicator"] == ind].sort_values("year")
        _shade_covid(ax)
        ax.fill_between(b["year"], b["peer_q1"], b["peer_q3"],
                        color=C_["peer_light"], alpha=0.45, lw=0, zorder=1,
                        label="Peer interquartile range")
        ax.plot(b["year"], b["africa_median"], color=C_["africa"], lw=1.1,
                ls=(0, (1, 1.6)), zorder=2, label="Africa median")
        ax.plot(b["year"], b["peer_median"], color=C_["median"], lw=1.9,
                ls="--", zorder=3, label="Peer median (8)")
        ax.plot(b["year"], b["nigeria"], color=C_["nigeria"], lw=3.0,
                zorder=4, label="Nigeria", solid_capstyle="round")

        _endpoint(ax, 2025, float(b["nigeria"].iloc[-1]),
                  f"{b['nigeria'].iloc[-1]:.0f}%", C_["nigeria"], dx=8)
        _endpoint(ax, 2025, float(b["peer_median"].iloc[-1]),
                  f"{b['peer_median'].iloc[-1]:.0f}%", C_["median"], dx=8, weight="normal")
        _endpoint(ax, 2025, float(b["africa_median"].iloc[-1]),
                  f"{b['africa_median'].iloc[-1]:.0f}%", C_["africa"], dx=8,
                  fontsize=7.5, weight="normal")

        ax.set_title(label, loc="left", pad=8)
        ax.set_xlim(2000, 2027.2)
        ax.set_ylim(0, 100)
        ax.set_xticks([2000, 2005, 2010, 2015, 2020, 2025])
        ax.set_yticks(range(0, 101, 20))
        ax.set_yticklabels([f"{v}%" for v in range(0, 101, 20)])
        _clean_axes(ax)
        ax.set_xlabel("")

    axes[0].set_ylabel("Coverage (%)")

    handles = [
        Line2D([0], [0], color=C_["nigeria"], lw=3, label="Nigeria"),
        Line2D([0], [0], color=C_["median"], lw=1.9, ls="--", label="Peer median (8 countries)"),
        Line2D([0], [0], color=C_["africa"], lw=1.1, ls=(0, (1, 1.6)), label="Africa median (47)"),
        Patch(facecolor=C_["peer_light"], alpha=0.45, label="Peer interquartile range"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.055),
               handlelength=2.6, columnspacing=1.6)

    titles(fig, "Nigeria remains last among its peers — and the gap is widening again",
           "DTP3 and measles (MCV1) coverage, 2000–2025. Shaded band = range "
           "between the 25th and 75th percentile of eight peer countries.")
    source(fig, WUENIC_NOTE)
    fig.subplots_adjust(top=0.80, bottom=0.16, left=0.07, right=0.98, wspace=0.08)
    save(fig, "fig01_nigeria_vs_benchmarks.png")


# --------------------------------------------------------------------------
# Figure 2 - peer dumbbell
# --------------------------------------------------------------------------
def fig02_dumbbell(d: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 6.2), sharey=True)
    panels = [("dtp3", "DTP3"), ("mcv1", "Measles (MCV1)")]

    for ax, (ind, label) in zip(axes, panels):
        sub = d["w"][d["w"]["iso3"].isin(C.PEER_ORDER) & d["w"]["year"].isin([2000, 2025])]
        piv = sub.pivot_table(index=["iso3", "country"], columns="year",
                              values=ind, aggfunc="first").reset_index()
        piv = piv.sort_values(2025)
        y = np.arange(len(piv))

        for i, (_, row) in enumerate(piv.iterrows()):
            is_nga = row["iso3"] == C.NIGERIA
            col = C_["nigeria"] if is_nga else C_["peer"]
            ax.plot([row[2000], row[2025]], [i, i], color=col,
                    lw=2.4 if is_nga else 1.5, alpha=1 if is_nga else 0.55,
                    zorder=2, solid_capstyle="round")
            ax.scatter(row[2000], i, s=46, facecolor="white", edgecolor=col,
                       linewidth=1.4, zorder=3)
            ax.scatter(row[2025], i, s=62, color=col, zorder=4)
            dx = 9 if row[2025] >= row[2000] else -9
            ax.annotate(f"{row[2025]:.0f}", (row[2025], i), xytext=(dx, 0),
                        textcoords="offset points", color=col, fontsize=8,
                        fontweight="bold" if is_nga else "normal",
                        va="center", ha="left" if dx > 0 else "right")

        ax.set_yticks(y)
        ax.set_yticklabels(piv["country"], fontsize=9)
        for tick, iso in zip(ax.get_yticklabels(), piv["iso3"]):
            if iso == C.NIGERIA:
                tick.set_fontweight("bold")
                tick.set_color(C_["nigeria"])
        ax.set_xlim(0, 108)
        ax.set_ylim(-0.7, len(piv) - 0.3)
        ax.set_xticks(range(0, 101, 20))
        ax.set_xticklabels([f"{v}%" for v in range(0, 101, 20)])
        ax.set_title(label, loc="left", pad=8)
        _clean_axes(ax, "x")

    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="white",
               markeredgecolor=C_["peer"], markersize=7, label="2000"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C_["peer"],
               markeredgecolor=C_["peer"], markersize=7, label="2025"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.055))

    titles(fig, "Peer countries improved; Nigeria ended the period last",
           "Coverage in 2000 (hollow) and 2025 (filled) among Nigeria and eight "
           "peer countries, sorted by 2025 coverage.")
    source(fig, WUENIC_NOTE)
    fig.subplots_adjust(top=0.80, bottom=0.15, left=0.16, right=0.97, wspace=0.10)
    save(fig, "fig03_peer_dumbbell.png")


# --------------------------------------------------------------------------
# Figure 3 - gap to peer median
# --------------------------------------------------------------------------
def fig03_gap(d: dict) -> None:
    fig, ax = plt.subplots(figsize=(10.4, 4.8))
    for ind, label, col in (("dtp3", "DTP3", C_["nigeria"]),
                            ("mcv1", "Measles (MCV1)", C_["peer"])):
        b = d["bench"][d["bench"]["indicator"] == ind].sort_values("year")
        ax.plot(b["year"], b["gap_to_peer_median"], color=col, lw=2.4,
                label=label, solid_capstyle="round")
        _endpoint(ax, 2025, float(b["gap_to_peer_median"].iloc[-1]),
                  f"{b['gap_to_peer_median'].iloc[-1]:.0f} pp", col, dx=8)

    ax.axhline(0, color=C_["text"], lw=1.0)
    ax.set_xlim(2000, 2028)
    ax.set_ylim(-48, 4)
    ax.set_yticks([-40, -30, -20, -10, 0])
    ax.set_yticklabels([f"{v} pp" for v in [-40, -30, -20, -10, 0]])
    ax.set_xticks([2000, 2005, 2010, 2015, 2020, 2025])
    _clean_axes(ax)
    ax.legend(loc="lower left", ncol=2, bbox_to_anchor=(0.0, -0.02))

    titles(fig, "Nigeria's gap to the peer median stopped narrowing after 2019",
           "Nigeria's coverage minus the median of eight African peers, "
           "percentage points (negative = Nigeria behind).")
    source(fig, WUENIC_NOTE)
    fig.subplots_adjust(top=0.78, bottom=0.18, left=0.09, right=0.97)
    save(fig, "fig02_gap_to_peer_median.png")


# --------------------------------------------------------------------------
# Figure 4 - African momentum
# --------------------------------------------------------------------------
def fig04_momentum(d: dict) -> None:
    p = d["progress"]
    p = p[p["indicator"] == "dtp3"].dropna(subset=["change_2019_2025"]).copy()
    p = p.sort_values("change_2019_2025", ascending=False).reset_index(drop=True)

    status_col = {"Improving": C_["teal"], "Stagnant": C_["secondary"],
                  "Declining": C_["coral"]}
    colors = [C_["nigeria"] if r["iso3"] == C.NIGERIA else status_col[r["status_2019_2025"]]
              for _, r in p.iterrows()]

    fig, ax = plt.subplots(figsize=(8.8, 11.6))
    y = np.arange(len(p))
    ax.barh(y, p["change_2019_2025"], color=colors, height=0.72, zorder=2)
    ax.axvline(0, color=C_["text"], lw=0.9, zorder=3)
    for x in (-5, 5):
        ax.axvline(x, color=C_["muted"], lw=0.8, ls=":", zorder=1)

    ax.set_yticks(y)
    ax.set_yticklabels(p["country"], fontsize=7.2)
    for tick, iso in zip(ax.get_yticklabels(), p["iso3"]):
        if iso == C.NIGERIA:
            tick.set_fontweight("bold")
            tick.set_color(C_["nigeria"])
    ax.invert_yaxis()
    ax.set_xlim(-24, 22)
    ax.set_xticks([-20, -10, 0, 10, 20])
    ax.set_xticklabels(["-20", "-10", "0", "+10", "+20"])
    ax.set_xlabel("Change in DTP3 coverage, 2019–2025 (percentage points)")
    _clean_axes(ax, "x")

    for i, v in enumerate(p["change_2019_2025"]):
        ax.text(v + (0.5 if v >= 0 else -0.5), i, f"{v:+.0f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=6.4,
                color=C_["text"], zorder=4)

    handles = [Patch(color=C_["teal"], label="Improving (+5 pp or more)"),
               Patch(color=C_["secondary"], label="Stagnant (-5 to +5 pp)"),
               Patch(color=C_["coral"], label="Declining (-5 pp or more)")]
    ax.legend(handles=handles, loc="lower right", bbox_to_anchor=(1.0, 0.01),
              fontsize=8, title="2019–2025 change", title_fontsize=8)

    n_stag = int((p["status_2019_2025"] == "Stagnant").sum())
    n_dec = int((p["status_2019_2025"] == "Declining").sum())
    n_imp = int((p["status_2019_2025"] == "Improving").sum())
    titles(fig, f"Progress stalled or reversed in {n_stag + n_dec} of {len(p)} African countries",
           f"DTP3 coverage change, 2019–2025. Stagnant: {n_stag}; declining: {n_dec}; "
           f"improving: {n_imp}. Nigeria is highlighted.")
    source(fig, WUENIC_NOTE)
    fig.subplots_adjust(top=0.92, bottom=0.07, left=0.22, right=0.96)
    save(fig, "fig04_africa_momentum.png")


# --------------------------------------------------------------------------
# Figures 5 and 6 - state maps
# --------------------------------------------------------------------------
def _map_panel(ax, geo, column, title, cmap, vmin, vmax, cbar_label,
               national=None, box_text=None):
    geo.plot(column=column, cmap=cmap, vmin=vmin, vmax=vmax, ax=ax,
             edgecolor="white", linewidth=0.55,
             legend=True,
             legend_kwds={"orientation": "horizontal", "shrink": 0.62,
                          "pad": 0.015, "aspect": 32,
                          "label": cbar_label})
    ax.set_axis_off()
    if title:
        ax.set_title(title, loc="left", pad=6, fontsize=11)
    if national is not None:
        ax.text(0.01, 0.02, national, transform=ax.transAxes, fontsize=8,
                color=C_["text"],
                bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#D9DFEC", lw=0.6))
    if box_text:
        ax.text(0.99, 0.02, box_text, transform=ax.transAxes, fontsize=7.4,
                color=C_["text"], ha="right", va="bottom",
                bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#D9DFEC", lw=0.6))


def fig05_state_maps(d: dict) -> None:
    geo = d["geo"]
    fig, axes = plt.subplots(1, 2, figsize=(15.2, 7.6))
    s = d["states"]
    nat = d["dhs_national"].iloc[0]

    _map_panel(axes[0], geo, "dtp3", "DTP3 coverage", CMAP_COVERAGE, 0, 100,
               "DTP3 coverage (%)", f"National: {nat['value_dtp3']:.1f}%",
               f"Highest: {s.iloc[0]['state']} {s.iloc[0]['dtp3']:.0f}%\n"
               f"Lowest: {s.iloc[-1]['state']} {s.iloc[-1]['dtp3']:.0f}%")
    _map_panel(axes[1], geo, "mcv1", "Measles (MCV1) coverage", CMAP_COVERAGE, 0, 100,
               "MCV1 coverage (%)", f"National: {nat['value_mcv1']:.1f}%",
               f"Highest: {s.sort_values('mcv1', ascending=False).iloc[0]['state']} "
               f"{s['mcv1'].max():.0f}%\n"
               f"Lowest: {s.sort_values('mcv1').iloc[0]['state']} "
               f"{s['mcv1'].min():.0f}%")

    titles(fig, "Immunization coverage is lowest in the North West and parts of the North Central zone",
           "Children aged 12–23 months, Nigeria Demographic and Health Survey 2023–24. "
           "State boundaries: geoBoundaries.")
    source(fig, DHS_NOTE)
    fig.subplots_adjust(top=0.84, bottom=0.06, left=0.02, right=0.98, wspace=0.02)
    save(fig, "fig06_state_maps_dtp3_mcv1.png")


def fig06_zero_dose(d: dict) -> None:
    geo = d["geo"]
    fig, ax = plt.subplots(figsize=(9.6, 8.4))
    s = d["states"].sort_values("none", ascending=False)
    nat = d["dhs_national"].iloc[0]
    _map_panel(ax, geo, "none", None,
               CMAP_RISK, 0, 90, "No vaccinations (%)",
               f"National: {nat['value_none']:.1f}%",
               f"Highest: {s.iloc[0]['state']} {s.iloc[0]['none']:.0f}%, "
               f"{s.iloc[1]['state']} {s.iloc[1]['none']:.0f}%, "
               f"{s.iloc[2]['state']} {s.iloc[2]['none']:.0f}%")
    titles(fig, "Zero-dose children are concentrated in the far North West",
           "Percentage of children aged 12–23 months who received no vaccinations, "
           "NDHS 2023–24.")
    source(fig, DHS_NOTE)
    fig.subplots_adjust(top=0.90, bottom=0.03, left=0.02, right=0.98)
    save(fig, "fig07_state_zero_dose.png")


# --------------------------------------------------------------------------
# Figure 7 - state ranking with CIs
# --------------------------------------------------------------------------
def fig07_state_ranking(d: dict) -> None:
    s = d["states"].sort_values("dtp3", ascending=False).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9.6, 11.8))
    y = np.arange(len(s))

    for i, row in s.iterrows():
        col = C.ZONE_COLORS[row["zone"]]
        ax.plot([row["dtp3_ci_low"], row["dtp3_ci_high"]], [i, i],
                color=col, lw=2.2, alpha=0.55, solid_capstyle="round", zorder=2)
        ax.scatter(row["dtp3"], i, s=46, color=col, zorder=3)
        ax.text(101.5, i, f"{row['dtp3']:.0f}", va="center", ha="left",
                fontsize=7.4, color=C_["text"], fontweight="bold")
        ax.text(108.5, i, f"{int(row['n_dtp3'])}", va="center", ha="left",
                fontsize=6.8, color=C_["muted"])

    national_dtp3 = float(d["dhs_national"].iloc[0]["value_dtp3"])
    ax.axvline(national_dtp3, color=C_["text"], lw=1.1, ls="--", zorder=1)
    ax.text(national_dtp3, -0.9, f" National {national_dtp3:.1f}%", fontsize=7.6,
            color=C_["text"], va="bottom", ha="left")
    ax.axvline(90, color=C_["teal"], lw=1.0, ls=":", zorder=1)
    ax.text(90, -0.9, " 90% target", fontsize=7.6, color=C_["teal"],
            va="bottom", ha="right")

    ax.set_yticks(y)
    ax.set_yticklabels(s["state"], fontsize=7.6)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_ylim(len(s) - 0.4, -1.4)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xticklabels([f"{v}%" for v in range(0, 101, 20)])
    ax.set_xlabel("DTP3 coverage, with approximate 95% confidence interval")
    _clean_axes(ax, "x")

    handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=col,
                      markersize=6, label=zone)
               for zone, col in C.ZONE_COLORS.items()]
    ax.legend(handles=handles, loc="lower right", ncol=2, fontsize=7.6,
              bbox_to_anchor=(1.0, 0.005), title="Geopolitical zone",
              title_fontsize=7.6)

    lo, hi = float(s["dtp3"].min()), float(s["dtp3"].max())
    titles(fig, f"State coverage ranges from {lo:.0f}% to {hi:.0f}% — an {hi - lo:.0f}-point gap",
           "DTP3 coverage among children aged 12–23 months, NDHS 2023–24. Bars = "
           "approximate 95% CI (Wilson, design effect 1.5); right-hand numbers = "
           "coverage and unweighted n.")
    source(fig, DHS_NOTE)
    fig.subplots_adjust(top=0.91, bottom=0.06, left=0.20, right=0.90)
    save(fig, "fig08_state_ranking.png")


# --------------------------------------------------------------------------
# Figure 8 - wealth gradient
# --------------------------------------------------------------------------
def fig08_wealth(d: dict) -> None:
    w = d["wealth"].copy()
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 5.6),
                             gridspec_kw={"width_ratios": [2.1, 1]})

    ax = axes[0]
    series = [("dtp1", "DTP1", "#B0BAD6", "o", 0), ("dtp3", "DTP3", C_["nigeria"], "o", 4),
              ("mcv1", "MCV1", C_["teal"], "s", -4), ("basic", "All basic", C_["median"], "^", 0)]
    x = w["quintile"].to_numpy()
    for col, label, color, marker, dy in series:
        ax.plot(x, w[col], color=color, lw=2.2, marker=marker, ms=5.5,
                label=label, solid_capstyle="round")
        ax.annotate(f"{w[col].iloc[-1]:.0f}", (5, w[col].iloc[-1]),
                    xytext=(7, dy), textcoords="offset points", fontsize=7.8,
                    color=color, va="center", fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(["Poorest\n(Q1)", "Q2", "Q3", "Q4", "Richest\n(Q5)"])
    ax.set_xlim(0.8, 5.5)
    ax.set_ylim(0, 100)
    ax.set_yticks(range(0, 101, 20))
    ax.set_yticklabels([f"{v}%" for v in range(0, 101, 20)])
    ax.set_ylabel("Coverage (%)")
    ax.set_title("Coverage rises steeply with household wealth", loc="left", pad=8)
    _clean_axes(ax)
    ax.legend(loc="upper left", ncol=2, fontsize=8)

    ax2 = axes[1]
    bars = ax2.bar(x, w["none"], color="#D2D8E8", width=0.72, zorder=2)
    bars[0].set_color(C_["nigeria"])
    bars[-1].set_color(C_["teal"])
    for xi, v in zip(x, w["none"]):
        ax2.text(xi, v + 1.8, f"{v:.0f}%", ha="center", fontsize=8,
                 color=C_["text"], fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Q1", "Q2", "Q3", "Q4", "Q5"])
    ax2.set_ylim(0, 60)
    ax2.set_yticks(range(0, 61, 10))
    ax2.set_yticklabels([f"{v}%" for v in range(0, 61, 10)])
    ax2.set_title("Zero-dose children", loc="left", pad=8)
    ax2.set_ylabel("% with no vaccinations")
    _clean_axes(ax2)

    gap = w["dtp3"].iloc[-1] - w["dtp3"].iloc[0]
    titles(fig, "Wealthier children are more than twice as likely to receive DTP3",
           f"DTP3 coverage is {w['dtp3'].iloc[-1]:.0f}% in the richest quintile and "
           f"{w['dtp3'].iloc[0]:.0f}% in the poorest — a {gap:.0f} percentage-point gap. "
           "NDHS 2023–24.")
    source(fig, DHS_NOTE)
    fig.subplots_adjust(top=0.79, bottom=0.15, left=0.07, right=0.97, wspace=0.28)
    save(fig, "fig09_wealth_gradient.png")


# --------------------------------------------------------------------------
# Figure 9 - urban vs rural
# --------------------------------------------------------------------------
def fig09_residence(d: dict) -> None:
    r = d["residence"].set_index("group")
    rows = [("dtp1", "DTP1"), ("dtp3", "DTP3"), ("mcv1", "MCV1"),
            ("basic", "All basic"), ("none", "Zero-dose")]
    fig, ax = plt.subplots(figsize=(9.8, 5.4))
    y = np.arange(len(rows))

    for i, (col, label) in enumerate(rows):
        urban, rural = r.loc["Urban", col], r.loc["Rural", col]
        ax.plot([rural, urban], [i, i], color="#D5DAE8", lw=5, solid_capstyle="round",
                zorder=1)
        ax.scatter(rural, i, s=110, color=C_["median"], zorder=3)
        ax.scatter(urban, i, s=110, color=C_["peer"], zorder=3)
        gap = rural - urban if col == "none" else urban - rural
        ax.text(max(urban, rural) + 3.2, i, f"{gap:+.0f} pp", va="center",
                fontsize=8.2, color=C_["text"], fontweight="bold")
        ax.text(rural - 2.5, i, f"{rural:.0f}", va="center", ha="right",
                fontsize=7.8, color=C_["median"])
        ax.text(urban + 1.0, i, f"{urban:.0f}", va="center", ha="left",
                fontsize=7.8, color=C_["peer"])

    ax.set_yticks(y)
    ax.set_yticklabels([label for _, label in rows], fontsize=9)
    ax.invert_yaxis()
    ax.set_xlim(0, 105)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xticklabels([f"{v}%" for v in range(0, 101, 20)])
    ax.set_xlabel("Coverage (%)")
    _clean_axes(ax, "x")

    handles = [Line2D([0], [0], marker="o", color="none", markerfacecolor=C_["peer"],
                      markersize=8, label="Urban"),
               Line2D([0], [0], marker="o", color="none", markerfacecolor=C_["median"],
                      markersize=8, label="Rural")]
    fig.legend(handles=handles, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.055))

    titles(fig, "Rural children are consistently less protected",
           "Urban and rural coverage, children aged 12–23 months, NDHS 2023–24. "
           "Labels show the rural disadvantage in percentage points.")
    source(fig, DHS_NOTE)
    fig.subplots_adjust(top=0.80, bottom=0.20, left=0.13, right=0.97)
    save(fig, "fig10_urban_rural.png")


# --------------------------------------------------------------------------
# Figure 10 - WUENIC vs survey
# --------------------------------------------------------------------------
def fig10_source(d: dict) -> None:
    src = d["source"]
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.6), sharey=True)
    panels = [("dtp3", "DTP3"), ("mcv1", "Measles (MCV1)")]

    for ax, (ind, label) in zip(axes, panels):
        s = src[src["indicator"] == ind].sort_values("survey_year_used")
        x = s["survey_year_used"].to_numpy()
        ax.plot(x, s["wuenic_same_year"], color=C_["nigeria"], lw=2.2,
                marker="o", ms=5, label="WUENIC estimate", zorder=3)
        ax.scatter(x, s["survey_estimate"], s=62, color=C_["peer"], zorder=4,
                   label="DHS survey", edgecolor="white", linewidth=1.0)
        ax.vlines(x, s["survey_estimate"], s["wuenic_same_year"],
                  color=C_["nigeria"], lw=5, alpha=0.18, zorder=2)

        for xi, sv, wv in zip(x, s["survey_estimate"], s["wuenic_same_year"]):
            if pd.notna(wv):
                ax.annotate(f"{wv - sv:+.0f}", (xi, max(sv, wv) + 3.2),
                            ha="center", fontsize=7.4, color=C_["nigeria"],
                            fontweight="bold")

        ax.set_xticks(x)
        ax.set_xticklabels(["2003", "2008", "2013", "2018", "2023–24"], fontsize=7.6)
        ax.set_ylim(0, 100)
        ax.set_yticks(range(0, 101, 20))
        ax.set_yticklabels([f"{v}%" for v in range(0, 101, 20)])
        ax.set_title(label, loc="left", pad=8)
        _clean_axes(ax)

    axes[0].set_ylabel("Coverage (%)")
    axes[0].legend(loc="upper left", fontsize=8)

    titles(fig, "Official estimates sit above what households report",
           "WUENIC model estimates matched to each DHS SurveyYear (2024 for the "
           "2023–24 fieldwork). Labels show WUENIC minus survey, in percentage points.")
    source(fig, "Sources: WHO/UNICEF WUENIC (2026 release); Nigeria DHS 2003–2023/24, "
                "The DHS Program. The two series are not interchangeable.")
    fig.subplots_adjust(top=0.79, bottom=0.16, left=0.08, right=0.98, wspace=0.08)
    save(fig, "fig11_wuenic_vs_survey.png")


# --------------------------------------------------------------------------
# Figure 11 - dropout scatter
# --------------------------------------------------------------------------
def fig11_dropout(d: dict) -> None:
    df = d["dropout"].dropna(subset=["dtp1", "dtp3"]).copy()
    fig, ax = plt.subplots(figsize=(9.4, 7.4))

    xx = np.linspace(0, 100, 100)
    ax.plot(xx, xx, color=C_["muted"], lw=1.0, ls="--", zorder=1)
    ax.plot(xx, xx * 0.9, color=C_["muted"], lw=0.8, ls=":", zorder=1)
    ax.plot(xx, xx * 0.75, color=C_["muted"], lw=0.8, ls=":", zorder=1)
    ax.text(44, 44 * 0.9 - 2.6, "10% dropout", fontsize=6.9, color=C_["muted"],
            ha="center", va="top")
    ax.text(18, 18 * 0.75 - 2.6, "25% dropout", fontsize=6.9, color=C_["muted"],
            ha="center", va="top")

    peers = df[df["iso3"].isin(C.PEERS)]
    others = df[~df["iso3"].isin(C.PEERS) & ~df["iso3"].eq(C.NIGERIA)]
    nga = df[df["iso3"].eq(C.NIGERIA)]

    ax.scatter(others["dtp1"], others["dtp3"], s=38, color="#C3CCE0",
               edgecolor="white", linewidth=0.6, zorder=3)
    ax.scatter(peers["dtp1"], peers["dtp3"], s=70, color=C_["peer"],
               edgecolor="white", linewidth=0.8, zorder=4, label="Peer countries")
    ax.scatter(nga["dtp1"], nga["dtp3"], s=190, color=C_["nigeria"],
               edgecolor="white", linewidth=1.6, zorder=6, label="Nigeria")

    label_offsets = {
        "NGA": (8, -14), "GHA": (-10, 2), "KEN": (8, -12), "ZAF": (-10, 8),
        "ETH": (-10, -12), "SEN": (-10, 8), "CIV": (-10, -12),
    }
    for _, row in df.iterrows():
        if row["iso3"] in label_offsets:
            dx, dy = label_offsets[row["iso3"]]
            ax.annotate(row["country"], (row["dtp1"], row["dtp3"]),
                        xytext=(dx, dy), textcoords="offset points",
                        fontsize=7.4, color=C_["text"],
                        fontweight="bold" if row["iso3"] == "NGA" else "normal",
                        ha="left" if dx > 0 else "right",
                        path_effects=[pe.withStroke(linewidth=2.5, foreground="white")])

    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xticks(range(0, 101, 20))
    ax.set_yticks(range(0, 101, 20))
    ax.set_xticklabels([f"{v}%" for v in range(0, 101, 20)])
    ax.set_yticklabels([f"{v}%" for v in range(0, 101, 20)])
    ax.set_xlabel("DTP1 coverage — children reached at all")
    ax.set_ylabel("DTP3 coverage — children completing the series")
    _clean_axes(ax)
    ax.grid(axis="x", color=C_["grid"], linewidth=0.6, alpha=0.7)
    ax.legend(loc="lower right", fontsize=8)

    titles(fig, "Nigeria loses children at both margins: access and completion",
           "DTP1 versus DTP3 coverage, 2025 WUENIC estimates. Distance below the "
           "45° line is dropout; distance from the right edge is unreached children.")
    source(fig, WUENIC_NOTE)
    fig.subplots_adjust(top=0.80, bottom=0.10, left=0.10, right=0.97)
    save(fig, "fig05_dropout_scatter.png")


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
def main() -> None:
    setup_style()
    d = load_data()
    print("Rendering figures...")
    fig01_benchmarks(d)
    fig02_dumbbell(d)
    fig03_gap(d)
    fig04_momentum(d)
    fig05_state_maps(d)
    fig06_zero_dose(d)
    fig07_state_ranking(d)
    fig08_wealth(d)
    fig09_residence(d)
    fig10_source(d)
    fig11_dropout(d)


if __name__ == "__main__":
    main()
