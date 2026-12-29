# The paper's campaign

The recorded runs behind every number of the paper: 30 seeds per generator, format, ablation and
rewrite, made in December 2026 on an Apple M2 Max (12 cores,
47 GiB of memory for Docker, 9 workers). Fandango and Tablao are version 1.3.2, Peach is 3.1.124.

- `analysis/CLAIMS.md` lists every claim with its measured values; `analysis/paper/` holds the
  tables, figures and numbers. `./evaluate.sh tables` recomputes both from the runs.
- Peach's seeds 0 to 9 are from an earlier campaign with the same Peach version, pits and time
  budget. Peach does not depend on Tablao, so these runs were kept.
- `readers/RQ4.json` and `peach/Free/RQ4/RQ4.json` hold the results of the 176 third-party readers.
  A signature is one reader and how it departs from the others. The signatures have numbers in random
  order instead of names; the [artifact guide](../../../ARTIFACT.md#what-to-know) says why. Four of them
  carry the ID of a public finding in [`BUGS.md`](../../../BUGS.md), which the paper's text counts by runs.
- `MANIFEST.json` and `STAMP.json` record the code that made the runs. Later changes to the
  repository do not affect them: `--algorithm tablao` now selects the paper's algorithm by default,
  which the runs selected by an option, `scripts/claims.py` and documentation were added, and the
  code that runs the third-party readers was left out. The inputs that `smoke` generates with the
  current code equal the first inputs of these runs.
