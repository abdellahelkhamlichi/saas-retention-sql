-- Gross and net revenue retention by cohort.
--
-- GRR counts contraction and churn only: it can never exceed 100%.
-- NRR adds expansion back in: it can exceed 100%, and that difference is the
-- whole point of reporting both. Plenty of dashboards label one as the other.
WITH base AS (
    SELECT a.account_id,
           a.signup_month,
           s.mrr AS starting_mrr
    FROM accounts a
    JOIN subscription_months s
      ON s.account_id = a.account_id
     AND s.month = a.signup_month
),
later AS (
    SELECT b.account_id,
           b.signup_month,
           b.starting_mrr,
           date_diff('month', b.signup_month, s.month) AS tenure_month,
           s.mrr AS current_mrr
    FROM base b
    JOIN subscription_months s USING (account_id)
),
at_tenure AS (
    SELECT b.signup_month,
           t.tenure_month,
           sum(b.starting_mrr) AS cohort_starting_mrr,
           sum(coalesce(l.current_mrr, 0)) AS cohort_current_mrr,
           -- GRR caps each account at its own starting MRR, so growth in one
           -- account cannot paper over a cancellation in another
           sum(least(coalesce(l.current_mrr, 0), b.starting_mrr)) AS capped_mrr
    FROM base b
    CROSS JOIN (SELECT unnest(generate_series(1, 23)) AS tenure_month) t
    LEFT JOIN later l
           ON l.account_id = b.account_id
          AND l.tenure_month = t.tenure_month
    WHERE b.signup_month + INTERVAL (t.tenure_month) MONTH
          <= (SELECT max(month) FROM subscription_months)
    GROUP BY 1, 2
)
SELECT signup_month,
       tenure_month,
       round(cohort_starting_mrr, 0)                               AS starting_mrr,
       round(cohort_current_mrr, 0)                                AS current_mrr,
       round(capped_mrr * 100.0 / cohort_starting_mrr, 1)          AS grr_pct,
       round(cohort_current_mrr * 100.0 / cohort_starting_mrr, 1)  AS nrr_pct
FROM at_tenure
ORDER BY 1, 2;
