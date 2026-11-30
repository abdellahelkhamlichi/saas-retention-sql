"""Generate a subscription billing export.

THIS DATA IS SIMULATED. No client data is used anywhere in this project.
The generator is here so every number in the analysis can be reproduced and
so the assumptions behind the data are visible rather than hidden:

  - 3,000 accounts sign up between 2024-01 and 2025-12
  - three plans, seat counts drawn per plan
  - monthly churn hazard falls with tenure (the usual shape: early churn is
    the bulk of it), rises for single-seat accounts, falls for annual billing
  - surviving accounts can add or drop seats, which is what makes revenue
    retention diverge from logo retention

Output mirrors the shape of a real billing export: one row per account per
month it was billed.
"""
import numpy as np
import pandas as pd

RNG = np.random.default_rng(11)
N_ACCOUNTS = 3000
START, END = pd.Timestamp("2024-01-01"), pd.Timestamp("2025-12-01")
MONTHS = pd.date_range(START, END, freq="MS")

PLANS = {"Starter": {"price": 29, "seats": (1, 4), "w": 0.52},
         "Growth":  {"price": 99, "seats": (3, 15), "w": 0.34},
         "Scale":   {"price": 299, "seats": (10, 60), "w": 0.14}}
COUNTRIES = ["FR", "DE", "UK", "ES", "NL", "US"]
CHANNELS = ["organic", "paid_search", "referral", "outbound"]

names = list(PLANS)
weights = [PLANS[p]["w"] for p in names]

signup_idx = RNG.integers(0, len(MONTHS), N_ACCOUNTS)
plan = RNG.choice(names, N_ACCOUNTS, p=weights)
seats = np.array([RNG.integers(*PLANS[p]["seats"]) for p in plan])
billing = RNG.choice(["monthly", "annual"], N_ACCOUNTS, p=[0.78, 0.22])
country = RNG.choice(COUNTRIES, N_ACCOUNTS)
channel = RNG.choice(CHANNELS, N_ACCOUNTS, p=[0.38, 0.27, 0.2, 0.15])
# latent quality of the account, never exported - this is what the analysis
# has to infer indirectly, exactly as in real life
latent = RNG.normal(0, 1, N_ACCOUNTS)

accounts = pd.DataFrame({
    "account_id": [f"A{100000 + i}" for i in range(N_ACCOUNTS)],
    "signup_month": MONTHS[signup_idx],
    "plan": plan, "initial_seats": seats, "billing_period": billing,
    "country": country, "acquisition_channel": channel})

rows = []
for i, acc in accounts.iterrows():
    cur_seats = int(acc["initial_seats"])
    price = PLANS[acc["plan"]]["price"]
    alive = True
    tenure = 0
    m = acc["signup_month"]
    while alive and m <= END:
        rows.append({"account_id": acc["account_id"], "month": m,
                     "plan": acc["plan"], "seats": cur_seats,
                     "mrr": round(price * cur_seats * 0.01, 2) * 100})
        tenure += 1
        m = m + pd.offsets.MonthBegin(1)
        if m > END:
            break
        # --- churn hazard -------------------------------------------------
        h = 0.085 * np.exp(-0.16 * tenure) + 0.011
        if cur_seats == 1:
            h *= 1.9
        if acc["billing_period"] == "annual":
            h *= 0.45 if tenure % 12 != 0 else 1.2
        if acc["plan"] == "Scale":
            h *= 0.7
        h *= float(np.exp(-0.35 * latent[i]))
        if RNG.random() < min(h, 0.6):
            alive = False
            continue
        # --- seat movement among survivors ---------------------------------
        r = RNG.random()
        if r < 0.055 + 0.03 * max(latent[i], 0):
            cur_seats += int(RNG.integers(1, max(2, cur_seats // 3 + 2)))
        elif r > 0.965:
            cur_seats = max(1, cur_seats - int(RNG.integers(1, 3)))

sub = pd.DataFrame(rows)
accounts.to_csv("data/accounts.csv", index=False)
sub.to_csv("data/subscription_months.csv", index=False)
print(f"{len(accounts):,} accounts, {len(sub):,} account-months, "
      f"MRR in the last month: {sub[sub['month'] == END]['mrr'].sum():,.0f}")
