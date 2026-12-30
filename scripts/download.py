"""Download public input data and check every selected SHA-256 digest."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
STAGES = ("demo", "wagers", "consecutive", "reference", "reconcile", "sensitivity", "all")
DEMO = {f"analyses/consecutive/BCH{i}-steps.parquet" for i in (0, 1)}


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def select(name, stage, chains):
    if stage == 'demo':
        return name in DEMO
    file = PurePosixPath(name).name
    if any(file.startswith(c) for c in {'BTC', 'BCH'} - chains):
        return False
    if stage == 'all':
        return True
    if name.startswith('data/wagers/'):
        return True
    if stage == 'reconcile':
        return name in {f'analyses/recovery/{c}-{kind}.parquet'
                        for c in chains for kind in ('tracks', 'steps', 'reference')}
    if stage == 'sensitivity':
        return name.startswith('analyses/orders/')
    if name.startswith(('data/bets/', 'data/ordering/')):
        return True
    if stage in ('consecutive', 'reference') and name.startswith('analyses/consecutive/'):
        return True
    if stage == 'reference':
        return (name == 'data/settlement/heights.parquet' or
                name in {f'analyses/orders/{c}/{c}0.parquet' for c in chains} or
                name in {f'analyses/recovery/{c}-{kind}.parquet'
                         for c in chains for kind in ('tracks', 'steps')})
    return False


def fetch(root, name, pin, expected, offline, authenticated):
    path = root / name
    if not path.resolve().is_relative_to(root) or path.is_symlink():
        raise ValueError(f'Unsafe output path {path}')
    if path.exists():
        if digest(path) != expected:
            raise ValueError(f'Checksum mismatch for {path}. Keep it and use a new --data directory.')
        return
    if offline:
        raise FileNotFoundError(path)
    from huggingface_hub import hf_hub_download
    hf_hub_download(repo_id=pin['repository'], repo_type='dataset', filename=name, revision=pin['revision'],
                    token=authenticated, local_dir=root)
    if digest(path) != expected:
        raise ValueError(f'Checksum mismatch for {path}')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=STAGES)
    parser.add_argument('--chain', choices=['BTC', 'BCH', 'both'], default='both')
    parser.add_argument('--data', type=Path, default=ROOT/'dataset')
    parser.add_argument('--authenticated', action='store_true',
                        help='Use your existing Hugging Face login instead of anonymous access')
    parser.add_argument('--offline', action='store_true', help='Verify an existing download')
    parser.add_argument('--list', action='store_true', help='Print selected paths without contacting the Hub')
    args = parser.parse_args()
    if args.stage == 'demo' and args.chain == 'BTC':
        parser.error('The two-file demonstration uses BCH. Omit --chain or select BCH.')
    chains = {'BTC', 'BCH'} if args.chain == 'both' else {args.chain}
    pin = json.loads((ROOT/'dataset.json').read_text(encoding='utf-8'))
    root = args.data.resolve()
    manifest = ROOT/pin['manifest']
    if digest(manifest) != pin['manifest_sha256']:
        raise ValueError('The included manifest does not match dataset.json')
    entries = {}
    for line in manifest.read_text(encoding='utf-8').splitlines():
        sha, name = line.split('  ', 1)
        if name in entries or name.startswith('/') or '..' in PurePosixPath(name).parts:
            raise ValueError(f'Unexpected path in manifest {name}')
        entries[name] = sha
    if len(entries) != pin['files']:
        raise ValueError('Incomplete file list')
    paths = [name for name in entries if select(name, args.stage, chains)]
    if not any(path.endswith('.parquet') for path in paths):
        raise ValueError('No Parquet files selected')
    if args.stage == 'demo' and not DEMO.issubset(paths):
        raise ValueError('Missing example inputs')
    for i, name in enumerate(paths, 1):
        print(f'{i}/{len(paths)}  {name}', flush=True)
        if not args.list:
            fetch(root, name, pin, entries[name], args.offline, args.authenticated)
    if not args.list:
        print(f'Verified {len(paths)} files and the manifest at {pin["revision"]}')


if __name__ == '__main__':
    main()
