#!/usr/bin/env python3
"""Check the paper's claims against a campaign's analysis.

    .venv/bin/python scripts/claims.py results/campaign

Writes `analysis/CLAIMS.md`, every claim of the evaluation with the numbers behind it and whether
it holds, and `analysis/paper/text-numbers.tex`, the numbers of the paper's text that numbers.tex
has no macro for (`x/...`). Reads what `evaluate.sh tables` has written. The claims are about 30
seeds and ten-minute runs, so a smaller campaign, such as the smoke test, is not checked.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from scripts.bug_catalog import catalog  # noqa: E402

FORMATS = ("png", "bmp", "tga", "wave", "tar", "cbor", "json", "xml")
TABLAO, NOTURNS, NOPART, FANDANGO = "tablao", "tablao-noturns", "tablao-nopartition", "fandango"
NAMES = {TABLAO: "Tablao", NOTURNS: "NoTurns", NOPART: "NoPart", FANDANGO: "Fandango"}
WORDS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
         "fifteen sixteen seventeen eighteen nineteen twenty").split()
SEEDS = 30


def word(value: float) -> str:
    return WORDS[int(value)] if value == int(value) and 0 <= value < len(WORDS) else f"{value:g}"


class Claims:
    """The campaign's numbers, the claims checked so far and the macros of the text."""

    def __init__(self, campaign: Path) -> None:
        self.campaign, self.rows, self.text = campaign, [], {}
        self.decision = json.loads((campaign / "analysis/DECISION.json").read_text())
        self.prose = json.loads((campaign / "analysis/paper/prose-values.json").read_text())
        self.macros = dict(re.findall(
            r"\\csname tn@(.+?)\\endcsname\{(.*)\}",
            (campaign / "analysis/paper/numbers.tex").read_text()))

    def number(self, key: str) -> float:
        """A macro's value; a value that was never reached (`>0`, `--`) is infinite."""
        value = self.macros[key].replace(",", "")
        return float(value) if re.fullmatch(r"-?\d+(\.\d+)?", value) else float("inf")

    def per_format(self, key: str) -> dict[str, float]:
        return {f: self.number(key.format(f"{f}_large")) for f in FORMATS}

    def claim(self, question: str, statement: str, holds: bool, measured: str) -> None:
        self.rows.append((question, statement, bool(holds), measured))


def listed(values: dict) -> str:
    return ", ".join(f"{k.upper()} {v:g}" if isinstance(v, (int, float)) else f"{k.upper()} {v}"
                     for k, v in values.items())


def rq1(c: Claims) -> None:
    inferred, declared = (c.per_format(f"subjects/{{}}/{k}") for k in ("inferred", "declared"))
    c.claim("RQ1", "Tablao infers a partition from every specification.",
            all(v >= 2 for v in inferred.values()), listed(inferred) + " classes")
    c.claim("RQ1", "On PNG, the 30 inferred classes coincide with the 30 labeled ones.",
            inferred["png"] == declared["png"] == 30, f"{inferred['png']:g} and {declared['png']:g}")
    variants = c.decision["rq1"]["invariance"]
    c.claim("RQ1", "Every rewrite infers as many classes as the original specification.",
            all(len({v["classes"] for v in x.values() if v.get("classes") is not None}) <= 1
                for x in variants.values()),
            f"{c.macros['rq1/invariance/ari/count']} rewrites, "
            f"{c.macros['rq1/invariance/identical']} with the same partition")
    change = {k[:-6]: v["maximum_change_from_original"]
              for k, v in c.prose["rewrite_sensitivity"].items()}
    c.text["rewrites/change"], c.text["rewrites/runs"] = word(max(change.values())), str(SEEDS)
    c.claim("RQ1", "A rewrite changes the median classes reached by at most two.",
            max(change.values()) <= 2, listed(change))
    same = {k[:-6]: v for k, v in c.prose["partition_agreement"].items()}
    index = {f: round(same[f]["ari_median"], 2) for f in FORMATS}
    c.text |= {f"agreement/{f}": f"{v:.2f}" for f, v in index.items()}
    c.claim("RQ1", "Inferred and labeled classes agree far more than by chance on every format.",
            index["png"] == 1 and min(index.values()) > 0.3,
            "median adjusted Rand index " + listed(index))
    whole = [f for f in FORMATS if same[f]["split_labels"] == 0]
    c.claim("RQ1", "On PNG, BMP, TGA and WAVE, all inputs of a labeled class fall into one inferred "
            "class in every run.", whole == ["png", "bmp", "tga", "wave"], ", ".join(whole).upper())
    checked = c.prose["independent_checks"]
    c.text["checked/millions"] = f"{checked['valid'] / 1e6:.1f}"
    c.claim("RQ1", "Every input that Tablao generates in ten minutes passes the independent validity "
            "checks.", checked["valid"] == checked["inputs"] > 0,
            f"{checked['valid']:,} of {checked['inputs']:,}")


