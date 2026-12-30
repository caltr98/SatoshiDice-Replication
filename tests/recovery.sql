-- Aggregate checks. Run with DuckDB from the root of the review bundle.
create macro ensure(a,m) as if(coalesce(a,false),true,error(m));
select ensure(count(*)=2 and sum(wagers)=7083085 and sum(bets)=10729233 and sum(retained)=7070308 and
 sum(incomplete+missing_prize+retained)=sum(wagers),'ledger coverage') from read_csv('results/*-scope.csv');
select ensure(sum(matched_paths)=3076176 and sum(incorrect_paths)=0 and sum(memberships)=7661066,'track verification')
 from read_csv('results/*-path-check.csv');
select ensure(sum(dated)=7093289 and sum(rows_n)=sum(dated) and max(maximum_scale_residual)<=0.5,'rate match') from 'results/prices.csv';
select ensure(sum(priced_n)=sum(settled_n) and sum(distinct_ends-settled_n)=6,'settlement dates') from 'results/settlement-prices.csv';
select ensure(count(*)=2 and countif(m.unique_wagers<>w.n or m.stakes_usd<>round(w.stakes,2) or m.net_usd<>round(w.gain,2))=0,'wallet money')
 from read_csv('results/*-money.csv') m join (select chain,sum(n) n,sum(stakes_usd) stakes,sum(net_usd) gain
 from read_csv('results/*-daily-usd.csv') group by chain) w using(chain);
select ensure(count(*)=406 and count(distinct(chain,seed))=406 and countif(memberships<valid or starts>valid)=0,'orders')
 from 'results/accounting-all.csv';
select ensure(count(*)=1218 and min(gap_pp)>0 and min(wallet_gap_pp)>0,'ordering robustness') from 'results/order-comparison.csv';
select ensure(count(*)=6 and min(orders)=203 and min(positive_gap)=203 and min(positive_gap_equal_wallet)=203,'direction') from 'results/gaps.csv';
select ensure(count(*)=42 and countif(a.changed_multiplier<>b.changed_odds or a.later_smaller_usd<>b.smaller_usd or
 a.later_n<>b.later_n or a.n<>b.n or a.n<>a.no_next+a.earlier_only+a.later_n)=0,'exact multiplier and follow-up')
 from read_csv('results/*-later-play.csv') a join read_csv('results/*-crosschecks.csv') b
 on a.chain=b.chain and a.rule=b.rule and a.bucket=b.grp;
select ensure(count(*)=6 and countif(a.streaks<>a.profitable+a.break_even+a.left_open or a.left_open<>a.last_positive+a.last_even+a.last_negative
 or round(100*a.left_open/a.streaks,2)<>a.open_percent or a.left_open<>b.n or a.left_open<c.n or a.left_open-c.n<>case
 when a.network='Bitcoin' then 0 when a.strategy='Flat Betting' then 6 when a.strategy='Martingale' then 1 else 2 end)=0,'outcome and settlement counts')
 from 'tables/11a-open-streaks.csv' a join (select network,strategy,sum(streaks) n from 'tables/11b-wallet-funding.csv' where checkpoint='Wager block' group by 1,2) b using(network,strategy)
 join (select network,strategy,sum(streaks) n from 'tables/11b-wallet-funding.csv' where checkpoint='Settlement block' group by 1,2) c using(network,strategy);
select ensure(count(*)=36 and countif(b.streaks<>p.streaks or p.streaks<>no_further_wager+further_play_only_through_settlement_block+wager_in_a_later_block
 or p.streaks<>no_wager_after_settlement+wager_in_a_later_block)=0,'funding and follow-up')
 from 'tables/11b-wallet-funding.csv' b join 'tables/12-later-play.csv' p using(network,strategy,funding) where b.checkpoint='Settlement block';
select ensure(count(*)=36 and countif(streaks<>no_further_wager+first_before_and_none_after+first_in_settlement_block_and_none_after+
 wager_in_a_later_block or no_wager_after_settlement<>streaks-wager_in_a_later_block)=0,'time partition') from 'tables/continuation.csv';
