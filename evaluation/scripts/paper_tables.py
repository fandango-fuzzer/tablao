#!/usr/bin/env python3
"""Export the paper's four evaluation tables and the numeric-key coverage report."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent / "fandango/src"), str(ROOT)]
from scripts.prose_values import values as prose_values
FORMATS = ('png_large', 'bmp_large', 'tga_large', 'wave_large', 'tar_large', 'cbor_large', 'json_large', 'xml_large')


def write(output):
    numbers = dict(re.findall(r'\\csname tn@(.+?)\\endcsname\{(.*)\}', (output/'numbers.tex').read_text()))
    decision = json.loads((output.parent/'DECISION.json').read_text())
    campaign = output.parent.parent
    (output/'prose-values.json').write_text(json.dumps(prose_values(campaign, decision), indent=2)+'\n')
    tables = output/'tables'
    tables.mkdir(exist_ok=True)
    for template in sorted((ROOT/'templates').glob('table*.tex')):
        text = template.read_text()
        def total(match):
            prefix, arm = match.groups()
            value = sum(float(numbers[f"{prefix}/{fmt}/{arm}"]) for fmt in FORMATS)
            return rf'\num{{{value:g}}}'
        text = re.sub(r'\\sumformatmedians\{([^}]+)\}\{([^}]+)\}', total, text)
        def number(match):
            command, key = match.groups()
            value = numbers[key]  # never silently substitute a missing measurement
            return r'\num{'+value+'}' if command == 'tnsep' else value
        text = re.sub(r'\\(tnsep|tn)\{([^}]+)\}', number, text)
        (tables/template.name).write_text('% Generated from recorded measurements and the adjudicated catalog.\n'+text)
    required = json.loads((ROOT/'templates/paper-keys.json').read_text())
    report = {'required': len(required), 'available': {k:numbers[k] for k in required if k in numbers},
              'missing': [k for k in required if k not in numbers]}
    (output/'paper-values.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'paper: four tables, {len(report["available"])}/{len(required)} referenced numeric keys')
    (output/'README.md').write_text("""# Paper assets

- Tables: [subjects](tables/table1-subjects.pdf), [coverage](tables/table2-coverage.pdf),
  [ablations](tables/table3-ablation.pdf), [defects](tables/table4-defects.pdf).
- Figures: [specification](figures/figure1-specification.pdf),
  [approach](figures/figure2-approach.pdf), [discovery](figures/eval_discovery.pdf),
  [class/code association](figures/eval_codeclasses.pdf), [ablation](figures/eval_ablation.pdf).
- Values: [LaTeX macros](numbers.tex), [evaluation keys](paper-values.json),
  [numbers of the text](text-numbers.tex), [derived prose values](prose-values.json),
  [adjudicated defects](bugs-summary.json). [Every claim, checked](../CLAIMS.md).

Measured assets use the selected campaign. The two explanatory diagrams are static examples;
confirmed-defect counts come from the adjudicated catalog. Table sources accompany their PDFs.
""")
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    write(parser.parse_args().output)