def rq2(c: Claims) -> None:
    for what, key in (("classes", "rq3/classes@k/fandango"),
                      ("parser branches", "rq4/coverage/branches@k/fandango")):
        c.claim("RQ2", f"Within k valid inputs, Tablao reaches more {what} than Fandango on all "
                "eight formats.", c.number(f"{key}/wins") == 8,
                f"{c.macros[f'{key}/wins']} wins, {c.macros.get(f'{key}/losses', '0')} losses")
    peach = json.loads((c.campaign / "peach/Free/branches-numbers.json").read_text())
    verdicts = [row.get("verdict", "win") for x in peach.values()
                for row in x["statistics"].values()]
    c.claim("RQ2", "It also reaches more classes and branches than Peach on all eight.",
            len(peach) == 8 and set(verdicts) == {"win"}, f"{verdicts.count('win')} wins of 16")
    c.text["peach/classes"] = f"{c.prose['peach_classes_at_k_pct']:.1f}"
    shares = {name: c.number(f"rq3/classes@k/{name}/share_pct") for name in (TABLAO, FANDANGO)}
    c.claim("RQ2", "Tablao reaches several times the baselines' share of the classes at k.",
            shares[TABLAO] > 3 * max(shares[FANDANGO], c.prose["peach_classes_at_k_pct"]),
            f"Tablao {shares[TABLAO]:g}%, Fandango {shares[FANDANGO]:g}%, "
            f"Peach {c.text['peach/classes']}%")
    gain = c.prose["branch_gain_over_stronger_baseline_at_k"]
    c.text["gain/mean"] = f"{gain['mean_relative_pct']:.1f}"
    c.text["gain/max"] = f"{gain['maximum_relative_pct']:.0f}"
    per_format = {k[:-6]: round(v, 1) for k, v in gain["per_format_relative_pct"].items()}
    c.claim("RQ2", "It covers more parser branches than the stronger baseline on every format.",
            len(per_format) == 8 and min(per_format.values()) > 0,
            f"mean {c.text['gain/mean']}%, most {c.text['gain/max']}%: " + listed(per_format))
    paths = "rq4/diversity/div_distinct_kpaths/fandango"
    ours, theirs = (c.per_format(f"{paths}/{{}}/{who}_median") for who in ("tablao", "other"))
    more = {f: round(100 * (ours[f] / theirs[f] - 1), 1) for f in FORMATS if theirs[f]}
    c.text["grammar/least"], c.text["grammar/most"] = (f"{v:.0f}" for v in (
        min(more.values(), default=0), max(more.values(), default=0)))
    c.text["grammar/formats/word"] = word(len(more))
    c.claim("RQ2", "Within 120 valid inputs, Tablao covers more grammar paths of up to three "
            "nonterminals than Fandango on all eight formats.", c.number(f"{paths}/wins") == 8,
            ", ".join(f"{f.upper()} {ours[f]:g} against {theirs[f]:g}" for f in FORMATS))
    valid = {f: c.number(f"rq2/{f}_large/fandango/valid_600") for f in ("png", "bmp", "tga")}
    c.claim("RQ2", "Fandango's median ten-minute run has no valid PNG, BMP or TGA input.",
            not any(valid.values()), listed(valid))
    ours, theirs = (c.per_format(f"rq2/{{}}/{a}/observed") for a in (TABLAO, FANDANGO))
    c.claim("RQ2", "Fandango reaches every class sooner than Tablao on CBOR only.",
            [f for f in FORMATS if theirs[f] < ours[f]] == ["cbor"],
            f"CBOR: {theirs['cbor']:g} against {ours['cbor']:g} inputs")
    wave = c.prose["wave_discovery"][FANDANGO]
    c.text["wave/observed"], c.text["wave/predicted"] = (
        f"{wave[k]:.1f}" for k in ("observed", "predicted"))
    c.claim("RQ2", "On WAVE, Fandango reaches fewer classes than independent draws would.",
            wave["observed"] < wave["predicted"],
            f"{c.text['wave/observed']}% observed, {c.text['wave/predicted']}% predicted")
    labels = {label.split("/")[0][:3] for path in (c.campaign / "peach/Free/wave_large").glob(
        "seed_*.valid.json.gz") for _i, label, _raw in json.load(gzip.open(path, "rt"))}
    c.claim("RQ2", "All of Peach's valid WAVE inputs are PCM.", labels == {"pcm"},
            ", ".join(sorted(labels)))
    code = c.prose["class_prediction"]
    for key, name in (("accuracy_median", "accuracy"), ("size_median", "size"),
                      ("permutation_max", "null")):
        c.text[f"prediction/{name}"] = f"{100 * code[key]:.1f}"
    c.claim("RQ2", "Covered branches predict an input's class better than its size or chance.",
            code["accuracy_median"] > max(code["size_median"], code["permutation_max"]),
            f"{c.text['prediction/accuracy']}% against {c.text['prediction/size']}% (size) and "
            f"{c.text['prediction/null']}% (permuted labels)")
    ratio = "rq4/novelty/buckets/mh/rr"
    c.claim("RQ2", "Inputs from new classes reach new parser behavior more often.",
            c.number(f"{ratio}/low") > 1,
            f"{c.macros[ratio]} times as often, 95% interval {c.macros[f'{ratio}/low']} to "
            f"{c.macros[f'{ratio}/high']}")


