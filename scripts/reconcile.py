"""Reconcile reference paths, balances, later play and the wallet-level ledger."""
from pathlib import Path
from argparse import ArgumentParser
import duckdb

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT/'results/recovery/results'


def compare(db, chain, name, table, keys, values):
    csv = TABLES/(table+'.csv')
    db.read_csv(str(csv), header=True).create_view('published', replace=True)
    using = ','.join(keys)
    cols = ','.join(keys+values)
    a = f'SELECT {cols} FROM {name}'
    b = f"SELECT {cols} FROM published WHERE chain='{chain}'"
    checks = db.execute(f"""SELECT count(*) FROM (
        ({a} EXCEPT ALL {b}) UNION ALL ({b} EXCEPT ALL {a}))""").fetchone()[0]
    if checks:
        raise ValueError(f'{chain} {table} disagrees with {name} on {checks} rows for {using}')
    print(f'{chain} agreement with {csv.name}')


def verify(chain, data, destination):
    with duckdb.connect(config={'threads':8, 'memory_limit':'32GB'}) as db:
        db.read_parquet(str(data/f'data/wagers/{chain}.parquet')).create_view('wagers')
        for view, suffix in (('tracks','tracks'), ('members','steps'), ('endpoints','reference')):
            path = data/f'analyses/recovery/{chain}-{suffix}.parquet'
            db.read_parquet(str(path)).create_view(view)
        db.execute((ROOT/'src/sql/reconcile.sql').read_text(encoding='utf-8'))
        compare(db, chain, 'outcomes','recovery',['rule'],
                'eligible_n profitable even open_n interrupted wallets open_wallets'.split())
        compare(db, chain, 'funds','figure11',['rule','pt'],
                'n wallets last_positive last_even last_negative empty_n below_min short_n changed_only unchanged outside'.split())
        compare(db, chain, 'later','figure12',['rule','status'],
                'n wallets no_next earlier_only later_n no_later'.split())
        compare(db, chain, 'totals',chain+'-money',[],['wallets','unique_wagers','stakes_usd','net_usd'])
        for name in ('outcomes','funds','later','totals'):
            db.sql(f'SELECT * FROM {name} ORDER BY ALL').write_csv(
                str(destination/f'{chain}-{name}.csv'), header=True)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--chain', choices=['BTC','BCH','both'], default='both')
    parser.add_argument('--data', type=Path, default=ROOT/'dataset')
    parser.add_argument('--work', type=Path, default=ROOT/'work/reconciled')
    args = parser.parse_args()
    args.work.mkdir(exist_ok=True, parents=True)
    for chain in ('BTC', 'BCH') if args.chain == 'both' else [args.chain]:
        verify(chain, args.data, args.work)
