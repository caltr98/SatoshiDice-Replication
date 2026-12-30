# Reading the Parquet files

Each file belongs to a stage. Start from the stage needed for your question. A chain prefix of `BTC` or `BCH` distinguishes the two ledgers. Always keep the chain with the identifier when combining tables.

| Directory | Observation or use |
|---|---|
| `data/bets` | One candidate betting output, including execution and settlement evidence |
| `data/payments` | Payment records for checking the output classification |
| `data/wagers` | One aggregate wallet transaction, including ordering barriers |
| `data/ordering` | Direct and indirect dependencies, plus the BCH game-order comparison |
| `data/settlement` | Block heights and settlement dates |
| `analyses/consecutive` | Membership steps and streak summaries for the three fixed orderings |
| `analyses/orders` | One compact set of order and strategy labels per chain and seed |
| `analyses/recovery` | Paths, memberships, reference checkpoints and derived wallet and activity tables |
| `analyses/balance` | Wallet balance checkpoints and additional records |
| `analyses/sensitivity` | Features used in the ordering comparisons |

## Wagers

* `actor` is a common-input address cluster. `h` and `pos` locate a transaction within its chain. `bet_txid` and `bet_vout` identify a source output.
* The aggregate `id` uses the minimum constituent identifier. Join wager-level results with the pair `(chain, id)`. `refq` records the reference sequence.
* `outputs` counts candidate outputs within the transaction. `bets` counts the executed bets. Filter on `bets > 0` for played wagers and on `ok` for complete wagers.
* `b` and `net` are stake and net gain in units of 10⁻⁸ coin. `price` is the daily USD price per coin scaled by 10¹². Net USD is `net * price / 1e20`. Use a wide integer for the product.
* `prize` uses the common denominator 87,360,000,000 for the sum of nominal gross prizes. A zero value marks missing odds in this table.

## Order files and rule codes

The consecutive filenames use suffixes 0, 1 and 2 for reference, Last and hash order. The compact order files use seeds 0, -1 and -2 for those same orderings. Seeds 1 through 200 are sampled orders. Seed -3 adds a BCH game-order check. There are 203 orders for BTC and 204 for BCH.

For each compact order, `slot0 + ref_offset` gives the zero-based row in the wager table sorted by `actor, refq`. In each rule column, 0 means excluded, 1 starts a streak and 2 continues it. The rule identifiers are 1 for Flat Betting, 2 for Martingale and 3 for D'Alembert.

## Recovery

`opening` identifies a path. A membership links that opening to wager `id`. The same wager can appear under multiple openings. `terminal` identifies the last member, and `state` is 0 for positive, 1 for break-even, 2 for open and 3 for interrupted. The three rule flags use bits 1, 2 and 4 respectively. Rule 0 in the summary tables covers all paths, including singletons.

The reference table records the wager checkpoint (`pt = 0`) and the settlement checkpoint (`pt = 1`). Some observations lack a settlement time. A missing later wager and a wager placed before settlement have different interpretations. Consult the [reconciliation query](https://github.com/caltr98/SatoshiDice-Replication/blob/main/src/sql/reconcile.sql) when aggregating these fields. Settlement information is retrospective.
