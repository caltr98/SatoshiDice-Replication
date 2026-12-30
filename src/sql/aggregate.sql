-- BTC schedule pairs 32/448 and 448/512 have identical gross rates.
-- Keep null rates at every other unresolved height. Do not infer odds from payments.
create view original_events as from '@bets';
create view rates as
with thresholds as (
 select id,h,(prob*65536)::bigint t from original_events
 where '@C'='BTC' and executed and m_num is null and h in (224761,224762,224791,300084)
), amounts as (
 select id,h,if(t=1,64000,976*65536+5*t) n,if(t=1,1,1000*t) d from thresholds
)
select id,h,n//gcd(n,d) num,d//gcd(n,d) den from amounts;
select if(count(*)=if('@C'='BTC',448,0) and count(distinct id)=count(*),true,error('rates')) from rates;
create view events as select o.* replace(coalesce(o.m_num,r.num) as m_num,coalesce(o.m_den,r.den) as m_den)
 from original_events o left join rates r using(id,h);
create view e as from events where barrier;
create macro check_ok(c) as if(c,true,error('invalid source or sequence'));
-- Exact common denominator of observed BTC and BCH multipliers.
select check_ok(countif(executed and m_num is not null and
 (m_den is null or m_den<=0 or 87360000000%m_den<>0 or m_num<=m_den))=0) from e;
create temp table tx as
select actor,h,pos,min(id) id, countif(executed) bets,count(*) outputs,
 bool_and(executed and b is not null and b>0 and net is not null) ok,
 sum(b)::bigint b,sum(net)::bigint net,min(price) price, max(price) lastprice,
 min(day) as dt, min(y) miny,max(y) maxy,
 countif(executed and net is null) gaps,
 max(payout_height) settled,
 case when bool_and(m_num is not null and m_den is not null)
 then sum(b::hugeint*m_num*(87360000000//m_den)) else 0 end::decimal(38,0) prize
from e group by actor,h,pos;
create temp table regimes as select id,h,pos,bet_vout, dense_rank() over(order by era,prob_lo,prob_hi,g,m_num,m_den,day<date '2013-01-03') r from e;
create temp table mult as select min(e.id) id, string_agg(r::varchar,',' order by bet_vout) layout
from regimes e semi join (select h,pos from tx where outputs>1) m using(h,pos) group by h,pos;
create temp table bundles as select id,-dense_rank() over(order by layout) grp from mult;
select check_ok(count(*)=count(distinct id) and countif(lastprice<>price or price is null or price<=0)=0
 and sum(bets)=@N and countif(bets>0)=@W and countif(ok and (b<=0 or net is null))=0) from tx;
copy (select t.* exclude(lastprice),coalesce(grp,r) regime from tx t join regimes using(id) left join bundles using(id)) to '@C-tx.parquet' (compression zstd);
copy (select bets>0 played,ok,bets<outputs incomplete,count(*) txs,sum(bets) bets,sum(gaps) missing,
 countif(ok and miny<>maxy) mixed,countif(ok and miny<>maxy and net>0) mixed_ahead,
 countif(ok and net>0) ahead,countif(ok and net=0) even_n,countif(ok and net<0) down,
 sum(b) filter(ok) stake,sum(net) filter(ok) gain,
 sum(b::hugeint*price) filter(ok)/1e20 usd,sum(net::hugeint*price) filter(ok)/1e20 usd_net
 from tx group by all order by 1,2,3) to 'out/@C-coverage.csv' (header);
copy (select countif(ok) complete,countif(ok and prize=0) missing,
 sum(bets) filter(ok and prize=0) affected_bets,max(prize) maximum
 from tx) to 'out/@C-missing-odds.csv' (header);
copy (select h,era,count(*) bets,count(distinct pos) wagers,count(r.id) recovered from original_events o left join rates r using(id,h) where executed and m_num is null group by h,era order by h) to 'out/@C-rates.csv' (header);
