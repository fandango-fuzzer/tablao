"""Fandango 1.3.2 reads a specification anew every time, whether or not its cache is asked for:
the outputs are the same, and no cache is written."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SPEC = """
<start> ::= <header> <body>
<header> ::= <len>
<len> ::= <digit>
<body> ::= <item>{1,5}
<item> ::= "a" | "b" | "c" <digit>
<digit> ::= "0" | "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9"

def width(body):
    return len(str(body))

where int(<len>) == width(<body>) % 10
"""


_GENERATE = """
import logging, random, sys
from fandango.api import Fandango
random.seed(0)
fan = Fandango(sys.argv[1], logging_level=logging.CRITICAL, use_stdlib=False,
               use_cache=sys.argv[2] == "cache")
from harness.arms import FANDANGO_ARMS
algorithm, options = FANDANGO_ARMS[sys.argv[3]]
settings = {"tablao_options": options} if options else {}
fan.init_population(algorithm=algorithm, random_seed=0, **settings)
outputs = []
for tree in fan.generate_solutions():
    outputs.append(tree.to_bytes().hex())
    if len(outputs) == 12:
        break
print(" ".join(outputs))
"""


@pytest.mark.parametrize("arm", ["fandango", "tablao"])
def test_outputs_are_the_same_with_and_without_the_cache(tmp_path, arm):
    def run(mode):
        env = dict(os.environ, PYTHONHASHSEED="0", XDG_CACHE_HOME=str(tmp_path),
                   PYTHONPATH=f"{ROOT.parent / 'fandango/src'}:{ROOT}")
        return subprocess.run(
            [sys.executable, "-c", _GENERATE, SPEC, mode, arm],
            env=env, check=True, capture_output=True, text=True, timeout=600,
        ).stdout

    fresh = run("fresh")
    assert len(fresh.split()) == 12
    assert run("cache") == fresh and run("cache") == fresh
    assert not list(tmp_path.rglob("*.pickle"))
