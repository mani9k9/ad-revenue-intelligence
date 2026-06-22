"""
Script 01 — Generate Raw Ad Impression Dataset
================================================
Simulates 50,000 ad impression records from an ad platform.
Includes intentional data quality issues for the cleaning pipeline.

Run: python data/01_generate_data.py
Output: data/raw_ad_impressions.csv
"""

import pandas as pd
import numpy as np
import os

np.random.seed(42)
N = 50000

print("Generating 50,000 ad impression records...")

# ── Core dimensions ──────────────────────────────────────────────
publishers    = ['PUB_001', 'PUB_002', 'PUB_003', 'PUB_004', 'PUB_005']
advertisers   = ['ADV_TECH', 'ADV_FINANCE', 'ADV_RETAIL', 'ADV_TRAVEL']
campaigns     = [f'CAMP_{i:03d}' for i in range(1, 21)]
ad_types      = ['Banner', 'Native', 'Video', 'Interstitial']
countries     = ['IN', 'US', 'UK', 'AE', 'SG']
devices       = ['Mobile', 'Desktop', 'Tablet']
page_cats     = ['Tech', 'Finance', 'Sports', 'Entertainment', 'Lifestyle']
user_segs     = ['High_Value', 'Mid_Value', 'Low_Value']
variants      = ['A', 'B']

# ── Base rows ────────────────────────────────────────────────────
dates = pd.date_range('2024-01-01', periods=180, freq='D')
df = pd.DataFrame({
    'impression_id' : range(1, N + 1),
    'date'          : np.random.choice(dates, N),
    'publisher_id'  : np.random.choice(publishers, N, p=[0.30, 0.25, 0.20, 0.15, 0.10]),
    'advertiser_id' : np.random.choice(advertisers, N, p=[0.40, 0.30, 0.20, 0.10]),
    'campaign_id'   : np.random.choice(campaigns, N),
    'ad_type'       : np.random.choice(ad_types,   N, p=[0.45, 0.30, 0.15, 0.10]),
    'country'       : np.random.choice(countries,  N, p=[0.40, 0.25, 0.15, 0.10, 0.10]),
    'device_type'   : np.random.choice(devices,    N, p=[0.60, 0.30, 0.10]),
    'page_category' : np.random.choice(page_cats,  N),
    'user_segment'  : np.random.choice(user_segs,  N, p=[0.20, 0.50, 0.30]),
    'variant'       : np.random.choice(variants,   N),
    'bid_price'     : np.round(np.random.uniform(0.5, 15.0, N), 3),
})

# ── Auction outcome ──────────────────────────────────────────────
floor_price = df['bid_price'].quantile(0.35)
df['won_auction'] = (df['bid_price'] > floor_price).astype(int)

# ── Variant B has slightly higher win rate (the A/B experiment) ──
b_mask = (df['variant'] == 'B') & (df['won_auction'] == 0)
flip   = np.random.rand(b_mask.sum()) < 0.04
df.loc[b_mask[b_mask].index[flip], 'won_auction'] = 1

# ── Cost, clicks, conversions, revenue ──────────────────────────
df['impression_cost'] = np.where(df['won_auction'] == 1,
    np.round(df['bid_price'] * np.random.uniform(0.75, 0.92, N), 3), 0)

# CTR varies by ad type and device
ctr_map   = {'Banner': 0.025, 'Native': 0.040, 'Video': 0.055, 'Interstitial': 0.035}
base_ctr  = df['ad_type'].map(ctr_map).values
device_m  = df['device_type'].map({'Mobile': 1.10, 'Desktop': 0.95, 'Tablet': 0.90}).values
final_ctr = np.clip(base_ctr * device_m, 0.01, 0.12)

df['clicks']      = np.where(df['won_auction'] == 1,
    np.random.binomial(1, final_ctr, N), 0)
df['conversions'] = np.where(df['clicks'] == 1,
    np.random.binomial(1, 0.12, N), 0)
df['revenue']     = np.where(df['won_auction'] == 1,
    np.round(df['impression_cost'] + df['clicks'] * np.random.uniform(0.5, 4.0, N), 3), 0)

# ── Inject intentional data quality issues ───────────────────────
# Missing country
df.loc[np.random.choice(N, 600, replace=False), 'country']   = np.nan
# Negative bid prices (invalid)
df.loc[np.random.choice(N, 250, replace=False), 'bid_price'] = -1
# Missing revenue on won impressions
df.loc[np.random.choice(N, 350, replace=False), 'revenue']   = np.nan
# Duplicate rows (150 exact duplicates)
dup_idx = np.random.choice(N, 150, replace=False)
df = pd.concat([df, df.iloc[dup_idx]], ignore_index=True)

# ── Save ─────────────────────────────────────────────────────────
out = os.path.join(os.path.dirname(__file__), 'raw_ad_impressions.csv')
df.to_csv(out, index=False)

print(f"Done. {len(df):,} rows written to {out}")
print(f"Intentional issues injected:")
print(f"  - {(df['bid_price'] < 0).sum()} negative bid prices")
print(f"  - {df['country'].isnull().sum()} missing country values")
print(f"  - {df['revenue'].isnull().sum()} missing revenue values")
print(f"  - 150 duplicate rows")
