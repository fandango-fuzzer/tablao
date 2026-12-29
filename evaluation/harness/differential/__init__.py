"""Differential testing of format implementations on valid inputs.

core.py holds the format-independent parts (outcomes, batch execution, comparison),
values.py the normalized values of each family of formats, registry.py the implementations
of each format, run.py the command line. fetch.py and build.sh obtain and build
the third-party implementations into build/differential/ (not tracked).
"""
