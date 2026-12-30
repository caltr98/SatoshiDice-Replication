create macro check_ok(c) as if(c,true,error('inconsistent aggregate wager'));
create view x as from '@C.parquet';
create temp table bets as
 select s.*,w.actor,w.h,w.pos,w.b,w.net,w.price,w.prize::hugeint gross,w.prize::hugeint value_i,w.bets outputs,w.settled,w.miny<>w.maxy as mixed
 from read_csv('@P.csv',header=false,columns={'rule':'INT','whole_key':'INT','position':'INT','id':'INT','seq':'INT'}) s join x w using(id) where w.ok;
create temp table steps as
with balances as (select *,sum(net) over w bal, lag(value_i) over w prev,lag(b) over w prior_stake,first_value(value_i) over w unit_i,lag(net) over w prior_net,
 first_value(b) over w opening from bets window w as(partition by rule,whole_key order by position))
select *,max(b+net-bal) over w required,
 greatest(0,max(bal) over(partition by rule,whole_key order by position rows between unbounded preceding and 1 preceding)) peak,
 min(position) filter(prior_net<0 and value_i>prev) over(partition by rule,whole_key) raised,
 case when rule=1 or prior_net=0 then prev when rule=2 then if(prior_net<0,2*prev,unit_i)
 else if(prior_net<0,prev+unit_i,greatest(unit_i,prev-unit_i)) end aim
from balances window w as(partition by rule,whole_key order by position);
select check_ok(countif((position=1)<>(id=whole_key) or (position>1 and 100*abs(value_i-aim)>5*aim)
 or (rule>1 and raised is null) or value_i<=0 or required<opening)=0) from steps;
copy steps to '@P-steps.parquet' (compression zstd);
create temp table streaks as
select rule,whole_key,min(actor) actor,count(*) n,sum(net) gain,
 sum(b::hugeint*price) volume,sum(net::hugeint*price) result,
 count(distinct actor) owners,min(position) first_step,max(position) last_step,max(seq)-min(seq)+1 span,
 countif(net>0) wins,sum(outputs) constituents,countif(mixed) mixed,
 first(b*price::hugeint order by position) base,
 sum(net*price::hugeint) filter(position=1) first_net,
 sum(b*price::hugeint) filter(position>=raised) post_b,
 sum(net*price::hugeint) filter(position>=raised) post_net,
 bool_or(bal>0) ever,bool_or(bal>=opening) goal,bool_or(bal>=opening and required<=opening) at1,
 bool_or(bal>=opening and required<=opening and position<raised) early,
 bool_or(prior_net<0 and value_i*100>prev*105) large_raise
from steps group by rule,whole_key;
copy streaks to '@P-streaks.parquet';
select check_ok(countif(n<2 or first_step<>1 or last_step<>n or span<>n or owners<>1)=0) from streaks;
select check_ok(count(*)=count(distinct(rule,id)) and countif(b is null or b<=0 or price is null or price<=0 or net is null)=0) from bets;
create temp table quality as
select rule,count(*) streaks,sum(n) bets,count(distinct actor) players,
 sum(volume)/1e20 wagered,sum(result)/1e20 result,countif(gain>0) ahead,
 countif(gain=0) even_n,countif(gain<0) behind
from streaks group by rule;
select check_ok(count(*)=3 and countif(q.streaks<>f.retained or q.bets<>f.wagers)=0)
 from quality q join 'out/@P-flow.csv' f using(rule);
copy quality to '@out/quality.csv' (header);
copy (select rule,count(*) streaks,sum(n) wagers,sum(constituents) constituents,count(distinct actor) players,
 100*sum(wins)/sum(n) wins,100*countif(gain>0)/count(*) ahead,sum(volume)/1e20 wagered,sum(result)/1e20 result,
 100*sum(result)/sum(volume) roi,sum(post_net)/1e20 post_usd,100*sum(post_net)/sum(post_b) post_roi,
 countif(goal) goal,countif(at1) at1,countif(early) early,countif(ever) ever,countif(ever and gain<0) lost,
 median(base)/1e20 medopen,sum(first_net)/1e20 first_net,countif(result=0) usd_even,
 avg(result) filter(result>0)/1e20 avgwin,avg(result) filter(result<0)/1e20 avgloss,
 countif(large_raise) as strict_n,100*sum(result) filter(large_raise)/sum(volume) filter(large_raise) strict_return,
 sum(mixed) mixed from streaks group by rule order by rule) to 'out/@P-results.csv' (header);
copy (select count(distinct actor) players,count(*) wagers,sum(bets) constituents,100*countif(net>0)/count(*) wins,sum(b::hugeint*price)/1e20 wagered,sum(net::hugeint*price)/1e20 result,
 100*sum(net::hugeint*price)/sum(b::hugeint*price) roi from x where ok) to 'out/@C-all.csv' (header);
copy (select count(*) common_n from bets m join bets d using(id) where m.rule=2 and d.rule=3) to 'out/@P-overlap.csv' (header);
drop table steps;
create temp table visits as select actor,h,count(*) n from x where bets>0 group by all;
copy (select rule,count(*) as raises,countif(b>prior_stake) as higher,
 countif(b=prior_stake) as same,countif(b<prior_stake) as lower,
 countif(position=raised) as first_raises,countif(position=raised and b>prior_stake) first_higher,
 countif(position=raised and b=prior_stake) first_same,countif(position=raised and b<prior_stake) first_lower
 from '@P-steps.parquet' where rule>1 and prior_net<0 and value_i>prev group by rule order by rule)
 to 'out/@P-raises.csv' (header);
