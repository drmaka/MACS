# Autonomy-enabling optimisation: AEO-Cert

**Bounded failure-certificate search for minimum-cost causal capability selection**

Mohammad Amir Khusru Akhtar  
Usha Martin University, Ranchi 834001, India

## Scope

AEO-Cert is a specialised exact combinatorial optimisation method for explicit monotone AND/OR decision circuits. It separates a minimum-cost acquisition master from a causal feasibility evaluator and returns batches of independently verified necessary inequalities. Its finite exactness theorem assumes exact master decisions. It is not a generic continuous black-box optimiser or a complete implementation of the earlier MACS resource ledger.

The preceding MACS study is available at [https://doi.org/10.5281/zenodo.25797292](https://doi.org/10.5281/zenodo.25797292). AEO-Cert develops a distinct restricted mathematical model.

## Computational results

Five synthetic benchmark families, 60 instances, five methods and 300 archived runs. Two-second time budget and 200 iterative oracle-call cap.

| Method | Solved |
| --- | ---: |
| Whole absent-set (down-set) exclusion | 16/60 |
| Greedy infeasibility growth | 18/60 |
| Single certificate | 41/60 |
| AEO-Cert batch (K=8) | 47/60 |
| Direct circuit MILP | 51/60 |

On the 41 common solved batch/single cases, median paired single-to-batch time ratio was 4.80 and median oracle-call ratio 4.42. Batch was quicker on 40. On the 10 common solved causal-tree cases, batch was quicker than direct MILP in every case, with a median direct-to-batch elapsed-time ratio of 2.57; direct MILP solved all 12 causal cases. Thus AEO-Cert has a measured conditional advantage in causal decision trees, not a universal advantage. The direct formulation solved more instances overall. Full per-family comparisons are in [results/family_performance.csv](results/family_performance.csv).

The independent audit verified 12,857 recorded cut occurrences and 173 optimal-status solution witnesses; every optimal solution on the small instances agrees with exhaustive enumeration. The 27 analytical conjunction fixtures and 12 threshold reference cases are additional controls, not part of the 300 solver runs. All eight implementation tests passed both original execution and release recheck. The synthetic benchmarks do not establish superiority on arbitrary optimisation problems, industrial reliability or empirical Mars data.

## Files

- [DESIGN.md](DESIGN.md): mathematical definition, termination and certificate arguments.
- [RELATED_WORK.md](RELATED_WORK.md): comparison with established implicit hitting sets, logic-based Benders, strong planning and fault-tree methods.
- [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md): original fixed benchmark design.
- [src/](src/): circuit solvers, benchmark generator, recursive evaluator, audit, reference calculations, and table/paired-comparison generators.
- [tests/](tests/): regression and exhaustive checks.
- [instances.zip](instances.zip): complete 60 original generated JSON instances.
- [results/](results/): complete raw runs, compressed certificate ledger, independent verification, execution receipts and derived tables.
- [figures/](figures/): figure sources.
- [SHA256SUMS](SHA256SUMS): release integrity register.

## Reproduction

Use a disposable checkout; archive-relative commands are:

```sh
cd AEO
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
unzip instances.zip
sha256sum -c SHA256SUMS
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python src/audit_results.py
PYTHONPATH=src python src/run_separation.py
PYTHONPATH=src python src/run_threshold_reference.py
python src/make_tables.py
```

For a fresh full run, use OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 and run PYTHONPATH=src python src/run_benchmarks.py in the disposable checkout, followed by the audit and table commands. The benchmark runner writes data/results in place. The original archive records the observed timings, and fresh timings or time-limited outcomes may differ. The independent check verifies cuts and feasible integer designs, not a complete machine-checkable proof of all MILP lower bounds.

Copyright © 2026 Mohammad Amir Khusru Akhtar. All rights reserved.
