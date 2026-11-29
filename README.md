# Immunization Coverage — Nigeria vs Africa

**Full analytical report: who is being reached, who is left behind, and where progress is stagnating**

Public Health Data Analytics · 29 November 2026  
WUENIC 2000–2025 · NDHS 2023–24 · 47 African countries · 37 Nigerian states · 11 charts

This README is the project's full report. It states the main question, aim and objectives, the data and methods, the findings with all figures and tables, the implications and priorities, and the reproducibility steps. A self-contained HTML version is also published on GitHub Pages from the `gh-pages` branch.

> **Open the dashboard:** [Immunization Coverage — Nigeria vs Africa on GitHub Pages](https://abdulbasit-ogunrinu.github.io/Immunization-Coverage---Nigeria-vs-Africa/reports/immunization_report.html). The HTML file keeps its original name and is served from the repository's `gh-pages` branch.

## About this project

This repository is a reproducible public-health data analysis of routine immunization coverage in Nigeria, benchmarked against the rest of Africa. It brings together WHO/UNICEF WUENIC estimates (2000–2025), the Nigerian DHS survey programme (including NDHS 2023–24 state, wealth, residence and education breakdowns), and Nigerian state boundaries.

- **Question:** who is being reached, who is left behind, and where has progress stagnated?
- **Scope:** 47 African countries, 9 comparison peers, 37 Nigerian states plus the FCT, 5 survey rounds, 11 charts and 10 tables.
- **Outputs:** the full standalone report in this README, a self-contained HTML dashboard, and every table and figure used to build them.
- **Reproducibility:** cached raw inputs with a SHA-256 manifest, explicit quality-assurance checks, and a one-command pipeline (`python -m src.run_all`).

---

## Contents

1. [Executive summary](#1-executive-summary)
2. [Project aim, objectives and research questions](#2-project-aim-objectives-and-research-questions)
3. [Data and methods](#3-data-and-methods)
4. [Findings](#4-findings)
5. [What the findings mean](#5-what-the-findings-mean)
6. [Priorities for action](#6-priorities-for-action)
7. [Limitations](#7-limitations)
8. [Conclusion](#8-conclusion)
9. [Research questions at a glance](#9-research-questions-at-a-glance)
10. [Visual identity](#10-visual-identity)
11. [Reproducibility and project structure](#11-reproducibility-and-project-structure)
12. [Appendices](#appendices)

---

## 1. Executive summary

Nigeria has more than doubled its DTP3 coverage since 2000. Yet in 2025 it is last among nine peer countries, 44th of 47 African countries, and the national average of 62% hides a state range from 11% to 95%. Progress has stalled since 2019, and the children who remain unreached are concentrated in the far North West, in poor and rural households, and among mothers with no education.

| Headline finding | Value |
| :--- | :--- |
| Nigeria DTP3 / MCV1, 2025 (WUENIC) | 62% / 56% |
| Gap to peer median | −28 pp DTP3, −30 pp MCV1 |
| Rank | 9th of 9 peers; 44th of 47 African countries (DTP3) |
| Change since 2019 | −4 pp DTP3, −2 pp MCV1 — classified *Stagnant* |
| State DTP3 range (NDHS 2023–24) | 11% (Sokoto) to 95% (Cross River) |
| Richest–poorest DTP3 gap | 50 pp (85% vs 36%) |
| Urban–rural DTP3 gap | 20 pp |
| Zero-dose children (no vaccinations) | 31% nationally; over 80% in Sokoto |
| WUENIC minus DHS, DTP3, 2023–24 | +9.6 pp |

**Catching up, but not enough.** DTP3 coverage rose from 29% in 2000 to 62% in 2025 (+33 percentage points), and measles (MCV1) from 33% to 56% (+23 pp). But since 2019, DTP3 has fallen by 4 pp and MCV1 by 2 pp.

**Last among peers.** In 2025 Nigeria's DTP3 coverage (62%) was 28 pp below the median of eight African peers (90%). MCV1 (56%) was 30 pp below the peer median (86%). Nigeria ranks 9th of 9 peers on both indicators and 44th of 47 African countries for DTP3.

**A stalled continent.** Using a ±5 pp threshold, 34 of 47 African countries were stagnant (20) or declining (14) between 2019 and 2025. Nigeria is stagnant at a much lower level than most: Chad (+18 pp), Cameroon (+16) and Equatorial Guinea (+16) made the largest gains; South Africa (−20) and Mozambique (−15) recorded the largest declines.

**A state divide.** DTP3 coverage ranges from 11% in Sokoto to 95% in Cross River — an 84-point gap. 12 states are below 50%, and three far-north-western states (Sokoto, Zamfara, Kebbi) are below 15%. In Sokoto, 84% of children received no vaccinations at all.

**Inequality is systematic.** DTP3 coverage is 85% in the richest wealth quintile and 36% in the poorest — a 50 pp gap (ratio 2.4; concentration index 0.18). Urban coverage is 65% versus 46% rural (20 pp), and children of mothers with no education are 55 pp behind those of mothers with higher education.

**Measurement matters.** WUENIC estimates sit about 10 pp above DHS survey estimates for DTP3 on average (NDHS 2023–24 vs WUENIC 2024: 53% survey vs 63% WUENIC). The survey also shows that 31% of children received no vaccinations. Relying on official estimates alone would overstate how many children are actually protected.

> **How to read this report.** **Two data systems, kept separate.** WUENIC is used for country comparisons and time trends; the DHS is used for state-level and household inequalities. The two are never pooled into a single series. **Coverage** means the percentage of children in the relevant age group who received the dose; **gap** means percentage points (pp). **Zero-dose** means a child who received no vaccinations at all.

---

## 2. Project aim, objectives and research questions

### Aim

To assess how Nigeria's childhood immunization coverage compares with other African countries, and to identify and quantify the geographical and socioeconomic inequalities that explain the gaps, so that the evidence can guide targeted, equitable and measurable action.

### Objectives

1. **Describe the national trend.** Measure Nigeria's DTP3 and MCV1 coverage from 2000 to 2025 and classify recent progress (improving, stagnant or declining).
2. **Benchmark against peers and the continent.** Compare Nigeria with eight selected African peers, the peer median and all 47 WHO African Region countries.
3. **Map momentum across Africa.** Identify which African countries improved, stagnated or declined between 2019 and 2025.
4. **Locate the gaps within Nigeria.** Rank the 37 states and the six geopolitical zones by DTP3, MCV1 and zero-dose coverage, and identify the lowest-coverage cluster.
5. **Quantify socioeconomic inequality.** Measure urban–rural, wealth-quintile and maternal-education gradients, including the slope index and concentration index.
6. **Test the measurement question.** Compare WUENIC official estimates with DHS survey estimates for the same years and discuss the implications for accountability.

### Main question

> **How does Nigeria's childhood immunization coverage, particularly DTP3 and MCV1, compare with other African countries, and what geographical and socioeconomic inequalities explain the gaps?**

Routine immunization is one of the best-value interventions in public health, and DTP3 and the first measles dose (MCV1) are standard tracers of how well a routine system is working. DTP3 measures completion of the primary series; MCV1 measures whether a child is protected against measles, a disease that remains a major cause of child mortality in Nigeria. Together they tell us whether children are being reached at all and whether they stay in the system.

Nigeria is the test case. It has one of the largest birth cohorts in Africa, so a coverage shortfall translates into a very large number of unprotected children. It also has unusually rich survey data: the 2023–24 NDHS provides state-level and household-level estimates that allow us to look behind the national average.

### Eight specific research questions

1. How has Nigeria's DTP3 and MCV1 coverage evolved over time?
2. How does Nigeria compare with selected peers and the peer median?
3. Which African countries have progressed or stagnated since 2019?
4. Which Nigerian states are highest and lowest, and how do zones compare?
5. How does coverage differ between urban and rural children?
6. How do wealth and socioeconomic status shape coverage?
7. Are the resulting geographical and socioeconomic inequalities substantial?
8. How do official (WUENIC) and survey (DHS) estimates diverge?

Section [9](#9-research-questions-at-a-glance) maps each question to the evidence; Section [4](#4-findings) presents the analysis.

---

## 3. Data and methods

The analysis combines international model-based estimates with a nationally representative household survey. Table 1 summarises the role of each source.

| Source | Provider | Role in analysis | Coverage / detail |
| :--- | :--- | :--- | :--- |
| WHO/UNICEF WUENIC | WHO Global Health Observatory | Country trends and peer comparison, 2000–2025 | 47 WHO African Region countries; DTP1, DTP3, MCV1 |
| NDHS 2023–24 | The DHS Program | State, wealth, residence and education inequalities | Children aged 12–23 months; 36 states + FCT |
| geoBoundaries | geoBoundaries (gbOpen) | State boundaries for choropleth maps | 37 ADM1 features; names harmonised to DHS labels |
| DHS national trend | The DHS Program | Survey-based national trend, 2003–2023/24 | Five DHS rounds with comparable indicators |

**Table 1.** Data sources used in the analysis.

**Definitions.** DTP3 is the percentage of one-year-olds who received three doses of a DTP-containing vaccine. MCV1 is the percentage who received a measles-containing vaccine; MCV2 is not analysed and is never combined with MCV1. WUENIC estimates are model-based official estimates produced by WHO and UNICEF. DHS estimates are household-survey estimates for children aged 12–23 months.

**Peer group.** The peer median is calculated across eight countries — Ghana, Kenya, South Africa, Ethiopia, Senegal, Rwanda, Uganda and Côte d'Ivoire — and excludes Nigeria. The group is fixed for the whole period and is purposive and relatively high-performing, so the peer median is a demanding benchmark rather than a representative African average. For that reason the report also shows the median of all African countries with data in each year (46–47). Missing observations are handled by taking the median of available peers and reporting the number available; in practice all eight peers have data in every year.

**Uncertainty.** The DHS API does not publish confidence intervals for these indicators. State intervals are therefore approximated with a Wilson interval using the unweighted denominator divided by a design effect of 1.5. These are indicative, not official DHS intervals; states with small samples are flagged as low precision. Country comparisons use WUENIC point estimates without intervals because the underlying model uncertainty is not distributed with the public data.

**Equity metrics.** The wealth gap is the difference between the richest (Q5) and poorest (Q1) quintiles. The slope index of inequality (SII) is the slope of coverage regressed on the cumulative wealth distribution; it approximates the absolute difference between the bottom and top of the distribution. The concentration index summarises the whole distribution: positive values mean coverage is concentrated among the better-off.

**Progress classification.** A country is classified as improving if DTP3 changed by at least +5 pp between 2019 and 2025, declining if it changed by −5 pp or less, and stagnant otherwise. The threshold is an analyst choice, not an official classification; the underlying changes are reported alongside the label so readers can apply their own judgement.

> **What this analysis does not do.** It does not estimate causal effects, pool survey and model estimates, analyse MCV2, or use administrative (DHIS2/NHIS) coverage. Administrative data were not available in a public, machine-readable form at the time of analysis; the measurement question is therefore addressed by comparing WUENIC with survey estimates, and the same caution applies to administrative records.

---

## 4. Findings

### 4.1 A long climb, then a plateau

Nigeria's DTP3 coverage rose from 29% in 2000 to 66% in 2019, fell to 50% in 2021, and recovered to 62% in 2025 — still below its pre-pandemic level. MCV1 followed a similar path: 33% in 2000, 58% in 2019, 48% in 2021, and 56% in 2025.

Three phases stand out. Between 2000 and 2014 coverage improved gradually, with DTP3 moving from 29% to 43%. Between 2015 and 2019 there was a faster climb, from 42% to 66%. Then came the pandemic: coverage fell in 2020–21 and the recovery since 2022 has been partial. The 2025 estimate is 4 pp below the 2019 level, which is why the long-run gain and the recent stagnation need to be told together.

![Figure 1 — Nigeria's DTP3 and MCV1 coverage against the peer and African medians, 2000–2025](outputs/figures/fig01_nigeria_vs_benchmarks.png)

**Figure 1.** Nigeria's DTP3 and MCV1 coverage against the peer median and the African median, 2000–2025. The shaded band is the interquartile range of the eight peer countries. Nigeria's line rises, but it rises inside a band that is itself moving upward. The peer median ends at 90% for DTP3 and 86% for MCV1, while Nigeria ends at 62% and 56%. The gap narrowed between 2000 and 2019 and has widened slightly since.

### 4.2 Last among peers

In 2025 Nigeria had the lowest DTP3 coverage of the nine peer countries (62%), below South Africa (65%) and far below Ghana (99%), Rwanda (95%) and Uganda (97%). The peer median is 90%, a gap of 28 pp. The picture is the same for MCV1: 56% against a peer median of 86%, a gap of 30 pp. Nigeria has ranked last among the nine peers in 25 of 26 years for DTP3, and in 15 of the 16 years since 2010 for MCV1 (8th in 2011). This is not a one-year anomaly; it is the persistent position of the country in this group.

![Figure 2 — Nigeria's gap to the peer median, 2000–2025](outputs/figures/fig02_gap_to_peer_median.png)

**Figure 2.** Nigeria's coverage minus the peer median, 2000–2025. Negative = Nigeria behind the peer median. The gap narrowed until 2019 and has widened slightly since.

| Country | DTP1 2025 | DTP3 2025 | MCV1 2025 | Δ DTP3 2000–25 | Δ DTP3 2019–25 | Status 2019–25 |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| Ghana | 99% | 99% | 93% | +11 | +2 | Stagnant |
| Uganda | 98% | 97% | 92% | +45 | +4 | Stagnant |
| Rwanda | 98% | 95% | 93% | +5 | -3 | Stagnant |
| Senegal | 94% | 91% | 92% | +39 | +0 | Stagnant |
| Kenya | 91% | 88% | 80% | +6 | -5 | Declining |
| Ethiopia | 84% | 81% | 77% | +51 | +11 | Improving |
| Côte d'Ivoire | 84% | 70% | 58% | +5 | -9 | Declining |
| South Africa | 67% | 65% | 66% | -8 | -20 | Declining |
| **Nigeria** | **70%** | **62%** | **56%** | **+33** | **-4** | **Stagnant** |

**Table 2.** Nigeria and eight peer countries: coverage in 2025 and change since 2000. Sorted by 2025 DTP3 coverage. Δ = change in percentage points.

![Figure 3 — Coverage in 2000 and 2025 for Nigeria and eight peers](outputs/figures/fig03_peer_dumbbell.png)

**Figure 3.** Coverage in 2000 (hollow) and 2025 (filled) for Nigeria and eight peers, sorted by 2025 coverage. Most peers improved; Nigeria remains at the bottom.

Nigeria's gain since 2000 (+33 pp) is the fourth-largest in the group, after Ethiopia (+51), Uganda (+45) and Senegal (+39). But it started from the lowest base, and the peers that were already near the ceiling — Ghana, Rwanda, Kenya — had little room to grow. The relevant comparison is therefore not only the size of the gain but the level reached: a country that starts at 29% and ends at 62% has improved, but it has not converged.

### 4.3 The wider African distribution

Against all 47 countries in the WHO African Region, Nigeria ranks 44th for DTP3 (62%) and 42nd for MCV1 (56%). The African medians are 84% and 82%. Even against this less demanding benchmark, Nigeria is 22 pp behind for DTP3 and 26 pp behind for MCV1.

The distribution of change is just as important as the distribution of levels. Between 2019 and 2025, 20 countries were stagnant and 14 declined, while 13 improved by at least 5 pp. The continent is not on a single upward path: some countries are pulling away, others are slipping back, and a large group is stuck.

![Figure 4 — Change in DTP3 coverage, 2019–2025, for all 47 African countries](outputs/figures/fig04_africa_momentum.png)

**Figure 4.** Change in DTP3 coverage, 2019–2025, for all 47 African countries. Teal = improving by at least 5 pp; grey = stagnant; coral = declining by at least 5 pp. Nigeria is highlighted.

| Country | DTP3 2019 | DTP3 2025 | Δ 2019–25 | Status |
| :--- | ---: | ---: | ---: | :--- |
| Chad | 53% | 71% | +18 | Improving |
| Cameroon | 67% | 83% | +16 | Improving |
| Equatorial Guinea | 62% | 78% | +16 | Improving |
| Guinea | 53% | 65% | +12 | Improving |
| Liberia | 71% | 83% | +12 | Improving |
| South Africa | 85% | 65% | -20 | Declining |
| Mozambique | 85% | 70% | -15 | Declining |
| Angola | 61% | 52% | -9 | Declining |
| Côte d'Ivoire | 79% | 70% | -9 | Declining |
| DR Congo | 73% | 65% | -8 | Declining |

**Table 3.** The five largest improvers and five largest decliners in DTP3 coverage, 2019–2025. WUENIC estimates; declines can reflect survey updates and revisions as well as changes in coverage.

Chad's +18 pp gain is notable because it started from a low base (53% in 2019) and reached 71% in 2025. Cameroon and Equatorial Guinea also gained 16 pp. At the other end, South Africa's 20-point decline and Mozambique's 15-point decline are large enough to matter for regional averages. WUENIC estimates are periodically revised, so a decline should be read as a change in the best available estimate, not necessarily as a fall in coverage on the ground.

### 4.4 Access before completion

Nigeria's DTP1 coverage in 2025 was 70%, against 92% for the peer median. DTP3 was 62%, implying a DTP1–DTP3 dropout of 11.4% — about two and a half times the African median of 4.6%. Ten countries have dropout above 10%, so Nigeria is not alone, but its combination of low access and high dropout is unusually poor.

The survey data sharpen the point. In the NDHS 2023–24, 31% of children aged 12–23 months had received no vaccinations at all. The binding constraint is therefore not only keeping children in the system; it is getting them into it. A strategy that focuses only on defaulter tracing will miss the children who never started.

![Figure 5 — DTP1 versus DTP3 coverage in 2025](outputs/figures/fig05_dropout_scatter.png)

**Figure 5.** DTP1 versus DTP3 coverage in 2025. Distance below the 45° line is dropout; distance from the right edge is children who were never reached.

### 4.5 Two Nigerias: the state and zone divide

The national average conceals an extraordinary range. DTP3 coverage is 11% in Sokoto, 13% in Zamfara and 13% in Kebbi, against 95% in Cross River, 88% in Lagos and 86% in Delta. The range is 84 pp. 12 states are below 50%; only one reaches 90% (Cross River, and its estimate is based on 69 children).

The geographical pattern is a southern belt of high coverage and a northern belt of low coverage, with important exceptions. The South South and South East zones average about 80% and 80%; the South West averages 70%. The North East averages 53% and the North Central 50%. The North West has the lowest mean (35%) but a much higher median (48%): three states — Sokoto, Zamfara and Kebbi — pull the mean down, while Kano, Kaduna, Katsina and Jigawa sit between 47% and 62%.

![Figure 6 — DTP3 and MCV1 coverage by state, NDHS 2023–24](outputs/figures/fig06_state_maps_dtp3_mcv1.png)

**Figure 6.** DTP3 and MCV1 coverage by state, NDHS 2023–24. Darker blue = higher coverage. The far North West is the clearest low-coverage cluster.

![Figure 7 — Share of children with no vaccinations by state](outputs/figures/fig07_state_zero_dose.png)

**Figure 7.** Share of children aged 12–23 months who received no vaccinations. Zero-dose children are concentrated in Sokoto, Kebbi and Zamfara.

| Zone | States | DTP3 mean | DTP3 median | DTP3 min | DTP3 max | MCV1 mean | Zero-dose mean |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| South South | 6 | 80% | 79% | 71% | 95% | 78% | 9% |
| South East | 5 | 80% | 80% | 76% | 83% | 76% | 6% |
| South West | 6 | 70% | 70% | 53% | 88% | 69% | 13% |
| North East | 6 | 53% | 55% | 42% | 60% | 53% | 26% |
| North Central | 7 | 50% | 44% | 35% | 85% | 46% | 33% |
| North West | 7 | 35% | 48% | 11% | 62% | 34% | 52% |

**Table 4.** Coverage by geopolitical zone, NDHS 2023–24. Unweighted mean across states; zone figures are descriptive and not population-weighted.

#### Ranking states without over-reading noise

State estimates rest on between 49 and 271 children. The median 95% interval is about 19 pp wide, and 17 of 37 states are flagged as low precision. That matters for how the ranking is read. The top of the table is not statistically stable: Cross River's interval (84–98) overlaps Lagos (78–93), Delta (76–92), the FCT (74–92) and several others. The bottom is much more robust: Sokoto (7–17), Zamfara (7–21) and Kebbi (9–19) all lie wholly below the national estimate.

The practical implication is to treat the top group as 'high-performing states' rather than a precise order, and to treat the bottom three as a genuine priority cluster. Lagos (88%, n=107) is the most robust high performer; Cross River's 95% is the highest point estimate but rests on 69 children.

![Figure 8 — State DTP3 coverage with approximate 95% intervals](outputs/figures/fig08_state_ranking.png)

**Figure 8.** State DTP3 coverage with approximate 95% confidence intervals, sorted by point estimate. Bars show uncertainty; the right-hand numbers are coverage and unweighted n.

| State | Zone | DTP3 | 95% CI | Zero-dose | n | Precision |
| :--- | :--- | ---: | :--- | ---: | ---: | :--- |
| Cross River | South South | 95% | 84–98 | 2% | 69 | Low |
| Lagos | South West | 88% | 78–93 | 3% | 107 | Moderate |
| Delta | South South | 86% | 76–92 | 6% | 112 | Moderate |
| Abuja Federal Capital Territory | North Central | 85% | 74–92 | 6% | 92 | Low |
| Edo | South South | 84% | 72–92 | 2% | 78 | Low |
| Niger | North Central | 37% | 28–46 | 51% | 166 | Moderate |
| Kwara | North Central | 35% | 25–47 | 48% | 105 | Low |
| Kebbi | North West | 13% | 9–19 | 78% | 226 | Moderate |
| Zamfara | North West | 13% | 7–21 | 73% | 145 | Moderate |
| Sokoto | North West | 11% | 7–17 | 84% | 210 | Moderate |

**Table 5.** The five highest and five lowest states for DTP3 coverage. Intervals are approximate (Wilson, design effect 1.5). Precision is flagged low when n < 100 or the interval is wider than 20 pp. The full 37-state table is in [Appendix B](#appendix-b-state-level-estimates).

### 4.6 Wealth

DTP3 coverage rises monotonically from 36% in the poorest quintile to 85% in the richest — a 50 pp gap and a ratio of 2.4. The slope index of inequality is 63 pp, and the concentration index is 0.18, indicating that coverage is concentrated among the better-off. The poorest quintile's DTP3 coverage is 18 pp below the DHS national estimate of 53%.

The zero-dose gradient is even steeper: 49% of children in the poorest quintile received no vaccinations, compared with 5% in the richest. MCV1 shows the same pattern (35% vs 84%), and so does completion of all eight basic antigens (28% vs 63%).

![Figure 9 — Coverage and zero-dose by wealth quintile](outputs/figures/fig09_wealth_gradient.png)

**Figure 9.** Coverage by household wealth quintile (left) and the share of zero-dose children (right), NDHS 2023–24. In the right panel the poorest quintile is the dark indigo bar and the richest is teal.

### 4.7 Residence and education

Urban children are consistently better protected than rural children: DTP3 65% versus 46% (a 20 pp gap), MCV1 64% versus 43% (a 21 pp gap), and zero-dose 17% versus 40%.

Maternal education shows the steepest gradient of all. DTP3 coverage is 34% among children of mothers with no education and 89% among children of mothers with higher education — a 55 pp gap. For MCV1 the gap is 56 pp.

![Figure 10 — Urban and rural coverage by indicator](outputs/figures/fig10_urban_rural.png)

**Figure 10.** Urban and rural coverage by indicator, NDHS 2023–24. Labels show the rural disadvantage in percentage points.

### 4.8 Overlapping disadvantage

These gradients are not independent. The same households are more likely to be poor, rural and headed by a mother with no education, and the same states combine low coverage with weak health-system capacity. The aggregate tables used here cannot separate the effects, but the pattern is consistent across every dimension: coverage falls monotonically as disadvantage rises, and the lowest cells combine all of the disadvantages. That is why a single national target is a weak instrument for change.

### 4.9 Measurement: official estimates vs survey estimates

WUENIC and the DHS answer different questions. WUENIC is a model-based official estimate, smoothed over time and informed by surveys, administrative reports and covariates. The DHS is a household survey with a defined sampling frame, recall and card-verification procedures. They should not be treated as interchangeable, and this analysis keeps them separate.

Figure 11 compares the two for the 5 DHS rounds with comparable indicators. For DTP3, WUENIC is higher than the survey in 5 of 5 rounds; the mean gap is 10.1 pp, at 9.6 pp for the 2023–24 survey (matched to WUENIC 2024). For MCV1 the gaps are smaller (mean 3.6 pp), but the direction is similar in the two most recent rounds.

![Figure 11 — WUENIC and DHS survey estimates for the same DHS SurveyYear](outputs/figures/fig11_wuenic_vs_survey.png)

**Figure 11.** WUENIC estimates matched to each DHS SurveyYear (2024 for the NDHS 2023–24 fieldwork). Labels show WUENIC minus survey, in percentage points.

| Survey | DTP3 survey | DTP3 WUENIC | Gap | MCV1 survey | MCV1 WUENIC | Gap |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2003 | 21% | 29% | +8 | 36% | 34% | -2 |
| 2008 | 35% | 53% | +18 | 41% | 53% | +12 |
| 2013 | 38% | 43% | +5 | 42% | 43% | +1 |
| 2018 | 50% | 61% | +11 | 54% | 56% | +2 |
| 2023–24 | 53% | 63% | +10 | 51% | 57% | +6 |

**Table 6.** Survey and WUENIC estimates matched on the DHS SurveyYear, Nigeria (2024 for the 2023–24 fieldwork). Gap = WUENIC minus survey, in percentage points. Positive = official estimate higher than the survey.

Several mechanisms can produce these gaps. WUENIC uses a one-year-old denominator, while the DHS uses children aged 12–23 months; the age windows overlap but are not identical. Survey estimates depend on card availability and maternal recall. WUENIC smooths volatile series and incorporates administrative reports, which can be inflated by denominator errors. And WUENIC is revised: the 2026 release used here differs from earlier vintages for some countries.

The implication is not that one source is 'right'. WUENIC is the appropriate series for international comparison and long-run trends; the DHS is the appropriate series for state-level and household-level inequality. The mistake is to mix them or to read the official estimate as a direct measurement of children reached. On the survey evidence, roughly one in three Nigerian children in the relevant age group received no vaccinations — a more sober starting point than the official estimate.

> **The administrative data gap.** Nigeria's DHIS2/NHIS administrative coverage was not available in a public, machine-readable form for this analysis. Administrative estimates are often higher than survey estimates, but the direction and size vary by state and year. Without access to those records, the WUENIC–survey comparison is the best available proxy for the measurement problem — and a reminder that data access is itself part of the accountability agenda.

---

## 5. What the findings mean

The headline is not that Nigeria has failed to improve. It has improved substantially since 2000. The headline is that improvement has not been enough to converge with peers, and that it has stalled at a level that leaves a third of children unvaccinated. Three things follow.

**First, the gap is structural, not temporary.** Nigeria has been last among these peers for almost the entire period. The 2015–2019 acceleration showed that rapid progress is possible; the post-2020 plateau showed that it is not self-sustaining. The difference between a country that reaches 62% and one that reaches 90% is not a single campaign; it is the routine system's ability to find every child, every year.

**Second, national averages are the wrong unit of accountability.** The 53% DHS national figure is an average of states at 11% and 95%, of households at 36% and 85%, and of urban and rural populations separated by 20 pp. A national target can be met while the poorest quintile and the far North West remain far behind. State-level and equity-disaggregated targets are needed to make progress visible where it matters.

**Third, measurement is part of the problem.** For DTP3 the WUENIC estimate matched to the 2023–24 survey year is about 10 pp above the survey. That is not a reason to discard either source; it is a reason to triangulate them, publish uncertainty, and avoid claiming coverage that the household data do not support. The survey's 31% zero-dose estimate is the more urgent number.

The comparison with peers also shows that the gap is not destiny. Ghana, Rwanda, Uganda and Senegal have reached 90% or more in the same region. Their trajectories suggest that the binding constraints are operational and political rather than epidemiological.

---

## 6. Priorities for action

The analysis points to six priorities. They are deliberately concrete and are derived from the patterns above; they are not a substitute for a costed operational plan.

| Priority | Where it bites | Evidence |
| :--- | :--- | :--- |
| Target the far North West | Sokoto, Zamfara, Kebbi; also Kwara, Niger, Kogi and Borno | DTP3 11–42%; zero-dose up to 84%; intervals wholly below the national level |
| Reach the never-vaccinated | Poorest quintile, rural households, mothers with no education | DTP1 70% vs peer median 92.5%; 31% zero-dose in the NDHS |
| Reduce DTP1–DTP3 dropout | States with high dropout, especially Benue, Borno, Plateau, Kwara | 11.4% national dropout vs 4.6% African median |
| Protect measles progress | States where MCV1 lags DTP3, including Kano, Nasarawa and Kogi | MCV1 56%; 6 pp below DTP3 nationally |
| Make equity explicit in targets | Federal and state planning; pro-poor financing and outreach | 50 pp wealth gap; 20 pp urban–rural gap; 55 pp education gap |
| Triangulate and publish data | Federal Ministry of Health, NPHCDA, state health teams | WUENIC–survey gap of 9.6 pp; administrative data not publicly accessible |

**Table 7.** Six intervention priorities implied by the analysis.

The sequencing matters. The first two priorities address the largest absolute gaps: the far North West and the never-vaccinated. Dropout and measles completion matter, but they are second-order compared with the number of children who never start. Equity and data are cross-cutting: without them, the first four priorities will be delivered to the easiest-to-reach children and will look better on paper than they are in practice.

---

## 7. Limitations

- **WUENIC is a model, not a measurement.** Estimates are smoothed and revised; the 2025 values are from the 2026 release and may change. A decline can reflect new survey evidence or a methodology update, not only a change in coverage.
- **The peer group is purposive.** It was chosen for geographic and economic diversity, but it is relatively high-performing. The peer median is a demanding benchmark; the African median is provided as a less demanding comparison.
- **State estimates are imprecise.** The DHS API does not publish confidence intervals. The Wilson intervals used here assume a design effect of 1.5 and are indicative. Small states and small differences should not be over-interpreted.
- **The DHS measures children aged 12–23 months.** WUENIC uses a one-year-old denominator. The age windows are close but not identical, which contributes to the WUENIC–survey gap.
- **Recall and card availability.** Survey coverage depends on mothers' recall and on whether vaccination cards can be seen. This can bias survey estimates in either direction.
- **No administrative data.** DHIS2/NHIS coverage was not available in a public, machine-readable form. The measurement question is addressed with WUENIC and the DHS, not with administrative records.
- **Survey vintage is fixed.** The DHS API also lists NG2025DHS, but this analysis retains NDHS 2023–24 as the primary survey so state, equity and WUENIC-comparison tables stay on one consistent vintage.
- **MCV2 is not analysed.** MCV1 is the primary measles indicator; MCV2 is a different dose and is not combined with MCV1.
- **Descriptive, not causal.** The equity analysis describes gradients; it does not identify the causal effect of wealth, residence or education.
- **No state × wealth cross-tab.** The DHS API provides state and wealth breakdowns separately, not their intersection. The analysis therefore cannot identify the poorest households within the lowest-coverage states.

---

## 8. Conclusion

Nigeria's immunization story is one of partial progress and persistent inequality. Coverage has more than doubled since 2000, but the country remains last among its peers, 44th of 47 in Africa, and stalled since 2019. The national average of 62% conceals a state range of 11% to 95%, a 50-point wealth gap, a 20-point urban–rural gap, and a 31% zero-dose rate in the survey data.

The most important story is not whether coverage is rising. It is who is being reached, who is being left behind, and where progress is stagnating. The evidence points to a concentrated geography (the far North West), a concentrated population (the poorest, rural and least-educated households), and a measurement problem that flatters the official numbers. Addressing those three things together is the condition for turning Nigeria's long climb into convergence.

---

## 9. Research questions at a glance

| Research question | What the data show |
| :--- | :--- |
| 1. How has Nigeria's DTP3 and MCV1 coverage evolved? | DTP3 29% → 62% (2000–2025), but −4 pp since 2019; MCV1 33% → 56%, −2 pp since 2019. |
| 2. How does Nigeria compare with peers and the peer median? | Last of 9 peers; DTP3 62% vs 90% (−28 pp); MCV1 56% vs 86% (−30 pp). |
| 3. Which countries progressed or stagnated? | 34 of 47 stagnant or declining 2019–2025; Chad +18, Cameroon +16, Equatorial Guinea +16; South Africa −20, Mozambique −15. |
| 4. Which states are highest and lowest? | Highest point estimate Cross River 95%; lowest Sokoto 11%; 12 states below 50%. |
| 5. How does coverage differ by residence? | Urban 65% vs rural 46% for DTP3 (20 pp); zero-dose 17% vs 40%. |
| 6. How do wealth and socioeconomic status matter? | Q5–Q1 gap 50 pp (85% vs 36%); SII 63 pp; concentration index 0.18. |
| 7. Are inequalities substantial? | Yes: every dimension shows a monotonic gradient, and the lowest groups combine multiple disadvantages. The state range alone is 84 pp. |
| 8. How do official and survey estimates differ? | WUENIC is ~10 pp above the DHS for DTP3 on average; 2023–24 gap +9.6 pp. Survey zero-dose is 31%. |

**Table 8.** Research questions mapped to the main finding.

---

## 10. Visual identity

All figures and the HTML report use the dashboard palette defined in `src/config.py` (`PALETTE`):

| Role | Hex |
| :--- | :--- |
| Primary | `#454F82` |
| Secondary | `#9AA5C5` |
| Background | `#F6F7FA` |

Supporting semantic colours (improving, declining, benchmarks) are derived from these anchors. Change the three values in `src/config.py` to rebrand every output.

**Typeface.** Montserrat is bundled in `assets/fonts` (400/600/700 static faces cut from the Google Fonts variable font; OFL licence included). Figures load it through matplotlib and the HTML embeds it as base64 `@font-face`, so both render identically offline.

---

## 11. Reproducibility and project structure

The project is a reproducible Python pipeline. Raw API responses are cached in `data/raw` with a manifest recording the URL, retrieval time, row count and SHA-256 hash of every file. Processed tables are written to `data/processed`; analysis outputs to `outputs/tables`; figures to `outputs/figures`.

```
src/
  config.py     paths, country groups, palette, analysis thresholds
  acquire.py    download/cache WHO, DHS and geoBoundaries data + manifest
  clean.py      harmonise, validate, write processed datasets
  analysis.py   benchmark, progress, state, equity and source-comparison tables
  viz.py        11 figures (220 dpi PNG)
  report.py     Markdown + self-contained HTML report
  run_all.py    full pipeline entry point

data/
  raw/          cached API responses and SHA-256 manifest
  processed/    analysis-ready CSVs and state GeoJSON

outputs/
  tables/       analysis tables and headline_metrics.json
  figures/      fig01 … fig11 (all charts used in this report)

reports/
  immunization_report.md
```

`python -m src.report` also writes `reports/immunization_report.html` locally; that self-contained file is published from the `gh-pages` branch rather than committed to the Python source branch.

### Run it

```bash
pip install -r requirements.txt

python -m src.run_all             # everything, in order
python -m src.run_all --force     # re-download raw files first
```

Or run stages individually:

```bash
python -m src.acquire
python -m src.clean
python -m src.analysis
python -m src.viz
python -m src.report
```

Raw downloads are cached; `src.acquire` records URL, timestamp, row count and SHA-256 hash for each file in `data/raw/manifest.json`. Hashes are computed from the exact bytes on disk, and every non-forced run verifies the cache before analysis. Re-running the pipeline reproduces the report from those cached inputs; use `--force` to replace stale or failed files.

**Outputs to open:** [the GitHub Pages dashboard](https://abdulbasit-ogunrinu.github.io/Immunization-Coverage---Nigeria-vs-Africa/reports/immunization_report.html) (self-contained; figures embedded, no external assets) or `reports/immunization_report.md`. The HTML is regenerated locally with `python -m src.report` and published on the `gh-pages` branch.

**Key inputs:** WHO Global Health Observatory WUENIC indicators `WHS4_100` (DTP3), `WHS8_110` (MCV1) and `VACCINECOVERAGE_DTP1`; DHS indicators `CH_VACC_C_DP1`, `CH_VACC_C_DP3`, `CH_VACC_C_MSL`, `CH_VACC_C_BAS` and `CH_VACC_C_NON`; NDHS 2023–24 (`NG2024DHS`); geoBoundaries NGA ADM1. The full source list and hashes are in `data/raw/manifest.json`.

**Data vintage:** WUENIC 2026 release (WHO Global Health Observatory, retrieved 29 November 2026); NDHS 2023–24 (fieldwork December 2023 – May 2024). Analysis and figures generated by the project pipeline. This report is descriptive and does not constitute an official evaluation.

---

## Appendices

### Appendix A. Data quality checks

| Check | Dataset | Result | Status | Detail |
| :--- | :--- | :--- | :--- | :--- |
| Countries in panel | WUENIC | 47 | PASS | expected 47; WHO African Region |
| Years in panel | WUENIC | 26 | PASS | 2000-2025; expected 26 |
| Duplicate country-year-indicator rows | WUENIC | 0 | PASS | – |
| Missing source coverage values | WUENIC | 0 | PASS | of 3633 raw rows; counted before dropping |
| Non-numeric coverage values | WUENIC | 0 | PASS | coerced to NaN then dropped |
| Values outside 0-100 | WUENIC | 0 | PASS | – |
| Years with peer data | WUENIC | 26 | PASS | expected 26 |
| Country-year-indicator cells | WUENIC | 3633 | INFO | 33 source cells absent (e.g. South Sudan 2000–2010) |
| DHS rounds in trend | DHS | 5 | PASS | expected 5; 2003, 2008, 2013, 2018, 2023–24 |
| DHS national DTP3 latest | DHS | 53.4 | PASS | 2023–24 |
| Unmapped DHS indicator codes | DHS | 0 | PASS | of 20 rows |
| States in NDHS 2023-24 table | DHS | 37 | PASS | expected 37 (36 states + FCT) |
| States with DTP3 estimate | DHS | 37 | PASS | – |
| States with <100 children (DTP3 denominator) | DHS | 12 | WARN | wide confidence intervals expected |
| Minimum state denominator (DTP3) | DHS | 49 | INFO | interpret small-state ranks with caution |
| State coverage range (DTP3) | DHS | 10.9-94.6 | INFO | – |
| Wealth groups | DHS | 5 | PASS | expected 5; Lowest, Second, Middle, Fourth, Highest |
| Residence groups | DHS | 2 | PASS | expected 2; Urban, Rural |
| Education groups | DHS | 4 | PASS | expected 4; No education, Primary, Secondary, Higher |
| Wealth gradient (DTP3, Q5-Q1) | DHS | 49.6 | INFO | percentage points |

**Table 9.** Automated data-quality checks run during cleaning.

### Appendix B. State-level estimates

| State | Zone | DTP3 | 95% CI | MCV1 | Zero-dose | n | Precision |
| :--- | :--- | ---: | :--- | ---: | ---: | ---: | :--- |
| Cross River | South South | 95% | 84–98 | 83% | 2% | 69 | Low |
| Lagos | South West | 88% | 78–93 | 88% | 3% | 107 | Moderate |
| Delta | South South | 86% | 76–92 | 87% | 6% | 112 | Moderate |
| Abuja Federal Capital Territory | North Central | 85% | 74–92 | 80% | 6% | 92 | Low |
| Edo | South South | 84% | 72–92 | 89% | 2% | 78 | Low |
| Imo | South East | 83% | 74–90 | 83% | 5% | 117 | Moderate |
| Enugu | South East | 82% | 69–90 | 82% | 13% | 74 | Low |
| Abia | South East | 80% | 67–88 | 75% | 1% | 81 | Low |
| Anambra | South East | 79% | 67–87 | 70% | 9% | 96 | Low |
| Ebonyi | South East | 76% | 67–83 | 70% | 2% | 176 | Moderate |
| Ekiti | South West | 76% | 59–87 | 74% | 6% | 49 | Low |
| Ogun | South West | 74% | 63–83 | 66% | 12% | 111 | Moderate |
| Bayelsa | South South | 73% | 61–83 | 71% | 15% | 84 | Low |
| Akwa Ibom | South South | 73% | 60–83 | 69% | 7% | 81 | Low |
| Rivers | South South | 71% | 59–80 | 68% | 21% | 103 | Low |
| Osun | South West | 67% | 52–79 | 67% | 8% | 65 | Low |
| Nasarawa | North Central | 67% | 57–76 | 56% | 18% | 135 | Moderate |
| Ondo | South West | 64% | 48–77 | 65% | 24% | 59 | Low |
| Jigawa | North West | 62% | 54–70 | 63% | 27% | 208 | Moderate |
| Gombe | North East | 60% | 51–68 | 58% | 26% | 176 | Moderate |
| Adamawa | North East | 59% | 49–68 | 56% | 25% | 149 | Moderate |
| Bauchi | North East | 58% | 50–66 | 57% | 32% | 209 | Moderate |
| Katsina | North West | 53% | 45–62 | 54% | 34% | 202 | Moderate |
| Oyo | South West | 53% | 40–65 | 55% | 27% | 91 | Low |
| Yobe | North East | 51% | 43–59 | 59% | 18% | 212 | Moderate |
| Kaduna | North West | 48% | 40–56 | 45% | 34% | 221 | Moderate |
| Kano | North West | 48% | 40–55 | 39% | 36% | 271 | Moderate |
| Taraba | North East | 47% | 37–58 | 42% | 32% | 126 | Low |
| Plateau | North Central | 47% | 38–57 | 44% | 27% | 152 | Moderate |
| Benue | North Central | 44% | 33–56 | 44% | 26% | 100 | Low |
| Borno | North East | 42% | 33–52 | 45% | 21% | 160 | Moderate |
| Kogi | North Central | 37% | 27–48 | 28% | 54% | 119 | Low |
| Niger | North Central | 37% | 28–46 | 35% | 51% | 166 | Moderate |
| Kwara | North Central | 35% | 25–47 | 36% | 48% | 105 | Low |
| Kebbi | North West | 13% | 9–19 | 14% | 78% | 226 | Moderate |
| Zamfara | North West | 13% | 7–21 | 15% | 73% | 145 | Moderate |
| Sokoto | North West | 11% | 7–17 | 11% | 84% | 210 | Moderate |

**Table 10.** Full state-level estimates, NDHS 2023–24. Approximate 95% intervals (Wilson, design effect 1.5). Sorted by DTP3 coverage.
