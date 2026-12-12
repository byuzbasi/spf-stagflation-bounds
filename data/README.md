# Source, design and data dictionary

## Provenance

European Central Bank, [Survey of Professional Forecasters](https://www.ecb.europa.eu/stats/ecb_surveys/survey_of_professional_forecasters/html/all_data.en.html), [individual forecasts by round](https://www.ecb.europa.eu/stats/prices/indic/forecast/shared/files/SPF_individual_forecasts_by_round.zip). The snapshot checked on 12 December 2026 contains 112 quarterly CSVs from 1999 Q1 to 2026 Q4. The survey ZIP is excluded from distribution. See the [ECB terms](https://www.ecb.europa.eu/services/disclaimer/html/index.en.html). The matching, calculations and presentation are independent work.

Expected archive SHA-256

```text
2cc90b6aba837821b9ad50187630394084b471a242fce2bfb710aae681084b71
```

The official link is mutable. A newer release may have a different checksum. Keep the original vintage locally for replication. Pass it with `--archive`. The [commands](../README.md) refuse a mismatch before parsing any records.

## Construction

1. Read only annual headline HICP and real GDP growth histograms in the first inflation section and the real GDP section. Match the anonymous source code and target across consecutive surveys. Hold the calendar year following the first survey year fixed. At year boundaries 1,154 of the exact pairs switch to a current-year forecast in the second survey. No point forecast is required.
2. A link requires at least one variable row in both surveys (5,532 links). Four nonempty histograms leave 4,723 pairs. Range checks and deviations strictly below 0.0000001 pp from 100 leave 4,715. Exact decimal totals leave 4,442 pairs spanning 104 codes and 28 target years. No scaling or renormalisation is applied.
3. Exact histograms supply the contents. Blank cells within these histograms start at zero. Allow every bin, including zeros, to move within its permitted interval and keep each histogram at 100. Account for a straddling bin by excluding it from the lower tail-mass calculation and allowing its full mass in the upper calculation. Inflation bin edges change in 2024 Q4.
4. Within a round, joint risk ranges from the excess of the two marginal probabilities over 100, floored at zero, to the smaller probability. Subtract the largest possible earlier risk from the smallest later risk for the free lower endpoint. Reverse roles and negate for the upper endpoint. The fixed-copula calculation also limits the change by how far the two marginal ranks move. Each code has its own copula.
5. Average endpoints across equally weighted matched codes within each transition. Larger panels permit any revision between −100 and +100 pp for every additional code. The contents of non-exact histograms do not enter. Each exclusion of code 14 is applied before counting all panels. Time summaries weight transitions equally.
6. Arithmetic uses decimals and rational numbers. For each exact pair, the stability path relaxes the fixed endpoint toward the free endpoint at one point per point of drift until its restriction ceases to bind. Averaging these paths yields a piecewise linear mean. The program checks roots using exact arithmetic, verifies corner allocations and constructs finite grid witnesses. Decisions precede serialization. There is no Monte Carlo calculation.

## Files and units

[transitions.csv](../results/transitions.csv) has 111 transitions × 9 definitions × 3 rounding rules × 3 panels × 2 inclusion choices, or 17,982 rows. Fixed and free endpoints share each row. All changes are later minus earlier, in percentage points (pp). Histograms represent beliefs about annual inflation and growth rates, measured in percent.

| Field | Meaning |
|---|---|
| `t`, `u`, `year` | First survey, next survey and fixed target calendar year |
| `clean` | 1 when neither survey falls in 2021 or 2022 |
| `pi`, `growth` | Annual HICP inflation at least this rate and annual real GDP growth strictly below this rate |
| `rule` | `exact` uses reported masses, `digits` allows half a unit at the finest reported decimal place within each histogram, `half` allows ±0.5 pp per bin |
| `drop14` | 1 removes code 14 from both surveys wherever present |
| `panel` | `exact` requires exact totals, `valid` requires range and tolerance, `reported` requires four reports |
| `n`, `extra`, `N` | Exact count, additional count and total panel count |
| `fixed_lo`, `fixed_hi` | Endpoints holding each code’s copula fixed across surveys |
| `free_lo`, `free_hi` | Endpoints permitting unrestricted changes in dependence |
| `*_sign` | Strict rise or fall (`up` or `down`), both directions, nonnegative, nonpositive, or flat |
| `*_gt0`, `*_gt5`, `*_gt10` | Unrounded lower endpoint strictly exceeds 0, 5 or 10 pp |
| `status0`, `delta0` | Both directions tested. `initial` means no strict direction even at zero drift. `finite` gives the first allowance admitting zero as an exact rational in pp. `robust` means no breakdown and an empty delta |
| `status5`, `status10`, `delta5`, `delta10` | Analogous tests of a strict rise above 5 or 10 pp. A fall does not qualify |

Read delta fields as text to preserve fractions. At 50 pp the dependence restriction no longer affects the bounds. Strict thresholds are illustrations and carry no official policy status.

| Other file | Unit and interpretation |
|---|---|
| [coverage](../results/coverage.csv) | 111 transitions with cumulative filter counts |
| [diagnostics](../results/diagnostics.csv) | 444 transition and model rows. Counts of required individual changes and mean bounds at the main thresholds. Independence multiplies the two marginal risks within code and survey |
| [paths](../results/paths.csv) | 31 knots for two selected episodes, with allowed drift, endpoints and exact critical value |
| [summary](../results/summary.csv) | 648 rows. For each configuration, `all` covers 111 transitions, `outside` covers 102 clean transitions, `old` ends before 2024 Q4 (102), `new` includes every later second round (9). Counts of `both` exclude one-sided intervals touching zero. Widths are mean upper minus lower endpoints |
| [breakdowns](../results/breakdowns.csv) | 139 rows with at least one finite decision crossing |
| [common](../results/common.csv) | 999 transition and definition rows. Minimum free lower and maximum free upper across 18 settings. `all_*` requires unanimity across these settings. Different panels describe different groups |

## Crosswalk to the working paper

[exhibits.py](../src/exhibits.py) assembles every display. [figures.py](../src/figures.py) redraws the two charts. Table 7 uses two decimal places with ties away from zero. Full endpoints and exact decision flags remain in the aggregate files.

| Output | Input and check |
|---|---|
| [Table 1](../results/table_01.csv) | Coverage totals and five selected transitions. Exact total 4,442 |
| [Table 2](../results/table_02.csv) | Diagnostics, strict signs at pair and mean level. Independence identifies 103 mean directions with reported masses |
| [Table 3](../results/table_03.csv) | Summary and transitions. Precision with all codes narrows 108 intervals |
| [Table 4](../results/table_04.csv) | Five exact-panel transitions with precision allowance. The 2008 Q2 critical drift is 17/540 pp |
| [Table 5](../results/table_05.csv) | Diagnostics and transitions, three comparisons for target 2023. Autumn requires 29 rises among 33 pairs |
| [Table 6](../results/table_06.csv) | Summary over 111 transitions per panel, 0, 5 and 10 pp decisions and widths |
| [Table 7](../results/table_07.csv) | Common lower endpoints for autumn 2022. Nine definitions, 18 settings each |
| [Figure 1](../results/figure_01.svg) | [Three comparisons](../results/figure_01.csv) using free bounds with precision and the reported-mass independence benchmark |
| [Figure 2](../results/figure_02.svg) | [Two clipped paths](../results/figure_02.csv) with exact crossing ratios. Different horizontal scales, first 0.1 and 20 pp of drift respectively |

The highlighted comparisons were selected after inspecting the results. These are restrictions on matched beliefs, with no sampling confidence level or causal interpretation.
