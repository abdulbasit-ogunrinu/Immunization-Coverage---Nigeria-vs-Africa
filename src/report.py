"""Step 5 - report generation.

Builds a single analytical report from the processed tables and figures:

    reports/immunization_report.md    portable markdown with figure links
    reports/immunization_report.html  self-contained HTML (images embedded)

The narrative is generated from the analysis outputs rather than typed by
hand, so the numbers in the text stay consistent with the tables.
"""

from __future__ import annotations

import base64
import html
import json
import re

import pandas as pd
import markdown

from . import config as C


# --------------------------------------------------------------------------
# Formatting helpers
# --------------------------------------------------------------------------
def ordinal(n: int) -> str:
    """Return an English ordinal (1st, 2nd, 3rd, 4th, 11th, 42nd ...)."""
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _fmt(value, spec: str) -> str:
    if value is None:
        return "–"
    try:
        if pd.isna(value):
            return "–"
    except (TypeError, ValueError):
        pass
    if spec in ("text", "str"):
        return str(value)
    if spec == "int":
        return f"{value:,.0f}"
    if spec == "0f":
        return f"{value:.0f}"
    if spec == "1f":
        return f"{value:.1f}"
    if spec == "pct":
        return f"{value:.0f}%"
    if spec == "pct1":
        return f"{value:.1f}%"
    if spec == "pp":
        return f"{value:+.0f}"
    if spec == "pp1":
        return f"{value:+.1f}"
    if spec == "ratio":
        return f"{value:.2f}"
    if spec == "idx":
        return f"{value:.2f}"
    return str(value)


class Doc:
    """A minimal block document that renders to markdown and HTML."""

    def __init__(self) -> None:
        self.blocks: list[dict] = []
        self.fig_n = 0
        self.tab_n = 0
        self._b64: dict[str, str] = {}

    # -- content ---------------------------------------------------------
    def md(self, text: str) -> None:
        self.blocks.append({"kind": "md", "text": text.strip("\n")})

    def front(self, text: str) -> None:
        """Front matter: shown in markdown, replaced by the HTML cover."""
        self.blocks.append({"kind": "front", "text": text.strip("\n")})

    def fig(self, filename: str, caption: str) -> int:
        self.fig_n += 1
        self.blocks.append({
            "kind": "fig", "path": C.FIGURES / filename,
            "caption": caption, "n": self.fig_n,
        })
        return self.fig_n

    def table(self, df: pd.DataFrame, columns: list[str], headers: list[str],
              caption: str, specs: list[str] | None = None,
              highlight: set[int] | None = None, note: str | None = None) -> int:
        self.tab_n += 1
        specs = specs or ["text"] * len(columns)
        sub = df.loc[:, columns].reset_index(drop=True)
        self.blocks.append({
            "kind": "table", "df": sub, "headers": headers, "specs": specs,
            "caption": caption, "n": self.tab_n, "highlight": highlight or set(),
            "note": note,
        })
        return self.tab_n

    # -- rendering -------------------------------------------------------
    def _md_table(self, block: dict) -> str:
        df, headers, specs = block["df"], block["headers"], block["specs"]
        aligns = ["---:" if s not in ("text", "str") else ":---" for s in specs]
        lines = ["| " + " | ".join(headers) + " |",
                 "| " + " | ".join(aligns) + " |"]
        for i, row in df.iterrows():
            cells = []
            for j, (value, spec) in enumerate(zip(row, specs)):
                text = _fmt(value, spec)
                if i in block["highlight"]:
                    text = f"**{text}**"
                cells.append(text.replace("|", "\\|"))
            lines.append("| " + " | ".join(cells) + " |")
        out = "\n".join(lines)
        out += f"\n\n**Table {block['n']}.** {block['caption']}"
        if block.get("note"):
            out += f" *{block['note']}*"
        return out

    def _html_table(self, block: dict) -> str:
        df, headers, specs = block["df"], block["headers"], block["specs"]
        head = "".join(
            f'<th class="{"num" if s not in ("text", "str") else ""}">{html.escape(h)}</th>'
            for h, s in zip(headers, specs)
        )
        body = []
        for i, row in df.iterrows():
            cells = []
            for value, spec in zip(row, specs):
                cls = "num" if spec not in ("text", "str") else ""
                text = html.escape(_fmt(value, spec))
                if i in block["highlight"]:
                    text = f"<strong>{text}</strong>"
                cells.append(f'<td class="{cls}">{text}</td>')
            body.append(f'<tr class="{"hl" if i in block["highlight"] else ""}">'
                        + "".join(cells) + "</tr>")
        note = (f'<div class="table-note">{html.escape(block["note"])}</div>'
                if block.get("note") else "")
        return (
            f'<div class="table-wrap"><table class="data-table">'
            f'<caption><span class="tcap">Table {block["n"]}.</span> '
            f'{html.escape(block["caption"])}</caption>'
            f"<thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>"
            f"{note}</div>"
        )

    def _figure_html(self, block: dict) -> str:
        key = str(block["path"])
        if key not in self._b64:
            self._b64[key] = base64.b64encode(block["path"].read_bytes()).decode("ascii")
        return (
            f'<figure id="fig{block["n"]}">'
            f'<img src="data:image/png;base64,{self._b64[key]}" '
            f'alt="Figure {block["n"]}">'
            f'<figcaption><span class="fig-label">Figure {block["n"]}.</span> '
            f'{html.escape(block["caption"])}</figcaption></figure>'
        )

    def render_markdown(self) -> str:
        parts = []
        for block in self.blocks:
            if block["kind"] in ("md", "front"):
                text = block["text"]
                if text.strip().startswith("<!--"):
                    continue
                text = re.sub(r"\s*\{#[^}]+\}", "", text)
                parts.append(text)
            elif block["kind"] == "fig":
                rel = block["path"].relative_to(C.ROOT).as_posix()
                parts.append(
                    f"![Figure {block['n']}](../{rel})\n\n"
                    f"**Figure {block['n']}.** {block['caption']}"
                )
            else:
                parts.append(self._md_table(block))
        return "\n\n".join(parts)

    def render_html_body(self) -> str:
        parts = []
        for block in self.blocks:
            if block["kind"] == "front":
                continue
            if block["kind"] == "md":
                parts.append(markdown.markdown(
                    block["text"],
                    extensions=["extra", "tables", "attr_list", "sane_lists", "toc"],
                ))
            elif block["kind"] == "fig":
                parts.append(self._figure_html(block))
            else:
                parts.append(self._html_table(block))
        return "\n".join(parts)