def rq3(c: Claims) -> None:
    shares = {a: c.number(f"rq3/classes@k/{a}/share_pct") for a in (NOPART, NOTURNS, TABLAO)}
    c.claim("RQ3", "Partitioning raises class coverage at k, and turns raise it further.",
            shares[NOPART] < shares[NOTURNS] < shares[TABLAO],
            ", ".join(f"{NAMES[a]} {v:g}%" for a, v in shares.items()))
    key = "rq4/coverage/branches@k/{}/{{}}/other_median"
    noturns, nopart = (c.per_format(key.format(a)) for a in (NOTURNS, NOPART))
    more = [f for f in FORMATS if noturns[f] > nopart[f]]
    c.claim("RQ3", "Partitioning increases parser branch coverage on five formats.",
            more == list(FORMATS[:5]), ", ".join(more).upper())
    classes = {a: c.per_format(f"rq3/classes@k/{{}}/{a}") for a in (TABLAO, NOTURNS, NOPART)}
    c.claim("RQ3", "On CBOR, JSON and XML, NoTurns reaches fewer classes than NoPart.",
            all(classes[NOTURNS][f] < classes[NOPART][f] for f in ("cbor", "json", "xml")),
            ", ".join(f"{f.upper()} {classes[NOTURNS][f]:g} against {classes[NOPART][f]:g}"
                      for f in ("cbor", "json", "xml")))
    c.claim("RQ3", "Turns reach more classes at k on every format.",
            all(classes[TABLAO][f] > classes[NOTURNS][f] for f in FORMATS),
            ", ".join(f"{f.upper()} {classes[TABLAO][f]:g} against {classes[NOTURNS][f]:g}"
                      for f in FORMATS))
    verdicts = [c.macros[f"rq4/coverage/branches@k/{NOTURNS}/{f}_large/verdict"] for f in FORMATS]
    c.text["turns/branches/wins"] = word(verdicts.count("win"))
    c.text["turns/branches/ties"] = word(verdicts.count("tie"))
    c.claim("RQ3", "Turns cover more parser branches on some formats and fewer on none.",
            "win" in verdicts and "loss" not in verdicts,
            f"{verdicts.count('win')} wins, {verdicts.count('tie')} ties")
    sides = {o: [c.macros[f"rq4/gap/buckets/inputs/{o}/30/{v}"] for v in ("ahead", "tied", "behind")]
             for o in (NOTURNS, NOPART)}
    c.claim("RQ3", "After 30 inputs, Tablao has the highest median side-bucket coverage of the three "
            "configurations on every format.",
            sides[NOTURNS] == ["8", "0", "0"] and sides[NOPART] == ["7", "0", "0"]
            and c.macros[f"rq2/bmp_large/{NOPART}/valid_600"] == "0",
            "ahead of NoTurns on {} formats and of NoPart on {}; NoPart has no valid BMP input".format(
                sides[NOTURNS][0], sides[NOPART][0]))
    seconds = c.prose["time_to_300_seconds"]["json_large"]
    for arm, name in ((TABLAO, "tablao"), (NOTURNS, "noturns")):
        c.text[f"json300/{name}"] = f"{seconds[arm]['median_after_setup']:.2f}"
    c.claim("RQ3", "Turns cost throughput on fast formats.",
            seconds[TABLAO]["median_after_setup"] > seconds[NOTURNS]["median_after_setup"],
            f"300 JSON inputs in {c.text['json300/tablao']} s against {c.text['json300/noturns']} s")
    for limit in ("16", "64"):
        base = f"rq3/ablation/tablao-budget{limit}"
        c.claim("RQ3", f"The limit of 32 classes is never worse than {limit}.",
                c.macros.get(f"{base}/losses", "0") == "0", f"{c.macros[f'{base}/wins']} wins")
    base, branches = "rq3/ablation/tablao-noart", c.prose["noart_branches"]
    c.claim("RQ3", "Without adaptive random testing, Tablao reaches as many classes at k and as many "
            "parser branches at 300 inputs on every format.",
            c.macros[f"{base}/ties"] == "8" and len(branches) == 8
            and {row["verdict"] for row in branches} == {"tie"},
            f"{c.macros[f'{base}/ties']} ties in classes, "
            f"{sum(row['verdict'] == 'tie' for row in branches)} ties in branches")
    long = c.prose["long_class_totals"]
    for arm, name in ((TABLAO, "tablao"), (NOTURNS, "noturns"), (NOPART, "nopart")):
        c.text[f"long/classes/{name}"] = f"{long[arm]:g}"
    c.text["long/classes/gap"] = f"{long[TABLAO] - long[NOTURNS]:g}"
    c.claim("RQ3", "After ten minutes, Tablao still reaches the most classes.",
            long[TABLAO] > long[NOTURNS] > long[NOPART],
            ", ".join(f"{NAMES[a]} {long[a]:g}" for a in (TABLAO, NOTURNS, NOPART)))
    tests = {row["format"][:-6]: row for row in c.prose["long_branch_tests"][NOPART]["tests"]}
    gains = {f: c.prose["long_branch_gains"][f"{f}_large"][NOPART] for f in FORMATS}
    for f in ("png", "bmp", "tga"):
        c.text[f"long/branches/{f}"] = f"{gains[f]:g}"
    c.text["long/branches/xml/word"] = word(-gains["xml"])
    c.claim("RQ3", "After ten minutes, it still covers more PNG, BMP and TGA branches than NoPart, "
            "and one fewer on XML.",
            all(tests[f]["verdict"] == "win" for f in ("png", "bmp", "tga")) and all(
                tests[f]["verdict"] == "tie" for f in ("wave", "tar", "cbor", "json"))
            and gains["xml"] == -1, listed(gains))
    rows = {row["format"][:-6]: row for row in c.prose["long_branch_tests"][NOTURNS]["tests"]}
    total = [sum(row[k] for row in rows.values()) for k in ("median", "median_other")]
    c.claim("RQ3", "After ten minutes, NoTurns has caught up with Tablao in parser branches.",
            len(rows) == 8 and {row["verdict"] for row in rows.values()} == {"tie"},
            f"ties on all eight formats; the medians sum to {total[0]:g} for Tablao and "
            f"{total[1]:g} for NoTurns")
    valid = {f: c.number(f"rq2/{f}_large/{NOPART}/valid_600") for f in ("png", "bmp")}
    c.text["nopart/png600"] = f"{valid['png']:g}"
    c.claim("RQ3", "In ten minutes, NoPart builds few valid PNG inputs and no BMP input.",
            valid["png"] < 100 and valid["bmp"] == 0, listed(valid))
    for f in ("cbor", "json"):
        medians = {c.macros[f"rq4/coverage/branches@300/{o}/{f}_large/{k}"]
                   for o in (NOTURNS, NOPART) for k in ("tablao_median", "other_median")}
        c.text[f"nested/{f}"] = "/".join(sorted(medians))
        c.claim("RQ3", f"At 300 inputs, the three configurations cover the same {f.upper()} "
                "branches.", len(medians) == 1, c.text[f"nested/{f}"])


