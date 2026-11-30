-- Monthly churn rate cut by the attributes a retention team can act on.
-- Expressed per account-month at risk, not per account: a cohort observed
-- for 18 months and one observed for 3 are not comparable otherwise.
WITH spans AS (
    SELECT s.account_id, s.month, s.seats, s.plan,
           a.billing_period, a.acquisition_channel,
           date_diff('month', a.signup_month, s.month) AS tenure_month,
           lead(s.month) OVER (PARTITION BY s.account_id ORDER BY s.month)
               AS next_month
    FROM subscription_months s
    JOIN accounts a USING (account_id)
),
flagged AS (
    SELECT *,
           CASE WHEN next_month IS NULL
                 AND month < (SELECT max(month) FROM subscription_months)
                THEN 1 ELSE 0 END AS churned_this_month,
           CASE WHEN seats = 1 THEN '1 seat'
                WHEN seats <= 5 THEN '2-5 seats'
                WHEN seats <= 20 THEN '6-20 seats'
                ELSE '20+ seats' END AS seat_band,
           CASE WHEN tenure_month < 3 THEN '0-2 months'
                WHEN tenure_month < 6 THEN '3-5 months'
                WHEN tenure_month < 12 THEN '6-11 months'
                ELSE '12+ months' END AS tenure_band
    FROM spans
)
SELECT 'plan' AS dimension, plan AS segment,
       count(*) AS account_months_at_risk,
       sum(churned_this_month) AS churned,
       round(sum(churned_this_month) * 100.0 / count(*), 2) AS monthly_churn_pct
FROM flagged GROUP BY 1, 2
UNION ALL
SELECT 'seats', seat_band, count(*), sum(churned_this_month),
       round(sum(churned_this_month) * 100.0 / count(*), 2)
FROM flagged GROUP BY 1, 2
UNION ALL
SELECT 'tenure', tenure_band, count(*), sum(churned_this_month),
       round(sum(churned_this_month) * 100.0 / count(*), 2)
FROM flagged GROUP BY 1, 2
UNION ALL
SELECT 'billing', billing_period, count(*), sum(churned_this_month),
       round(sum(churned_this_month) * 100.0 / count(*), 2)
FROM flagged GROUP BY 1, 2
UNION ALL
SELECT 'channel', acquisition_channel, count(*), sum(churned_this_month),
       round(sum(churned_this_month) * 100.0 / count(*), 2)
FROM flagged GROUP BY 1, 2
ORDER BY dimension, monthly_churn_pct DESC;
