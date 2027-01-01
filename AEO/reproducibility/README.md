# AEO-Cert: bounded failure-certificate decomposition

Mohammad Amir Khusru Akhtar — Usha Martin University, Angara, Ranchi 835103, Jharkhand, India.

Computational reproducibility package for **Bounded failure-certificate decomposition for minimum-cost causal capability selection**.

The original AEO-Cert baseline remains in the parent AEO directory. This release contains a self-contained copy of the original baseline source/results and the extended positive-circuit and finite-horizon information-state implementation, independently verified benchmarks, comparative runs, statistical analyses, development ablations and synthetic restoration cases.

## Contents and verification

- `archives/`: independent ZIP volumes organized by scientific component. Each preserves the relative import and data paths used by the executed source. The `aeo/revision/GATE_*` directory names inside the volumes identify the fixed historical source layout; they are not editorial stages for readers.
- `payload_manifest.json`: every extracted member's SHA-256 and size, plus the original SHA where a scientific protocol's administrative wording or a checksum list was cleaned. Raw experiment receipts, outcomes, failure records and reference data retain their original bytes.
- `SHA256SUMS`: integrity of the release files.
- `restore_and_verify.py`: standard-library integrity and archive accounting; reconstructs a local reproduction directory, checks result archives and compares scheduled run counts.
- `requirements.txt`: numerical dependencies used in the experiments.

From this directory, run:

```sh
python restore_and_verify.py --dest reproduced
python -m pip install -r requirements.txt
```

The numerical environment was Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 (bundled HiGHS 1.8.0), Matplotlib 3.10.8 for plots. Use a separate working copy to run tests or experiments; never overwrite the archived receipt data. In the restored directory, baseline files are in `aeo/certified_search`; enhanced algorithm in `aeo/revision/GATE_03`; mathematical/causal checks in `GATE_04`; benchmark transformations in `GATE_05`; timed comparative experiment in `GATE_06`; statistical/ablation in `GATE_07`; restoration application in `GATE_08`.

Example independent checks from the restored directory:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cd aeo/certified_search
unzip -n instances.zip
PYTHONPATH=src python -m unittest discover -s tests -v
cd ../revision/GATE_03
python -m unittest discover -s tests -v
cd ../GATE_04
python -m unittest discover -s tests -v
python verify_archive.py
cd ../GATE_05
python src/test_transformations.py
cd ../GATE_06
python src/verify_checkpoints.py results/checkpoint_[0-9][0-9] --exact results/exact_n16_all.jsonl
cd ../GATE_07
python src/audit_gate7.py
cd ../GATE_08
python src/negative_tests.py
```

For reproduction of benchmark input construction, retrieve PACE 2025 files at the pinned sources with `GATE_05/src/rehydrate_public.py /path/to/pace25`. The source manifest specifies exact hashes; upstream PACE 2025 raw files are not redistributed here because redistribution permission was not established. PACE 2018 licensed inputs and attribution are included. The experiment protocol in `GATE_06/EXECUTION_PROTOCOL.md`, predeclared schedules and later analysis/application protocols describe budgets, solver options, sampling and limits. For a fresh timed run, from the comparative directory:

```sh
python src/watchdog.py --hs-dir /path/to/pace25 --runtime-dir /path/to/new/runtime --workers 6 --start-seq 1 --end-seq 1864
```

Run duration and outcomes may vary with hardware and resource contention. No attempt should be discarded on failure. Archived records, not fresh timings, underlie the manuscript. The 1,864 comparative scheduled attempts include 1,081 optimal-status, 20 independently verified infeasible and 763 timeout receipts. An original interrupted launch and recovery are retained. The 224 ablations contain 209 optimal-status and 15 timeouts; the 72 application attempts contain 52 optimal, 10 infeasible and 10 timeouts. Fifty-six independent small-instance references remain available. The original 300-attempt baseline and its independent repeat are also retained separately.

Direct circuit MILP is the stronger observed overall comparator; the adaptive controls do not demonstrate uniform superiority. The restoration examples are synthetic rather than calibrated plant observations. Code and evidence are provided for scholarly inspection under the existing repository copyright notice; third-party rights and licences remain unchanged.
