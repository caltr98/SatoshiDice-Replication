-- Filtering by length preserves the actual reference matching in each reconstruction.
copy (with freq as (select rule,n,count(*) total,countif(gain>0) ahead from streaks group by all)
      select rule,k,sum(total) n,sum(ahead) wins,100*sum(ahead)/sum(total) rate
      from freq, range(2,16) t(k) where n>=k group by rule,k) to '@out/minimum.csv' (header);

copy (select rule,case when n<=10 then n when n<=15 then 15 when n<=20 then 20
      when n<=30 then 30 when n<=50 then 50 when n<=100 then 100 when n<=150 then 150
      when n<=200 then 200 else 201 end k,count(*) n from streaks group by all)
      to '@out/length.csv' (header);

create temp table amounts as
select rule, position=1 opening,case
 when b<100000 then 0 when b<500000 then 1 when b<1000000 then 2 when b<5000000 then 3
 when b<10000000 then 4 when b<50000000 then 5 when b<100000000 then 6 else 7 end k,
 count(*) n,sum(b::hugeint*price) volume
from bets group by all;
copy (select rule,k,'all' kind,sum(n) n,sum(volume)/sum(n)/1e20 usd from amounts group by all
      union all select rule,k,'opening',n,volume/n/1e20 from amounts where opening)
      to '@out/stakes.csv' (header);

create temp table players as
select rule,actor,sum(n) activity,sum(gain)/1e8 coin,sum(result)/1e20 usd
from streaks group by all;
copy (with bins as (select *,case when activity<=10 then 10 when activity<=25 then 25
      when activity<=50 then 50 when activity<=100 then 100 when activity<=250 then 250
      when activity<=500 then 500 when activity<=1000 then 1000 when activity<=2500 then 2500
      when activity<=5000 then 5000 when activity<=10000 then 10000 else 10001 end k from players)
      select rule,k,count(*) n,sum(activity) bets,quantile_cont(coin,.25) coin_q1,
      median(coin) coin_q2,quantile_cont(coin,.75) coin_q3,quantile_cont(usd,.25) usd_q1,
      median(usd) usd_q2,quantile_cont(usd,.75) usd_q3 from bins group by all)
      to '@out/activity.csv' (header);

create temp table signed_results as
select rule,sign(gain) side,abs(gain)/1e8 x from streaks where gain<>0;
create temp table quartiles as
select rule,side,quantile_cont(x,.25) q1,median(x) q2,quantile_cont(x,.75) q3
from signed_results group by all;
copy (with scored as (
 select *,x between q1-1.5*(q3-q1) and q3+1.5*(q3-q1) inside_box
 from signed_results join quartiles using(rule,side))
 select rule,side,q1,q2,q3,count(*) n,avg(x) mean,min(x) smallest,max(x) largest,
 min(x) filter(inside_box) lo,max(x) filter(inside_box) hi,countif(not inside_box) outliers
 from scored group by all) to '@out/boxes.csv' (header);

-- Order within one height cannot affect block gaps or maximal same-height runs.
-- Count each player's transaction once for the comparator, and one bet per
-- wager in each retained streak for within-streak transitions.
create temp table heights as
select rule,'player' kind,p.actor series,h,v.n from players p join visits v using(actor)
union all
select rule,'streak',whole_key,h,count(*) from bets group by rule,whole_key,h;
copy (select rule,kind,n k,count(*) n from heights where n>=2 group by rule,kind,heights.n)
      to '@out/runs.csv' (header);
create temp table intervals as
select rule,kind,n,h-lag(h) over(partition by rule,kind,series order by h) gap from heights;
copy (select rule,kind,0 k,sum(n-1) n from intervals group by all
      union all select rule,kind,least(gap,51) k,count(*) n from intervals where gap is not null group by all)
      to '@out/gaps.csv' (header);
copy (select rule,kind,sum(n) wagers,countif(gap is null) series,count(*) heights
      from intervals group by all) to '@out/timing.csv' (header);
