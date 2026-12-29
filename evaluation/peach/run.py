#!/usr/bin/env python3
"""Run Peach 3 on a pit for a budget per seed and label every input it writes.

    PYTHONPATH=. .venv/bin/python peach/run.py wave_large --seeds 0-29 --seconds 600 --out DIR

Each seed runs with Mono in the evaluation image. Peach writes one file per
iteration (its FilePerIteration publisher) and one `.Control` file per control iteration,
which replays the pit's defaults and is not an input. Peach 3 seeds iteration i of a run
with seed s from s + i, so runs with seeds s and s + 1 repeat each other one iteration apart;
seed n of this script is Peach's seed n * SEED_STRIDE, which keeps the runs' iterations
apart for any run shorter than SEED_STRIDE iterations. The budget starts when the first file
appears (Peach's setup, parsing the pit, is not charged, as for the other generators) and the
process is stopped when it ends. Every input is then checked by the subject's oracle and
labelled by its labeller (harness/formats/<subject>.py), and `<out>/<subject>/seed_<n>.json`
records, per input in Peach's order, its arrival time in seconds after setup and its declared
class (None when invalid), and `<out>/<subject>/seed_<n>.valid.json.gz` the valid inputs
themselves (index into the inputs, class, bytes in hex), so that their coverage can be
measured later. The input files are deleted after labelling unless --keep.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import gzip
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from harness import formats

ROOT = Path(__file__).resolve().parent
PITS = {"wave_large": "wave.xml", "png_large": "png.xml", "bmp_large": "bmp.xml",
        "tga_large": "tga.xml", "tar_large": "tar.xml", "cbor_large": "cbor.xml",
        "json_large": "json.xml", "xml_large": "xml.xml"}
PEACH_EXE = Path(os.environ.get("PEACH_EXE", "/opt/peach/Peach.exe"))
SEED_STRIDE = 100_000_007


def _seeds(text: str) -> list[int]:
    first, _, last = text.partition("-")
    return list(range(int(first), int(last or first) + 1))


def run_seed(subject: str, seed: int, seconds: float, out: Path, keep: bool,
             test: str = "Free") -> dict:
    record = out / subject / f"seed_{seed}.json"
    valid = out / subject / f"seed_{seed}.valid.json.gz"
    if record.exists() and valid.exists():
        previous = json.loads(record.read_text())
        if previous.get("test") == test and previous.get("seconds") == seconds:
            return previous
    if not PEACH_EXE.is_file():
        raise FileNotFoundError(f"Peach release missing: {PEACH_EXE}")
    folder = out / subject / f"seed_{seed}"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    log = (out / subject / f"seed_{seed}.log").open("w")
    command = ["mono", str(PEACH_EXE), f"-DOUT={folder.resolve()}", "--seed",
               str(seed * SEED_STRIDE), PITS[subject], test]
    process = subprocess.Popen(command, cwd=ROOT / "pits",
                               stdout=log, stderr=subprocess.STDOUT)
    try:
        begun = time.monotonic()
        while not any(folder.iterdir()):
            if process.poll() is not None or time.monotonic() - begun > 300:
                raise RuntimeError(f"{subject} seed {seed}: Peach wrote nothing (see {log.name})")
            time.sleep(0.2)
        start = min(p.stat().st_mtime for p in folder.iterdir())
        time.sleep(max(0.0, start + seconds - time.time()))
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        log.close()
    return label_seed(subject, seed, seconds, out, keep, test)


def label_seed(subject: str, seed: int, seconds: float, out: Path, keep: bool,
               test: str = "Free") -> dict:
    """Label the files of a seed's folder (its budget from the first file Peach wrote). A
    labeller that raises on an input counts it invalid (`labeller_errors`): the oracles were
    written for the other generators' inputs, and a truncated header can make one fail."""
    folder = out / subject / f"seed_{seed}"
    start = min(p.stat().st_mtime for p in folder.iterdir())
    spec = formats.load(subject)
    inputs = sorted((p for p in folder.iterdir() if p.suffix != ".Control" and p.stem.isdigit()),
                    key=lambda p: int(p.stem))
    records, valid, errors = [], [], 0
    for path in inputs:
        arrival = path.stat().st_mtime - start
        if arrival > seconds:
            continue
        raw = path.read_bytes()
        try:
            label = spec.class_of(raw) if spec.valid(raw) else None
        except Exception:
            label, errors = None, errors + 1
        if label:
            valid.append([len(records), label, raw.hex()])
        records.append([round(arrival, 3), label])
    record = {"subject": subject, "seed": seed, "peach_seed": seed * SEED_STRIDE, "test": test,
              "seconds": seconds,
              "inputs": records, "controls": sum(p.suffix == ".Control" for p in folder.iterdir()),
              "labeller_errors": errors}
    (out / subject / f"seed_{seed}.json").write_text(json.dumps(record) + "\n")
    with gzip.open(out / subject / f"seed_{seed}.valid.json.gz", "wt") as stream:
        json.dump(valid, stream)
    if not keep:
        shutil.rmtree(folder)
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("subject", choices=sorted(PITS))
    parser.add_argument("--seeds", type=_seeds, default=_seeds("0-29"))
    parser.add_argument("--seconds", type=float, default=600.0)
    parser.add_argument("--workers", type=int, default=10)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--keep", action="store_true", help="keep the input files")
    parser.add_argument("--relabel", action="store_true",
                        help="only label the seeds' folders left by an earlier run")
    parser.add_argument("--test", default="Free",
                        help="the pit's test: Default (every mutator) or Free (no element removal, "
                             "duplication or swap)")
    args = parser.parse_args()
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        if args.relabel:
            jobs = {pool.submit(label_seed, args.subject, seed, args.seconds,
                                args.out.resolve(), args.keep, args.test): seed
                    for seed in args.seeds}
        else:
            jobs = {pool.submit(run_seed, args.subject, seed, args.seconds,
                                args.out.resolve(), args.keep, args.test): seed
                    for seed in args.seeds}
        for job in concurrent.futures.as_completed(jobs):
            record = job.result()
            valid = [c for _t, c in record["inputs"] if c]
            print(f"{args.subject} seed {record['seed']}: {len(record['inputs'])} inputs, "
                  f"{len(valid)} valid, {len(set(valid))} classes", flush=True)


if __name__ == "__main__":
    main()
