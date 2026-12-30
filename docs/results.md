# From the paper to the files

All paths in the tables below are relative to [results](../results). Replace `CHAIN` with `BTC` or `BCH`. File suffix 0 denotes the reference order. Run [scripts/figures.py](../scripts/figures.py) to create the PDFs under `work/figures`. Figure 11 uses two PDFs.

| Quantity | CSV or directory |
|---|---|
| Played and complete wagers | `ledger/out/CHAIN-coverage.csv` |
| Baseline wager outcomes | `ledger/out/CHAIN-all.csv` |
| Fixed-order streak counts and returns | `ledger/out/CHAIN0-results.csv`, with suffixes 1 and 2 for Last and hash order |
| Membership by order in the BCH example | `examples/bch_martingale_membership.csv` |
| Consecutive streak outcomes | `recovery/results/CHAIN-journal.csv` |
| Recovery outcomes, interrupted paths and open wallets | `recovery/results/recovery.csv` |
| Order comparisons | `ledger/order-sensitivity/ranges.csv` |
| Funding and payout shares | `flows/wager-flows.csv` and `flows/wager-flows-bounds.csv` |

| Figure | Input | Output stem |
|---|---|---|
| 1 | Dependency example in `src/figures/ordering.py` | `ordering-utxo` |
| 2 | `ledger/tables/CHAIN0/length.csv` | `pula/lengths` |
| 3 | `ledger/tables/CHAIN0/activity.csv` | `pula/activity-flat` |
| 4 and 5 | `ledger/tables/CHAIN0/stakes.csv` | `pula/opening`, `pula/stakes` |
| 6 | `ledger/tables/CHAIN0/boxes-usd.csv` | `pula/boxes` |
| 7 and 8 | `ledger/tables/CHAIN0/activity.csv` | `pula/activity-martingale`, `pula/activity-dalembert` |
| 9 and 10 | `ledger/order-sensitivity` and `ledger/one-stake` | `budget_targets`, `budget_one_stake` |
| 11 | `recovery/results/recovery.csv` and `recovery/results/figure11.csv` | `recovery`, `budget_continuation_pool` |
| 12 | `recovery/results/figure12.csv` | `post_settlement_pool` |
| 13 and 14 | `ledger/order-sensitivity` and the matching code in `src/figures` | `pula/sensitivity/filters`, `pula/sensitivity/overview` |
| 15 | `flows` | `wager-flows` |

For example, the BCH row for rule 2 in `ledger/out/BCH0-results.csv` has 12,793 consecutive Martingale streaks and 35,605 wagers. The 10,311 positive wagers give a 28.96% wager win rate. In the corresponding recovery summary, 8,001 paths finish ahead, 226 break even and 4,631 remain open. Those three outcomes sum to 12,858 eligible paths. The separate 1,336 interrupted paths are outside that denominator.
