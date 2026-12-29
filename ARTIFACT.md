# Artifact guide

This guide reproduces the evaluation of *Language-Based Partition Testing* (ICST 2027).

## Purpose

The artifact holds Tablao, the eight specifications, the baselines (Fandango 1.3.2 and Peach
3.1.124), all measurement code and the recorded runs. We apply for the badges **Artifact
Available** and **Artifact Reviewed**:

- *Documented*: this guide, the [user guide](docs/USAGE.md) and [`evaluation/README.md`](evaluation/README.md).
- *Consistent and complete*: `tables` recomputes every table, figure and number of the paper, and
  `CLAIMS.md` checks each claim.
- *Exercisable*: `smoke` runs the experiments in minutes, `full` repeats the paper's campaign, and the
  test suite covers the engine and the harness. One part of RQ4 has recorded results only
  ([see below](#what-to-know)).

## Provenance

The source is <https://github.com/fandango-fuzzer/tablao>. The code is under the Apache License 2.0;
[NOTICE](NOTICE) lists the third-party parts and their licenses.

## Data

[`evaluation/results/campaign`](evaluation/results/campaign/README.md) holds the recorded runs of the
paper (590 MB). All inputs are generated; there are no personal data. No step needs a
paid service.

## Setup

- Docker, on Linux or macOS. Nothing else is installed on the host. We ran everything on ARM64; the
  [`artifact` workflow](.github/workflows/artifact.yml) builds the image and runs `smoke` on x86-64.
- 25 GB of free disk space, and a network connection to build the image.
- 16 GB of memory for Docker. `full` runs one job per 5 GB of memory, up to one per core but one.

The times below are from an Apple M2 Max with 12 cores and 47 GiB of memory for Docker.

## Usage

Run all commands from the root of the repository.

| | Step | Time | Expected result |
|---|---|---|---|
| 1 | Build the image | 10 min | the image `tablao` |
| 2 | `check` | 20 s | `all checks passed` |
| 3 | `tables` | 7 min | `claims: 51 of 51 hold` |
| 4 | `smoke` | 12 min | `verification passed` |
| 5 | `full` (optional) | about 40 h | `verification passed` |

```bash
docker build -f evaluation/Dockerfile -t tablao .
docker run --rm tablao check
docker run --rm -v "$PWD/evaluation/results:/tablao/evaluation/results" tablao tables
docker run --rm -v "$PWD/evaluation/results:/tablao/evaluation/results" tablao smoke
docker run --rm -v "$PWD/evaluation/results:/tablao/evaluation/results" tablao full
```

- `tables` recomputes the paper's tables, figures and numbers from the recorded runs in
  `evaluation/results/campaign`.
- `smoke` runs the experiments with 2 seeds and short time limits, and writes to
  `evaluation/results/smoke`. It shows that all stages work; its numbers are too small to compare
  with the paper's.
- `full` repeats the paper's campaign with 30 seeds and writes to `evaluation/results/full`. It
  resumes where it stopped if it is interrupted. Numbers that depend on time vary with the machine,
  and `CLAIMS.md` reports the claims that do not hold in the new runs.

### Where to find the paper's results

All paths are below `evaluation/results/campaign/analysis/`.

| Paper | File |
|---|---|
| Every claim, with its measured values | `CLAIMS.md` |
| Table I, specifications and classes | `paper/tables/table1-subjects.pdf` |
| Table II, classes and branches against Fandango and Peach | `paper/tables/table2-coverage.pdf` |
| Table III, partitioning and turns | `paper/tables/table3-ablation.pdf` |
| Table IV, bugs and vulnerabilities | `paper/tables/table4-defects.pdf`, from [`BUGS.md`](BUGS.md) |
| Discovery curves, code of the classes, ablation (figures) | `paper/figures/eval_*.pdf` |
| Numbers in the text | `paper/numbers.tex`, `paper/text-numbers.tex` |

### What to know

- **Bugs need a manual step.** The scripts find deviations between implementations. We examined
  their causes by hand, and [`BUGS.md`](BUGS.md) lists the confirmed ones with their status upstream.
  The scripts count from this list.
- **Some findings are not named.** `BUGS.md` names a reader once its vulnerability is fixed or public,
  and once the report of its bug is public.
- **The third-party readers are not in this version.** RQ4 replays the inputs through the
  implementations of each format and through 176 third-party readers. The results of both are
  recorded here, and `tables` computes all of the paper's numbers from them. The code that runs the
  readers is left out, and their results use numbers instead of names, because they could point to
  vulnerabilities that are not fixed yet. We will add both once the vulnerabilities are fixed or public.
- **Tests.** `docker run --rm --entrypoint ./test.sh tablao` runs the test suite (1,755 tests, 3 min).
- **Other uses.** The [user guide](docs/USAGE.md) shows how to run Tablao on your own
  specification. [`evaluation/README.md`](evaluation/README.md) describes the commands, outputs and
  code of the evaluation.
