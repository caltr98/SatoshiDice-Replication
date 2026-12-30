-- Run from the data directory. Each id is a wager in one chain.
-- Rule 2 is Martingale. Include each retained opening wager.
WITH first_order AS (
    SELECT id, net
    FROM 'analyses/consecutive/BCH0-steps.parquet'
    WHERE rule = 2
), last_order AS (
    SELECT id, net
    FROM 'analyses/consecutive/BCH1-steps.parquet'
    WHERE rule = 2
), comparison AS (
    SELECT coalesce(a.id, b.id) AS id,
           a.id IS NOT NULL AS in_first, b.id IS NOT NULL AS in_last,
           coalesce(a.net, b.net) AS net,
           CASE WHEN a.id IS NOT NULL AND b.id IS NOT NULL
                THEN a.net IS DISTINCT FROM b.net ELSE false END AS changed
    FROM first_order AS a FULL JOIN last_order AS b USING (id)
)
SELECT CASE WHEN in_first AND in_last THEN 'both'
            WHEN in_first THEN 'reference only'
            ELSE 'last only' END AS membership,
       count(*) AS wagers, countif(net > 0) AS wins,
       countif(changed) AS differing_net_results
FROM comparison
GROUP BY membership
ORDER BY membership;
