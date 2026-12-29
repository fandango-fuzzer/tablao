import re
from pathlib import Path

from scripts.bug_catalog import catalog


BUGS = Path(__file__).resolve().parents[2] / "BUGS.md"


def test_the_summary_tables_match_the_rows():
    summary, text = catalog(BUGS), BUGS.read_text()
    for name, arm in (("Tablao", "tablao"), ("Tablao without turns", "noturns"), ("Fandango", "fandango"),
                      ("Tablao without the partition", "nopartition"), ("Peach", "peach")):
        counts = summary["arms"][arm]
        assert f"| {name} | {counts['bugs']} | {counts['vulnerabilities']} |" in text
    for label, key in (("Fixed in a release", "Fixed in"), ("Fixed, not released",) * 2,
                       ("Declined",) * 2, ("No fix yet",) * 2):
        bugs, vulnerabilities = (summary["status"][kind].get(key, 0) for kind in ("bugs", "vulnerabilities"))
        assert f"| {label} | {bugs} | {vulnerabilities} |" in text
    exclusive = text.split("## Exposed only by partitioning")[1].split("\n## ")[0]
    assert len(re.findall(r"^\| [A-Z]\d+ \|", exclusive, re.M)) == summary["partition_only"]


def test_final_adjudicated_counts_match_the_paper():
    summary = catalog(BUGS)
    assert (summary["bugs"], summary["vulnerabilities"], summary["all_four"]) == (93, 14, 85)
    assert summary["partition_only"] == 6
    assert summary["arms"] == {
        "tablao": {"bugs": 93, "vulnerabilities": 14, "unique": 6, "missed": 0},
        "noturns": {"bugs": 90, "vulnerabilities": 14, "unique": 4, "missed": 3},
        "nopartition": {"bugs": 81, "vulnerabilities": 13, "unique": 0, "missed": 13},
        "fandango": {"bugs": 75, "vulnerabilities": 11, "unique": 0, "missed": 21},
        "peach": {"bugs": 31, "vulnerabilities": 2, "unique": 0, "missed": 74},
    }
    partition = summary["partition"]
    assert (partition["bugs"], partition["vulnerabilities"], partition["total"]) == (11, 1, 12)
    assert partition["peach_also"] == 6
    assert partition["exclusive"] == {"bugs": 5, "vulnerabilities": 1}
    assert partition["formats"] == {"BMP": 9, "TGA": 1, "TAR": 1, "XML": 1}
    assert partition["nopartition_missed_fandango_exposed"] == 1
