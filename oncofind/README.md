<img src="https://raw.githubusercontent.com/sanjeevi0078/oncofind/main/docs/assets/hero.svg" width="100%" alt="This gene does nothing. Three of 17 tests say it matters. A bar chart of 17 survival splits for a simulated gene with no effect: three pass the usual 0.05 cut-off, none pass the corrected one.">

# oncofind

**Search real cancer cohorts for genes linked to survival, without being fooled by luck.**

[![Tests](https://github.com/sanjeevi0078/oncofind/actions/workflows/tests.yml/badge.svg)](https://github.com/sanjeevi0078/oncofind/actions/workflows/tests.yml)
[![PyPI](https://img.shields.io/pypi/v/oncofind?color=7a2e20)](https://pypi.org/project/oncofind/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-7a2e20)](https://pypi.org/project/oncofind/)
[![License: MIT](https://img.shields.io/badge/license-MIT-7a2e20)](https://github.com/sanjeevi0078/oncofind/blob/main/LICENSE)

```bash
pip install oncofind
```

## The trap this tool fell into

To ask whether a gene affects survival, you split patients into "high" and "low" and compare how long each group lived. But where do you split? Try enough places and one of them will look like a discovery.

oncofind has an `optimal` mode that tries **17 splits** and keeps the best. Here is what that does to 1,000 simulated cohorts in which the gene has **no effect at all**:

| | Cohorts where the useless gene looks significant |
|---|---:|
| Best of 17 splits, taken at face value | **360 of 1,000** (36.0%) |
| Same split, Bonferroni-corrected for 17 tries | **56 of 1,000** (5.6%) |

A fair test is fooled about 5% of the time. The correction is built in, splits that leave fewer than 5 patients on one side are rejected, and both rules have tests. Reproduce the table in about three minutes:

```bash
git clone https://github.com/sanjeevi0078/oncofind && cd oncofind/oncofind
pip install -e .
python scripts/cutpoint_false_positives.py
```

## Use it on real data

```bash
oncofind download --cancer BRCA --n-samples 100              # TCGA data from the NIH Genomic Data Commons
oncofind deg      --cancer BRCA --mode tumor_vs_normal --method ttest
oncofind survival --cancer BRCA --gene TP53
oncofind score    --cancers BRCA --top-n 200
oncofind report   --help                                     # bundle results into one HTML file
```

Allow about 2 GB of disk space per cancer type.

<p align="center">
  <img src="https://raw.githubusercontent.com/sanjeevi0078/oncofind/main/oncofind/docs/images/volcano.png" width="48%" alt="Volcano plot of differentially expressed genes">
  <img src="https://raw.githubusercontent.com/sanjeevi0078/oncofind/main/oncofind/docs/images/heatmap.png" width="48%" alt="Clustered expression heatmap">
</p>
<p align="center">
  <img src="https://raw.githubusercontent.com/sanjeevi0078/oncofind/main/oncofind/docs/images/survival.png" width="70%" alt="Kaplan-Meier survival curves">
</p>

## How it works

```mermaid
flowchart LR
    G["Genomic Data<br/>Commons"] --> E["Expression<br/>(Parquet, DuckDB)"]
    G --> C["Clinical data"]
    E --> D["Differential<br/>expression"]
    C --> D
    E --> S["Survival<br/>analysis"]
    C --> S
    D --> X["CCCS score"]
    S --> X
    X --> V["Check against<br/>COSMIC census"]
    X --> R["HTML report"]
```

- **One regression for every gene.** Differential expression is solved as a single vectorised NumPy least-squares fit across 60,000+ genes, adjusted for clinical covariates such as age and sex. PyDESeq2 is available with `--method deseq2`.
- **Nothing invented for missing outcomes.** Patients without survival data are left out of survival tests, not filled in.
- **Every run is recorded** in a JSON manifest, so a result can be repeated.

## The CCCS score

The Cross-Cancer Consistency Score (0 to 1) ranks genes that behave the same way in several cancers:

| Part | Weight | Rewards |
|---|---:|---|
| Survival | 0.35 | Expression split linked to survival |
| Direction | 0.25 | Up in every cancer, or down in every cancer |
| Magnitude | 0.25 | Large fold changes |
| Significance | 0.15 | Small adjusted p-values |

The weights are a design choice, not something learned from data. `scripts/weight_sensitivity.py` measures how much rankings move when they change. Details: [CCCS methodology](https://github.com/sanjeevi0078/oncofind/blob/main/oncofind/docs/science/cccs_methodology.md).

## What it can't do

- **It doesn't find cancer driver genes.** Only about 1% of its top 100 candidates are in COSMIC's Tier 1 list. That list is built from mutations, and oncofind sees only expression, so it mostly surfaces downstream genes.
- **Bonferroni is strict.** Neighbouring splits overlap, so real but weak effects can be missed.
- **It's a research tool.** Nothing here is medical advice.

To run `oncofind validate`, download the Cancer Gene Census yourself from [COSMIC](https://cancer.sanger.ac.uk/census). It needs a free registration and isn't redistributed here.

## Cite

```
Sanjeevi Uthchav S. oncofind: pan-cancer biomarker discovery from the command line. 2026.
https://github.com/sanjeevi0078/oncofind
```

MIT licence.
