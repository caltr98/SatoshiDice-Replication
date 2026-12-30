# SatoshiDice replication

This repository connects **10,729,233 bets** to **7,083,085 wagers** on Bitcoin (BTC) and Bitcoin Cash (BCH). It contains the analysis code, aggregate results and examples for comparing Flat Betting, Martingale and D'Alembert under different orders of wagers within a block.

[Dataset on Hugging Face](https://huggingface.co/datasets/caltr98/SatoshiDice) · [Earlier SatoshiDice project](https://github.com/caltr98/SatoshiDiceAnalysis) · [Results and figures](docs/results.md) · [Reproduction guide](docs/reproduce.md) · [Data dictionary](docs/data_dictionary.md)

## Start with the examples

Use Python 3.11 in a fresh environment. The examples, aggregate checks and figure scripts run using the files in this repository. The [full dataset and smaller downloads](https://huggingface.co/datasets/caltr98/SatoshiDice) are available separately on Hugging Face.

```bash
git clone https://github.com/caltr98/SatoshiDice-Replication.git
cd SatoshiDice-Replication
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python examples/win_rate.py
python examples/recovery.py
python tests/check.py
python scripts/figures.py
```

On Windows PowerShell, activate the environment with `.\.venv\Scripts\Activate.ps1`. The table checks read [results](results). The figure scripts write 16 PDFs to `work/figures`. To start from transaction outputs, see the [reproduction guide](docs/reproduce.md).

## Why does the wager win rate change with the order?

The numerator counts wagers with a positive net result. The denominator counts the wagers retained by a rule. Changing the order can change which wagers satisfy that rule. Each wager keeps its original payment and stake.

| BCH Martingale sample | Wagers | Positive net results | Win rate |
|---|---:|---:|---:|
| Earliest eligible position (reference) | 35,605 | 10,311 | 28.96% |
| Latest eligible position (Last) | 35,645 | 10,489 | 29.43% |

The orders share 29,819 wagers, including 8,779 wins. The reference order alone retains 5,786 wagers with 1,532 wins. Last alone retains 5,826 with 1,710 wins. The [example](examples/win_rate.py) builds both rates from these three groups. With the two source tables, it also [joins the samples by wager ID](examples/win_rate.sql) and checks that all 29,819 shared net amounts agree.

Across **all complete BCH wagers**, the rate stays fixed at 649,037 / 1,786,828, or 36.32%.

## How does a streak end?

A consecutive streak follows adjacent wagers within a wallet. A recovery streak can continue after intervening wagers and closes at the first nonnegative cumulative balance. A single wager can belong to several recovery paths. For wallet profit, count it once. The [recovery example](examples/recovery.py) shows how two paths can share a wager.

| Task | Where to start |
|---|---|
| Understand the sampling rules, prize targets and order constraints | [Methods](docs/methods.md) |
| Trace a result to a CSV and plotting script | [Results and figures](docs/results.md) |
| Check saved recovery paths and wallet accounting | [Reference checks](docs/reproduce.md#reference-checks) |
| Recompute ordering sensitivity | [Order comparisons](docs/reproduce.md#ordering-sensitivity) |
| Build the native engine and run a synthetic test | [C++ replay](docs/reproduce.md#native-engine) |
| Inspect data coverage, exclusions and source terms | [Sources](docs/data_sources.md) and [validation](docs/validation.md) |

The [funding and payout chart](results/flows) uses an earlier extract of 7,083,086 betting transactions. This extract contains one more BCH transaction and ten more bets. Use the strategy ledger for streak results. The [source guide](docs/data_sources.md) gives both sets of counts.

## Reuse and citation

[MIT](LICENSE) covers the original software. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) covers original tables and documentation to the extent the contributors control those rights. Coin Metrics community rates retain [CC BY-NC 4.0](https://github.com/coinmetrics/data/blob/master/LICENSE). Read the [third-party notices](NOTICE) before reusing data. Please cite the [software](CITATION.cff) with the Git commit you used and, when applicable, the matching [data revision](dataset.json).
