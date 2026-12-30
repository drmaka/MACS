# Computational provenance and verification

The original research revision is:

[drmaka/Open-Letter, commit 10f5fa69c639ceee9338557a1635585030ca9766](https://github.com/drmaka/Open-Letter/commit/10f5fa69c639ceee9338557a1635585030ca9766).

The reference enumerator, independent graph solver, checker, synthetic inputs, four predecessor programs, prototype tests, experimental scripts, results and execution receipts are retained from this immutable source. The independent study used the earlier reference baseline at commit `2b1537008ae304f824e417cb7b07628bdeb62bd5`.

The fifty original source files selected for the computational archive were each checked against the corresponding Git blob at the immutable source revision. Forty-four are byte-identical in this publication package, including all executable code, archived result data and original execution receipts. Six scientific documentation or bibliography files have limited editorial changes to remove internal project administration and clarify the scope of the earlier reference implementation. The mapping, source and archive Git blob IDs, and SHA-256 hashes appear in [SOURCE_PROVENANCE.tsv](SOURCE_PROVENANCE.tsv). The source execution receipts retain their original hash records and directory labels; administrative status records and historical readme drafts are not republished.

The broader [ACVM V2 mathematical specification](mathematical_model/ACVM_V2_formal_specification.md) is adapted editorially from [the original formal specification](https://github.com/drmaka/Open-Letter/blob/10f5fa69c639ceee9338557a1635585030ca9766/revised/acvm_v2/GATE2_FORMAL_SPECIFICATION_V2.md), original Git blob `f10b66b21d3ca1e17a3c2bc6d7c7d637683e0917`. Its mathematical assumptions, analytical proofs and counterexamples are retained, but the broader specification is not the executed bounded benchmark. The paper bibliography and figure fragments accompany the supplied final research manuscript; they are not independently executed models.

## Standalone reproducibility check

A fresh copy of the publication package was executed in Python 3.12.16 with NumPy 2.3.5 and SciPy 1.17.0. Both research runners completed successfully. The 14 prototype tests, 20 reference tests and 23 graph/checker tests all passed, and each of the four predecessor scripts completed successfully. Twelve CSV result tables matched all original scientific rows after excluding machine-specific timing fields. Six result JSON files matched their original scientific contents after excluding timing fields; five matched byte for byte.

The [fresh execution and comparison record](verification/reproduction.json) contains the actual command outputs, exit statuses and comparison details. The original archived results and execution receipts were not overwritten.

The checksum manifest `SHA256SUMS` identifies the contents of the standalone archive. It excludes itself.

No book manuscript or source in the originating repository was changed by this publication transfer.
