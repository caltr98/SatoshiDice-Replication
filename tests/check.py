"""Check the supplied tables without downloading the participant-level data."""
import csv
import hashlib
from pathlib import Path
import math
import os

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'results/ledger/out'
RECOVERY = ROOT/'results/recovery'
FLOWS = ROOT/'results/flows'
# Checksums of the earlier flow extract, before the BCH strategy-ledger revision.
FLOW_HASHES = {
    'controls.csv': '26e2d47499f5b727a01eae3b3704eb1c23ef1901a9d17fbeecb3889801558e48',
    'wager-flows.csv': '78bf28c017779754351580542daa208d2e515fa1ac4fc420c8fc71884f359cb3',
    'wager-flows-bounds.csv': 'a53b996541e40226afbd7c22754c2c4447de33bb5d367d4c34ad048156768afa'
}


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def check_recovery():
    cwd = Path.cwd()
    try:
        os.chdir(RECOVERY)
        with duckdb.connect() as db:
            sql = (ROOT/'tests/recovery.sql').read_text(encoding='utf-8')
            statements = db.extract_statements(sql)
            for statement in statements:
                db.execute(statement)
            print('Recovery checks passed.', len(statements), 'SQL statements including setup.')
    finally:
        os.chdir(cwd)


def compare(actual, expected, label):
    if actual != expected:
        raise ValueError(f'{label} differs. Found {actual}, expected {expected}')


def check_strategy_tables():
    outcome = {(r['chain'], r['rule']): r for c in ('BTC', 'BCH')
               for r in read(RECOVERY/f'results/{c}-journal.csv')}
    for c in ('BTC', 'BCH'):
        coverage = read(OUT/f'{c}-coverage.csv')
        baseline, = read(OUT/f'{c}-all.csv')
        n = sum(int(r['txs']) for r in coverage if r['ok'] == 'true')
        wins = sum(int(r['ahead']) for r in coverage if r['ok'] == 'true')
        compare(n, int(baseline['wagers']), c)
        compare(round(100*wins/n, 2), round(float(baseline['wins']), 2), c)
        print(f'{c} complete wagers    {wins:,} / {n:,} = {100*wins/n:.4f}%')
        for r in read(OUT/f'{c}0-results.csv'):
            check = outcome[c, r['rule']]
            for field, column in [('original_n', 'streaks'), ('wallets', 'players')]:
                compare(int(r[column]), int(check[field]), (c, column))
            n = sum(int(check[x]) for x in ('positive_n', 'even_n', 'negative_n'))
            compare(n, int(r['streaks']), c)
            for field, column in [('net_usd', 'result'), ('stake_usd', 'wagered')]:
                compare(round(float(r[column]), 2), float(check[field]), (c, column))
            roi = 100*float(r['result'])/float(r['wagered'])
            compare(round(roi, 2), round(float(r['roi']), 2), (c, 'roi'))


def check_flow_inputs():
    for name, sha in FLOW_HASHES.items():
        payload = (FLOWS/name).read_bytes().replace(b'\r\n', b'\n')
        compare(hashlib.sha256(payload).hexdigest(), sha, name)
    rows = read(FLOWS/'wager-flows-bounds.csv')
    for r in rows:
        if not float(r['min_pct']) <= float(r['pct']) <= float(r['max_pct']):
            raise ValueError(r)
    for chain in ('BTC', 'BCH'):
        for side in {r['side'] for r in rows}:
            share = math.fsum(float(r['pct']) for r in rows
                              if r['side'] == side and r['chain'] == chain)
            compare(round(share, 2), 100.0, (chain, side))
    print('Flow inputs match the source snapshot. All shares fall within their bounds.')


if __name__ == '__main__':
    check_recovery()
    check_strategy_tables()
    check_flow_inputs()
