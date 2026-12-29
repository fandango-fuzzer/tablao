# Peach baseline

The main evaluation runs Peach Community 3.1.124 through `evaluate.sh`; no separate image is
needed. `run.py` saves valid inputs, `analyze.py` measures class coverage, `coverage.py` and
`branches.py` measure parser coverage, and `rq4.py` replays both defect harnesses.

Pits use legal-value hints for free fields, relations and fixups for derived fields, and
valid defaults selected from the specifications' first legal alternatives. No sample files
are supplied. The `Free` test disables element removal, duplication, and swapping; optional
parts remain mutable through array mutators. `express.py` checks non-default classes.

Each logical seed maps to a distinct Peach seed using a stride of 100,000,007. Control
iterations are excluded. Thirty independent seeds run for ten minutes per format in the
full configuration. Stored labels and validity checks use the same format harness as the
other generators.
