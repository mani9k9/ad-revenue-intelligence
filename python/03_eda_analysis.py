"""
Script 03 — Exploratory Data Analysis
========================================
Generates 8 analytical charts covering revenue trends,
funnel performance, device/ad type breakdown, and more.

Run: python python/03_eda_analysis.py
Input:  data/clean_ad_impressions.csv
Output: outputs/eda_report.png  +  outputs/eda_summary.csv
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
import os

CLEAN   = os.path.join(os.path.dirname(__file__), '..', 'data', 'clean_ad_impressions.csv')
OUT_PNG = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'eda_report.png')
OUT_CSV = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'eda_summary.csv')
os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)

# ── Load ─────────────────────────────────────────────────────────
df   = pd.read_csv(CLEAN, parse_dates=['date'])
won  = df[df['won_auction'] == 1].copy()

# ── Palette ──────────────────────────────────────────────────────
PRIMARY  = '#1F4E79'
GOLD     = '#B5924C'
COLORS   = ['#1F4E79', '#B5924C', '#2E75B6', '#A9D18E', '#FF6B6B']
sns.set_theme(style='whitegrid', font='Arial')

# ── Aggregations ─────────────────────────────────────────────────
daily   = won.groupby(won['date'].dt.date).agg(
    revenue=('revenue', 'sum'),
    impressions=('won_auction', 'count'),
    clicks=('clicks', 'sum')
).reset_index()
daily['ctr'] = daily['clicks'] / daily['impressions'] * 100

device  = won.groupby('device_type').agg(
    impressions=('won_auction', 'count'),
    clicks=('clicks', 'sum'),
    revenue=('revenue', 'sum')
).reset_index()
device['ctr'] = device['clicks'] / device['impressions'] * 100

ad_rev  = won.groupby('ad_type')['revenue'].sum().sort_values(ascending=False).reset_index()

seg_rev = won.groupby('user_segment')['revenue'].sum().reset_index()

hourly  = df.groupby('hour').size().reset_index(name='impressions')

pub_rev = won.groupby('publisher_id').agg(
    revenue=('revenue', 'sum'),
    win_rate=('won_auction', 'mean')
).reset_index().sort_values('revenue', ascending=True)

# Funnel
funnel = pd.DataFrame({
    'Stage'  : ['Impressions', 'Won Auctions', 'Clicks', 'Conversions'],
    'Count'  : [len(df), len(won), int(won['clicks'].sum()), int(won['conversions'].sum())],
})

cat_rev = won.groupby('page_category').agg(
    revenue=('revenue', 'sum'),
    profit=('profit', 'sum')
).reset_index().sort_values('revenue', ascending=False)

# ── Figure ────────────────────────────────────────────────────────
fig = plt.figure(figsize=(22, 18))
fig.suptitle('Ad Revenue Intelligence — EDA Report', fontsize=20, fontweight='bold', color=PRIMARY, y=0.98)
gs  = gridspec.GridSpec(3, 3, figure=fig, hspace=0.45, wspace=0.35)

# 1. Daily Revenue Trend
ax1 = fig.add_subplot(gs[0, :2])
ax1.plot(daily['date'], daily['revenue'], color=PRIMARY, linewidth=1.5)
ax1.fill_between(daily['date'], daily['revenue'], alpha=0.12, color=PRIMARY)
ax1.set_title('Daily Revenue Trend', fontweight='bold', fontsize=13)
ax1.set_xlabel('Date'); ax1.set_ylabel('Revenue ($)')
ax1.tick_params(axis='x', rotation=30)

# 2. CTR by Device
ax2 = fig.add_subplot(gs[0, 2])
bars = ax2.bar(device['device_type'], device['ctr'], color=COLORS[:3])
ax2.bar_label(bars, fmt='%.2f%%', padding=3, fontsize=9)
ax2.set_title('CTR by Device Type', fontweight='bold', fontsize=13)
ax2.set_ylabel('CTR (%)')

# 3. Revenue by Ad Type
ax3 = fig.add_subplot(gs[1, 0])
bars3 = ax3.barh(ad_rev['ad_type'], ad_rev['revenue'], color=COLORS)
ax3.bar_label(bars3, fmt='$%.0f', padding=3, fontsize=9)
ax3.set_title('Revenue by Ad Type', fontweight='bold', fontsize=13)
ax3.set_xlabel('Revenue ($)')

# 4. User Segment Revenue Pie
ax4 = fig.add_subplot(gs[1, 1])
wedges, texts, autotexts = ax4.pie(
    seg_rev['revenue'], labels=seg_rev['user_segment'],
    autopct='%1.1f%%', colors=COLORS, startangle=90,
    textprops={'fontsize': 10}
)
ax4.set_title('Revenue by User Segment', fontweight='bold', fontsize=13)

# 5. Hourly Impression Volume
ax5 = fig.add_subplot(gs[1, 2])
ax5.plot(hourly['hour'], hourly['impressions'], color=GOLD, marker='o', markersize=4, linewidth=2)
ax5.set_title('Impression Volume by Hour', fontweight='bold', fontsize=13)
ax5.set_xlabel('Hour of Day'); ax5.set_ylabel('Impressions')
ax5.set_xticks(range(0, 24, 2))

# 6. Publisher Revenue Ranking
ax6 = fig.add_subplot(gs[2, 0])
colors_pub = [PRIMARY if i == len(pub_rev)-1 else GOLD for i in range(len(pub_rev))]
bars6 = ax6.barh(pub_rev['publisher_id'], pub_rev['revenue'], color=colors_pub)
ax6.bar_label(bars6, fmt='$%.0f', padding=3, fontsize=9)
ax6.set_title('Revenue by Publisher', fontweight='bold', fontsize=13)
ax6.set_xlabel('Revenue ($)')

# 7. Conversion Funnel
ax7 = fig.add_subplot(gs[2, 1])
bar_colors = [PRIMARY, '#2E75B6', GOLD, '#A9D18E']
bars7 = ax7.bar(funnel['Stage'], funnel['Count'], color=bar_colors)
ax7.bar_label(bars7, fmt='%,.0f', padding=3, fontsize=9)
ax7.set_title('Ad Delivery Funnel', fontweight='bold', fontsize=13)
ax7.set_ylabel('Count'); ax7.tick_params(axis='x', rotation=15)
for i in range(1, len(funnel)):
    pct = funnel['Count'].iloc[i] / funnel['Count'].iloc[i-1] * 100
    ax7.annotate(f'{pct:.1f}%', xy=(i, funnel['Count'].iloc[i]),
                 xytext=(i, funnel['Count'].iloc[i] + funnel['Count'].max() * 0.03),
                 ha='center', fontsize=9, color='gray')

# 8. Page Category Revenue vs Profit
ax8 = fig.add_subplot(gs[2, 2])
x = range(len(cat_rev))
width = 0.4
ax8.bar([i - width/2 for i in x], cat_rev['revenue'], width=width, label='Revenue', color=PRIMARY)
ax8.bar([i + width/2 for i in x], cat_rev['profit'],  width=width, label='Profit',  color=GOLD)
ax8.set_xticks(list(x))
ax8.set_xticklabels(cat_rev['page_category'], rotation=20, fontsize=9)
ax8.set_title('Revenue vs Profit by Page Category', fontweight='bold', fontsize=13)
ax8.legend(fontsize=9); ax8.set_ylabel('($)')

plt.savefig(OUT_PNG, dpi=150, bbox_inches='tight')
print(f"✅ EDA chart saved to: {OUT_PNG}")

# ── EDA Summary CSV ───────────────────────────────────────────────
summary = pd.DataFrame({
    'Metric': [
        'Total Impressions', 'Won Auctions', 'Win Rate (%)',
        'Total Clicks', 'Overall CTR (%)',
        'Total Conversions', 'Overall CVR (%)',
        'Total Revenue ($)', 'Total Cost ($)', 'Total Profit ($)',
        'Avg Revenue per Won Impression'
    ],
    'Value': [
        f"{len(df):,}",
        f"{len(won):,}",
        f"{len(won)/len(df)*100:.2f}%",
        f"{won['clicks'].sum():,}",
        f"{won['clicks'].sum()/len(won)*100:.3f}%",
        f"{won['conversions'].sum():,}",
        f"{won['conversions'].sum()/won['clicks'].sum()*100:.3f}%",
        f"${won['revenue'].sum():,.2f}",
        f"${won['impression_cost'].sum():,.2f}",
        f"${won['profit'].sum():,.2f}",
        f"${won['revenue'].mean():.4f}",
    ]
})
summary.to_csv(OUT_CSV, index=False)
print(f"✅ EDA summary saved to: {OUT_CSV}")
print()
print(summary.to_string(index=False))
