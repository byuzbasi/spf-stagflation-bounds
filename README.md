![Stagflation Bounds. Euro area survey evidence, 1999 Q1 through 2026 Q4.](assets/banner.svg)

# When Do Separate Forecasts Reveal a Change in Stagflation Risk?

**Bahadır Yüzbaşı and Mehmet Temiz**  
Working paper · Research software 1.0.0 · 13 December 2026

[Open the interactive explorer](https://byuzbasi.github.io/spf-stagflation-bounds/) · [Download the code](https://github.com/byuzbasi/spf-stagflation-bounds/archive/refs/heads/main.zip) · [Citation](CITATION.cff) · [Licensing](LICENSING.md)

The ECB Survey of Professional Forecasters (SPF) elicits separate probabilities for inflation and growth. A policy analyst wants to know whether the risk of **both** high inflation and weak growth rose. This archive asks which changes are compatible with those separate forecasts. It follows the same anonymous survey codes across adjacent rounds for the same calendar year.

## Try the explorer

Open [docs/index.html](docs/index.html) in a local browser with JavaScript enabled. Keep the four files in `docs/` together. No server, network connection, third-party fonts or account is needed to explore the results. A repository file viewer may display HTML source.

1. Switch between growth below 1% and an outright contraction. Both use annual headline inflation of at least 3%.
2. Select **Explore the evidence**. Choose a survey transition and a cell in the nine-definition grid. The highlighted matrix reports lower endpoints under your current settings.
3. Change rounding, dependence and sample membership. Download the selected CSV row for both dependence assumptions or move along the timeline with the arrow keys.

The default view deliberately starts with a conservative sensitivity case. For the paper’s primary specification, choose **Exact totals**, **By precision**, **Free to change**, include code 14, and select 3% inflation and 1% growth.

## What the bounds reveal

With precision-based rounding, holding each respondent’s copula fixed narrows the mean interval in 108 of 111 transitions. It identifies a strict direction in only four, compared with three under free dependence. See [Table 3](results/table_03.csv).

Between 2022 Q3 and Q4, the mean revision for 2023 is positive under all 18 free-dependence comparisons at the main thresholds. The smallest lower bound is **+15.5625 pp**. With growth below zero the corresponding lower bound is **−0.30 pp**. The [nine definitions](results/table_07.csv) show why a policy conclusion can depend on the growth cutoff. Each panel describes its own population.

![Feasible ranges and independence benchmarks for three selected transitions.](results/figure_01.svg)

The lines use free dependence with a precision allowance. Dots use independence and reported masses. These are separate assumptions. Episodes were selected after inspection. The ranges describe feasibility, carry no confidence level and have no causal interpretation. Overlapping transitions share rounds and codes. A code does not guarantee continuity of personnel.

## Run locally

Use CPython 3.12 or 3.13. Only the standard library is imported. No packages, API key, random seeds or model fitting are required. Run the following from the parent of the project folder. If you downloaded a GitHub ZIP, the extracted folder may have a branch suffix such as `-main`. Use that folder name in the commands.

```sh
cd spf-stagflation-bounds
python3 -B -S replicate.py check
python3 -B -S -m unittest discover -s tests -v
```

These checks work offline and cover the shipped snapshot. For independent reconstruction from source, start in the same parent directory in a fresh shell. Skip `fetch` when the correct archive is already present.

```sh
cd spf-stagflation-bounds
python3 -B -S replicate.py fetch
python3 -B -S replicate.py verify
python3 -B -S replicate.py build --out runs/check-01
```

- `fetch` saves the [official ECB archive](https://www.ecb.europa.eu/stats/prices/indic/forecast/shared/files/SPF_individual_forecasts_by_round.zip) to `data/spf.zip` only after checking SHA-256. On macOS a Python certificate error can trigger a retry with the system curl and TLS verification. The data vintage must match in either case.
- `verify` parses the source again, checks arithmetic and compares all generated results and the explorer payload byte for byte with this snapshot. To use an archived copy, pass `--archive` and its ZIP file path to `verify` or `build`. No network is used for these commands.
- `build` reconstructs `results/` and a complete `docs/` inside a **new** directory. Existing destinations are refused. The work is deterministic and short. After interruption start with a fresh output name. No checkpoint state is required.
- Keep assertions enabled. A source change must be investigated separately. Never bypass a fingerprint error or change the reference hashes to make a different release pass.

## Reproduce a result in Python

From the project root, run this short offline example in a Python session.

```python
import csv
from pathlib import Path

with Path("results/common.csv").open(encoding="utf-8", newline="") as stream:
    for r in csv.DictReader(stream):
        if r["t"] == "2022Q3" and r["pi"] == "3.0":
            print(r["growth"], r["min_lower"], r["all_gt10"])
```

The ascending growth thresholds 0, 0.5 and 1 return minimum lower bounds of −0.30, +10.55 and +15.5625 pp. The strict rise above 10 pp survives all 18 configurations for the last two thresholds only.

## Code and evidence

| Stage | Implementation | Check |
|---|---|---|
| Read, filter and match | [survey.py](src/survey.py) | 112 rounds and four-stage counts |
| Bound probabilities and revisions | [bounds.py](src/bounds.py) | Independent tail allocation, copula grid witnesses and exact crossings |
| Aggregate the nine definitions | [study.py](src/study.py) | 17,982 rows and 999 cross-scenario comparisons |
| Rebuild the seven tables | [exhibits.py](src/exhibits.py) | [Table and field map](data/README.md) |
| Draw two figures | [figures.py](src/figures.py) | [Coordinates 1](results/figure_01.csv) and [2](results/figure_02.csv) |
| Export and verify | [serialize.py](src/serialize.py) and [site.py](src/site.py) | [Checksums](results/checksums.sha256) and [tests](tests/test_replication.py) |

## Source and citation

Source of survey data: European Central Bank, [Survey of Professional Forecasters](https://www.ecb.europa.eu/stats/ecb_surveys/survey_of_professional_forecasters/html/all_data.en.html), quarterly individual forecasts through 2026 Q4. Matching, event definitions, bounds, tables and plots are independent transformations. See [data provenance](data/README.md) and [ECB terms](https://www.ecb.europa.eu/services/disclaimer/html/index.en.html). The archive includes aggregate results only. Future updates to the source link may require a preserved vintage.

Yüzbaşı, B. and Temiz, M. (2026). *Stagflation Bounds* (version 1.0.0) [Computer software]. [GitHub](https://github.com/byuzbasi/spf-stagflation-bounds). The paper is a working draft and has yet to undergo peer review. The code is licensed under GPL-3.0-only. Original documentation and original research outputs are licensed under CC BY 4.0. [Licensing details](LICENSING.md) distinguish these materials from ECB data. See [version notes](CHANGELOG.md) and [contribution guidance](CONTRIBUTING.md).
