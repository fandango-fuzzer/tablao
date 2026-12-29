"""The paper's numbers and tables (scripts/paper.py) from the analysis of a synthetic campaign."""

from __future__ import annotations

import json
import math

import pytest

from tests.test_analyze import _campaign, _script, analyze, fake_labeller  # noqa: F401

paper = _script("paper")


def test_numbers_are_printed_as_the_paper_prints_them():
    assert paper.number(3) == "3" and paper.number(20.0) == "20"
    # p: three significant digits below 0.1, so that 0.0496 does not print as 0.05.
    assert paper.number(0.0496, "rq4/x/pooled/p") == "0.0496"
    assert paper.number(0.31, "rq3/x/p_holm") == "0.31"
    assert paper.number(0.00002, "rq4/x/pooled/p") == r"\ensuremath{{<}0.001}"
    assert paper.number(0.7777, "rq3/classes@k/fandango/png_large/a12") == "0.78"
    assert paper.number(0.5, "rq3/classes@k/fandango/a12/median") == "0.50"
    assert paper.number(0.13716) == "0.137" and paper.number(1234.6) == "1235"
    assert paper.number(None) == "--" and paper.number(math.nan) == "--"
    assert paper.number(math.inf) == r"\ensuremath{\infty}"
    # Never rounded onto a bound it does not equal, nor into scientific notation.
    assert paper.number(0.99996) == r"\ensuremath{{>}0.999}" and paper.number(1.0) == "1"
    assert paper.number(0.996, "rq1/invariance/a12/min") == r"\ensuremath{{>}0.99}"
    assert paper.number(99.97, "rq3/classes@T/tablao/share_pct") == r"\ensuremath{{>}99.9}"
    assert paper.number(99.97, "rq1/necessity/either_pct/median") == r"\ensuremath{{>}99}"
    assert paper.number(73.07, "rq3/classes@k/tablao/share_pct") == "73.1"
    assert paper.number(7.9e-05) == r"\ensuremath{{<}0.001}"
    assert paper.number(-0.0004) == r"\ensuremath{{>}{-}0.001}"
    assert paper.number(0.04996, "rq3/x/p_holm") == "0.04996"
    # Rounded as Python's format rounds (TABLES.md), and a minus sign.
    assert paper.number(1592.5) == "1592" and paper.number(0.1235) == "0.123"
    assert paper.number(2187.5, "rq4/coverage/branches@k/fandango/xml_large/other_median") == "2187.5"
    assert paper.number(141.5, "rq4/coverage/branches@k/cbor_large/tablao") == "141.5"
    assert paper.number(0.575, "rq3/x/fandango/s/a12") == "0.57"
    assert paper.number(1.0, "rq1/invariance/s/reorder/ari") == "1.00"
    assert paper.number(5.77, "rq3/x/fandango/gain_pts") == "5.8"
    assert paper.number(-2.2) == r"\ensuremath{-}2.2" and paper.number(-3) == r"\ensuremath{-}3"
    assert paper.number("tinycbor 0.6.0") == "tinycbor 0.6.0"
    assert paper.number("a_b & 50%") == r"a\_b \& 50\%"


def test_text_is_escaped_for_latex():
    assert paper.escape("Â12 of x_y > 3 | #1") == (
        r"\ensuremath{\hat{A}_{12}} of x\_y \textgreater{} 3 \textbar{} \#1")
    assert paper.escape("A12 vs original, 2^63") == (
        r"\ensuremath{\hat{A}_{12}} vs original, 2\ensuremath{^{63}}")
    assert paper.escape(r"a\b") == r"a\textbackslash{}b"


