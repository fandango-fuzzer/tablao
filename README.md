# Tablao: Language-Based Partition Testing

Tablao generates test inputs from a [Fandango](https://github.com/fandango-fuzzer/fandango)
specification, a grammar with constraints written in Python. It

1. **partitions** the input language into equivalence classes, which it infers from the choices
   in the grammar and the constraints;
2. **constructs** valid inputs of each class, with lengths, checksums and offsets computed; and
3. **takes turns**: each class gives one input before any class gives a second.

A few inputs then cover what the specification distinguishes. The first 30 PNG files, for example,
hold all 30 valid combinations of color type, bit depth and interlacing.

This repository holds Tablao, which is part of a copy of Fandango 1.3.2, and the evaluation of the
paper *Language-Based Partition Testing* (ICST 2027).

## Installation

Tablao needs Python 3.11 or later.

```bash
git clone https://github.com/fandango-fuzzer/tablao.git
cd tablao
python3 -m venv .venv && source .venv/bin/activate
pip install ./fandango
```

The clone downloads 400 MB, most of it the recorded runs of the paper. To get only the tool and the
specifications (10 MB), replace the first two lines with:

```bash
git clone --filter=blob:none --sparse https://github.com/fandango-fuzzer/tablao.git
cd tablao && git sparse-checkout set fandango docs examples evaluation/specs
```

## Quick start

Generate 30 PNG files, one per class (about 20 seconds):

```bash
fandango fuzz -f evaluation/specs/png_large.fan --algorithm tablao -n 30 -d pngs --filename-extension .png
```

`--algorithm tablao` selects Tablao; without it, the same command runs Fandango's own algorithm.
From Python:

```python
from fandango import Fandango

with open("examples/record.fan") as spec:
    fan = Fandango(spec)

for tree in fan.fuzz(algorithm="tablao", desired_solutions=10, random_seed=0):
    print(bytes(tree))
```

The [user guide](docs/USAGE.md) shows how to use your own specification, see its classes and set
the options.

## Reproducing the paper

All experiments run in one Docker image:

```bash
docker build -f evaluation/Dockerfile -t tablao .
docker run --rm -v "$PWD/evaluation/results:/tablao/evaluation/results" tablao tables
```

`tables` recomputes every table, figure and number of the paper from the recorded runs, and checks
each claim. The [artifact guide](ARTIFACT.md) lists all steps with their times and expected results.

## Structure

| Path | Contents |
|---|---|
| [`docs/USAGE.md`](docs/USAGE.md), `examples/` | How to use Tablao |
| [`fandango/`](fandango/src/fandango/evolution/algorithm/tablao/README.md) | Fandango 1.3.2 with Tablao in `src/fandango/evolution/algorithm/tablao/` |
| [`ARTIFACT.md`](ARTIFACT.md) | How to reproduce the paper |
| [`evaluation/`](evaluation/README.md) | Specifications, parsers, harness, scripts and recorded runs |
| [`BUGS.md`](BUGS.md) | The bugs and vulnerabilities found, with links to the reports and fixes |

## Citation

```bibtex
@inproceedings{zamudio2027tablao,
  title     = {Language-Based Partition Testing},
  author    = {Zamudio Amaya, Jos{\'e} Antonio and Krodinger, Lukas and Fraser, Gordon and Zeller, Andreas},
  booktitle = {IEEE International Conference on Software Testing, Verification and Validation (ICST)},
  year      = {2027}
}
```

## License

Apache License 2.0 ([LICENSE](LICENSE)). The copy of Fandango in `fandango/` keeps the EUPL 1.2, and
other third-party parts keep their own licenses ([NOTICE](NOTICE)).
