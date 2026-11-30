# Subscription retention analytics in SQL — cohorts, GRR/NRR and an MRR bridge

Five queries that answer the questions a subscription business asks every
month, written to be read and argued with rather than run blindly: how each
signup cohort decays, how much revenue is kept once expansion and contraction
are separated, where this month's MRR moved, which segments leak, and which
accounts to look at on Monday.

> **The data in this repository is simulated.** `generate_data.py` creates it,
> the generator is documented, and the seed is fixed. No client data is used
> anywhere in this project, and none of the numbers below describe a real
> company. Cohort analysis needs a dated event history, and no public dataset
> with one was available to me, so I wrote the generator instead of quietly
> re-labelling a snapshot dataset as a time series. What is demonstrated here
> is the SQL and the metric definitions; the business conclusions are about
> the simulation.

![cohort retention](outputs/fig_cohort_heatmap.png)

**Shape of the data:** 3,000 accounts signing up across 24 months
(2024-01 to 2025-12), 26,656 account-months, three plans, monthly and annual
billing, seat counts that move up and down over the life of an account.
`data/subscription_months.csv` has the shape of a billing export: one row per
account per month billed.

## The five queries

| File | What it answers |
|---|---|
| `sql/01_cohort_retention.sql` | Of the accounts that signed up in month X, how many are still billed N months later |
| `sql/02_revenue_retention.sql` | GRR and NRR by cohort and tenure |
| `sql/03_mrr_movement.sql` | New / expansion / contraction / churned MRR each month |
| `sql/04_churn_drivers.sql` | Monthly churn rate per segment, exposure-adjusted |
| `sql/05_at_risk.sql` | A rules-based watchlist of accounts still active |

Three details in them are worth more than the output itself, because they are
the ones that silently corrupt a retention dashboard:

**A tenure spine, not a self-join on existing rows.** A cohort that happens to
bill nobody in a given month has no rows for it. Join on what exists and that
month vanishes from the result instead of appearing as a zero, which makes
every curve look better than reality. `01` builds the tenure grid first and
left-joins into it, and cuts off the months a cohort has not yet lived through
so they stay empty rather than reading as churn.

**GRR capped per account.** Gross revenue retention caps each account at its own
starting MRR (`least(current, starting)`), so one account doubling its seats
cannot paper over another account cancelling. Net revenue retention adds
expansion back. Reporting one under the other's name is common and flattering.

**A complete account × month grid for the bridge.** A cancelled account has no
row in the month it leaves, so without the grid the churned bucket reads zero
and the bridge still appears to balance. With it, the identity holds:
`new + expansion − contraction − churned = net change`, and it reconciles to
the cent in all 24 months.

![GRR and NRR](outputs/fig_grr_nrr.png)

## What the simulation shows

Averaged across cohorts at 12 months: **GRR 65.4%, NRR 75.4%** — the ten-point
gap is expansion revenue. Logo retention at 12 months runs 53% to 65% by
cohort, mean 59.4%.

![MRR bridge](outputs/fig_mrr_bridge.png)

Churn is concentrated exactly where a retention team would hope it is —
somewhere addressable:

![churn drivers](outputs/fig_churn_drivers.png)

| Segment | Monthly churn | Account-months at risk |
|---|---|---|
| First 3 months | 7.22% | 7,992 |
| 12+ months | 1.67% | 5,396 |
| Single-seat accounts | 7.90% | 3,618 |
| 20+ seats | 2.52% | 3,288 |
| Monthly billing | 4.76% | 19,965 |
| Annual billing | 2.20% | 6,691 |

Rates are per account-month at risk, not per account: a cohort observed for 18
months and one observed for 3 are otherwise not comparable, and churn rates
computed per account quietly reward young cohorts.

`sql/05_at_risk.sql` turns those findings into a watchlist — single seat, under
three months old, monthly billing, seats lost in the last quarter — covering
€751,874 of MRR across 300 accounts. It is deliberately rules-based: that is
the honest baseline any churn model has to beat, and in
[the telecom](https://github.com/abdellahelkhamlichi/customer-churn-prediction)
and [bank](https://github.com/abdellahelkhamlichi/bank-churn-segment-audit)
projects I show what beating it takes.

## Limits

- Simulated data. The generator's churn hazard is a smooth function of tenure,
  seats and billing period, so the drivers found here are the ones put in.
  Real bases have seasonality, pricing changes, outages and sales-team effects,
  and none of that is here.
- Reactivations are counted as new MRR rather than as a bucket of their own.
  Real billing exports need the distinction; adding it is one `CASE` branch.
- Churn is defined as "no longer billed in the following month". Businesses
  with grace periods, pauses or dunning need a definition that tolerates gaps,
  and that definition has to be agreed before any of this is run.

## Running it

```bash
pip install -r requirements.txt
python3 generate_data.py   # writes data/accounts.csv and data/subscription_months.csv
python3 run.py             # runs every query in sql/, writes outputs/*.csv
python3 plots.py           # figures
```

DuckDB runs the SQL, so there is nothing to install beyond the requirements
file. The queries are standard enough to port to Postgres or BigQuery with
small changes to the date functions.
