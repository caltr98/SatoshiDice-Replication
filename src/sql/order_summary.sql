-- Map every label to its reference row. A value of 1 starts a streak,
-- 2 continues it, and 0 excludes that slot from the rule.
WITH tags AS (
    SELECT slot0, slot0::BIGINT + ref_offset AS ref_idx,
           unnest([1, 2, 3]) AS rule, unnest([flat, martingale, dalembert]) AS tag
    FROM read_parquet(?) WHERE chain = ? AND seed = ?
), runs AS (
    SELECT rule, ref_idx, slot0, tag,
           max(slot0) FILTER (tag = 1) OVER
             (PARTITION BY rule ORDER BY slot0 ROWS UNBOUNDED PRECEDING) AS start_at
    FROM tags WHERE tag <> 0
), streaks AS (
    SELECT rule, start_at, count(*) AS n, sum(net) AS gain,
           countif(net > 0) AS wins, sum(volume) AS volume, sum(result) AS result,
           bool_and(ok AND tag IN (1, 2)) AND count(*) >= 2
             AND min(slot0) = start_at AND min(actor) = max(actor)
             AND count(*) = max(slot0) - start_at + 1 AS valid
    FROM runs JOIN base USING (ref_idx)
    GROUP BY rule, start_at
)
SELECT rule, IF(bool_and(coalesce(valid, false)), count(*), error('invalid streak')) AS streaks,
       sum(n) AS wagers, sum(wins) AS wins, countif(gain > 0) AS profitable,
       sum(volume) AS volume, sum(result) AS result
FROM streaks
GROUP BY rule
ORDER BY rule;
