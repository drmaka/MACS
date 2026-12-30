# Computational provenance and verification

The public MACS archive retains the reference enumerator, independent graph solver, checker, synthetic inputs, four predecessor programs, prototype tests, experimental scripts, results and execution receipts. Earlier computational source identities were checked when establishing this archive. The executable source files, input data, archived numerical results and original execution receipts remain unchanged.

The public archive includes the broader [ACVM V2 mathematical specification](mathematical_model/ACVM_V2_formal_specification.md), the restricted reference-model contract, the graph formulation and literature evidence. The broader specification is not the executed bounded benchmark. The paper bibliography and figure fragments accompany the research manuscript; they are not independently executed models. Editorial changes to the supporting documentation do not affect computational semantics or numerical results.

The current public archive file identities for the computational package are recorded in [SOURCE_PROVENANCE.tsv](SOURCE_PROVENANCE.tsv). The original execution receipts contain their original input and artifact checksums; the current `SHA256SUMS` records the current public files, including updated documentation. Historical receipt hashes for earlier documentation versions are not intended to match subsequently edited text.

## Standalone reproducibility check

A fresh copy of the publication package was executed in Python 3.12.16 with NumPy 2.3.5 and SciPy 1.17.0. Both research runners completed successfully. The 14 prototype tests, 20 reference tests and 23 graph/checker tests all passed, and each of the four predecessor scripts completed successfully. Twelve CSV result tables matched all original scientific rows after excluding machine-specific timing fields. Six result JSON files matched their original scientific contents after excluding timing fields; five matched byte for byte.

The [fresh execution and comparison record](verification/reproduction.json) contains the actual command outputs, exit statuses and comparison details. The original archived results and execution receipts were not overwritten.

The checksum manifest `SHA256SUMS` identifies the contents of the standalone archive. It excludes itself.
