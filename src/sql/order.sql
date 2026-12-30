create macro check_ok(c) as if(c,true,error('invalid sequence'));
create temp table x as select t.*,a.refq,a.lastq,a.hashq from '@C-tx.parquet' t
join '@ranks' a using(actor,h,pos,id);
select check_ok(count(*)=(select count(*) from '@C-tx.parquet') and count(*)=count(distinct id)
 and count(*)=count(distinct(actor,refq)) and count(*)=count(distinct(actor,lastq))
 and count(*)=count(distinct(actor,hashq))) from x;
copy (from x order by actor,refq) to '@C.parquet' (compression zstd);
copy (select actor,h,pos,id,coalesce(b,0),coalesce(net,0),price,bets,ok::int,regime,refq,lastq,hashq,coalesce(prize,0)
 from x order by actor,refq) to '@C.txt' (header false,delimiter ' ');
copy (select src,dst from '@edges' order by 1,2) to '@C.edges' (header false,delimiter ' ');
