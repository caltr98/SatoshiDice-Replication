-- The path table can share one id across several openings. Work inside one
-- opening at a time for streaks, and outside the membership table for wallets.
CREATE TEMP VIEW paths AS
    SELECT t.*, w.net AS last_net FROM tracks t JOIN wagers w ON w.id=t.terminal;
CREATE TEMP VIEW step_balance AS
    SELECT s.opening, w.actor, w.id, w.b, w.price, w.net, w.refq,
           sum(w.net) OVER (PARTITION BY s.opening ORDER BY w.refq) AS running,
           s.cumulative AS recorded
    FROM members s JOIN wagers w USING(id);
CREATE TEMP TABLE rollup AS
    SELECT opening, count(*) AS n, count(DISTINCT id) AS unique_n,
           min(actor) AS wallet, max(actor) AS other_wallet,
           first(id ORDER BY refq) AS first_id, last(id ORDER BY refq) AS last_id,
           sum(net) AS result, sum(b::HUGEINT*price) AS stake_dollars,
           sum(net::HUGEINT*price) AS net_dollars,
           countif(running IS DISTINCT FROM recorded) AS disagreements,
           countif(running >= 0) AS nonnegative
    FROM step_balance GROUP BY opening;

SELECT IF(count(*)=0,true,error('Path accounting failed')) FROM rollup r
    FULL JOIN paths t USING(opening)
    WHERE t.actor IS NULL OR r.n IS NULL OR t.actor <> wallet OR other_wallet <> wallet
      OR r.n <> t.length_n OR r.unique_n <> r.n OR r.first_id <> t.opening OR r.last_id <> t.terminal
      OR r.result <> t.balance OR r.stake_dollars <> t.stake_usd_raw OR r.net_dollars <> t.net_usd_raw
      OR r.disagreements > 0 OR r.nonnegative <> (t.state IN (0, 1))::INT
      OR (t.balance > 0) <> (t.state=0) OR (t.balance = 0) <> (t.state=1);

-- Rule 0 is the pool, including singletons. Rules 1, 2 and 3 need a retained
-- flag and at least two wagers. Exclude interrupted tracks from the denominator.
CREATE TEMP VIEW labelled AS
    SELECT p.*, rule FROM paths p CROSS JOIN range(4) AS rules(rule)
    WHERE (rule=0) OR (p.flags & (1 << greatest(0,rule-1))) <> 0;
CREATE TEMP TABLE outcomes AS
    SELECT rule, countif(state<>3) AS eligible_n, countif(state=0) AS profitable,
           countif(state=1) AS even, countif(state=2) AS open_n, countif(state=3) AS interrupted,
           count(DISTINCT actor) FILTER (state<>3) AS wallets,
           count(DISTINCT actor) FILTER (state=2) AS open_wallets,
           sum(length_n) AS memberships,
           100*countif(state=2)/countif(state<>3) AS open_pct
    FROM labelled GROUP BY rule;
CREATE TEMP TABLE funds AS
    SELECT rule, pt, count(*) AS n, count(DISTINCT actor) AS wallets,
           countif(net>0) AS last_positive, countif(net=0) AS last_even, countif(net<0) AS last_negative,
           countif(status=0) AS empty_n, countif(status=1) AS below_min,
           countif(status=2) AS short_n, countif(status=3) AS changed_only,
           countif(status=4) AS unchanged, countif(status=5) AS outside
    FROM endpoints GROUP BY rule, pt;
CREATE TEMP TABLE later AS
    SELECT rule, status, count(*) AS n, count(DISTINCT actor) AS wallets,
           countif(next_id IS NULL OR next_id < 0) AS no_next,
           countif(next_id >= 0 AND (after_id IS NULL OR after_id < 0)) AS earlier_only,
           countif(after_id >= 0) AS later_n,
           countif(after_id IS NULL OR after_id < 0) AS no_later
    FROM endpoints WHERE pt=1 GROUP BY rule, status;
CREATE TEMP TABLE totals AS
    SELECT count(DISTINCT actor) AS wallets, count(*) AS unique_wagers,
           round(sum(b::HUGEINT*price)/1e20, 2) AS stakes_usd,
           round(sum(net::HUGEINT*price)/1e20, 2) AS net_usd
    FROM wagers WHERE ok AND prize>0;
