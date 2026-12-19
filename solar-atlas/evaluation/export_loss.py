"""Export a trainer_state.json without copying private checkpoint paths."""
import csv
import json
import math
import sys
from pathlib import Path


def render(rows):
    # Log scale keeps the initial drop and later fluctuations visible.
    def x(step):
        return 85 + 680 * step / 800

    def y(loss):
        return 65 - 85 * math.log10(loss)

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 405">',
           '<title>Checkpoint 781 training and validation loss by optimizer step</title>',
           '<rect width="820" height="405" fill="#fff"/>',
           '<g font-family="Arial,sans-serif" font-size="14" fill="#243445">',
           '<text x="25" y="31" font-size="18" font-weight="bold">Loss (log scale)</text>',
           '<text x="415" y="31" fill="#006b75">Training · 10-step intervals</text>',
           '<text x="620" y="31" fill="#b74412">● Validation</text>']
    for tick in (1, .1, .01, .001, .0001):
        if y(tick) > 350:
            break
        svg.append(f'<path d="M85 {y(tick)}h680" stroke="#d7dfe5"/>')
        svg.append(f'<text x="74" y="{y(tick)+5}" text-anchor="end">{tick}</text>')
    for step in range(0, 801, 100):
        svg.append(f'<text x="{x(step)}" y="360" text-anchor="middle">{step}</text>')
    points = ' '.join(f'{x(int(r["step"])):.1f},{y(float(r["loss"])):.1f}' for r in rows if r['loss'])
    svg.append(f'<polyline fill="none" stroke="#006b75" stroke-width="2" points="{points}"/>')
    for row in rows:
        if row['eval_loss']:
            a, b = x(int(row['step'])), y(float(row['eval_loss']))
            svg.append(f'<circle cx="{a}" cy="{b}" r="6" fill="#b74412" stroke="white"/>')
            svg.append(f'<text x="{a}" y="{b-15}" text-anchor="end" fill="#a13309">{float(row["eval_loss"]):.7f}</text>')
    svg.append('<text x="425" y="390" text-anchor="middle">Optimizer step</text></g></svg>')
    return '\n'.join(svg) + '\n'


if __name__ == '__main__':
    folder = Path(__file__).resolve().parent
    data = folder / 'loss.csv'
    if len(sys.argv) == 2:
        history = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))['log_history']
        with data.open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, ['step', 'epoch', 'loss', 'eval_loss', 'learning_rate'],
                                    extrasaction='ignore', lineterminator='\n')
            writer.writeheader()
            writer.writerows(r for r in history if 'loss' in r or 'eval_loss' in r)
    with data.open(encoding='utf-8') as f:
        (folder / 'loss.svg').write_text(render(list(csv.DictReader(f))), encoding='utf-8', newline='\n')