def rq4(c: Claims) -> None:
    bugs = catalog(ROOT.parent / "BUGS.md")
    counts, partition = bugs["arms"], bugs["partition"]
    c.claim("RQ4", "Tablao exposes every bug and vulnerability of the catalog.",
            counts["tablao"]["missed"] == 0,
            f"{bugs['bugs']} bugs and {bugs['vulnerabilities']} vulnerabilities")
    order = [sum(counts[a][k] for k in ("bugs", "vulnerabilities"))
             for a in ("tablao", "noturns", "nopartition", "fandango", "peach")]
    c.claim("RQ4", "Partitioned generation finds the most bugs and vulnerabilities.",
            min(order[:2]) > max(order[2:]),
            "Tablao {}, NoTurns {}, NoPart {}, Fandango {}, Peach {}".format(*order))
    c.claim("RQ4", "Some defects are exposed only with a partition.", bugs["partition_only"] > 0,
            f"bugs: {partition['exclusive']['bugs']}, vulnerabilities: "
            f"{partition['exclusive']['vulnerabilities']}, against all other generators")
    c.claim("RQ4", "Of the defects that neither NoPart nor Fandango exposes, one is on TGA, nine are on "
            "BMP, and the other two are on TAR and XML.",
            partition["formats"] == {"BMP": 9, "TGA": 1, "TAR": 1, "XML": 1},
            listed(partition["formats"]))
    recorded = c.campaign / "readers/RQ4.json"
    for name in ("implementations", "readers") if recorded.exists() else ("implementations",):
        rows = {o: [c.macros[f"rq4/{name}/deviations@30/{o}/{v}"] for v in ("wins", "ties", "losses")]
                for o in (NOTURNS, NOPART, FANDANGO)}
        c.claim("RQ4", f"Within 30 inputs, Tablao exposes the most deviations in {name}, with no "
                "losses.", all(row[2] == "0" for row in rows.values()),
                "; ".join(f"{NAMES[o]}: {w} wins, {t} ties, {l} losses"
                          for o, (w, t, l) in rows.items()))
        total = {o: c.number(f"rq4/{name}/deviations@300/{o}/median_sum")
                 for o in (TABLAO, NOTURNS, NOPART, FANDANGO)}
        c.claim("RQ4", f"The lead in {name} remains at 300 inputs.",
                total[TABLAO] > max(total[o] for o in total if o != TABLAO),
                ", ".join(f"{NAMES[o]} {v:g}" for o, v in total.items()))
        ratio = f"rq4/{name}/novelty/mh/rr"
        c.claim("RQ4", f"Inputs from new classes expose new deviations in {name} more often.",
                c.number(f"{ratio}/low") > 1, f"{c.macros[ratio]} times as often")
        for n in ("30", "300"):
            pairs = c.prose["peach_deviation_comparison"][name][n]
            c.claim("RQ4", f"Tablao exposes more deviations in {name} than Peach on every format "
                    f"within {n} inputs.",
                    len(pairs) == 8 and all(x["tablao"] > x["peach"] for x in pairs.values()),
                    ", ".join(f"{k[:-6].upper()} {x['tablao']:g} against {x['peach']:g}"
                              for k, x in pairs.items()))
    for arm, name in (("tablao", "tablao"), ("noturns", "noturns"), ("nopartition", "nopart"),
                      ("fandango", "fandango"), ("peach", "peach")):
        for key, short in (("bugs", "bugs"), ("vulnerabilities", "vulns"), ("unique", "unique"),
                           ("missed", "missed")):
            c.text[f"bugs/{name}/{short}"] = str(counts[arm][key])
    text = {"bugs": bugs["bugs"], "vulns": bugs["vulnerabilities"],
            "nopart/missed/fandango": partition["nopartition_missed_fandango_exposed"],
            "partition/defects": partition["total"], "partition/bugs": partition["bugs"],
            "partition/vulns": partition["vulnerabilities"],
            "partition/peach": partition["peach_also"],
            "partition/exclusive": partition["exclusive"]["bugs"], "bmp": partition["formats"]["BMP"]}
    c.text |= {f"bugs/{k}": str(v) for k, v in text.items()}
    if recorded.exists():
        readers_by_bug(c, bugs, json.loads(recorded.read_text()))
    for key in [k for k in c.text if k.startswith("bugs/")]:
        value = word(int(c.text[key]))
        c.text[f"{key}/word"], c.text[f"{key}/Word"] = value, value[:1].upper() + value[1:]


