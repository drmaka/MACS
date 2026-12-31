# Minimum Autonomy-Enabling Cargo Selection for Mars Settlements (MACS)

**A causal, finite-horizon optimisation framework**

Mohammad Amir Khusru Akhtar  
Usha Martin University, Ranchi 834001, India  
akakhtar.2024@gmail.com

## Research paper

Akhtar, M. A. K. (2026). *Minimum autonomy-enabling cargo selection for Mars settlements: A causal, finite-horizon optimisation framework* (Version V1). Zenodo. [https://doi.org/10.5281/zenodo.25797292](https://doi.org/10.5281/zenodo.25797292)

## Research scope

MACS selects the least-mass admissible cargo manifest that supports a causal operating policy meeting essential-service entitlements, qualified local replacement obligations and specified external material-service dependency limits. The method builds on the Aegis Civilisation Viability Model (ACVM), introduced in *Open Letter: Project Aegis* (Shunya, revised edition 2026).

The finite model combines discrete cargo deliveries, inventory and provenance ledgers, bounded production and repair jobs, qualified workforce and shared assets, disruption histories, and terminal constraints. A reference dynamic programme and a separate forward state-transition graph mixed-integer linear programme evaluate the bounded model. An independent path-ledger checker replays feasible policies using exact arithmetic.

The input data are synthetic. The results establish properties of the specified finite model; they do not establish operational safety, empirical Martian reliability, indefinite autonomy or full implementation of all eight ACVM V2 extensions.

## Principal computational results

| Benchmark result | Recorded outcome |
| --- | --- |
| Budget-admissible baseline manifests | 58 |
| Agreement between reference and graph solvers | 58/58 |
| Joint-feasible baseline manifests | 11 |
| Independently replayed feasible baseline policies | 11/11 |
| Unique minimum-mass joint manifest | 001100 (tool and fabricator) |
| Minimum joint landed mass, cost, volume | 5, 6, 4 (normalised units) |
| Replacement closure RICI and external service dependency EDI | 1 and 0 on both benchmark histories |
| Minimum mass for service alone | 2 (oxygen stock; does not meet joint closure) |
| Prototype / reference / graph-checker regression tests | 14 / 20 / 23 (57 in total) |
| Deterministic generated comparison cases | 6/6 optimum-mass agreement |
| Sparse extended horizons | 30, 180, 780, 1825 and 3650 days |
| Predecessor ACVM numerical scripts | 4 completed; 44 recorded cases |

A manifest is one distinct bounded cargo-selection vector, not a mission or observed experimental settlement. A regression test verifies a specified software or mathematical condition. The 57 tests are not 57 independent human, laboratory or Martian experiments. The 3650-day case has a single sparse declared history; its result is right-censored.

## Repository contents

| Location | Purpose |
| --- | --- |
| [mathematical_model/ACVM_V2_formal_specification.md](mathematical_model/ACVM_V2_formal_specification.md) | Broader analytical formulation, proofs and counterexamples; not a claim that all extensions are implemented |
| [reference_enumerator/MODEL_CONTRACT.md](reference_enumerator/MODEL_CONTRACT.md) | Bounded reference-model assumptions and recurrence |
| [reference_enumerator/src/](reference_enumerator/src/) | Original reference enumerator and exact rational recursion |
| [reference_enumerator/data/](reference_enumerator/data/) | Complete synthetic benchmark and generator |
| [reference_enumerator/experiments/](reference_enumerator/experiments/) | Reference experimental program and evaluation protocol |
| [reference_enumerator/results/](reference_enumerator/results/) | All 58 manifests, sensitivity and frontier tables, witness and original execution receipt |
| [reference_enumerator/prototype_snapshot/](reference_enumerator/prototype_snapshot/) | Original four-file prototype and its 14 tests |
| [reference_enumerator/legacy/](reference_enumerator/legacy/) | Four predecessor ACVM scripts |
| [macs_completion/FORMAL_MODEL.md](macs_completion/FORMAL_MODEL.md) | Graph MILP, reserve objective, equivalence proof and witness verification |
| [macs_completion/src/](macs_completion/src/) | Schema, graph solver, independent checker and constructed fixtures |
| [macs_completion/experiments/](macs_completion/experiments/) | Comparative and extended-horizon experiments |
| [macs_completion/results/](macs_completion/results/) | Full parity records, all 11 feasible witness summaries and policies, generated scenarios, comparator outcomes, stress results and original execution receipt |
| [reference_enumerator/tests/](reference_enumerator/tests/) and [macs_completion/tests/](macs_completion/tests/) | Reference and independent regression suites (20 and 23 tests) |
| [macs_completion/evidence/](macs_completion/evidence/) and [references.bib](references.bib) | Comparative literature evidence and paper bibliography |
| [figures/](figures/) | Four figure sources accompanying the research paper |
| [PROVENANCE.md](PROVENANCE.md) | Source revision, file identity and verification record |

The archived computational data are authoritative for the specified synthetic cases. The paper's table and figure summaries are not additional independent experiments.

## Reproducibility

The recorded execution environment is Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0 (HiGHS through SciPy), on Linux x86-64. The original execution receipts retain actual process output, status and source hashes. Use a disposable checkout for execution because the original experimental scripts write results in place; retain the deposited archival CSV and JSON files unchanged.

```sh
git clone https://github.com/drmaka/MACS.git
cd MACS
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python reference_enumerator/run_all.py
python macs_completion/run_all.py
```

The reference runner executes the reference tests, benchmark experiments, preserved prototype tests and four predecessor scripts. The independent runner executes the separate graph/checker tests and experiments against the recorded reference results. Runtime and software environment fields in a fresh receipt may differ across machines; the finite model results should be compared separately from timing.

Original input and output files are archived with the recorded receipts. The full benchmark catalogue is in `reference_enumerator/results/portfolios.csv`; the independent comparison is in `macs_completion/results/independent_portfolio_parity.csv`; all jointly feasible policies are in `macs_completion/results/all_feasible_witnesses.json`.

## Relationship to Project Aegis

The published scientific companion in *Open Letter: Project Aegis — Blueprint for Building Mars’s First Self-Sustaining City* introduces the seven-dimensional ACVM framework and reports the predecessor oxygen and coupled-resource demonstrations. This repository focuses on the subsequent bounded MACS formulation. The continuous predecessor intervention threshold differs from the discrete completed-safe-interval measure used in the finite benchmark.

**Published book editions**

- [English Kindle Edition](https://a.co/d/0eBOkGSI)
- [Hindi Kindle Edition](https://amzn.in/d/07GxXaNs)

## AEO-Cert: autonomy-enabling optimisation

The [AEO computational archive](AEO/) contains a distinct, structured certificate-based optimisation study: 60 synthetic benchmark instances, all 300 solver runs, the complete verified certificate ledger, code, tests, mathematical formulation and performance comparisons. On the ten commonly solved causal-tree instances, AEO-Cert batching was faster than direct MILP in every case (median paired time ratio 2.57); direct MILP solved two additional causal-tree cases and more instances overall. The archive claims this conditional measured advantage, not universal superiority. The original MACS computational files and paper remain unchanged.

## Citation and rights

Akhtar, M. A. K. (2026). *MACS: Minimum Autonomy-Enabling Cargo Selection for Mars Settlements*. Computational research archive. https://github.com/drmaka/MACS.

Citation metadata are supplied in [CITATION.cff](CITATION.cff). For computational reproducibility, cite the immutable repository commit corresponding to the deposited manuscript version.

Copyright © 2026 Mohammad Amir Khusru Akhtar. All rights reserved.

See [COPYRIGHT](COPYRIGHT) for the rights notice.
