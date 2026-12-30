# How wagers and streaks are counted

## Wager outcomes

The ledger combines bets in the same wallet transaction. Add the stakes and the net payments across its outputs. A complete wager wins when its net amount is positive. Break-even wagers stay in the denominator. The unfiltered rates are 2,338,244 / 5,283,650 on BTC and 649,037 / 1,786,828 on BCH.

The scheduled gross prize is the sum of each stake times its historical payout multiplier, before payout rounding and fees. A known prize lets the engine compare stakes across changes in terms. The aggregation code recovers 448 missing BTC rates at heights 224761, 224762, 224791 and 300084 where the relevant schedules agree. The [SQL](https://github.com/caltr98/SatoshiDice-Replication/blob/main/src/sql/aggregate.sql) records the exact arithmetic.

## Order within a block

Spend dependencies constrain the order, including dependencies through intervening transactions outside SatoshiDice. Among eligible transactions, the reference order takes the earliest recorded position and Last takes the latest. The hash order uses a deterministic hash ranking. Each sampled order chooses among the transactions eligible at that step. This procedure need not give every complete ordering the same probability.

## Two definitions of a streak

For a consecutive streak, each next wager must meet the rule's target within the inclusive 5% tolerance. Targets are expressed in nominal gross prizes. Flat Betting retains the preceding prize. Martingale doubles the preceding prize after a loss and returns to the opening prize after a win. D'Alembert adds the opening unit after a loss and subtracts it after a win, down to the opening unit. A tie repeats the previous amount. See the [matching implementation](https://github.com/caltr98/SatoshiDice-Replication/blob/main/src/engine/scan.cpp) for the prize comparison and handling of limits.

Consecutive streaks contain at least two wagers and are disjoint within each rule. For Martingale and D'Alembert the retained streak must include a qualifying raise after a loss. The entire streak counts, including the opening wager and any wagers that also match Flat Betting. An unresolved raise affects the raise classification.

For recovery streaks, the [engine](https://github.com/caltr98/SatoshiDice-Replication/blob/main/src/engine/pool.cpp) keeps multiple paths open for each wallet. A wager can extend several compatible paths. An unmatched loss opens a path. An unmatched nonnegative wager can stand alone. A path closes when its cumulative net amount first reaches or exceeds zero in native units. An incomplete observation can interrupt a path. Paths still below zero at the end of observation remain open.

## Choosing the denominator

Use the wagers selected by one rule and one ordering for that rule's wager win rate. Reordering can change membership while leaving every individual payment unchanged. A profitable streak has positive cumulative net return. For wallet totals, count a shared wager once. For dollar ROI, divide total net dollars by total dollars staked. Averaging the individual wallet ratios gives a different measure.
