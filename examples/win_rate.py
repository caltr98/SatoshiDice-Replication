"""Count BCH Martingale wins in the earliest and latest eligible orders."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT/'results/examples/bch_martingale_membership.csv'


def counts_from_steps(directory):
    import duckdb
    sql = Path(__file__).with_name('win_rate.sql').read_text(encoding='utf-8')
    cwd = Path.cwd()
    try:
        os.chdir(directory)
        with duckdb.connect() as db:
            return db.execute(sql).fetchall()
    finally:
        os.chdir(cwd)


def saved_counts():
    with TABLE.open(encoding='utf-8', newline='') as stream:
        return [(r['membership'], int(r['wagers']), int(r['wins']), int(r['differing_net_results']))
                for r in csv.DictReader(stream)]


def demo(directory=None):
    rows = saved_counts()
    if directory is not None:
        observed = counts_from_steps(directory)
        if observed != rows:
            raise ValueError(f'The joined steps differ from {TABLE.name}')
        print('The two source tables reproduce the supplied counts.')
    else:
        print(f'Using {TABLE.name}. Pass --data to rejoin the two source tables.')
    counts = {}
    print(f"{'Membership':17s} {'Wagers':>10s} {'Wins':>10s} {'Changed net':>13s}")
    for group, n, wins, changed in rows:
        label = str(changed) if group == 'both' else 'n/a'
        print(f'{group:17s} {n:10,d} {wins:10,d} {label:>13s}')
        if changed:
            raise ValueError('A shared wager has two different net results')
        counts[group] = n, wins
    for order, number in [('reference', 0), ('last', 1)]:
        n, wins = [a + b for a, b in zip(counts['both'], counts[order+' only'])]
        print(f'{order.capitalize()} order   {wins:,} / {n:,} = {100*wins/n:.4f}%')
        file = ROOT/'results/ledger/out'/f'BCH{number}-results.csv'
        with file.open(encoding='utf-8', newline='') as stream:
            expected, = [r for r in csv.DictReader(stream) if r['rule'] == '2']
        if n != int(expected['wagers']) or wins != round(float(expected['wins'])*n/100):
            raise ValueError(f'Check the {order} membership counts')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, help='Root of the original Parquet download')
    demo(parser.parse_args().data)
