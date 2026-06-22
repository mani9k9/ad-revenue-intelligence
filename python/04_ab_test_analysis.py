"""
Script 04 — A/B Test Statistical Analysis
==========================================
Compares Variant A vs Variant B on CTR, CVR, and Revenue.
Uses chi-square test for proportions and t-test for revenue.
Outputs a detailed report and chart.

Run: python python/04_ab_test_analysis.py
Input:  data/clean_ad_impressions.csv
Output: outputs/ab_test_results.png  +  outputs/ab_test_report.csv
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy import stats
import os

CLEAN       = os.path.join(os.path.dirname(__file__), '..', 'data', 'clean_ad_impressions.csv')
OUT_PNG     = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'ab_test_results.png')
OUT_REPORT  = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'ab_test_report.csv')
os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)

PRIMARY = '#1F4E79'
GOLD    = '#B5924C'
GREEN   = '#2E7D32'
RED     = '#C62828'
ALPHA   = 0.05

# ── Load ─────────────────────────────────────────────────────────
df  = pd.read_csv(CLEAN, parse_dates=['date'])
won = df[df['won_auction'] == 1].copy()

a = won[won['variant'] == 'A']
b = won[won['variant'] == 'B']

# ── Compute metrics ───────────────────────────────────────────────
def metrics(grp, name):
    n          = len(grp)
    clicks     = int(grp['clicks'].sum())
    convs      = int(grp['conversions'].sum())
    ctr        = clicks / n * 100
    cvr        = convs / clicks * 100 if clicks > 0 else 0
    avg_rev    = grp['revenue'].mean()
    total_rev  = grp['revenue'].sum()
    avg_bid    = grp['bid_price'].mean()
    win_rate   = n / len(df[df['variant'] == name]) * 100
    return {
        'Variant'           : name,
        'Sample Size'       : n,
        'Clicks'            : clicks,
        'CTR (%)'           : round(ctr, 3),
        'Conversions'       : convs,
        'CVR (%)'           : round(cvr, 3),
        'Avg Revenue/Imp'   : round(avg_rev, 4),
        'Total Revenue'     : round(total_rev, 2),
        'Avg Bid Price'     : round(avg_bid, 3),
        'Win Rate (%)'      : round(win_rate, 2),
    }

ma = metrics(a, 'A')
mb = metrics(b, 'B')
comp = pd.DataFrame([ma, mb]).set_index('Variant')

print("=" * 60)
print("  A/B TEST ANALYSIS — VARIANT A vs VARIANT B")
print("=" * 60)
print(f"\nHypotheses:")
print(f"  H₀: No significant difference between Variant A and B")
print(f"  H₁: Significant difference exists")
print(f"  Significance level (α): {ALPHA}\n")
print("── Group Metrics ───────────────────────────────────────────")
print(comp.T.to_string())

# ── Test 1: Chi-square for CTR ────────────────────────────────────
contingency_ctr = [
    [a['clicks'].sum(),   len(a) - a['clicks'].sum()],
    [b['clicks'].sum(),   len(b) - b['clicks'].sum()],
]
chi2_ctr, p_ctr, dof_ctr, _ = stats.chi2_contingency(contingency_ctr)
sig_ctr = p_ctr < ALPHA
lift_ctr = (mb['CTR (%)'] - ma['CTR (%)']) / ma['CTR (%)'] * 100

print(f"\n── Test 1: Chi-Square Test — Click-Through Rate ────────────")
print(f"  Chi² statistic : {chi2_ctr:.4f}")
print(f"  P-value        : {p_ctr:.4f}")
print(f"  Significant    : {'YES ✅' if sig_ctr else 'NO ❌'}")
print(f"  CTR Lift (B/A) : {lift_ctr:+.2f}%")

# ── Test 2: Chi-square for CVR ────────────────────────────────────
contingency_cvr = [
    [a['conversions'].sum(), a['clicks'].sum() - a['conversions'].sum()],
    [b['conversions'].sum(), b['clicks'].sum() - b['conversions'].sum()],
]
chi2_cvr, p_cvr, dof_cvr, _ = stats.chi2_contingency(contingency_cvr)
sig_cvr = p_cvr < ALPHA
lift_cvr = (mb['CVR (%)'] - ma['CVR (%)']) / ma['CVR (%)'] * 100 if ma['CVR (%)'] > 0 else 0

print(f"\n── Test 2: Chi-Square Test — Conversion Rate ───────────────")
print(f"  Chi² statistic : {chi2_cvr:.4f}")
print(f"  P-value        : {p_cvr:.4f}")
print(f"  Significant    : {'YES ✅' if sig_cvr else 'NO ❌'}")
print(f"  CVR Lift (B/A) : {lift_cvr:+.2f}%")

# ── Test 3: T-test for revenue per impression ─────────────────────
t_stat, p_rev = stats.ttest_ind(a['revenue'], b['revenue'], equal_var=False)
sig_rev = p_rev < ALPHA
lift_rev = (mb['Avg Revenue/Imp'] - ma['Avg Revenue/Imp']) / ma['Avg Revenue/Imp'] * 100

print(f"\n── Test 3: Welch T-Test — Revenue per Impression ──────────")
print(f"  T-statistic    : {t_stat:.4f}")
print(f"  P-value        : {p_rev:.4f}")
print(f"  Significant    : {'YES ✅' if sig_rev else 'NO ❌'}")
print(f"  Revenue Lift   : {lift_rev:+.2f}%")

# ── Recommendation ────────────────────────────────────────────────
print(f"\n{'='*60}")
print("  BUSINESS RECOMMENDATION")
print(f"{'='*60}")
if sig_ctr and lift_ctr > 0:
    decision = "SHIP VARIANT B"
    reason   = f"Statistically significant CTR improvement of {lift_ctr:+.2f}%"
    color_d  = GREEN
elif sig_ctr and lift_ctr < 0:
    decision = "KEEP VARIANT A"
    reason   = f"Variant B shows statistically significant CTR degradation of {lift_ctr:+.2f}%"
    color_d  = RED
else:
    decision = "CONTINUE TESTING"
    reason   = "No statistically significant difference detected. Increase sample size or test duration."
    color_d  = GOLD

print(f"  Decision : {decision}")
print(f"  Reason   : {reason}")
print(f"  CTR Lift : {lift_ctr:+.2f}%  |  CVR Lift : {lift_cvr:+.2f}%  |  Revenue Lift : {lift_rev:+.2f}%")

# ── Save report CSV ───────────────────────────────────────────────
report = pd.DataFrame([
    {'Test': 'CTR (Chi-Square)',           'Chi2/T': round(chi2_ctr, 4), 'P-Value': round(p_ctr, 4), 'Significant': sig_ctr, 'Lift (%)': round(lift_ctr, 2)},
    {'Test': 'CVR (Chi-Square)',           'Chi2/T': round(chi2_cvr, 4), 'P-Value': round(p_cvr, 4), 'Significant': sig_cvr, 'Lift (%)': round(lift_cvr, 2)},
    {'Test': 'Revenue/Imp (Welch T-Test)', 'Chi2/T': round(t_stat, 4),   'P-Value': round(p_rev, 4), 'Significant': sig_rev, 'Lift (%)': round(lift_rev, 2)},
])
report.to_csv(OUT_REPORT, index=False)

# ── Visualisation ─────────────────────────────────────────────────
fig = plt.figure(figsize=(18, 13))
fig.suptitle('A/B Test Analysis — Variant A vs Variant B',
             fontsize=18, fontweight='bold', color=PRIMARY, y=0.98)
gs = gridspec.GridSpec(2, 3, figure=fig, hspace=0.45, wspace=0.38)

bar_kw = dict(width=0.4, edgecolor='white', linewidth=0.8)
lbl_kw = dict(padding=4, fontsize=10)

def side_bars(ax, vals_a, vals_b, title, ylabel, fmt='%.3f'):
    x = [0]
    ba = ax.bar([i - 0.22 for i in x], [vals_a], color=PRIMARY, label='Variant A', **bar_kw)
    bb = ax.bar([i + 0.22 for i in x], [vals_b], color=GOLD,    label='Variant B', **bar_kw)
    ax.bar_label(ba, fmt=fmt, **lbl_kw)
    ax.bar_label(bb, fmt=fmt, **lbl_kw)
    ax.set_title(title, fontweight='bold', fontsize=12)
    ax.set_ylabel(ylabel)
    ax.set_xticks([])
    ax.legend(fontsize=9)

# 1. CTR
ax1 = fig.add_subplot(gs[0, 0])
side_bars(ax1, ma['CTR (%)'], mb['CTR (%)'], f'CTR (p={p_ctr:.4f})', 'CTR (%)', fmt='%.3f%%')
ax1.set_title(f'CTR {"✅ Significant" if sig_ctr else "❌ Not Significant"}  (p={p_ctr:.4f})',
              fontweight='bold', fontsize=11,
              color=GREEN if sig_ctr else RED)

# 2. CVR
ax2 = fig.add_subplot(gs[0, 1])
side_bars(ax2, ma['CVR (%)'], mb['CVR (%)'], 'CVR (%)', 'CVR (%)', fmt='%.3f%%')
ax2.set_title(f'CVR {"✅ Significant" if sig_cvr else "❌ Not Significant"}  (p={p_cvr:.4f})',
              fontweight='bold', fontsize=11,
              color=GREEN if sig_cvr else RED)

# 3. Revenue per impression
ax3 = fig.add_subplot(gs[0, 2])
side_bars(ax3, ma['Avg Revenue/Imp'], mb['Avg Revenue/Imp'],
          'Avg Revenue / Impression', 'Revenue ($)', fmt='$%.4f')
ax3.set_title(f'Revenue {"✅ Significant" if sig_rev else "❌ Not Significant"}  (p={p_rev:.4f})',
              fontweight='bold', fontsize=11,
              color=GREEN if sig_rev else RED)

# 4. Revenue distribution
ax4 = fig.add_subplot(gs[1, :2])
ax4.hist(a['revenue'], bins=40, alpha=0.6, color=PRIMARY, label='Variant A', density=True)
ax4.hist(b['revenue'], bins=40, alpha=0.6, color=GOLD,    label='Variant B', density=True)
ax4.axvline(a['revenue'].mean(), color=PRIMARY, linestyle='--', linewidth=1.5, label=f'A mean ${a["revenue"].mean():.4f}')
ax4.axvline(b['revenue'].mean(), color=GOLD,    linestyle='--', linewidth=1.5, label=f'B mean ${b["revenue"].mean():.4f}')
ax4.set_title('Revenue per Impression Distribution — A vs B', fontweight='bold', fontsize=12)
ax4.set_xlabel('Revenue ($)'); ax4.set_ylabel('Density')
ax4.legend(fontsize=9)

# 5. Recommendation box
ax5 = fig.add_subplot(gs[1, 2])
ax5.axis('off')
box_color = '#E8F5E9' if decision == 'SHIP VARIANT B' else '#FFEBEE' if 'KEEP' in decision else '#FFF8E1'
ax5.text(0.5, 0.80, 'RECOMMENDATION', ha='center', va='center',
         fontsize=13, fontweight='bold', color=PRIMARY, transform=ax5.transAxes)
ax5.text(0.5, 0.60, decision, ha='center', va='center',
         fontsize=16, fontweight='bold',
         color=GREEN if 'SHIP' in decision else RED if 'KEEP' in decision else GOLD,
         transform=ax5.transAxes)
ax5.text(0.5, 0.42, f'CTR Lift:     {lift_ctr:+.2f}%', ha='center', fontsize=11, transform=ax5.transAxes)
ax5.text(0.5, 0.30, f'CVR Lift:     {lift_cvr:+.2f}%', ha='center', fontsize=11, transform=ax5.transAxes)
ax5.text(0.5, 0.18, f'Revenue Lift: {lift_rev:+.2f}%', ha='center', fontsize=11, transform=ax5.transAxes)
ax5.add_patch(plt.Rectangle((0.05, 0.05), 0.90, 0.88, fill=True, facecolor=box_color,
                              edgecolor=PRIMARY, linewidth=1.5, transform=ax5.transAxes))
ax5.set_zorder(-1)

plt.savefig(OUT_PNG, dpi=150, bbox_inches='tight')
print(f"\n✅ A/B test chart saved to  : {OUT_PNG}")
print(f"✅ A/B test report saved to : {OUT_REPORT}")
