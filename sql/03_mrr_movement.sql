-- Monthly MRR bridge: where the change in recurring revenue came from.
--   new + expansion - contraction - churned = net change
--
-- Written against a complete account x month grid. Without the grid, a
-- cancelled account simply has no row in the month it left, so the churned
-- bucket silently reads zero and the bridge still appears to balance.
WITH months AS (
    SELECT DISTINCT month FROM subscription_months
),
grid AS (
    SELECT a.account_id, m.month
    FROM accounts a
    CROSS JOIN months m
),
mrr AS (
    SELECT g.account_id,
           g.month,
           coalesce(s.mrr, 0) AS mrr
    FROM grid g
    LEFT JOIN subscription_months s
           ON s.account_id = g.account_id
          AND s.month = g.month
),
moved AS (
    SELECT account_id, month, mrr,
           coalesce(lag(mrr) OVER (PARTITION BY account_id
                                   ORDER BY month), 0) AS mrr_prev
    FROM mrr
)
SELECT month,
       round(coalesce(sum(CASE WHEN mrr_prev = 0 AND mrr > 0
                               THEN mrr END), 0), 0)              AS new_mrr,
       round(coalesce(sum(CASE WHEN mrr_prev > 0 AND mrr > mrr_prev
                               THEN mrr - mrr_prev END), 0), 0)   AS expansion_mrr,
       round(coalesce(sum(CASE WHEN mrr > 0 AND mrr < mrr_prev
                               THEN mrr_prev - mrr END), 0), 0)   AS contraction_mrr,
       round(coalesce(sum(CASE WHEN mrr = 0 AND mrr_prev > 0
                               THEN mrr_prev END), 0), 0)         AS churned_mrr,
       round(sum(mrr - mrr_prev), 0)                              AS net_change_mrr,
       round(sum(mrr), 0)                                         AS closing_mrr
FROM moved
GROUP BY 1
ORDER BY 1;
