# IESET v3 Corpus Evaluation Report

- **Snapshot ID:** `e4378ecb8d1b72a2`
- **Total Executed Hypotheses:** `4004`
- **Valid Graded Hypotheses (passed all diagnostic gates):** `3828` (95.6%)
- **Scoreboard Gate (Contested & Policy-Regime Only):** `357` eligible specs, `816` uncontested consensus specs withheld from school rankings
- **Two-Spec Independent Agreement:** `206` families tested across ≥2 estimators (`125` sign-consistent, `20` sign-conflicting)
- **School Coverage Balance:** `16` schools, unique families min=`33` / median=`67` / max=`147` (min high-tier=`2`)
- **Total Estimation Compute Time:** `95.83s`

## Verdicts

| Verdict | Count | Share |
|---|---:|---:|
| `SUPPORTED` | 1413 | 35.3% |
| `REFUTED` | 162 | 4.0% |
| `NULL` | 2253 | 56.3% |
| `INVALID_DESIGN` | 148 | 3.7% |
| `INSUFFICIENT_DATA` | 27 | 0.7% |
| `ERROR` | 1 | 0.0% |

## Awarded Evidence Tiers

| Tier | Count |
|---|---:|
| `causal_identified` | 23 |
| `quasi_experimental` | 78 |
| `associational` | 3674 |
| `descriptive` | 53 |
| `rejected` | 176 |

## By Estimator

| Estimator | Total | SUPPORTED | REFUTED | NULL | INVALID | INSUF |
|---|---:|---:|---:|---:|---:|---:|
| `bilateral` | 40 | 33 | 0 | 7 | 0 | 0 |
| `did_staggered` | 76 | 8 | 1 | 14 | 53 | 0 |
| `event_study` | 76 | 10 | 1 | 35 | 30 | 0 |
| `iv_2sls` | 106 | 16 | 4 | 39 | 46 | 1 |
| `local_proj` | 687 | 202 | 35 | 447 | 3 | 0 |
| `panel_twfe` | 2316 | 733 | 95 | 1465 | 5 | 17 |
| `period_growth` | 643 | 393 | 26 | 219 | 0 | 5 |
| `synth_control` | 46 | 7 | 0 | 25 | 11 | 3 |
| `time_series_break` | 14 | 11 | 0 | 2 | 0 | 1 |

## Primary Economic School Scoreboard (Economics-Only, Contested, Family-Deduplicated, 5-Pillar Floor)

| Status | School | Fams | Pillars | W | L | Null | Net | Dir. Acc. | 95% CI | Causal/QE | Invalid |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---:|
| `RANKED` | `ordoliberal` | 105 | 6/6 | 50 | 7 | 45 | +43 | 87.7% | [77%, 94%] | `4W-1L-8N` | 12 |
| `RANKED` | `chicago_monetarism` | 130 | 6/6 | 57 | 11 | 59 | +46 | 83.8% | [73%, 91%] | `5W-1L-12N` | 11 |
| `RANKED` | `classical_liberal` | 147 | 6/6 | 58 | 16 | 70 | +42 | 78.4% | [68%, 86%] | `4W-3L-15N` | 9 |
| `RANKED` | `austrian` | 138 | 6/6 | 56 | 17 | 62 | +39 | 76.7% | [66%, 85%] | `4W-1L-11N` | 11 |
| `RANKED` | `institutionalism` | 45 | 5/6 | 19 | 4 | 20 | +15 | 82.6% | [63%, 93%] | `0W-0L-3N` | 0 |
| `RANKED` | `new_keynesian` | 73 | 6/6 | 27 | 13 | 31 | +14 | 67.5% | [52%, 80%] | `2W-1L-3N` | 4 |
| `RANKED` | `social_democratic` | 52 | 5/6 | 16 | 9 | 25 | +7 | 64.0% | [44%, 80%] | `2W-2L-4N` | 3 |
| `RANKED` | `developmentalism` | 33 | 5/6 | 14 | 8 | 10 | +6 | 63.6% | [43%, 80%] | `0W-0L-2N` | 1 |
| `RANKED` | `market_socialist` | 52 | 5/6 | 11 | 16 | 24 | -5 | 40.7% | [24%, 59%] | `2W-2L-2N` | 1 |
| `RANKED` | `post_keynesian` | 90 | 6/6 | 16 | 32 | 41 | -16 | 33.3% | [22%, 48%] | `2W-3L-9N` | 11 |
| `RANKED` | `marxian` | 62 | 5/6 | 9 | 23 | 29 | -14 | 28.1% | [16%, 45%] | `1W-3L-4N` | 1 |
| `RANKED` | `mmt` | 67 | 4/6 | 10 | 27 | 29 | -17 | 27.0% | [15%, 43%] | `1W-3L-1N` | 12 |
| `RANKED` | `democratic_socialist` | 82 | 6/6 | 9 | 28 | 44 | -19 | 24.3% | [13%, 40%] | `2W-3L-11N` | 11 |
| `RANKED` | `marxist_leninist` | 52 | 6/6 | 6 | 23 | 22 | -17 | 20.7% | [10%, 38%] | `1W-1L-4N` | 2 |
| `RANKED` | `eco_socialist` | 57 | 5/6 | 5 | 23 | 27 | -18 | 17.9% | [8%, 36%] | `1W-2L-5N` | 4 |
| `RANKED` | `degrowth` | 36 | 4/6 | 1 | 21 | 12 | -20 | 4.5% | [1%, 22%] | `0W-1L-4N` | 2 |

## By Topic

| Topic | Total | SUPPORTED | REFUTED | NULL | INVALID | INSUF |
|---|---:|---:|---:|---:|---:|---:|
| `distribution` | 298 | 104 | 8 | 181 | 4 | 1 |
| `energy` | 322 | 161 | 10 | 134 | 16 | 1 |
| `fiscal` | 588 | 185 | 43 | 339 | 18 | 3 |
| `growth` | 420 | 140 | 24 | 247 | 9 | 0 |
| `healthcare` | 270 | 125 | 3 | 134 | 7 | 1 |
| `housing` | 145 | 32 | 7 | 95 | 0 | 11 |
| `housing_finance` | 52 | 18 | 5 | 29 | 0 | 0 |
| `institutional_quality` | 431 | 175 | 9 | 229 | 16 | 2 |
| `labour` | 245 | 47 | 12 | 182 | 1 | 3 |
| `monetary` | 489 | 241 | 25 | 156 | 63 | 3 |
| `regulatory` | 180 | 41 | 4 | 135 | 0 | 0 |
| `trade` | 399 | 100 | 9 | 278 | 12 | 0 |
| `welfare_architecture` | 165 | 44 | 3 | 114 | 2 | 2 |
