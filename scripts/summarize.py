"""Recompute the main sensitivity table directly from the saved membership labels."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
KEYS = {0: 'reference', -1: 'last_order', -2: 'tx_hash', -3: 'game_id'}
FIELDS = ('streaks', 'wagers', 'win_rate', 'profit_rate', 'whole.roi')
RANGES = ('minimum', 'p05', 'med', 'p95', 'maximum')


def summaries(db, data, chain, seeds):
    wagers = data/f'data/wagers/{chain}.parquet'
    db.execute("""CREATE TEMP TABLE base AS
            SELECT row_number() OVER (ORDER BY actor, refq) - 1 AS ref_idx,
                   actor, id, ok, net, b::HUGEINT * price AS volume,
                   net::HUGEINT * price AS result
            FROM read_parquet(?)""", [str(wagers)])
    sql = (ROOT/'src/sql/order_summary.sql').read_text(encoding='utf-8')
    for seed in seeds:
        order = data/f'analyses/orders/{chain}/{chain}{seed}.parquet'
        records = db.execute(sql, [str(order), chain, seed]).fetchall()
        if len(records) != 3:
            raise ValueError(f'Incomplete order {chain} {seed}')
        for rule, n, steps, wins, profitable, volume, result in records:
            yield dict(chain=chain, seed=seed, rule=rule, streaks=n, wagers=steps,
                       wins=wins, profitable=profitable, win_rate=100*wins/steps,
                       profit_rate=100*profitable/n, **{'whole.roi': 100*result/volume})
        print(f'{chain} order {seed} complete', flush=True)


def check_table(rows, chain):
    path = ROOT/'results/ledger/order-sensitivity/ranges.csv'
    with path.open(encoding='utf-8-sig', newline='') as f:
        targets = {(int(r['rule']), r['metric']): r for r in csv.DictReader(f)
                   if r['chain'] == chain and r['metric'] in FIELDS}
    for (rule, metric), target in targets.items():
        subset = {r['seed']: r[metric] for r in rows if r['rule'] == rule}
        values = {KEYS[s]: v for s, v in subset.items() if s in KEYS}
        if 1 in subset:
            sample = [subset[s] for s in range(1, 201)]
            if int(target['defined']) != len(sample):
                raise ValueError('Different number of random orders')
            values.update(zip(RANGES, np.percentile(sample, (0, 5, 50, 95, 100))))
        for key, actual in values.items():
            published = float(target[key])
            if metric in ('wagers', 'streaks'):
                matches = actual == published
            else:
                # The tables report rates as percentages with two decimal places.
                matches = round(float(actual), 2) == round(published, 2)
            if not matches:
                raise ValueError((chain, rule, metric, key, actual, published))
    if len(targets) != 3 * len(FIELDS):
        raise ValueError('Some target metrics are absent')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--orders', choices=['demo', 'fixed', 'all'], default='fixed')
    parser.add_argument('--chain', choices=['BTC', 'BCH', 'both'], default='both')
    parser.add_argument('--data', type=Path, default=ROOT/'dataset')
    parser.add_argument('--work', type=Path, default=ROOT/'work')
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    for chain in ('BTC', 'BCH') if args.chain == 'both' else [args.chain]:
        seeds = [0, -1]
        if args.orders != 'demo':
            seeds += [-2] if chain == 'BTC' else [-2, -3]
        if args.orders == 'all':
            seeds += list(range(1, 201))
        with duckdb.connect(config={'threads': 8, 'memory_limit': '32GB'}) as db:
            rows = list(summaries(db, args.data, chain, seeds))
        check_table(rows, chain)
        output = args.work/f'{chain}-orders-{args.orders}.csv'
        with output.open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f'Checked {len(seeds)} orders for {chain}. Saved {output}')


if __name__ == '__main__':
    main()
