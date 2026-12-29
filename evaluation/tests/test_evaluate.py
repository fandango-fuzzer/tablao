"""evaluate.sh: the default number of workers."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _default_workers(cgroup: Path) -> int:
    script = (ROOT / "evaluate.sh").read_text()
    function = re.search(r"^default_workers\(\) \{.*?^\}$", script, re.S | re.M).group(0)
    completed = subprocess.run(
        ["bash", "-c", f"set -euo pipefail\n{function}\ndefault_workers"],
        capture_output=True, text=True, check=True, env={"CGROUP_ROOT": str(cgroup),
                                                         "PATH": "/usr/bin:/bin:/usr/sbin"})
    return int(completed.stdout)


def test_workers_follow_a_cgroup_cpu_quota_and_memory_limit(tmp_path):
    unlimited = _default_workers(tmp_path / "none")
    if unlimited < 3:
        pytest.skip("too few cores here to see a quota")
    (tmp_path / "cpu.max").write_text("max 100000\n")
    assert _default_workers(tmp_path) == unlimited
    (tmp_path / "cpu.max").write_text("250000 100000\n")  # docker --cpus 2.5
    assert _default_workers(tmp_path) == 2
    (tmp_path / "memory.max").write_text(f"{5 * 1024 ** 3}\n")  # docker --memory 5g
    assert _default_workers(tmp_path) == 1


def test_defects_mode_runs_rq4s_instruments_and_then_the_tables(tmp_path):
    out = tmp_path / "campaign"
    (out / "p1").mkdir(parents=True)
    (out / "analysis").mkdir()
    (out / "peach" / "Free").mkdir(parents=True)
    (out / "peach" / "Default").mkdir()
    (out / "analysis" / "TABLES.md").write_text("tables\n")
    log = tmp_path / "calls"
    python = tmp_path / "python"
    python.write_text(
        f'#!/bin/sh\necho "$1 $2" >> "{log}"\n'
        'if [ "$1" = scripts/paper_figures.py ]; then\n'
        '  mkdir -p "$3"\n'
        '  for name in eval_discovery eval_codeclasses eval_ablation; do\n'
        '    printf x > "$3/$name.pdf"\n'
        '  done\n'
        'fi\n')
    python.chmod(0o755)
    completed = subprocess.run(
        [str(ROOT / "evaluate.sh"), "defects", str(out)], capture_output=True, text=True,
        env={"PYTHON": str(python), "WORKERS": "1", "PATH": "/usr/bin:/bin"})
    assert completed.returncode == 0, completed.stderr
    assert [line.split()[0] for line in log.read_text().splitlines()] == [
        "scripts/defects.py", "peach/rq4.py", "scripts/analyze.py",
        "peach/analyze.py", "peach/coverage.py", "peach/branches.py",
        "scripts/figures.py", "scripts/paper_figures.py", "scripts/bug_catalog.py",
        "scripts/paper.py", "scripts/paper_tables.py", "scripts/claims.py",
        "scripts/render_assets.py"]
    assert f"Paper outputs: {out}/analysis/paper" in completed.stdout
