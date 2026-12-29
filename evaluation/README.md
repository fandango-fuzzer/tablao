# Evaluation

Run the commands below from the repository root. One image contains Fandango 1.3.2 with
Tablao, Peach Community 3.1.124, eight instrumented parsers, the independent validity checks
and labelers, and the harness for the implementations of each format.

```sh
docker build -f evaluation/Dockerfile -t tablao .
docker run --rm tablao check
docker run --rm -v "$PWD/evaluation/results:/tablao/evaluation/results" tablao smoke
docker run --rm -v "$PWD/evaluation/results:/tablao/evaluation/results" tablao full
docker run --rm -v "$PWD/evaluation/results:/tablao/evaluation/results" tablao tables
```

| Command | Result |
| --- | --- |
| `check` | Check installed generators, parsers, and implementations. |
| `smoke` | Exercise every stage on small budgets in `results/smoke`. |
| `full` | Run all experiments in `results/full`. |
| `tables [DIR]` | Recompute analysis, coverage, tables, and figures from saved inputs, and check the paper's claims; default `results/campaign`. |
| `defects [DIR]` | Replay saved inputs, including Peach's, through the implementations of RQ4, then regenerate outputs. |

The entry point is `evaluation/evaluate.sh`. In the container its working directory is
`/tablao/evaluation`. Set `OUT` to select another result directory and `WORKERS` to limit
parallelism. Automatic worker selection respects Docker CPU and memory limits. Each shared-engine run has
a 5 GB memory ceiling. The [artifact guide](../ARTIFACT.md) lists
the time each command takes.
Repeated commands resume completed stages; records from a different generation configuration
are rejected rather than combined.

## Research questions

1. **What equivalence classes does Tablao infer, and how sensitive are they to the specification's wording?**
   Infer classes and compare five equivalent rewrites.
2. **How does Tablao compare with Fandango and Peach in equivalence-class and parser-code coverage?**
   Measure input and time budgets, class frequencies, branch coverage, and class/code associations.
3. **What do partitioning and turns each add to Tablao?**
   Compare NoPart, NoTurns, and Tablao, including throughput, long runs, and class-budget sensitivity.
4. **Which bugs and vulnerabilities do these class gains expose, and why?**
   Replay the first 300 valid inputs through implementations and readers and relate deviations to
   the adjudicated findings catalog. The replay through the 176 third-party readers has recorded
   results only; the [artifact guide](../ARTIFACT.md#what-to-know) says why.

The full configuration uses seeds 0–29 throughout. A separate three-seed pilot determines
each format's time budget. Smoke uses seeds 0–1 and shortened budgets. Both use the same stage
implementations. Peach uses the `Free` pit test, legal-value hints, computed-field fixups,
and no supplied sample files. Its saved inputs enter the same coverage and defect harnesses.

## Outputs

All outputs are below the chosen result directory:

- `pilot/`, `p1/`, `p2/`, `long/`: shared-engine generation records and saved valid inputs.
- `specs/`: specification rewrite and inference measurements.
- `peach/Free/`: Peach records, valid inputs, coverage, and `RQ4/` replay results.
- `readers/`: the recorded results of the third-party readers, without their names (only in
  `results/campaign`).
- `analysis/CLAIMS.md`: every claim of the paper, whether it holds, and its measured values.
- `analysis/DECISION.json`, `analysis/TABLES.md`: measurements and statistical comparisons.
- `analysis/paper/numbers.tex`, `text-numbers.tex`: numeric LaTeX macros.
- `analysis/paper/tables/table1-subjects.tex` through `table4-defects.tex`: the paper tables, also rendered as PDFs.
- `analysis/paper/figures/eval_discovery.pdf`, `eval_codeclasses.pdf`, `eval_ablation.pdf`:
  the experimental figures; `figure1-specification.pdf` and `figure2-approach.pdf` reproduce
  the explanatory diagrams.
- `analysis/paper/paper-values.json`, `prose-values.json`: referenced and derived prose values.
- `MANIFEST.json`, `STAMP.json`: source fingerprints and environment information.
- `VERIFICATION.json`: completeness checks for a smoke or full campaign.

Generation and replay produce deviations, not automatically confirmed bugs. [`BUGS.md`](../BUGS.md) is the
adjudicated catalog; its counts and generator attribution are exported separately in
`analysis/paper/bugs-summary.json`. Raw records retain their original seeds and measurements.

## Layout

`scripts/` orchestrates and analyzes the experiment; `harness/` supplies oracles, labelers,
coverage and replay; `specs/` holds grammars; `peach/` holds pits and replay support;
`csubjects/` holds instrumented parser sources; `data/` holds pinned dependencies;
`tests/` tests the engine and evaluation. Run the suite with
`docker run --rm --entrypoint ./test.sh tablao`.