NARROW = "V5"  # the defect that a narrow interlaced PNG exposes


def readers_by_bug(c: Claims, bugs: dict, readers: dict) -> None:
    """The claims about single findings. The signatures of four public findings carry the ID of
    their row in BUGS.md."""
    of = {row["bug"]: key for key, row in readers["signatures"].items() if "bug" in row}

    def runs(bug: str, arm: str) -> int:
        return len({seed for per_arm in readers["results"].values()
                    for seed, run in per_arm.get(arm, {}).items() if of[bug] in run["first"]})

    exposed = {arm: runs(NARROW, arm) for arm in (TABLAO, NOTURNS, NOPART)}
    c.text["bugs/adam7/nopart"] = str(exposed[NOPART])
    c.claim("RQ4", "A narrow interlaced PNG exposes one defect in every run with the partition and "
            "in few without.", exposed[TABLAO] == exposed[NOTURNS] == SEEDS
            and exposed[NOPART] < SEEDS / 3,
            ", ".join(f"{NAMES[arm]} {n} runs" for arm, n in exposed.items()))
    chance = [bug for bug, names in bugs["found_by"].items() if "no turns" not in names]
    found = {bug: runs(bug, TABLAO) for bug in chance} if set(chance) <= of.keys() else {}
    c.text["bugs/chance"] = str(max(found.values(), default=0))
    c.claim("RQ4", "The bugs that NoTurns misses are wrong file types, exposed in at most three "
            "of Tablao's runs.", bool(found) and max(found.values()) <= 3, listed(found) + " runs")


