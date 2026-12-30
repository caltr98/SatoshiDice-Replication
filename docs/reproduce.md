# Reproduction guide

Clone [the repository](https://github.com/caltr98/SatoshiDice-Replication) and run commands from its root. Use Python 3.11 in a virtual environment. The full replay needs Linux, GNU C++17 and OpenMP. The examples, figures and table checks use Python alone.

## Start small

```bash
python -m pip install -r requirements.txt
python examples/win_rate.py
python examples/recovery.py
python tests/check.py
python scripts/figures.py
```

These commands read the supplied aggregate tables. The figures go to `work/figures`. The [figure index](results.md) connects each panel to its inputs.

## Select a download

The [dataset on Hugging Face](https://huggingface.co/datasets/caltr98/SatoshiDice) contains individual Parquet files. The downloader uses the input revision in [dataset.json](../dataset.json) and verifies every selected file against [SHA256SUMS.txt](../data/SHA256SUMS.txt). Access is public. Omit `--authenticated` for anonymous downloads.

```bash
python -m pip install -r requirements-download.txt
python scripts/download.py demo --list
python scripts/download.py demo
python examples/win_rate.py --data dataset
```

The example reads only two BCH files. It checks the shared wagers individually and compares the three membership counts with the saved CSV.

| Download | Inputs |
|---|---|
| `demo` | Reference and Last BCH consecutive steps |
| `wagers` | Classified betting outputs, ordering constraints and wager tables |
| `consecutive` | Wager inputs plus the three fixed consecutive results |
| `reference` | Consecutive inputs, settlement heights, reference order and recovery paths |
| `reconcile` | Wagers, paths, membership steps and reference checkpoints |
| `sensitivity` | Wagers and saved order files |
| `all` | All 456 core Parquet files, 3,602,094,318 bytes |

Add `--chain BTC` or `--chain BCH` to select a chain. Omit the option for both. Use `--data PATH` consistently for a custom input directory. With `--offline` the downloader verifies existing files without network access. A checksum mismatch stops the download and preserves the local file.

## Reference checks

```bash
python scripts/download.py reconcile --chain BCH
python scripts/reconcile.py --chain BCH
```

This checks the running net result of each recovery path, funding and later play at the checkpoints, and wallet totals. It uses the supplied balance observations. Outputs go to `work/reconciled`.

## Ordering sensitivity

```bash
python scripts/download.py sensitivity --chain BCH
python scripts/summarize.py --chain BCH --orders fixed
python scripts/summarize.py --chain BCH --orders all
```

The first summary decodes the fixed orders. The second includes 200 sampled orders. Use `--orders demo` to compare reference and Last. See [the data dictionary](data_dictionary.md) before joining order files to the ledger. Encoded offsets point to reference rows. Use the wager table to recover the IDs.

## Native engine

```bash
python tests/test_pool.py
python scripts/download.py reference --chain BCH
python scripts/replay.py reference --chain BCH
```

The synthetic test uses no downloaded inputs. The replay builds the C++ engine with GNU g++ and compares regenerated rows with the archived reference. For BTC, substitute `BTC` in both download and replay commands. To stop earlier, use the matching `wagers` or `consecutive` mode for both commands. The wager-only mode uses DuckDB.

For both chains and every saved order, use a separate output directory with room for intermediate files.

```bash
python scripts/download.py all
python scripts/replay.py all --work work/full
```

The replay uses eight threads and a DuckDB memory limit of 32 GB. Keep output outside the dataset directory. The optional `src/orderings/pack_orders.cpp` converter for existing engine binaries requires the DuckDB C header and library. The published Parquet files are already converted.

The replay starts with classified blockchain outputs and the supplied spending dependencies. It does not rebuild a node, cluster raw blockchain addresses or reconstruct external historical labels.
