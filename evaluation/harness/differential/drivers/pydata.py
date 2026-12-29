"""Python implementations of JSON for the differential harness, behind the driver line
protocol (harness/differential/core.py):

    build/differential/venv/bin/python -I pydata.py <implementation> <file>...

prints one line per file: `<index> TAB ok TAB <json>`, `<index> TAB reject TAB <message>`, or
`<index> TAB crash TAB <message>` when the library raised an exception outside its documented
error types. The value shape is that of drivers/json.h. The file is self-contained because
it runs with `-I`; it is separate from pydriver.py so that the two can change independently.
"""
from __future__ import annotations

import json
import sys


def _hex(text: str) -> str:
    return text.encode("utf-8", "surrogatepass").hex()


# JSON ---------------------------------------------------------------------------------------


def _json_tree(value):
    if value is None:
        return {"null": True}
    if value is True or value is False:
        return {"bool": value}
    if isinstance(value, int):
        return {"number": str(value)}
    if isinstance(value, float):
        return {"number": repr(value)}
    if isinstance(value, str):
        return {"string": _hex(value)}
    if isinstance(value, list):
        return {"array": [_json_tree(item) for item in value]}
    if isinstance(value, dict):
        return {"object": [[_hex(key), _json_tree(item)] for key, item in value.items()]}
    raise TypeError(f"unexpected JSON value {type(value).__name__}")


def ujson(data: bytes):
    """ujson (UltraJSON) into Python objects: a dict keeps the last value of a duplicated
    name; integers are Python ints, other numbers floats."""
    import ujson as library
    return _json_tree(library.loads(data))


IMPLEMENTATIONS = {
    "ujson": (ujson, "ujson.JSONDecodeError ValueError"),
}


def _expected(names: str) -> tuple[type, ...]:
    import builtins
    import importlib
    classes = []
    for name in names.split():
        module, _, attribute = name.rpartition(".")
        if not module:
            classes.append(getattr(builtins, name))
            continue
        classes.append(getattr(importlib.import_module(module), attribute))
    return tuple(classes)


def _exit_on_fatal_signals() -> None:
    """A crash inside a compiled extension must not raise a macOS crash report: libc's _exit
    is installed as the handler of the fatal signals (as in pydriver.py)."""
    import ctypes
    import signal
    libc = ctypes.CDLL(None)
    libc.signal.argtypes = [ctypes.c_int, ctypes.c_void_p]
    handler = ctypes.cast(libc._exit, ctypes.c_void_p)
    for signum in (signal.SIGSEGV, signal.SIGBUS, signal.SIGABRT, signal.SIGFPE,
                   signal.SIGILL):
        libc.signal(int(signum), handler)


def main() -> None:
    _exit_on_fatal_signals()
    name, paths = sys.argv[1], sys.argv[2:]
    function, errors = IMPLEMENTATIONS[name]
    expected = _expected(errors)
    sys.setrecursionlimit(10000)
    for index, path in enumerate(paths):
        with open(path, "rb") as source:
            data = source.read()
        try:
            value = function(data)
        except expected as error:
            line = f"{index}\treject\t{type(error).__name__}: {error}"[:500]
        except Exception as error:  # outside the library's documented errors
            line = f"{index}\tcrash\tpython {type(error).__name__}: {error}"[:500]
        else:
            line = f"{index}\tok\t{json.dumps(value, allow_nan=False)}"
        sys.stdout.write(line.replace("\n", " ") + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