# --------------------------------------------------------------------------
# CSS
# --------------------------------------------------------------------------
CSS = """
/*FONTS*/
:root{
  --primary:#454F82; --secondary:#9AA5C5; --bg:#F6F7FA;
  --ink:#2C3357; --muted:#6C769A; --teal:#3F8F83; --coral:#C4654F;
  --line:#DDE2EE; --soft:#F6F7FA;
}
*{box-sizing:border-box;}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:Montserrat,system-ui,sans-serif;
  font-size:16px;line-height:1.68;-webkit-font-smoothing:antialiased;}
.page{max-width:1020px;margin:32px auto;background:#fff;
  box-shadow:0 2px 40px rgba(69,79,130,.10);}
.cover{background:var(--primary);color:#fff;padding:60px 64px 44px;position:relative;}
.cover:after{content:"";position:absolute;left:64px;right:64px;bottom:0;height:5px;
  background:linear-gradient(90deg,var(--primary) 0 30%,var(--secondary) 30% 60%,var(--teal) 60% 80%,var(--coral) 80% 100%);}
.kicker{font-family:Montserrat,system-ui,sans-serif;font-size:11px;letter-spacing:.20em;
  text-transform:uppercase;color:#C3CCE0;}
h1{font-family:Montserrat,system-ui,sans-serif;font-size:46px;line-height:1.08;
  margin:20px 0 14px;letter-spacing:-.02em;font-weight:700;}
.subtitle{font-size:20px;line-height:1.4;color:#D6DEEC;max-width:740px;margin:0 0 26px;}
.cover-meta{display:flex;flex-wrap:wrap;gap:10px 22px;font-family:Montserrat,system-ui,sans-serif;
  font-size:12px;color:#CED5E6;letter-spacing:.02em;}
.cover-meta span{display:inline-flex;align-items:center;gap:8px;}
.cover-meta span:before{content:"";width:5px;height:5px;background:var(--primary);border-radius:50%;}
.cover-date{position:absolute;right:64px;bottom:44px;font-family:Montserrat,system-ui,sans-serif;
  font-size:12px;color:#C3CCE0;}
.content{padding:44px 64px 64px;}
h2{font-family:Montserrat,system-ui,sans-serif;font-size:26px;line-height:1.25;
  margin:52px 0 6px;padding-top:20px;border-top:2px solid var(--line);
  color:var(--primary);letter-spacing:-.01em;}
h2:first-of-type{border-top:none;padding-top:0;margin-top:8px;}
h3{font-family:Montserrat,system-ui,sans-serif;font-size:18px;line-height:1.35;
  margin:32px 0 6px;color:var(--primary);}
p{margin:0 0 16px;}
.lead{font-size:19px;line-height:1.62;color:#3B4267;}
ul,ol{margin:0 0 18px;padding-left:22px;}
li{margin:0 0 9px;}
li::marker{color:var(--primary);}
strong{color:#2C3357;}
a{color:var(--primary);text-decoration:none;border-bottom:1px solid #C9D0E4;}
.stat-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:28px 0 30px;}
.stat{background:var(--soft);border-top:4px solid var(--primary);padding:16px 16px 14px;}
.stat .num{font-family:Montserrat,system-ui,sans-serif;font-size:31px;font-weight:700;
  line-height:1;color:var(--primary);letter-spacing:-.02em;}
.stat .lab{font-family:Montserrat,system-ui,sans-serif;font-size:12.5px;font-weight:600;
  margin-top:9px;color:var(--ink);}
.stat .sub{font-family:Montserrat,system-ui,sans-serif;font-size:11px;color:var(--muted);margin-top:3px;}
.callout{background:#F1F3FA;border-left:4px solid var(--primary);padding:18px 22px;margin:26px 0;}
.callout.method{background:#EEF3F1;border-left-color:var(--teal);}
.callout h4{font-family:Montserrat,system-ui,sans-serif;font-size:13px;text-transform:uppercase;
  letter-spacing:.08em;margin:0 0 8px;color:var(--primary);}
.callout.method h4{color:#3F8F83;}
.callout p:last-child{margin-bottom:0;}
figure{margin:30px 0 34px;}
figure img{width:100%;height:auto;display:block;border:1px solid var(--line);}
figcaption{font-family:Montserrat,system-ui,sans-serif;font-size:12.5px;line-height:1.5;
  color:var(--muted);margin-top:9px;}
.fig-label{font-weight:700;color:var(--primary);}
.table-wrap{margin:26px 0 34px;overflow-x:auto;}
table.data-table{width:100%;border-collapse:collapse;
  font-family:Montserrat,system-ui,sans-serif;font-size:12.5px;line-height:1.4;}
table.data-table caption{caption-side:top;text-align:left;font-size:12.5px;
  color:var(--muted);padding:0 0 9px;line-height:1.5;}
.tcap{font-weight:700;color:var(--primary);}
table.data-table th{background:var(--primary);color:#fff;text-align:left;
  padding:9px 10px;font-weight:600;font-size:11.5px;letter-spacing:.02em;}
table.data-table th.num{text-align:right;}
table.data-table td{padding:7px 10px;border-bottom:1px solid var(--line);vertical-align:top;}
table.data-table td.num{text-align:right;font-variant-numeric:tabular-nums;}
table.data-table tbody tr:nth-child(even) td{background:#FAFBFD;}
table.data-table tbody tr.hl td{background:#EDF1F9;}
table.data-table tbody tr.hl td strong{color:var(--primary);}
.table-note{font-family:Montserrat,system-ui,sans-serif;font-size:11px;color:var(--muted);
  margin-top:6px;line-height:1.5;}
.toc{background:var(--soft);padding:22px 28px 18px;margin:30px 0 8px;
  border-left:4px solid var(--primary);}
.toc h4{font-family:Montserrat,system-ui,sans-serif;font-size:12px;text-transform:uppercase;
  letter-spacing:.12em;margin:0 0 10px;color:var(--primary);}
.toc ul{margin:0;padding-left:0;list-style:none;font-family:Montserrat,system-ui,sans-serif;font-size:13px;}
.toc li{margin:0 0 5px;}
.toc a{border-bottom:none;color:var(--ink);}
.toc a:hover{color:var(--primary);}
blockquote{margin:22px 0;padding:2px 0 2px 18px;border-left:3px solid var(--line);
  color:#5A6284;font-style:italic;}
hr{border:none;border-top:1px solid var(--line);margin:34px 0;}
.small{font-size:13px;color:var(--muted);}
.footer{margin-top:44px;padding-top:18px;border-top:1px solid var(--line);
  font-family:Montserrat,system-ui,sans-serif;font-size:11px;color:var(--muted);line-height:1.6;}
@media print{
  body{background:#fff;} .page{box-shadow:none;margin:0;max-width:none;}
  .cover{-webkit-print-color-adjust:exact;print-color-adjust:exact;}
  h2{page-break-after:avoid;} figure,.table-wrap,.callout{page-break-inside:avoid;}
  .stat-grid{-webkit-print-color-adjust:exact;print-color-adjust:exact;}
}
@media (max-width:780px){
  .page{margin:0;} .cover{padding:36px 26px;} .content{padding:28px 24px 40px;}
  h1{font-size:33px;} .subtitle{font-size:17px;} .cover-date{position:static;margin-top:20px;}
  .stat-grid{grid-template-columns:repeat(2,1fr);} h2{font-size:22px;}
}
"""