def test_every_markdown_table_becomes_a_tabular_named_after_its_section():
    text = "\n".join([
        "# Results", "## Subjects", "", "| subject | k |", "|---|---:|", "| png_large | 30 |",
        "## RQ3. Do partitioning and turns reach more classes and parser code, sooner and more often?",
        "### Classes within the first k inputs", "", "| subject | Â12 |", "|---|---:|",
        "| png_large | 1.00 + |", "", "Some text.", "", "| signature | arm |", "|---|---|",
        r"| cbor \| reject | tablao |", "", "#### Reader population", "", "branches@30:", "",
        "| subject | gap |", "|---|---:|", "| png_large | -2.2 |", "| wave_large | - |"])
    tables = paper.tables_of(text)
    assert [name for name, *_ in tables] == [
        "subjects", "rq3-classes-within-the-first-k-inputs",
        "rq3-classes-within-the-first-k-inputs-2",
        "rq3-classes-within-the-first-k-inputs-reader-population-branches-30"]
    _name, headings, align, rows = tables[1]
    assert headings.endswith("> Classes within the first k inputs") and align == ["l", "r"]
    assert rows == [["subject", "Â12"], ["png_large", "1.00 +"]]
    assert tables[2][3][1] == ["cbor | reject", "tablao"]
    latex = paper.tabular(*tables[1][1:])
    assert r"\begin{tabular}{lr}" in latex and r"\toprule" in latex
    assert r"subject & \ensuremath{\hat{A}_{12}} \\" in latex
    assert r"png\_large & 1.00 + \\" in latex
    assert latex.rstrip().endswith(r"\end{tabular}%")
    gap = paper.tabular(*tables[3][1:])
    assert r"png\_large & \ensuremath{-}2.2 \\" in gap and r"wave\_large & -- \\" in gap
    assert paper._cell("7.88e-05") == r"\ensuremath{7.88\times10^{-5}}"
    assert paper._cell("2.67 [1, inf]") == r"2.67 [1, \ensuremath{\infty}]"
    assert paper._cell("mean 1-10", header=True) == "mean 1--10"
    assert paper._cell("tablao-noturns") == "tablao-noturns"
    with pytest.raises(ValueError):
        paper.tables_of("## Subjects\n| a | b |\n|---|---|\n| 1 | 2 | 3 |\n")
    with pytest.raises(ValueError):
        paper.tables_of("## Subjects\n| a | b |\n|---|\n| 1 | 2 |\n")


def test_the_numbers_of_a_campaign_follow_its_decisions(tmp_path):
    _campaign(tmp_path)
    decision = analyze.decide(tmp_path, resamples=200)
    values = paper.numbers_of(decision).values
    assert values["subjects/count"] == "1" and values["subjects/png_large/k"] == "5"
    # Tablao against Fandango on the primary metric: one win (scripts/analyze.py's test).
    assert values["rq3/classes@k/fandango/wins"] == "1"
    assert values["rq3/classes@k/fandango/png_large/verdict"] == "win"
    assert values["rq3/classes@k/png_large/tablao"] == "4"
    assert values["rq3/classes@k/png_large/fandango"] == "1"
    assert values["rq3/classes@k/fandango/png_large/tablao_median"] == "4"
    assert values["rq3/classes@k/fandango/png_large/other_median"] == "1"
    # The summaries over the subjects: Tablao's share of the producible classes within k.
    assert values["rq3/classes@k/tablao/median_sum"] == "4"
    assert values["rq3/classes@k/tablao/share_pct"] == "80.0"
    assert values["rq3/classes@k/fandango/share_pct"] == "20.0"
    assert values["rq3/classes@k/fandango/gain_pts"] == "60.0"
    assert values["rq3/classes@k/tablao/all"] == "0"
    # A count that did not reach every class within its view prints as a lower bound.
    assert values["rq2/png_large/fandango/observed"].startswith(r"\ensuremath{>}")
    assert values["rq2/png_large/fandango/observed/censored"] == "yes"
    assert values["rq2/png_large/tablao/observed"] == "5"
    assert values["rq2/png_large/fandango/top_share"] == "0.9"
    assert values["rq2/fandango/predicted/never"] == "1"
    assert values["rq3/ablation/tablao-nofold/wins"] == "1"
    assert values["rq1/invariance/rewrites"] == "0"
    latex = paper.numbers_of(decision).latex("DECISION.json")
    assert r"\expandafter\def\csname tn@rq3/classes@k/fandango/wins\endcsname{1}" in latex
    assert r"\textbf{??\detokenize{#1}}" in latex


def test_the_files_written_from_an_analysis_folder(tmp_path):
    _campaign(tmp_path)
    decision = analyze.decide(tmp_path, resamples=200)
    analysis = tmp_path / "analysis"
    analysis.mkdir(exist_ok=True)
    (analysis / "DECISION.json").write_text(json.dumps(decision, default=str))
    (analysis / "TABLES.md").write_text(analyze.markdown(decision, None))
    written = paper.write(analysis, analysis / "paper")
    names = {path.name for path in written}
    assert "numbers.tex" in names and "subjects.tex" in names
    assert "rq3-classes-within-the-first-k-inputs.tex" in names
    assert all(path.read_text().startswith("% Generated by scripts/paper.py") for path in written)

    tables = analysis / "paper" / "tables"
    obsolete = tables / "rq4-obsolete.tex"
    obsolete.write_text(paper.tabular("Old RQ4", ["l"], [["old"], ["1"]]))
    custom = tables / "table2-coverage.tex"
    custom.write_text("% Generated from recorded measurements and the adjudicated catalog.\n")
    paper.write(analysis, analysis / "paper")
    assert not obsolete.exists()
    assert custom.read_text().startswith("% Generated from recorded measurements")
    assert (tables / "subjects.tex").exists()


def test_a_key_latex_cannot_name_is_refused():
    with pytest.raises(ValueError):
        paper.Numbers().add("rq3/a b", 1)
