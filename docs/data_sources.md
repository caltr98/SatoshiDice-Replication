# Sources and coverage

The [replication dataset](https://huggingface.co/datasets/caltr98/SatoshiDice) contains classified betting outputs, transaction-level wagers, ordering constraints and derived analysis tables. The [code repository](https://github.com/caltr98/SatoshiDice-Replication) starts from those classified outputs. It includes the aggregate tables as well as examples that work without a blockchain node.

| Coverage | Bitcoin | Bitcoin Cash |
|---|---:|---:|
| Last block considered | 478,558 | 980,113 |
| Candidate outputs | 6,421,503 | 4,504,944 |
| Executed bets | 6,356,403 | 4,372,830 |
| Played wagers | 5,285,321 | 1,797,764 |
| Complete wagers | 5,283,650 | 1,786,828 |
| Complete wagers with a nominal prize | 5,283,480 | 1,786,828 |

## From a payment to a wager

One transaction can fund multiple bets. The analysis groups its outputs into one wager and keeps interruptions in the ordering. Restricting the wager table to rows with `bets > 0` counts played wagers. Requiring `ok` gives the complete sample. The strategy match also needs a known nominal prize. The 170 complete BTC wagers without one remain in the baseline.

The reconstruction draws on Bitcoin and Bitcoin Cash blockchain records, the BigQuery Bitcoin Cash dataset, Alchemy, archived game rules, SatoshiDice service records and payout transactions. The [service chronology and rule evidence](https://github.com/caltr98/SatoshiDiceAnalysis/tree/main/evidence/service-history) document the historical changes. The [earlier payment classification](https://github.com/caltr98/SatoshiDiceAnalysis/tree/main/evidence/payment-classification) records a previous treatment of BCH payments. A recorded game outcome and the sign of a wager's net return answer different questions.

## Which counts go with the flow chart?

The historical [funding and payout extract](https://github.com/caltr98/SatoshiDiceAnalysis/tree/21282518dec52ec0f77dc5c5facb966cd42a4425/evidence/wager-flows) counts 4,372,840 BCH bets in 1,797,765 transactions. The strategy ledger counts 4,372,830 BCH bets in 1,797,764 transactions. Both use 6,356,403 BTC bets in 5,285,321 transactions. Use the earlier denominators only for the flow chart. Its [source list](https://github.com/caltr98/SatoshiDiceAnalysis/blob/21282518dec52ec0f77dc5c5facb966cd42a4425/evidence/wager-flows/sources.bib) documents external labels, including WalletExplorer, GraphSense and Blockchain.com.

## Attribution and reuse

Credit Calogero Turco, *SatoshiDice: Wagers, streaks and wallet balances*, with the [dataset URL](https://huggingface.co/datasets/caltr98/SatoshiDice) and revision. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) applies to the original compilation, derived tables and documentation within the contributors' rights. Indicate any changes when sharing these materials.

Daily USD conversions use [Coin Metrics community data](https://github.com/coinmetrics/data). The rates retain the source's [CC BY-NC 4.0 terms](https://github.com/coinmetrics/data/blob/master/LICENSE). The tables align daily prices to wagering dates and use integer scaling for arithmetic. Historical records, external labels and other third-party materials retain their own terms. The software in the [replication repository](https://github.com/caltr98/SatoshiDice-Replication/blob/main/LICENSE) is available under MIT.

A wallet identifier represents an inferred cluster of addresses. Clusters can split one user's funds or combine addresses under different control. Neither a shared cluster nor a matching sequence establishes who controlled it or which strategy they intended to follow.