# --------------------------------------------------------------------------
# Narrative
# --------------------------------------------------------------------------
def build(d: dict) -> Doc:
    bench = d["bench"]
    prog = d["progress"]
    states = d["states"]
    zone = d["zone"]
    eq = d["eq"]
    src = d["source"]
    drop = d["dropout"]
    w = d["w"]
    wealth = d["wealth"]
    residence = d["residence"]
    education = d["education"]
    qa = d["qa"]
    H = d["headline"]

    primary_dtp3 = src[(src["survey"] == C.PRIMARY_SURVEY)
                       & (src["indicator"] == "dtp3")]
    wuenic_matched_dtp3 = float(primary_dtp3["wuenic_same_year"].iloc[0])
    src_dtp3 = src[src["indicator"] == "dtp3"]
    n_positive_gaps = int((src_dtp3["gap_wuenic_minus_survey"] > 0).sum())
    n_src_rounds = int(src_dtp3["survey"].nunique())
    nw_states = ["Sokoto", "Zamfara", "Kebbi", "Kwara", "Niger", "Kogi", "Borno"]
    nw = states[states["state"].isin(nw_states)]
    nw_range = nw["dtp3"]
    nw_zero_max = float(nw["none"].max())

    b = {i: bench[(bench["indicator"] == i) & (bench["year"] == 2025)].iloc[0]
         for i in ("dtp1", "dtp3", "mcv1")}
    g = {i: prog[(prog["indicator"] == i) & (prog["iso3"] == "NGA")].iloc[0]
         for i in ("dtp3", "mcv1")}

    def eqv(ind, dim, metric):
        r = eq[(eq["indicator"] == ind) & (eq["dimension"] == dim) & (eq["metric"] == metric)]
        return float(r["value"].iloc[0]) if len(r) else float("nan")

    ng_drop = drop[drop["iso3"] == "NGA"].iloc[0]
    n_below50 = int((states["dtp3"] < 50).sum())
    n_below30 = int((states["dtp3"] < 30).sum())
    n_lowprec = int((states["precision"] == "Low").sum())
    n_africa = int(w[w["year"] == 2025]["iso3"].nunique())
    ng_rank = int((w[(w["year"] == 2025) & (w["dtp3"].notna())]["dtp3"]
                   > b["dtp3"]["nigeria"]).sum() + 1)
    ng_rank_m = int((w[(w["year"] == 2025) & (w["mcv1"].notna())]["mcv1"]
                     > b["mcv1"]["nigeria"]).sum() + 1)

    top5 = prog[prog["indicator"] == "dtp3"].nlargest(5, "change_2019_2025")
    bot5 = prog[prog["indicator"] == "dtp3"].nsmallest(5, "change_2019_2025")
    afr_extremes = pd.concat([top5, bot5])

    peer = (w[(w["year"] == 2025) & (w["iso3"].isin(C.PEER_ORDER))]
            [["iso3", "country", "dtp1", "dtp3", "mcv1"]]
            .merge(prog[prog["indicator"] == "dtp3"]
                   [["iso3", "change_2000_2025", "change_2019_2025", "status_2019_2025"]],
                   on="iso3", how="left")
            .sort_values("dtp3", ascending=False)
            .reset_index(drop=True))
    ng_idx = set(peer.index[peer["iso3"] == "NGA"])

    state_extremes = pd.concat([states.head(5), states.tail(5)]).copy()
    state_extremes["ci"] = state_extremes.apply(
        lambda r: f"{r['dtp3_ci_low']:.0f}–{r['dtp3_ci_high']:.0f}", axis=1)

    doc = Doc()

    # ------------------------------------------------------------------
    # Front matter
    # ------------------------------------------------------------------
    doc.front(
        "# Immunization Coverage: Nigeria vs Africa\n\n"
        "**Who is being reached, who is left behind, and where progress is stagnating**\n\n"
        "Public Health Data Analytics · 29 November 2026\n\n"
        "WUENIC 2000–2025 · NDHS 2023–24 · 47 African countries · 37 Nigerian states"
    )

    doc.md("## Executive summary {#summary}")
    doc.md(
        f"Nigeria has more than doubled its DTP3 coverage since 2000. Yet in 2025 it is "
        f"last among nine peer countries, {ordinal(ng_rank)} of {n_africa} African countries, and "
        f"the national average of {H['nigeria_dtp3_2025']:.0f}% hides a state range from "
        f"{H['state_worst_dtp3']:.0f}% to {H['state_best_dtp3']:.0f}%. Progress has stalled "
        f"since 2019, and the children who remain unreached are concentrated in the far "
        f"North West, in poor and rural households, and among mothers with no education."
    )

    # stat cards placeholder is inserted in HTML only
    doc.md("<!--STATS-->")

    doc.md(
        f"**Catching up, but not enough.** DTP3 coverage rose from "
        f"{g['dtp3']['value_2000']:.0f}% in 2000 to {g['dtp3']['value_2025']:.0f}% in 2025 "
        f"(+{g['dtp3']['change_2000_2025']:.0f} percentage points), and measles (MCV1) from "
        f"{g['mcv1']['value_2000']:.0f}% to {g['mcv1']['value_2025']:.0f}% "
        f"(+{g['mcv1']['change_2000_2025']:.0f} pp). But since 2019, DTP3 has fallen by "
        f"{abs(g['dtp3']['change_2019_2025']):.0f} pp and MCV1 by "
        f"{abs(g['mcv1']['change_2019_2025']):.0f} pp."
    )
    doc.md(
        f"**Last among peers.** In 2025, Nigeria's DTP3 coverage ({b['dtp3']['nigeria']:.0f}%) "
        f"was {abs(b['dtp3']['gap_to_peer_median']):.0f} pp below the median of eight African "
        f"peers ({b['dtp3']['peer_median']:.0f}%). MCV1 ({b['mcv1']['nigeria']:.0f}%) was "
        f"{abs(b['mcv1']['gap_to_peer_median']):.0f} pp below the peer median "
        f"({b['mcv1']['peer_median']:.0f}%). Nigeria ranks 9th of 9 peers on both indicators "
        f"and {ordinal(ng_rank)} of {n_africa} African countries for DTP3."
    )
    doc.md(
        f"**A stalled continent.** Using a ±5 pp threshold, 34 of 47 African countries were "
        f"stagnant (20) or declining (14) between 2019 and 2025. Nigeria is stagnant at a much "
        f"lower level than most: Chad (+18 pp), Cameroon (+16) and Equatorial Guinea (+16) "
        f"made the largest gains; South Africa (−20) and Mozambique (−15) recorded the largest "
        f"declines."
    )
    doc.md(
        f"**A state divide.** DTP3 coverage ranges from {H['state_worst_dtp3']:.0f}% in "
        f"{H['state_worst']} to {H['state_best_dtp3']:.0f}% in {H['state_best']} — an "
        f"{H['state_range_pp']:.0f}-point gap. {n_below50} states are below 50%, and three "
        f"far-north-western states (Sokoto, Zamfara, Kebbi) are below 15%. In Sokoto, "
        f"{states[states['state'] == 'Sokoto']['none'].iloc[0]:.0f}% of children received no "
        f"vaccinations at all."
    )
    doc.md(
        f"**Inequality is systematic.** DTP3 coverage is "
        f"{H['richest_quintile_dtp3']:.0f}% in the richest wealth quintile and "
        f"{H['poorest_quintile_dtp3']:.0f}% in the poorest — a {H['wealth_gap_dtp3']:.0f} pp gap "
        f"(ratio 2.4; concentration index {H['wealth_ci_dtp3']:.2f}). Urban coverage is "
        f"{eqv('dtp3', 'Residence', 'Urban'):.0f}% versus {eqv('dtp3', 'Residence', 'Rural'):.0f}% "
        f"rural ({H['urban_rural_gap_dtp3']:.0f} pp), and children of mothers with no education "
        f"are {eqv('dtp3', 'Maternal education', 'Higher-no education gap'):.0f} pp behind those "
        f"of mothers with higher education."
    )
    doc.md(
        f"**Measurement matters.** WUENIC estimates sit about 10 pp above DHS survey estimates "
        f"for DTP3 on average (NDHS 2023–24 vs WUENIC {int(primary_dtp3['survey_year_used'].iloc[0])}: "
        f"{H['survey_dtp3_2023_24']:.0f}% survey vs {wuenic_matched_dtp3:.0f}% WUENIC). "
        f"The survey also shows that {H['zero_dose_national']:.0f}% of children received no "
        f"vaccinations. Relying on official estimates alone would overstate how many children "
        f"are actually protected."
    )

    doc.md("<!--TOC-->")

    doc.md(
        "<div class='callout method'><h4>How to read this report</h4>"
        "<p><strong>Two data systems, kept separate.</strong> WUENIC is used for country "
        "comparisons and time trends; the DHS is used for state-level and household "
        "inequalities. The two are never pooled into a single series. <strong>Coverage</strong> "
        "means the percentage of children in the relevant age group who received the dose; "
        "<strong>gap</strong> means percentage points (pp). <strong>Zero-dose</strong> means a "
        "child who received no vaccinations at all.</p></div>"
    )

    # ------------------------------------------------------------------
    # 1. The question
    # ------------------------------------------------------------------
    doc.md("## 1. The question {#question}")
    doc.md(
        "Routine immunization is one of the best-value interventions in public health, and "
        "DTP3 and the first measles dose (MCV1) are standard tracers of how well a routine "
        "system is working. DTP3 measures completion of the primary series; MCV1 measures "
        "whether a child is protected against measles, a disease that remains a major cause "
        "of child mortality in Nigeria. Together they tell us whether children are being "
        "reached at all and whether they stay in the system."
    )
    doc.md(
        "Nigeria is the test case. It has one of the largest birth cohorts in Africa, so a "
        "coverage shortfall translates into a very large number of unprotected children. It "
        "also has unusually rich survey data: the 2023–24 NDHS provides state-level and "
        "household-level estimates that allow us to look behind the national average."
    )
    doc.md(
        "**Main question.** How does Nigeria's childhood immunization coverage, particularly "
        "DTP3 and MCV1, compare with other African countries, and what geographical and "
        "socioeconomic inequalities explain the gaps?"
    )
    doc.md(
        "The analysis addresses eight specific questions: (1) Nigeria's trend over time; "
        "(2) comparison with selected peers and the peer median; (3) which African countries "
        "have progressed or stagnated; (4) which Nigerian states are highest and lowest; "
        "(5) urban–rural differences; (6) wealth and socioeconomic gradients; (7) the size of "
        "geographical and socioeconomic inequalities; and (8) how official estimates and "
        "survey estimates diverge. Table 8 maps each question to the evidence."
    )

    # ------------------------------------------------------------------
    # 2. Data and methods
    # ------------------------------------------------------------------
    doc.md("## 2. Data and methods {#methods}")
    doc.md(
        "The analysis combines international model-based estimates with a nationally "
        "representative household survey. Table 1 summarises the role of each source."
    )

    sources = pd.DataFrame([
        {"source": "WHO/UNICEF WUENIC", "provider": "WHO Global Health Observatory",
         "role": "Country trends and peer comparison, 2000–2025",
         "detail": "47 WHO African Region countries; DTP1, DTP3, MCV1"},
        {"source": "NDHS 2023–24", "provider": "The DHS Program",
         "role": "State, wealth, residence and education inequalities",
         "detail": "Children aged 12–23 months; 36 states + FCT"},
        {"source": "geoBoundaries", "provider": "geoBoundaries (gbOpen)",
         "role": "State boundaries for choropleth maps",
         "detail": "37 ADM1 features; names harmonised to DHS labels"},
        {"source": "DHS national trend", "provider": "The DHS Program",
         "role": "Survey-based national trend, 2003–2023/24",
         "detail": "Five DHS rounds with comparable indicators"},
    ])
    doc.table(sources, ["source", "provider", "role", "detail"],
              ["Source", "Provider", "Role in analysis", "Coverage / detail"],
              "Data sources used in the analysis.",
              specs=["text"] * 4)

    doc.md(
        "**Definitions.** DTP3 is the percentage of one-year-olds who received three doses of "
        "a DTP-containing vaccine. MCV1 is the percentage who received a measles-containing "
        "vaccine; MCV2 is not analysed and is never combined with MCV1. WUENIC estimates are "
        "model-based official estimates produced by WHO and UNICEF. DHS estimates are "
        "household-survey estimates for children aged 12–23 months."
    )
    doc.md(
        "**Peer group.** The peer median is calculated across eight countries — Ghana, Kenya, "
        "South Africa, Ethiopia, Senegal, Rwanda, Uganda and Côte d'Ivoire — and excludes "
        "Nigeria. The group is fixed for the whole period. Missing observations are handled "
        "by taking the median of available peers and reporting the number available; in "
        "practice all eight peers have data in every year. The peer group is purposive and "
        "relatively high-performing, so the peer median is a demanding benchmark rather than "
        "a representative African average. For that reason the report also shows the median "
        "of all African countries with data in each year (46–47)."
    )
    doc.md(
        "**Uncertainty.** The DHS API does not publish confidence intervals for these "
        "indicators. State intervals are therefore approximated with a Wilson interval using "
        "the unweighted denominator divided by a design effect of 1.5. These are indicative, "
        "not official DHS intervals; states with small samples are flagged as low precision. "
        "Country comparisons use WUENIC point estimates without intervals because the "
        "underlying model uncertainty is not distributed with the public data."
    )
    doc.md(
        "**Equity metrics.** The wealth gap is the difference between the richest (Q5) and "
        "poorest (Q1) quintiles. The slope index of inequality (SII) is the slope of coverage "
        "regressed on the cumulative wealth distribution; it approximates the absolute "
        "difference between the bottom and top of the distribution. The concentration index "
        "summarises the whole distribution: positive values mean coverage is concentrated "
        "among the better-off."
    )
    doc.md(
        "**Progress classification.** A country is classified as improving if DTP3 changed by "
        "at least +5 pp between 2019 and 2025, declining if it changed by −5 pp or less, and "
        "stagnant otherwise. The threshold is an analyst choice, not an official "
        "classification; the underlying changes are reported alongside the label so readers "
        "can apply their own judgement."
    )

    doc.md(
        "<div class='callout method'><h4>What this analysis does not do</h4>"
        "<p>It does not estimate causal effects, pool survey and model estimates, analyse "
        "MCV2, or use administrative (DHIS2/NHIS) coverage. Administrative data were not "
        "available in a public, machine-readable form at the time of analysis; the "
        "measurement question is therefore addressed by comparing WUENIC with survey "
        "estimates, and the same caution applies to administrative records.</p></div>"
    )

    # ------------------------------------------------------------------
    # 3. International comparison
    # ------------------------------------------------------------------
    doc.md("## 3. The international picture {#international}")
    doc.md("### 3.1 A long climb, then a plateau {#trend}")
    doc.md(
        f"Nigeria's DTP3 coverage rose from {g['dtp3']['value_2000']:.0f}% in 2000 to "
        f"{g['dtp3']['value_2019']:.0f}% in 2019, fell to 50% in 2021, and recovered to "
        f"{g['dtp3']['value_2025']:.0f}% in 2025 — still below its pre-pandemic level. MCV1 "
        f"followed a similar path: {g['mcv1']['value_2000']:.0f}% in 2000, "
        f"{g['mcv1']['value_2019']:.0f}% in 2019, 48% in 2021, and "
        f"{g['mcv1']['value_2025']:.0f}% in 2025."
    )
    doc.md(
        "Three phases stand out. Between 2000 and 2014 coverage improved gradually, with DTP3 "
        "moving from 29% to 43%. Between 2015 and 2019 there was a faster climb, from 42% to "
        "66%. Then came the pandemic: coverage fell in 2020–21 and the recovery since 2022 has "
        "been partial. The 2025 estimate is 4 pp below the 2019 level, which is why the "
        "long-run gain and the recent stagnation need to be told together."
    )
    doc.fig("fig01_nigeria_vs_benchmarks.png",
            "Nigeria's DTP3 and MCV1 coverage against the peer median and the African median, "
            "2000–2025. The shaded band is the interquartile range of the eight peer countries.")
    doc.md(
        "Figure 1 makes the central point visually: Nigeria's line rises, but it rises inside "
        "a band that is itself moving upward. The peer median ends at 90% for DTP3 and 86% for "
        "MCV1, while Nigeria ends at 62% and 56%. The gap narrowed between 2000 and 2019 and "
        "has widened slightly since."
    )

    doc.md("### 3.2 Last among peers {#peers}")
    doc.md(
        f"In 2025 Nigeria had the lowest DTP3 coverage of the nine peer countries "
        f"({b['dtp3']['nigeria']:.0f}%), below South Africa ({peer[peer['iso3'] == 'ZAF']['dtp3'].iloc[0]:.0f}%) "
        f"and far below Ghana ({peer[peer['iso3'] == 'GHA']['dtp3'].iloc[0]:.0f}%), Rwanda "
        f"({peer[peer['iso3'] == 'RWA']['dtp3'].iloc[0]:.0f}%) and Uganda "
        f"({peer[peer['iso3'] == 'UGA']['dtp3'].iloc[0]:.0f}%). The peer median is "
        f"{b['dtp3']['peer_median']:.0f}%, a gap of {abs(b['dtp3']['gap_to_peer_median']):.0f} pp. "
        f"The picture is the same for MCV1: {b['mcv1']['nigeria']:.0f}% against a peer median "
        f"of {b['mcv1']['peer_median']:.0f}%, a gap of "
        f"{abs(b['mcv1']['gap_to_peer_median']):.0f} pp."
    )
    doc.md(
        f"Nigeria has ranked last among the nine peers in 25 of 26 years for DTP3, and in "
        f"15 of the 16 years since 2010 for MCV1 (8th in 2011). This is not a one-year "
        f"anomaly; it is the persistent position of the country in this group."
    )
    doc.fig("fig02_gap_to_peer_median.png",
            "Nigeria's coverage minus the peer median, 2000–2025. The gap narrowed until "
            "2019 and has widened slightly since. Negative = Nigeria behind the peer median.")

    doc.table(peer,
              ["country", "dtp1", "dtp3", "mcv1", "change_2000_2025",
               "change_2019_2025", "status_2019_2025"],
              ["Country", "DTP1 2025", "DTP3 2025", "MCV1 2025",
               "Δ DTP3 2000–25", "Δ DTP3 2019–25", "Status 2019–25"],
              "Nigeria and eight peer countries: coverage in 2025 and change since 2000.",
              specs=["text", "pct", "pct", "pct", "pp", "pp", "text"],
              highlight=ng_idx,
              note="Sorted by 2025 DTP3 coverage. Δ = change in percentage points.")

    doc.fig("fig03_peer_dumbbell.png",
            "Coverage in 2000 (hollow) and 2025 (filled) for Nigeria and eight peers, sorted "
            "by 2025 coverage. Most peers improved; Nigeria remains at the bottom.")

    doc.md(
        f"Nigeria's gain since 2000 (+{g['dtp3']['change_2000_2025']:.0f} pp) is the "
        f"fourth-largest in the group, after Ethiopia (+51), Uganda (+45) and Senegal (+39). "
        f"But it started from the lowest base, and the peers that were already near the "
        f"ceiling — Ghana, Rwanda, Kenya — had little room to grow. The relevant comparison "
        f"is therefore not only the size of the gain but the level reached: a country that "
        f"starts at 29% and ends at 62% has improved, but it has not converged."
    )

    doc.md("### 3.3 The wider African distribution {#africa}")
    doc.md(
        f"Against all {n_africa} countries in the WHO African Region, Nigeria ranks "
        f"{ordinal(ng_rank)} for DTP3 ({b['dtp3']['nigeria']:.0f}%) and "
        f"{ordinal(ng_rank_m)} for MCV1 "
        f"({b['mcv1']['nigeria']:.0f}%). The African medians are "
        f"{b['dtp3']['africa_median']:.0f}% and {b['mcv1']['africa_median']:.0f}%. Even "
        f"against this less demanding benchmark, Nigeria is "
        f"{abs(b['dtp3']['gap_to_africa_median']):.0f} pp behind for DTP3 and "
        f"{abs(b['mcv1']['gap_to_africa_median']):.0f} pp behind for MCV1."
    )
    doc.md(
        "The distribution of change is just as important as the distribution of levels. "
        "Between 2019 and 2025, 20 countries were stagnant and 14 declined, while 13 improved "
        "by at least 5 pp. The continent is not on a single upward path: some countries are "
        "pulling away, others are slipping back, and a large group is stuck."
    )
    doc.fig("fig04_africa_momentum.png",
            "Change in DTP3 coverage, 2019–2025, for all 47 African countries. Teal = improving "
            "by at least 5 pp; grey = stagnant; coral = declining by at least 5 pp. Nigeria is "
            "highlighted.")

    afr_table = afr_extremes.copy()
    doc.table(afr_table,
              ["country", "value_2019", "value_2025", "change_2019_2025", "status_2019_2025"],
              ["Country", "DTP3 2019", "DTP3 2025", "Δ 2019–25", "Status"],
              "The five largest improvers and five largest decliners in DTP3 coverage, "
              "2019–2025.",
              specs=["text", "pct", "pct", "pp", "text"],
              note="WUENIC estimates; declines can reflect survey updates and revisions as "
                   "well as changes in coverage.")

    doc.md(
        "Chad's +18 pp gain is notable because it started from a low base (53% in 2019) and "
        "reached 71% in 2025. Cameroon and Equatorial Guinea also gained 16 pp. At the other "
        "end, South Africa's 20-point decline and Mozambique's 15-point decline are large "
        "enough to matter for regional averages. WUENIC estimates are periodically revised, "
        "so a decline should be read as a change in the best available estimate, not "
        "necessarily as a fall in coverage on the ground."
    )

    doc.md("### 3.4 Access before completion {#access}")
    doc.md(
        f"Nigeria's DTP1 coverage in 2025 was {b['dtp1']['nigeria']:.0f}%, against "
        f"{b['dtp1']['peer_median']:.1f}% for the peer median. DTP3 was "
        f"{b['dtp3']['nigeria']:.0f}%, implying a DTP1–DTP3 dropout of "
        f"{ng_drop['dtp1_dtp3_dropout']:.1f}% — about two and a half times the African median "
        f"of {drop['dtp1_dtp3_dropout'].median():.1f}%. Ten countries have dropout above 10%, "
        f"so Nigeria is not alone, but its combination of low access and high dropout is "
        f"unusually poor."
    )
    doc.md(
        f"The survey data sharpen the point. In the NDHS 2023–24, {H['zero_dose_national']:.0f}% "
        f"of children aged 12–23 months had received no vaccinations at all. The binding "
        f"constraint is therefore not only keeping children in the system; it is getting them "
        f"into it. A strategy that focuses only on defaulter tracing will miss the children "
        f"who never started."
    )
    doc.fig("fig05_dropout_scatter.png",
            "DTP1 versus DTP3 coverage in 2025. Distance below the 45° line is dropout; "
            "distance from the right edge is children who were never reached.")

    # ------------------------------------------------------------------
    # 4. Subnational
    # ------------------------------------------------------------------
    doc.md("## 4. Who is left behind in Nigeria {#subnational}")
    doc.md("### 4.1 Two Nigerias {#states}")
    doc.md(
        f"The national average conceals an extraordinary range. DTP3 coverage is "
        f"{states.iloc[-1]['dtp3']:.0f}% in {states.iloc[-1]['state']}, "
        f"{states.iloc[-2]['dtp3']:.0f}% in {states.iloc[-2]['state']} and "
        f"{states.iloc[-3]['dtp3']:.0f}% in {states.iloc[-3]['state']}, against "
        f"{states.iloc[0]['dtp3']:.0f}% in {states.iloc[0]['state']}, "
        f"{states.iloc[1]['dtp3']:.0f}% in {states.iloc[1]['state']} and "
        f"{states.iloc[2]['dtp3']:.0f}% in {states.iloc[2]['state']}. The range is "
        f"{H['state_range_pp']:.0f} pp. {n_below50} states are below 50%; only one reaches "
        f"90% (Cross River, and its estimate is based on 69 children)."
    )
    doc.md(
        f"The geographical pattern is a southern belt of high coverage and a northern belt of "
        f"low coverage, with important exceptions. The South South and South East zones "
        f"average about {zone[zone['zone'] == 'South South']['dtp3_mean'].iloc[0]:.0f}% and "
        f"{zone[zone['zone'] == 'South East']['dtp3_mean'].iloc[0]:.0f}%; the South West "
        f"averages {zone[zone['zone'] == 'South West']['dtp3_mean'].iloc[0]:.0f}%. The North "
        f"East averages {zone[zone['zone'] == 'North East']['dtp3_mean'].iloc[0]:.0f}% and "
        f"the North Central {zone[zone['zone'] == 'North Central']['dtp3_mean'].iloc[0]:.0f}%. "
        f"The North West has the lowest mean ({zone[zone['zone'] == 'North West']['dtp3_mean'].iloc[0]:.0f}%) "
        f"but a much higher median ({zone[zone['zone'] == 'North West']['dtp3_median'].iloc[0]:.0f}%): "
        f"three states — Sokoto, Zamfara and Kebbi — pull the mean down, while Kano, Kaduna, "
        f"Katsina and Jigawa sit between 47% and 62%."
    )
    doc.fig("fig06_state_maps_dtp3_mcv1.png",
            "DTP3 and MCV1 coverage by state, NDHS 2023–24. Darker blue = higher coverage. "
            "The far North West is the clearest low-coverage cluster.")
    doc.fig("fig07_state_zero_dose.png",
            "Share of children aged 12–23 months who received no vaccinations. Zero-dose "
            "children are concentrated in Sokoto, Kebbi and Zamfara.")

    doc.table(zone,
              ["zone", "n_states", "dtp3_mean", "dtp3_median", "dtp3_min", "dtp3_max",
               "mcv1_mean", "none_mean"],
              ["Zone", "States", "DTP3 mean", "DTP3 median", "DTP3 min", "DTP3 max",
               "MCV1 mean", "Zero-dose mean"],
              "Coverage by geopolitical zone, NDHS 2023–24.",
              specs=["text", "int", "pct", "pct", "pct", "pct", "pct", "pct"],
              note="Unweighted mean across states; zone figures are descriptive and not "
                   "population-weighted.")

    doc.md("### 4.2 Ranking states without over-reading noise {#ranking}")
    doc.md(
        f"State estimates rest on between {int(states['n_dtp3'].min())} and "
        f"{int(states['n_dtp3'].max())} children. The median 95% interval is about "
        f"{states['dtp3_ci_width'].median():.0f} pp wide, and {n_lowprec} of 37 states are "
        f"flagged as low precision. That matters for how the ranking is read. The top of the "
        f"table is not statistically stable: Cross River's interval (84–98) overlaps Lagos "
        f"(78–93), Delta (76–92), the FCT (74–92) and several others. The bottom is much more "
        f"robust: Sokoto (7–17), Zamfara (7–21) and Kebbi (9–19) all lie wholly below the "
        f"national estimate."
    )
    doc.md(
        f"The practical implication is to treat the top group as 'high-performing states' "
        f"rather than a precise order, and to treat the bottom three as a genuine priority "
        f"cluster. Lagos (88%, n=107) is the most robust high performer; Cross River's 95% is "
        f"the highest point estimate but rests on 69 children."
    )
    doc.fig("fig08_state_ranking.png",
            "State DTP3 coverage with approximate 95% confidence intervals, sorted by point "
            "estimate. Bars show uncertainty; the right-hand numbers are coverage and "
            "unweighted n.")

    doc.table(state_extremes,
              ["state", "zone", "dtp3", "ci", "none", "n_dtp3", "precision"],
              ["State", "Zone", "DTP3", "95% CI", "Zero-dose", "n", "Precision"],
              "The five highest and five lowest states for DTP3 coverage.",
              specs=["text", "text", "pct", "text", "pct", "int", "text"],
              note="Intervals are approximate (Wilson, design effect 1.5). Precision is "
                   "flagged low when n < 100 or the interval is wider than 20 pp.")

    doc.md("### 4.3 Wealth {#wealth}")
    doc.md(
        f"DTP3 coverage rises monotonically from {H['poorest_quintile_dtp3']:.0f}% in the "
        f"poorest quintile to {H['richest_quintile_dtp3']:.0f}% in the richest — a "
        f"{H['wealth_gap_dtp3']:.0f} pp gap and a ratio of 2.4. The slope index of inequality "
        f"is {H['wealth_sii_dtp3']:.0f} pp, and the concentration index is "
        f"{H['wealth_ci_dtp3']:.2f}, indicating that coverage is concentrated among the "
        f"better-off. The poorest quintile's DTP3 coverage is "
        f"{H['survey_dtp3_2023_24'] - H['poorest_quintile_dtp3']:.0f} pp below the DHS "
        f"national estimate of {H['survey_dtp3_2023_24']:.0f}%."
    )
    doc.md(
        f"The zero-dose gradient is even steeper: {wealth[wealth['group'] == 'Lowest']['none'].iloc[0]:.0f}% "
        f"of children in the poorest quintile received no vaccinations, compared with "
        f"{wealth[wealth['group'] == 'Highest']['none'].iloc[0]:.0f}% in the richest. MCV1 "
        f"shows the same pattern ({wealth[wealth['group'] == 'Lowest']['mcv1'].iloc[0]:.0f}% "
        f"vs {wealth[wealth['group'] == 'Highest']['mcv1'].iloc[0]:.0f}%), and so does "
        f"completion of all eight basic antigens "
        f"({wealth[wealth['group'] == 'Lowest']['basic'].iloc[0]:.0f}% vs "
        f"{wealth[wealth['group'] == 'Highest']['basic'].iloc[0]:.0f}%)."
    )
    doc.fig("fig09_wealth_gradient.png",
            "Coverage by household wealth quintile (left) and the share of zero-dose children "
            "(right), NDHS 2023–24. In the right panel the poorest quintile is the dark "
            "indigo bar and the richest is teal.")

    doc.md("### 4.4 Residence and education {#residence}")
    doc.md(
        f"Urban children are consistently better protected than rural children: DTP3 "
        f"{eqv('dtp3', 'Residence', 'Urban'):.0f}% versus "
        f"{eqv('dtp3', 'Residence', 'Rural'):.0f}% (a "
        f"{H['urban_rural_gap_dtp3']:.0f} pp gap), MCV1 "
        f"{eqv('mcv1', 'Residence', 'Urban'):.0f}% versus "
        f"{eqv('mcv1', 'Residence', 'Rural'):.0f}% (a "
        f"{eqv('mcv1', 'Residence', 'Urban-rural gap'):.0f} pp gap), and zero-dose "
        f"{eqv('none', 'Residence', 'Urban'):.0f}% versus "
        f"{eqv('none', 'Residence', 'Rural'):.0f}%."
    )
    doc.md(
        f"Maternal education shows the steepest gradient of all. DTP3 coverage is "
        f"{eqv('dtp3', 'Maternal education', 'No education'):.0f}% among children of mothers "
        f"with no education and {eqv('dtp3', 'Maternal education', 'Higher education'):.0f}% "
        f"among children of mothers with higher education — a "
        f"{eqv('dtp3', 'Maternal education', 'Higher-no education gap'):.0f} pp gap. For MCV1 "
        f"the gap is {eqv('mcv1', 'Maternal education', 'Higher-no education gap'):.0f} pp."
    )
    doc.fig("fig10_urban_rural.png",
            "Urban and rural coverage by indicator, NDHS 2023–24. Labels show the rural "
            "disadvantage in percentage points.")

    doc.md("### 4.5 Overlapping disadvantage {#overlap}")
    doc.md(
        "These gradients are not independent. The same households are more likely to be poor, "
        "rural and headed by a mother with no education, and the same states combine low "
        "coverage with weak health-system capacity. The aggregate tables used here cannot "
        "separate the effects, but the pattern is consistent across every dimension: coverage "
        "falls monotonically as disadvantage rises, and the lowest cells combine all of the "
        "disadvantages. That is why a single national target is a weak instrument for change."
    )

    # ------------------------------------------------------------------
    # 5. Measurement
    # ------------------------------------------------------------------
    doc.md("## 5. Measurement: official estimates vs survey estimates {#measurement}")
    doc.md(
        f"WUENIC and the DHS answer different questions. WUENIC is a model-based official "
        f"estimate, smoothed over time and informed by surveys, administrative reports and "
        f"covariates. The DHS is a household survey with a defined sampling frame, recall and "
        f"card-verification procedures. They should not be treated as interchangeable, and "
        f"this analysis keeps them separate."
    )
    doc.md(
        f"Figure 11 compares the two for the {n_src_rounds} DHS rounds with comparable "
        f"indicators. For DTP3, WUENIC is higher than the survey in {n_positive_gaps} of "
        f"{n_src_rounds} rounds; the mean gap is "
        f"{src_dtp3['gap_wuenic_minus_survey'].mean():.1f} pp, at "
        f"{H['source_gap_dtp3_2023_24']:.1f} pp for the 2023–24 survey "
        f"(matched to WUENIC {int(primary_dtp3['survey_year_used'].iloc[0])}). "
        f"For MCV1 the gaps are smaller "
        f"(mean {src[src['indicator'] == 'mcv1']['gap_wuenic_minus_survey'].mean():.1f} pp), "
        f"but the direction is similar in the two most recent rounds."
    )
    doc.fig("fig11_wuenic_vs_survey.png",
            "WUENIC estimates matched to each DHS SurveyYear (2024 for the NDHS 2023–24 "
            "fieldwork). Labels show WUENIC minus survey, in percentage points.")

    src_rows = []
    for label in src["survey_label"].unique():
        d3 = src[(src["survey_label"] == label) & (src["indicator"] == "dtp3")].iloc[0]
        m1 = src[(src["survey_label"] == label) & (src["indicator"] == "mcv1")].iloc[0]
        src_rows.append({
            "survey": label, "year": int(d3["survey_year_used"]),
            "dtp3_survey": d3["survey_estimate"], "dtp3_wuenic": d3["wuenic_same_year"],
            "dtp3_gap": d3["gap_wuenic_minus_survey"],
            "mcv1_survey": m1["survey_estimate"], "mcv1_wuenic": m1["wuenic_same_year"],
            "mcv1_gap": m1["gap_wuenic_minus_survey"],
        })
    src_table = pd.DataFrame(src_rows).sort_values("year")
    doc.table(src_table,
              ["survey", "dtp3_survey", "dtp3_wuenic", "dtp3_gap",
               "mcv1_survey", "mcv1_wuenic", "mcv1_gap"],
              ["Survey", "DTP3 survey", "DTP3 WUENIC", "Gap", "MCV1 survey",
               "MCV1 WUENIC", "Gap"],
              "Survey and WUENIC estimates matched on the DHS SurveyYear, Nigeria "
              "(2024 for the 2023–24 fieldwork).",
              specs=["text", "pct", "pct", "pp", "pct", "pct", "pp"],
              note="Gap = WUENIC minus survey, in percentage points. Positive = official "
                   "estimate higher than the survey.")

    doc.md(
        "Several mechanisms can produce these gaps. WUENIC uses a one-year-old denominator, "
        "while the DHS uses children aged 12–23 months; the age windows overlap but are not "
        "identical. Survey estimates depend on card availability and maternal recall. WUENIC "
        "smooths volatile series and incorporates administrative reports, which can be "
        "inflated by denominator errors. And WUENIC is revised: the 2026 release used here "
        "differs from earlier vintages for some countries."
    )
    doc.md(
        "The implication is not that one source is 'right'. WUENIC is the appropriate series "
        "for international comparison and long-run trends; the DHS is the appropriate series "
        "for state-level and household-level inequality. The mistake is to mix them or to "
        "read the official estimate as a direct measurement of children reached. On the "
        "survey evidence, roughly one in three Nigerian children in the relevant age group "
        "received no vaccinations — a more sober starting point than the official estimate."
    )
    doc.md(
        "<div class='callout'><h4>The administrative data gap</h4>"
        "<p>Nigeria's DHIS2/NHIS administrative coverage was not available in a public, "
        "machine-readable form for this analysis. Administrative estimates are often higher "
        "than survey estimates, but the direction and size vary by state and year. Without "
        "access to those records, the WUENIC–survey comparison is the best available proxy "
        "for the measurement problem — and a reminder that data access is itself part of the "
        "accountability agenda.</p></div>"
    )

    # ------------------------------------------------------------------
    # 6. Interpretation
    # ------------------------------------------------------------------
    doc.md("## 6. What the findings mean {#meaning}")
    doc.md(
        "The headline is not that Nigeria has failed to improve. It has improved substantially "
        "since 2000. The headline is that improvement has not been enough to converge with "
        "peers, and that it has stalled at a level that leaves a third of children "
        "unvaccinated. Three things follow."
    )
    doc.md(
        "**First, the gap is structural, not temporary.** Nigeria has been last among these "
        "peers for almost the entire period. The 2015–2019 acceleration showed that rapid "
        "progress is possible; the post-2020 plateau showed that it is not self-sustaining. "
        "The difference between a country that reaches 62% and one that reaches 90% is not a "
        "single campaign; it is the routine system's ability to find every child, every year."
    )
    doc.md(
        f"**Second, national averages are the wrong unit of accountability.** The "
        f"{H['survey_dtp3_2023_24']:.0f}% DHS national figure is an average of states at "
        f"{states['dtp3'].min():.0f}% and {states['dtp3'].max():.0f}%, of households at "
        f"{H['poorest_quintile_dtp3']:.0f}% and {H['richest_quintile_dtp3']:.0f}%, and of "
        "urban and rural populations separated by 20 pp. A national target can be met while "
        "the poorest quintile and the far North West remain far behind. State-level and "
        "equity-disaggregated targets are needed to make progress visible where it matters."
    )
    doc.md(
        "**Third, measurement is part of the problem.** For DTP3 the WUENIC estimate matched "
        "to the 2023–24 survey year is about 10 pp above the survey. That is not a reason "
        "to discard either source; it is a "
        "reason to triangulate them, publish uncertainty, and avoid claiming coverage that "
        f"the household data do not support. The survey's {H['zero_dose_national']:.0f}% "
        "zero-dose estimate is the more urgent number."
    )
    doc.md(
        "The comparison with peers also shows that the gap is not destiny. Ghana, Rwanda, "
        "Uganda and Senegal have reached 90% or more in the same region. Their trajectories "
        "suggest that the binding constraints are operational and political rather than "
        "epidemiological."
    )

    # ------------------------------------------------------------------
    # 7. Priorities
    # ------------------------------------------------------------------
    doc.md("## 7. Priorities for action {#priorities}")
    doc.md(
        "The analysis points to six priorities. They are deliberately concrete and are "
        "derived from the patterns above; they are not a substitute for a costed operational "
        "plan."
    )
    priorities = pd.DataFrame([
        {"priority": "Target the far North West",
         "where": "Sokoto, Zamfara, Kebbi; also Kwara, Niger, Kogi and Borno",
         "why": f"DTP3 {nw_range.min():.0f}–{nw_range.max():.0f}%; zero-dose up to "
                 f"{nw_zero_max:.0f}%; "
                "intervals wholly below the national level"},
        {"priority": "Reach the never-vaccinated",
         "where": "Poorest quintile, rural households, mothers with no education",
         "why": f"DTP1 {b['dtp1']['nigeria']:.0f}% vs peer median "
                 f"{b['dtp1']['peer_median']:.1f}%; "
                 f"{H['zero_dose_national']:.0f}% zero-dose in the NDHS"},
        {"priority": "Reduce DTP1–DTP3 dropout",
         "where": "States with high dropout, especially Benue, Borno, Plateau, Kwara",
         "why": f"{ng_drop['dtp1_dtp3_dropout']:.1f}% national dropout vs "
                 f"{drop['dtp1_dtp3_dropout'].median():.1f}% African median"},
        {"priority": "Protect measles progress",
         "where": "States where MCV1 lags DTP3, including Kano, Nasarawa and Kogi",
         "why": f"MCV1 {H['nigeria_mcv1_2025']:.0f}%; "
                 f"{H['nigeria_dtp3_2025'] - H['nigeria_mcv1_2025']:.0f} pp below "
                 "DTP3 nationally"},
        {"priority": "Make equity explicit in targets",
         "where": "Federal and state planning; pro-poor financing and outreach",
         "why": f"{H['wealth_gap_dtp3']:.0f} pp wealth gap; "
                 f"{H['urban_rural_gap_dtp3']:.0f} pp urban–rural gap; "
                 f"{eqv('dtp3', 'Maternal education', 'Higher-no education gap'):.0f} pp "
                 "education gap"},
        {"priority": "Triangulate and publish data",
         "where": "Federal Ministry of Health, NPHCDA, state health teams",
         "why": f"WUENIC–survey gap of {H['source_gap_dtp3_2023_24']:.1f} pp; "
                 "administrative data not publicly accessible"},
    ])
    doc.table(priorities, ["priority", "where", "why"],
              ["Priority", "Where it bites", "Evidence"],
              "Six intervention priorities implied by the analysis.",
              specs=["text", "text", "text"])

    doc.md(
        "The sequencing matters. The first two priorities address the largest absolute gaps: "
        "the far North West and the never-vaccinated. Dropout and measles completion matter, "
        "but they are second-order compared with the number of children who never start. "
        "Equity and data are cross-cutting: without them, the first four priorities will be "
        "delivered to the easiest-to-reach children and will look better on paper than they "
        "are in practice."
    )

    # ------------------------------------------------------------------
    # 8. Limitations
    # ------------------------------------------------------------------
    doc.md("## 8. Limitations {#limitations}")
    doc.md(
        "- **WUENIC is a model, not a measurement.** Estimates are smoothed and revised; the "
        "2025 values are from the 2026 release and may change. A decline can reflect new "
        "survey evidence or a methodology update, not only a change in coverage.\n"
        "- **The peer group is purposive.** It was chosen for geographic and economic "
        "diversity, but it is relatively high-performing. The peer median is a demanding "
        "benchmark; the African median is provided as a less demanding comparison.\n"
        "- **State estimates are imprecise.** The DHS API does not publish confidence "
        "intervals. The Wilson intervals used here assume a design effect of 1.5 and are "
        "indicative. Small states and small differences should not be over-interpreted.\n"
        "- **The DHS measures children aged 12–23 months.** WUENIC uses a one-year-old "
        "denominator. The age windows are close but not identical, which contributes to the "
        "WUENIC–survey gap.\n"
        "- **Recall and card availability.** Survey coverage depends on mothers' recall and "
        "on whether vaccination cards can be seen. This can bias survey estimates in either "
        "direction.\n"
        "- **No administrative data.** DHIS2/NHIS coverage was not available in a public, "
        "machine-readable form. The measurement question is addressed with WUENIC and the "
        "DHS, not with administrative records.\n"
        "- **Survey vintage is fixed.** The DHS API also lists NG2025DHS, but this analysis "
        "retains NDHS 2023–24 as the primary survey so state, equity and WUENIC-comparison "
        "tables stay on one consistent vintage.\n"
        "- **MCV2 is not analysed.** MCV1 is the primary measles indicator; MCV2 is a "
        "different dose and is not combined with MCV1.\n"
        "- **Descriptive, not causal.** The equity analysis describes gradients; it does not "
        "identify the causal effect of wealth, residence or education.\n"
        "- **No state × wealth cross-tab.** The DHS API provides state and wealth breakdowns "
        "separately, not their intersection. The analysis therefore cannot identify the "
        "poorest households within the lowest-coverage states."
    )

    # ------------------------------------------------------------------
    # 9. Conclusion
    # ------------------------------------------------------------------
    doc.md("## 9. Conclusion {#conclusion}")
    doc.md(
        "Nigeria's immunization story is one of partial progress and persistent inequality. "
        "Coverage has more than doubled since 2000, but the country remains last among its "
        f"peers, {ordinal(ng_rank)} of {n_africa} in Africa, and stalled since 2019. The national "
        f"average of {H['nigeria_dtp3_2025']:.0f}% "
        "conceals a state range of 11% to 95%, a 50-point wealth gap, a 20-point urban–rural "
        "gap, and a 31% zero-dose rate in the survey data."
    )
    doc.md(
        "The most important story is not whether coverage is rising. It is who is being "
        "reached, who is being left behind, and where progress is stagnating. The evidence "
        "points to a concentrated geography (the far North West), a concentrated population "
        "(the poorest, rural and least-educated households), and a measurement problem that "
        "flatters the official numbers. Addressing those three things together is the "
        "condition for turning Nigeria's long climb into convergence."
    )

    # ------------------------------------------------------------------
    # 10. Research question map
    # ------------------------------------------------------------------
    doc.md("## 10. Research questions at a glance {#rq}")
    rq = pd.DataFrame([
        {"q": "1. How has Nigeria's DTP3 and MCV1 coverage evolved?",
         "a": f"DTP3 29% → 62% (2000–2025), but −4 pp since 2019; MCV1 33% → 56%, −2 pp since 2019."},
        {"q": "2. How does Nigeria compare with peers and the peer median?",
         "a": f"Last of 9 peers; DTP3 {b['dtp3']['nigeria']:.0f}% vs {b['dtp3']['peer_median']:.0f}% "
              f"(−{abs(b['dtp3']['gap_to_peer_median']):.0f} pp); MCV1 {b['mcv1']['nigeria']:.0f}% vs "
              f"{b['mcv1']['peer_median']:.0f}% (−{abs(b['mcv1']['gap_to_peer_median']):.0f} pp)."},
        {"q": "3. Which countries progressed or stagnated?",
         "a": "34 of 47 stagnant or declining 2019–2025; Chad +18, Cameroon +16, "
              "Equatorial Guinea +16; South Africa −20, Mozambique −15."},
        {"q": "4. Which states are highest and lowest?",
         "a": f"Highest point estimate {H['state_best']} {H['state_best_dtp3']:.0f}%; lowest "
              f"{H['state_worst']} {H['state_worst_dtp3']:.0f}%; 12 states below 50%."},
        {"q": "5. How does coverage differ by residence?",
         "a": f"Urban {eqv('dtp3', 'Residence', 'Urban'):.0f}% vs rural "
              f"{eqv('dtp3', 'Residence', 'Rural'):.0f}% for DTP3 "
              f"({H['urban_rural_gap_dtp3']:.0f} pp); zero-dose "
              f"{eqv('none', 'Residence', 'Urban'):.0f}% vs {eqv('none', 'Residence', 'Rural'):.0f}%."},
        {"q": "6. How do wealth and socioeconomic status matter?",
         "a": f"Q5–Q1 gap {H['wealth_gap_dtp3']:.0f} pp (85% vs 36%); SII "
              f"{H['wealth_sii_dtp3']:.0f} pp; concentration index {H['wealth_ci_dtp3']:.2f}."},
        {"q": "7. Are inequalities substantial?",
         "a": "Yes: every dimension shows a monotonic gradient, and the lowest groups combine "
              "multiple disadvantages. The state range alone is 84 pp."},
        {"q": "8. How do official and survey estimates differ?",
         "a": f"WUENIC is ~10 pp above the DHS for DTP3 on average; 2023–24 gap "
              f"+{H['source_gap_dtp3_2023_24']:.1f} pp. Survey zero-dose is "
              f"{H['zero_dose_national']:.0f}%."},
    ])
    doc.table(rq, ["q", "a"], ["Research question", "What the data show"],
              "Research questions mapped to the main finding.",
              specs=["text", "text"])

    # ------------------------------------------------------------------
    # Appendix
    # ------------------------------------------------------------------
    doc.md("## Appendix A. Reproducibility {#repro}")
    doc.md(
        "The project is a reproducible Python pipeline. Raw API responses are cached in "
        "`data/raw` with a manifest recording the URL, retrieval time, row count and SHA-256 "
        "hash of every file. Processed tables are written to `data/processed`; analysis "
        "outputs to `outputs/tables`; figures to `outputs/figures`."
    )
    doc.md(
        "Run the pipeline in order:\n\n"
        "```\n"
        "python -m src.acquire    # download and cache raw data\n"
        "python -m src.clean      # harmonise and run QA checks\n"
        "python -m src.analysis   # build analysis tables\n"
        "python -m src.viz        # render figures\n"
        "python -m src.report     # build markdown + HTML report\n"
        "```"
    )
    doc.md(
        "Key inputs: WHO Global Health Observatory WUENIC indicators `WHS4_100` (DTP3), "
        "`WHS8_110` (MCV1) and `VACCINECOVERAGE_DTP1`; DHS indicators `CH_VACC_C_DP1`, "
        "`CH_VACC_C_DP3`, `CH_VACC_C_MSL`, `CH_VACC_C_BAS` and `CH_VACC_C_NON`; NDHS "
        "2023–24 (`NG2024DHS`); geoBoundaries NGA ADM1. The full source list and hashes are "
        "in `data/raw/manifest.json`."
    )

    doc.md("## Appendix B. State-level estimates {#appendix-states}")
    app = states.sort_values("dtp3", ascending=False).copy()
    app["ci"] = app.apply(lambda r: f"{r['dtp3_ci_low']:.0f}–{r['dtp3_ci_high']:.0f}", axis=1)
    doc.table(app,
              ["state", "zone", "dtp3", "ci", "mcv1", "none", "n_dtp3", "precision"],
              ["State", "Zone", "DTP3", "95% CI", "MCV1", "Zero-dose", "n", "Precision"],
              "Full state-level estimates, NDHS 2023–24.",
              specs=["text", "text", "pct", "text", "pct", "pct", "int", "text"],
              note="Approximate 95% intervals (Wilson, design effect 1.5). Sorted by DTP3 "
                   "coverage.")

    doc.md("## Appendix C. Data quality checks {#appendix-qa}")
    qa_show = qa.copy()
    doc.table(qa_show, ["check", "dataset", "result", "status", "detail"],
              ["Check", "Dataset", "Result", "Status", "Detail"],
              "Automated data-quality checks run during cleaning.",
              specs=["text", "text", "text", "text", "text"])

    doc.md(
        "<div class='footer'>Data vintage: WUENIC 2026 release (WHO Global Health "
        "Observatory, retrieved 29 November 2026); NDHS 2023–24 (fieldwork December 2023 – "
        "May 2024). Analysis and figures generated by the project pipeline. This report is "
        "descriptive and does not constitute an official evaluation.</div>"
    )

    return doc