select ensure(count(*)=1 and bool_and(n=4630 and empty_n=2705 and below_min=686 and short_n=65 and short_total=3456 and
 changed_only=273 and unchanged=895 and sufficient=1168 and outside=6 and target_impossible=16),'reference funding')
 from 'results/figure11.csv' where chain='BCH' and rule=2 and pt=1;
select ensure(count(*)=1 and bool_and(streaks=3456 and no_further_wager=641 and no_wager_after_settlement=2502 and
 wager_in_a_later_block=954 and distinct_first_later_wagers=639 and wallets_with_later_wagers=374 and
 lower_dollar_stake=688 and changed_multiplier=524 and lower_dollar_stake_and_changed_multiplier=341 and incoming_in_between=453),
 'manuscript counts') from 'tables/continuation.csv' where network='Bitcoin Cash' and strategy='Martingale' and funding='Shortfall';
select ensure(count(*)=4 and countif(net_usd<>case step_label when 'first and third' then -0.18 when 'second and third' then 4.20
 when 'wallet over three' then -4.56 else -0.32 end)=0,'worked examples') from 'results/examples-accounting.csv';
select ensure(count(*)=75127 and countif(minimum_usd<=0 or maximum_usd<minimum_usd or day_utc is null)=0,'daily limits')
 from 'limits/daily-limits-usd.csv';
select ensure(count(*)=180 and countif(basis='forum_display')=10 and countif(not positive_display)=2 and countif(usd_per_unit is null)=0,
 'source coverage') from 'limits/captured-menus-usd.csv';
select ensure(count(*)=1 and bool_and(outputs=4504944 and operator_n=2638840 and caps=1624 and rejections=10 and
 record_violations+bad_rejections+bad_caps+exact_violations+outside_paid+outside_with_evidence=0 and conflicting_implied_caps=1
 and ledger_below=2408 and ledger_above=256),'limit evidence') from 'limits/final-audit.csv';
select ensure(count(*)=1 and bool_and(affected=21 and includes_below=18 and includes_above=3),'affected paths')
 from 'limits/ledger-coverage.csv' where rule=2 and state=2;

select ensure(count(*)=3 and list(matching_streaks order by step_number)=[0,0,2] and
 list(matching_strategy_pairs order by step_number)=[0,0,3] and list(singleton_started order by step_number)=[1,1,0] and
 list(affected_streaks_closed order by step_number)=[0,0,1] and round(sum(net_gain_usd),2)=-4.56,'pool example')
 from 'tables/wager-example.csv';
select ensure(count(*)=1 and bool_and(unique_terminals=4164 and shared_terminal=293 and cost_varies=9 and ledger_mismatches=0),
 'within-rule sharing') from 'results/BCH-shared-ends.csv' where rule=2;
select ensure(count(*)=1 and bool_and(sent_usd=4767.04 and stake_usd=1787.64 and multiplier=1.5 and paid_usd=2681.46 and returned_excess_usd=2979.40),
 'observed capped bet') from 'limits/observations-usd.csv' where game_id=982652;

with admission as (
 select *,if(network='Bitcoin','BTC','BCH') as chain from 'tables/admissions.csv'
), distinct_streaks as (
 select chain,sum(n) as labels,sum(if(rule=2 and flags=6,n,0)) as overlapping
 from read_csv('results/*-labels.csv') where pt=0 group by chain
)
select ensure(count(*)=2 and bool_and(a.usable=o.valid and a.none_matched=o.starts
 and a.one_match+a.multiple_matches+a.none_matched=a.usable and a.multiple_matches=o.shared_wagers
 and a.most_matches=o.max_matches and a.singleton_profit=o.single_wins and a.singleton_even=o.single_ties
 and a.singleton_profit+a.singleton_even+a.singleton_open+a.singleton_interrupted+a.extended=a.none_matched
 and a.singleton_open+a.open_after_extension=r.n and a.open_with_strategy=d.labels-d.overlapping),
 'pool admissions, singletons and distinct open streaks') from admission a join 'results/overlap.csv' o using(chain)
 join read_csv('results/*-outcomes.csv') r using(chain) join distinct_streaks d using(chain) where r.rule=0 and r.state=2;
