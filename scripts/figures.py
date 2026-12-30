"""Render the introductory example and the fifteen empirical figures from the CSVs."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PANELS = (
    "ordering-utxo", "pula/lengths", "pula/opening", "pula/stakes",
    "pula/boxes", "pula/activity-flat", "pula/activity-martingale",
    "pula/activity-dalembert", "budget_targets", "budget_one_stake",
    "recovery", "budget_continuation_pool", "post_settlement_pool",
    "pula/sensitivity/filters", "pula/sensitivity/overview", "wager-flows"
)


def main():
    environment = dict(os.environ, MPLBACKEND='Agg', PYTHONUTF8='1')
    for script in ('ordering', 'plot', 'recovery', 'filters', 'flows'):
        path = ROOT/'src/figures'/f'{script}.py'
        subprocess.run([sys.executable, str(path)], cwd=ROOT, env=environment, check=True)
    for name in PANELS:
        path = ROOT/'work/figures'/f'{name}.pdf'
        if not path.is_file() or path.read_bytes()[:5] != b'%PDF-':
            raise ValueError(f'No PDF at {path}')
        print(path.relative_to(ROOT))


if __name__ == '__main__':
    main()