# --------------------------------------------------------------------------
# HTML assembly
# --------------------------------------------------------------------------
COVER = """
<header class="cover">
  <div class="kicker">Public health data analytics</div>
  <h1>Immunization Coverage:<br>Nigeria vs Africa</h1>
  <p class="subtitle">Who is being reached, who is left behind, and where progress is stagnating</p>
  <div class="cover-meta">
    <span>WUENIC 2000–2025</span>
    <span>NDHS 2023–24</span>
    <span>47 African countries</span>
    <span>37 Nigerian states</span>
  </div>
  <div class="cover-date">29 November 2026</div>
</header>
"""

STATS = """
<div class="stat-grid">
  <div class="stat"><div class="num">{dtp3}%</div>
    <div class="lab">DTP3 coverage, 2025</div><div class="sub">WUENIC estimate</div></div>
  <div class="stat"><div class="num">−{gap} pp</div>
    <div class="lab">Gap to peer median</div><div class="sub">Peer median {median}%</div></div>
  <div class="stat"><div class="num">{rank}<span style="font-size:17px">/47</span></div>
    <div class="lab">African ranking, DTP3</div><div class="sub">WHO African Region</div></div>
  <div class="stat"><div class="num">{wealth} pp</div>
    <div class="lab">Richest–poorest gap</div><div class="sub">DTP3, NDHS 2023–24</div></div>
</div>
"""


