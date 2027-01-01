# Autonomy-enabling optimisation: AEO-Cert for minimum-cost causal capability selection via bounded failure certificates

**Mohammad Amir Khusru Akhtar**  
Usha Martin University, Angara, Ranchi 835103, Jharkhand, India

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25870882.svg)](https://doi.org/10.5281/zenodo.25870882)

## Research Paper and Reproducibility Archive

The AEO-Cert research manuscript and supplementary
computational materials are permanently archived on Zenodo.

**DOI:** https://doi.org/10.5281/zenodo.25870882

---

## Overview

Autonomy-enabling optimisation (AEO) asks which capabilities must be acquired before uncertainty is resolved so that an admissible operating policy exists. AEO-Cert is a specialised certificate-based decomposition algorithm for minimum-cost selection on positive Boolean circuits. It separates a minimum-cost hitting-set acquisition master from a causal feasibility evaluator and uses bounded failure-certificate propagation through shared gates to generate independently verified necessary inequalities.

The preceding Minimum Autonomy-Enabling Cargo Selection (MACS) study, *Minimum autonomy-enabling cargo selection for Mars settlements: A causal, finite-horizon optimisation framework* (2026), is available as a [Zenodo preprint](https://doi.org/10.5281/zenodo.25797292). AEO-Cert addresses a distinct, domain-independent mathematical problem inspired by that study; it is neither a generic continuous black-box optimiser nor a complete implementation of the earlier MACS resource ledger.

## Scientific contributions

- Candidate-conditioned bounded failure-certificate separation with independent complement evaluation of every admitted inequality.
- Soundness, separation completeness for any positive retention width, safe dominance, conditional exactness, finite termination and correctness of the persistent integer scan.
- A linear-size shared directed acyclic graph with exponentially many minimal failure certificates, distinguishing bounded separation from complete enumeration.
- A finite-world information-state encoding preserving nonanticipative policy feasibility under the specified inventory and service constraints.
- Adaptive certificate retention, cut selection and comparative evaluation against direct circuit mixed-integer programming and other applicable methods.

Global optimality is conditional on exact master decisions and successful verification. The structural result does not imply uniform computational superiority.

## Manuscript and supplementary material

| File | Description |
| --- | --- |
| [Manuscript PDF](submission/AEO_Cert_COR_Submission.pdf) | Full research manuscript for journal consideration |
| [LaTeX source ZIP](submission/AEO_Cert_COR_Submission_LaTeX.zip) | Manuscript sources, bibliography and figures |
| [Supplementary material ZIP](submission/AEO_Cert_COR_Supplementary_Material.zip) | Supplementary proofs, protocols, detailed tables and verification evidence |
| [Highlights](submission/AEO_Cert_COR_Highlights.txt) | Principal research contributions |

## Revised computational evaluation

| Experimental component | Attempts | Optimal-status | Infeasible | Timeouts |
| --- | ---: | ---: | ---: | ---: |
| Comparative experiments | 1,864 | 1,081 | 20 | 763 |
| Development ablations | 224 | 209 | 0 | 15 |
| Synthetic restoration experiments | 72 | 52 | 10 | 10 |
| **Total** | **2,160** | **1,342** | **30** | **788** |

These figures describe the revised computational evaluation, excluding the separately archived 300 original baseline runs and their independent repeat.

On 176 held-out instances, adaptive AEO-Cert decided 140, fixed batch separation 135, and direct circuit MILP 147. Independent enumeration of 12,288 designs established exact objectives or infeasibility across twelve synthetic restoration cases (ten feasible and two infeasible). The archive also preserves 56 independent small-instance references. Timeouts, failures and the interrupted launch and recovery are retained.

Direct circuit MILP is the stronger observed overall comparator. The adaptive controls do not establish uniform superiority; the restoration cases are synthetic, not calibrated industrial observations. These distinctions are discussed in the manuscript.

## Computational reproducibility

The [reproducibility package](reproducibility/) contains the preserved original baseline, enhanced implementation, mathematical validation, generated and transformed public benchmark instances, comparative results, statistical analysis, ablation experiments and restoration application evidence.

- [Reproduction documentation](reproducibility/README.md)
- [24 scientific archive volumes](reproducibility/archives/)
- [Payload manifest](reproducibility/payload_manifest.json)
- [Archive integrity checksums](reproducibility/SHA256SUMS)
- [Restoration and verification script](reproducibility/restore_and_verify.py)
- [Citation metadata](reproducibility/CITATION.cff)
- [Immutable evaluated reproducibility archive](https://github.com/drmaka/MACS/tree/e6b4cd005a3952537643f5994ab4d27453497dde/AEO/reproducibility)

The code and evidence are publicly available for scholarly inspection. PACE 2025 raw inputs are not redistributed; the archive provides pinned upstream links and checksum-verifying retrieval scripts. No DOI has been assigned to this computational archive.

Use a disposable checkout to restore and verify the revised evidence:

```sh
cd AEO/reproducibility
python restore_and_verify.py --dest reproduced
python -m pip install -r requirements.txt
```

The reproduction documentation describes the original computational environment, individual verification commands, and fresh execution procedures. Fresh timings or resource-limited outcomes may differ; archived records underlie the manuscript.

## Original baseline study (preserved separately)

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

### Original baseline files

- [DESIGN.md](DESIGN.md): mathematical definition, termination and certificate arguments.
- [RELATED_WORK.md](RELATED_WORK.md): comparison with established implicit hitting sets, logic-based Benders, strong planning and fault-tree methods.
- [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md): original fixed benchmark design.
- [src/](src/): circuit solvers, benchmark generator, recursive evaluator, audit, reference calculations, and table/paired-comparison generators.
- [tests/](tests/): regression and exhaustive checks.
- [instances.zip](instances.zip): complete 60 original generated JSON instances.
- [results/](results/): complete raw runs, compressed certificate ledger, independent verification, execution receipts and derived tables.
- [figures/](figures/): figure sources.
- [SHA256SUMS](SHA256SUMS): original baseline file integrity register (with the current README checksum).

### Original baseline reproduction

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
