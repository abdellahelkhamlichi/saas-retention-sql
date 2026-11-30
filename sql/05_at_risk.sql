-- Accounts still active in the last billed month, ranked by the signals the
-- churn analysis above identified. This is a rules-based watchlist, not a
-- model: it is what a team can run in SQL on Monday morning, and it is the
-- honest baseline any churn model has to beat.
WITH last_month AS (
    SELECT max(month) AS m FROM subscription_months
),
current_accounts AS (
    SELECT s.account_id, s.month, s.seats, s.mrr, s.plan,
           a.billing_period, a.signup_month,
           date_diff('month', a.signup_month, s.month) AS tenure_month
    FROM subscription_months s
    JOIN accounts a USING (account_id)
    WHERE s.month = (SELECT m FROM last_month)
),
seat_trend AS (
    SELECT account_id,
           max(CASE WHEN rn = 1 THEN seats END) AS seats_now,
           max(CASE WHEN rn = 4 THEN seats END) AS seats_3mo_ago
    FROM (SELECT account_id, seats,
                 row_number() OVER (PARTITION BY account_id
                                    ORDER BY month DESC) AS rn
          FROM subscription_months) t
    WHERE rn IN (1, 4)
    GROUP BY 1
)
SELECT c.account_id, c.plan, c.seats, c.mrr, c.tenure_month,
       c.billing_period,
       coalesce(t.seats_3mo_ago - t.seats_now, 0) AS seats_lost_3mo,
       (CASE WHEN c.seats = 1 THEN 2 ELSE 0 END
      + CASE WHEN c.tenure_month < 3 THEN 2 ELSE 0 END
      + CASE WHEN c.billing_period = 'monthly' THEN 1 ELSE 0 END
      + CASE WHEN coalesce(t.seats_3mo_ago - t.seats_now, 0) > 0
             THEN 2 ELSE 0 END) AS risk_points
FROM current_accounts c
LEFT JOIN seat_trend t USING (account_id)
ORDER BY risk_points DESC, c.mrr DESC
LIMIT 300;