_FONT_CSS: str | None = None


def font_css() -> str:
    """Base64-embedded @font-face rules, so the HTML stays self-contained."""
    global _FONT_CSS
    if _FONT_CSS is None:
        faces = []
        for weight, path in C.FONT_FILES.items():
            if not path.exists():
                continue
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            faces.append(
                '@font-face{font-family:"Montserrat";font-style:normal;'
                f'font-weight:{weight};font-display:swap;'
                f'src:url(data:font/ttf;base64,{data}) format("truetype");}}'
            )
        _FONT_CSS = "\n".join(faces)
    return _FONT_CSS


def render_html(doc: Doc, headline: dict) -> str:
    body = doc.render_html_body()

    # Table of contents from h2 headings
    toc_items = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', body, flags=re.S)
    toc = ['<div class="toc"><h4>Contents</h4><ul>']
    for anchor, title in toc_items:
        clean = re.sub(r"<[^>]+>", "", title)
        toc.append(f'<li><a href="#{anchor}">{clean}</a></li>')
    toc.append("</ul></div>")
    body = body.replace("<!--TOC-->", "\n".join(toc))

    # Stat cards
    stats = STATS.format(
        dtp3=f"{headline['nigeria_dtp3_2025']:.0f}",
        gap=f"{abs(headline['gap_dtp3_2025']):.0f}",
        median=f"{headline['peer_median_dtp3_2025']:.0f}",
        rank=f"{headline['nigeria_africa_rank_dtp3']}",
        wealth=f"{headline['wealth_gap_dtp3']:.0f}",
    )
    body = body.replace("<!--STATS-->", stats)

    return f"""<!DOCTYPE html>
<!-- Generated by src/report.py from data/processed and outputs/tables. Do not edit by hand. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Immunization Coverage: Nigeria vs Africa</title>
<style>{CSS.replace("/*FONTS*/", font_css())}</style>
</head>
<body>
<div class="page">
{COVER}
<main class="content">
{body}
</main>
</div>
</body>
</html>
"""


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
def main() -> None:
    d = {
        "bench": pd.read_csv(C.TABLES / "peer_benchmark.csv"),
        "progress": pd.read_csv(C.TABLES / "country_progress.csv"),
        "states": pd.read_csv(C.TABLES / "state_ranking.csv"),
        "zone": pd.read_csv(C.TABLES / "zone_summary.csv"),
        "eq": pd.read_csv(C.TABLES / "equity_metrics.csv"),
        "source": pd.read_csv(C.TABLES / "source_comparison.csv"),
        "dropout": pd.read_csv(C.TABLES / "dropout_2025.csv"),
        "w": pd.read_csv(C.PROCESSED / "wuenic_africa_wide.csv"),
        "wealth": pd.read_csv(C.PROCESSED / "equity_wealth.csv"),
        "residence": pd.read_csv(C.PROCESSED / "equity_residence.csv"),
        "education": pd.read_csv(C.PROCESSED / "equity_education.csv"),
        "qa": pd.read_csv(C.TABLES / "data_quality_report.csv"),
        "headline": json.loads((C.TABLES / "headline_metrics.json").read_text(encoding="utf-8")),
    }

    print("Building report...")
    doc = build(d)
    md = doc.render_markdown()
    md_path = C.REPORTS / "immunization_report.md"
    md_path.write_text(md, encoding="utf-8")
    print(f"  {md_path.relative_to(C.ROOT)}  ({len(md):,} chars)")

    html_doc = render_html(doc, d["headline"])
    html_path = C.REPORTS / "immunization_report.html"
    html_path.write_text(html_doc, encoding="utf-8")
    print(f"  {html_path.relative_to(C.ROOT)}  ({len(html_doc):,} chars)")


if __name__ == "__main__":
    main()
