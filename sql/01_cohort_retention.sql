-- Logo retention: of the accounts that signed up in month X, how many are
-- still billed N months later.
--
-- The join is deliberately written against a generated tenure spine rather
-- than against whatever months happen to exist in the data: without the
-- spine, a month in which a cohort happened to bill nobody disappears from
-- the result instead of showing up as a zero, and the curve reads better
-- than reality.
WITH cohort AS (
    SELECT account_id, signup_month
    FROM accounts
),
billed AS (
    SELECT s.account_id,
           c.signup_month,
           date_diff('month', c.signup_month, s.month) AS tenure_month
    FROM subscription_months s
    JOIN cohort c USING (account_id)
),
cohort_size AS (
    SELECT signup_month, count(*) AS accounts
    FROM cohort
    GROUP BY 1
),
spine AS (
    SELECT cs.signup_month, cs.accounts, t.tenure_month
    FROM cohort_size cs
    CROSS JOIN (SELECT unnest(generate_series(0, 23)) AS tenure_month) t
    -- only tenure months the cohort has actually had the chance to reach
    WHERE cs.signup_month + INTERVAL (t.tenure_month) MONTH
          <= (SELECT max(month) FROM subscription_months)
)
SELECT sp.signup_month,
       sp.tenure_month,
       sp.accounts                                  AS cohort_size,
       count(DISTINCT b.account_id)                  AS retained,
       round(count(DISTINCT b.account_id) * 100.0 / sp.accounts, 1) AS retained_pct
FROM spine sp
LEFT JOIN billed b
       ON b.signup_month = sp.signup_month
      AND b.tenure_month = sp.tenure_month
GROUP BY 1, 2, 3
ORDER BY 1, 2;
