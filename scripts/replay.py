"""Reproduce the two strategy definitions from the public payment-level data."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import os
import subprocess
import duckdb

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT/'src/sql'
ENGINE = ROOT/'src/engine'
SCOPE = {'BTC':(6356403,5285321), 'BCH':(4372830,1797764)}


def relative(path):
    return path.resolve().as_posix().replace("'", "''")


def query(db,filename,params):
    sql = (SQL/filename).read_text(encoding='utf-8')
    for key,value in params.items():
        sql = sql.replace('@'+key,str(value))
    db.execute(sql)


def build(directory):
    directory.mkdir(exist_ok=True,parents=True)
    for name in ('scan','orders','pool'):
        exe = directory/name
        src = ENGINE/(name+'.cpp')
        if not exe.exists() or any(p.stat().st_mtime>exe.stat().st_mtime for p in (src,ENGINE/'scan.cpp')):
            subprocess.run(['g++','-std=c++17','-O3','-ffp-contract=off','-fopenmp',
                            str(src),'-o',str(exe)],check=True)


def connect():
    db=duckdb.connect(config={'threads':8,'memory_limit':'32GB'})
    db.execute("SET TimeZone='UTC'")
    return db


def compare(db,actual,expected,columns='*'):
    a = f"SELECT {columns} FROM '{relative(actual)}'"
    b = f"SELECT {columns} FROM '{relative(expected)}'"
    difference = db.execute(f"SELECT count(*) FROM (({a} EXCEPT ALL {b}) UNION ALL ({b} EXCEPT ALL {a}))").fetchone()[0]
    if difference:
        raise ValueError(f'{actual} differs from {expected} by {difference} rows')
    print('Exact row match',expected.name,flush=True)


def aggregate(data,chain):
    n,w=SCOPE[chain]
    with connect() as db:
        query(db,'aggregate.sql',dict(C=chain,N=n,W=w,bets=relative(data/f'data/bets/{chain}.parquet')))
    ranks=data/f'data/wagers/{chain}.parquet'
    edges=data/f'data/ordering/{chain}-dependencies.parquet'
    with connect() as db:
        query(db,'order.sql',dict(C=chain,ranks=relative(ranks),edges=relative(edges)))
        compare(db,Path(f'{chain}.parquet'),ranks)
        if chain=='BCH':
            game=relative(data/'data/ordering/BCH-game-order.parquet')
            db.execute(f"COPY (SELECT id,rank0 FROM '{game}' ORDER BY rank0) TO 'id-order.txt' (HEADER FALSE,DELIMITER ' ')")


def prepare_heights(data,chain):
    heights=relative(data/'data/settlement/heights.parquet')
    with connect() as db:
        db.execute(f"""COPY (SELECT chain,id,coalesce(settled,-1) FROM '{heights}'
                  WHERE chain='{chain}' ORDER BY id) TO 'recovery/heights.txt'
                  (HEADER FALSE,DELIMITER ' ')""")


def consecutive(binary,data,chain):
    subprocess.run([binary/'scan',chain],check=True)
    for order in range(3):
        prefix=chain+str(order)
        destination=Path('tables',prefix)
        destination.mkdir(exist_ok=True,parents=True)
        args=dict(C=chain,P=prefix,out=destination.as_posix())
        with connect() as db:
            query(db,'metrics.sql',args)
            query(db,'distributions.sql',args)
            for key in ('steps','streaks'):
                file=Path(f'{prefix}-{key}.parquet')
                compare(db,file,data/'analyses/consecutive'/file)


def check_binary(data,chain,seed):
    # The per-slot delta reverses the compression in src/orderings/pack_orders.cpp.
    source=relative(data/f'analyses/orders/{chain}/{chain}{seed}.parquet')
    output=Path(f'orders/{chain}{seed}.bin')
    expected=hashlib.sha256()
    with connect() as db:
        words=db.execute(f"""SELECT ((slot0::BIGINT+ref_offset)::UBIGINT
             | (flat::UBIGINT<<24) | (martingale::UBIGINT<<26) | (dalembert::UBIGINT<<28))::UINTEGER AS word
             FROM '{source}' ORDER BY slot0""").fetchnumpy()['word']
        expected.update(words.astype('<u4',copy=False).tobytes())
    with output.open('rb') as file:
        observed=hashlib.file_digest(file,'sha256')
    if observed.digest()!=expected.digest():
        raise ValueError(f'Generated order differs from {source}')


def recovery_check(db,data,chain):
    tracks=data/f'analyses/recovery/{chain}-tracks.parquet'
    steps=relative(data/f'analyses/recovery/{chain}-steps.parquet')
    names='actor,opening,terminal,length_n,flags,possible,undetermined,state,balance,net_usd_raw,stake_usd_raw'.split(',')
    schema=','.join(f"'{c}':'HUGEINT'" for c in names)
    db.execute(f"""COPY (SELECT * FROM read_csv('recovery/{chain}.tracks',header=false,
                  columns={{{schema}}})) TO 'recovery/{chain}-tracks.parquet' (COMPRESSION ZSTD)""")
    compare(db,Path(f'recovery/{chain}-tracks.parquet'),tracks)
    db.execute(f"""CREATE TEMP TABLE replayed AS SELECT * FROM read_csv('recovery/{chain}.steps',
                  header=false,columns={{'opening':'BIGINT','id':'BIGINT'}})""")
    n=db.execute(f"""SELECT count(*) FROM ((FROM replayed EXCEPT ALL SELECT opening,id FROM '{steps}')
                  UNION ALL (SELECT opening,id FROM '{steps}' EXCEPT ALL FROM replayed))""").fetchone()[0]
    if n: raise ValueError(f'Recovery memberships differ by {n} rows')
    print('Exact membership match',chain,flush=True)


def run_chain(chain,mode,data,work,binary):
    folder=work/chain
    for name in ('out','orders','recovery/orders'):
        (folder/name).mkdir(exist_ok=True,parents=True)
    os.chdir(folder)
    aggregate(data,chain)
    if mode=='wagers':
        return
    consecutive(binary,data,chain)
    if mode=='consecutive':
        return
    prepare_heights(data,chain)
    seeds=[0] if mode=='reference' else list(range(-3 if chain=='BCH' else -2,201))
    subprocess.run([binary/'orders',chain]+(['0'] if mode=='reference' else []),check=True)
    for seed in seeds:
        check_binary(data,chain,seed)
    print(f'Checked {len(seeds)} encoded orders for {chain}',flush=True)
    subprocess.run([binary/'pool',chain]+(['0'] if mode=='reference' else []),cwd='recovery',check=True)
    with connect() as db:
        recovery_check(db,data,chain)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['wagers','consecutive','reference','all'])
    parser.add_argument('--chain',choices=['BTC','BCH','both'],default='both')
    parser.add_argument('--data',type=Path,default=ROOT/'dataset')
    parser.add_argument('--work',type=Path,default=ROOT/'work')
    args=parser.parse_args()
    data=args.data.resolve()
    work=args.work.resolve()
    if data==work or work.is_relative_to(data):
        raise ValueError('Keep the output directory separate from the downloaded data')
    os.environ['OMP_NUM_THREADS']='8'
    binary=work/'bin'
    if args.mode!='wagers':
        build(binary)
    for chain in SCOPE if args.chain=='both' else [args.chain]:
        run_chain(chain,args.mode,data,work,binary)


if __name__=='__main__':
    main()
