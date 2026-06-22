"""
Script 02 — Data Cleaning Pipeline
=====================================
Loads raw ad impression data, identifies quality issues,
cleans and enriches, then saves the clean dataset.

Run: python python/02_data_cleaning.py
Input:  data/raw_ad_impressions.csv
Output: data/clean_ad_impressions.csv
"""

import pandas as pd
import numpy as np
import os

RAW   = os.path.join(os.path.dirname(__file__), '..', 'data', 'raw_ad_impressions.csv')
CLEAN = os.path.join(os.path.dirname(__file__), '..', 'data', 'clean_ad_impressions.csv')

# ── Load ─────────────────────────────────────────────────────────
df = pd.read_csv(RAW)
original_rows = len(df)
print("=" * 55)
print("  DATA QUALITY REPORT — RAW DATASET")
print("=" * 55)
print(f"Total rows          : {len(df):,}")
print(f"Columns             : {list(df.columns)}")
print()
print("── Null values per column ─────────────────────────────")
print(df.isnull().sum()[df.isnull().sum() > 0].to_string())
print()
print("── Specific issues ────────────────────────────────────")
print(f"Negative bid_price  : {(df['bid_price'] < 0).sum():,}")
print(f"Duplicate rows      : {df.duplicated().sum():,}")
print(f"Won=0 but revenue>0 : {((df['won_auction']==0) & (df['revenue']>0)).sum():,}")
print(f"Won=1 but revenue=0 : {((df['won_auction']==1) & (df['revenue']==0)).sum():,}")
print()

# ── Step 1: Remove duplicates ────────────────────────────────────
df = df.drop_duplicates()
print(f"After removing duplicates : {len(df):,} rows (removed {original_rows - len(df):,})")

# ── Step 2: Remove invalid bid prices ───────────────────────────
df = df[df['bid_price'] >= 0]
print(f"After removing neg bids   : {len(df):,} rows")

# ── Step 3: Fill missing values ──────────────────────────────────
df['country'] = df['country'].fillna('Unknown')
df['revenue'] = df['revenue'].fillna(0)
df['impression_cost'] = df['impression_cost'].fillna(0)

# ── Step 4: Type conversions ─────────────────────────────────────
df['date']        = pd.to_datetime(df['date'])
df['won_auction'] = df['won_auction'].astype(int)
df['clicks']      = df['clicks'].fillna(0).astype(int)
df['conversions'] = df['conversions'].fillna(0).astype(int)

# ── Step 5: Enrich with derived columns ─────────────────────────
df['month']       = df['date'].dt.to_period('M').astype(str)
df['week']        = df['date'].dt.isocalendar().week.astype(int)
df['day_of_week'] = df['date'].dt.day_name()
df['hour']        = df['date'].dt.hour
df['is_weekend']  = df['date'].dt.dayofweek.isin([5, 6]).astype(int)
df['profit']      = df['revenue'] - df['impression_cost']

# ── Step 6: Validation assertions ───────────────────────────────
assert df['bid_price'].min() >= 0,       "❌ Negative bids still present"
assert df['country'].isnull().sum() == 0, "❌ Null countries still present"
assert df['revenue'].isnull().sum() == 0, "❌ Null revenue still present"
assert df.duplicated().sum() == 0,        "❌ Duplicates still present"

print()
print("=" * 55)
print("  CLEANING COMPLETE")
print("=" * 55)
print(f"Final row count     : {len(df):,}")
print(f"Rows removed        : {original_rows - len(df):,}")
print(f"Columns now         : {len(df.columns)}")
print()
print("── Post-clean summary ─────────────────────────────────")
won = df[df['won_auction'] == 1]
print(f"Won impressions     : {len(won):,} ({len(won)/len(df)*100:.1f}%)")
print(f"Total revenue       : ${df['revenue'].sum():,.2f}")
print(f"Total clicks        : {df['clicks'].sum():,}")
print(f"Total conversions   : {df['conversions'].sum():,}")
print(f"Overall CTR         : {df['clicks'].sum()/len(won)*100:.3f}%")

df.to_csv(CLEAN, index=False)
print(f"\n✅ Clean data saved to: {CLEAN}")
