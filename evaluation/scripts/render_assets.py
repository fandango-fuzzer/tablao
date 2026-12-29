#!/usr/bin/env python3
"""Render the paper's two explanatory figures and four measured tables as PDFs."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def render(output: Path):
    output = output.resolve()
    build = output / "build-tex"
    build.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, TEXMFHOME=str(ROOT / "templates/texmf"), SOURCE_DATE_EPOCH="1793664000")
    files = sorted((ROOT / "templates/illustrations").glob("*.tex"))
    files += sorted((output / "tables").glob("table[1-4]-*.tex"))
    for path in files:
        kind = "table" if path.name.startswith("table") else "figure"
        width = "3.5in" if kind == "table" else "7.16in"
        number = re.search(r"\d+", path.stem)[0]
        text = re.sub(r"\\begin\{(?:figure\*|table)\}\[t\]", "", path.read_text())
        text = re.sub(r"\\end\{(?:figure\*|table)\}", "", text)
        text = text.replace(r"\caption{", rf"\captionof{{{kind}}}{{")
        if kind == "table":
            # A fixed-width tabular* can overflow its declared box, which standalone
            # then clips. Measure the natural table and shrink it only when needed.
            text = text.replace(r"\begin{tabular*}{\columnwidth}",
                                r"\begin{adjustbox}{max width=\linewidth}\begin{tabular}")
            text = text.replace(r"\end{tabular*}", r"\end{tabular}\end{adjustbox}")
        preamble = (ROOT / "templates/assets-preamble.tex").read_text()
        document = (rf"\documentclass[border=2pt,varwidth={width}]{{standalone}}" + "\n"
                    + preamble + rf"\setlength{{\textwidth}}{{{width}}}" + "\n"
                    + rf"\setcounter{{{kind}}}{{{int(number)-1}}}" + "\n"
                    + r"\begin{document}" + "\n"
                    + rf"\begin{{minipage}}{{{width}}}" + "\n" + text
                    + "\n" + r"\end{minipage}\end{document}" + "\n")
        source = build / path.name
        source.write_text(document)
        completed = subprocess.run(["pdflatex", "-halt-on-error", "-interaction=nonstopmode",
                                    source.name], cwd=build, env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (build / f"{path.stem}.stdout").write_text(completed.stdout)
        if completed.returncode:
            raise RuntimeError(f"cannot render {path.name}:\n" + completed.stdout[-4000:])
        target = output / ("tables" if kind == "table" else "figures") / f"{path.stem}.pdf"
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(build / f"{path.stem}.pdf", target)
        print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
