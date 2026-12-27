# Public Tabular Biomechanics Example — BMClab Balance Data Set (BDS)

> **Exploratory and educational use only.** These outputs illustrate measurement extraction and descriptive summaries on publicly available datasets. They are not clinical validations, medical assessments, or diagnostic tools.

## Dataset Source & License

- **Dataset:** Balance Data Set (BDS) — [`BMClab/datasets/BDS/BDSinfoCOP.txt`](https://github.com/BMClab/datasets/blob/master/BDS/BDSinfoCOP.txt) (Biomechanics and Motor Control Lab, UFABC, Brazil)
- **Citation:** Santos DA, Duarte M. (2016) *A public data set of human balance evaluations.* PeerJ 4:e2648. https://doi.org/10.7717/peerj.2648
- **License:** [Creative Commons Attribution 4.0 International (CC-BY-4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Scope:** 1,930 posturography trials across 163 subjects (ages 18.3–85.8 years), 4 standing conditions (`Firm`/`Foam` × `Open`/`Closed` eyes).

## Computed Results

`bmclab_bds_balance.csv` contains 16 core columns extracted from `BDSinfoCOP.txt` (**1,930 trials**, **163 unique subjects**, 0 missing values across the 8 summarized numeric metrics).

| Metric | Mean | Median | SD | Min | Max |
|---|---:|---:|---:|---:|---:|
| Age (years) | 47.84 | 41.42 | 22.88 | 18.33 | 85.83 |
| Height (cm) | 162.34 | 161.80 | 9.64 | 140.00 | 189.80 |
| Weight (kg) | 62.21 | 63.10 | 8.06 | 44.00 | 75.90 |
| BMI (kg/m²) | 23.71 | 23.68 | 3.29 | 17.25 | 31.99 |
| Mini-BESTest (`Best_T`) | 21.22 | 22.00 | 4.28 | 4.00 | 28.00 |
| `COParea` (cm²) | 10.55 | 6.83 | 10.89 | 0.28 | 126.84 |
| `COPvelo` (cm/s) | 2.18 | 1.82 | 1.46 | 0.40 | 10.18 |
| `COPmfreq` (Hz) | 0.30 | 0.29 | 0.11 | 0.08 | 0.87 |

- Median `COPvelo`: **0.795 cm/s** (Young, Firm / Eyes Open) → **4.151 cm/s** (Old, Foam / Eyes Closed).
- Median `COParea`: **2.023 cm²** (Young, Firm / Eyes Open) → **23.274 cm²** (Old, Foam / Eyes Closed).

![BMClab COP Metrics by Condition](bmclab_bds_cop_by_condition.png)