def write(campaign: Path) -> bool:
    out = campaign / "analysis/CLAIMS.md"
    seeds = min(len(list((campaign / "p1" / f"{f}_large").glob("seed_*.json"))) for f in FORMATS)
    if seeds < SEEDS:
        out.write_text(f"# The paper's claims\n\nNot checked: the claims are about {SEEDS} seeds, "
                       f"and this campaign has {seeds}.\n")
        print(f"claims: not checked, they need {SEEDS} seeds")
        return True
    claims = Claims(campaign)
    for part in (rq1, rq2, rq3, rq4):
        part(claims)
    held = sum(row[2] for row in claims.rows)
    lines = ["# The paper's claims", "", f"{held} of {len(claims.rows)} claims hold in this campaign.",
             "Written by `scripts/claims.py`; `k` is a format's number of labeled classes.", ""]
    for question in ("RQ1", "RQ2", "RQ3", "RQ4"):
        lines += [f"## {question}", "", "| Claim | Holds | Measured |", "|---|---|---|"]
        lines += [f"| {statement} | {'yes' if holds else '**no**'} | {measured} |"
                  for q, statement, holds, measured in claims.rows if q == question]
        lines.append("")
    out.write_text("\n".join(lines))
    (campaign / "analysis/paper/text-numbers.tex").write_text(
        "% Generated by scripts/claims.py; do not edit.\n" + "".join(
            f"\\expandafter\\def\\csname tn@x/{k}\\endcsname{{{v}}}\n"
            for k, v in claims.text.items()))
    print(f"claims: {held} of {len(claims.rows)} hold ({out})")
    for _question, statement, holds, measured in claims.rows:
        if not holds:
            print(f"does not hold: {statement} {measured}", file=sys.stderr)
    return held == len(claims.rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("campaign", type=Path)
    raise SystemExit(0 if write(parser.parse_args().campaign.resolve()) else 1)
