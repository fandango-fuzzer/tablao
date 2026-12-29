"""Pytest configuration for the tests.

Activates Fandango's beartype runtime type-checking before the Tablao package is
imported, so the tests run under the same contract checking used during development.
(Trimmed from Fandango's own test conftest to just what these tests need.)
"""

import os
import sys
from pathlib import Path

import pytest

# Direct `python -m pytest` must also use the checked-out engine. A non-editable
# install in an existing .venv can otherwise silently run obsolete source.
VENDORED_SRC = Path(__file__).resolve().parents[2] / "fandango" / "src"
if str(VENDORED_SRC) not in sys.path:
    sys.path.insert(0, str(VENDORED_SRC))

from fandango.beartype import activate_beartype


def pytest_configure(config: pytest.Config) -> None:
    os.environ["FANDANGO_RAISE_ALL_EXCEPTIONS"] = "1"
    os.environ["FANDANGO_DISABLE_UPDATE_CHECK"] = "1"
    if not os.environ.get("FANDANGO_FORCE_SKIP_BEARTYPE", False):
        os.environ["FANDANGO_RUN_BEARTYPE"] = "1"
        activate_beartype()
