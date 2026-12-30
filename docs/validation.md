# What the checks cover

The [input manifest](../data/SHA256SUMS.txt) pins the contents of all 456 Parquet files. The [release manifest](../SHA256SUMS.txt) covers the GitHub files except itself. The dataset also carries its own manifest. Each digest belongs to the file bytes at the indicated path.

| Check | Evidence |
|---|---|
| [Table checks](../tests/check.py) | Baseline counts, strategy counts and returns, recovery accounting, and the original flow CSV digests |
| [Win-rate example](../examples/win_rate.py) with `--data dataset` | A join by BCH wager ID across the two orders and comparison of shared net results |
| [Replay](../scripts/replay.py) in reference mode | Multiset comparisons of wager and consecutive tables, encoded reference order and recovery paths and memberships |
| [Order summaries](../scripts/summarize.py) | Counts and rates reconstructed from saved order labels and ledger rows |
| [Reconciliation](../scripts/reconcile.py) | Recovery accounting, terminal balances, funding and subsequent play |
| [Synthetic case](../tests/test_pool.py) | Overlap, break-even, interruption and open paths |

The release uses previously computed research outputs. During preparation, the reference replay matched the stored wager rows, three fixed consecutive orderings, reference order and recovery results on each chain. This comparison checks consistency with the archived implementation. It cannot independently establish wallet ownership or the completeness of historical game records.

The flow chart uses an [earlier extract](data_sources.md#which-counts-go-with-the-flow-chart). Interrupted paths and missing odds remain identifiable. Use the [methods](methods.md) to choose the right denominator for each result.
