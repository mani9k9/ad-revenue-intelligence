-- ============================================================
-- AD REVENUE INTELLIGENCE — SQL ANALYSIS QUERIES
-- Tool: SQLite (load clean_ad_impressions.csv via DB Browser
--       for SQLite or DBeaver)
-- ============================================================


-- ── QUERY 1: Daily Revenue Trend with CTR ────────────────────
SELECT
    DATE(date)                                          AS day,
    COUNT(*)                                            AS total_impressions,
    SUM(won_auction)                                    AS won_auctions,
    ROUND(SUM(won_auction) * 100.0 / COUNT(*), 2)      AS win_rate_pct,
    SUM(clicks)                                         AS total_clicks,
    ROUND(SUM(clicks) * 100.0 / NULLIF(SUM(won_auction), 0), 3) AS ctr_pct,
    ROUND(SUM(revenue), 2)                              AS total_revenue
FROM ad_impressions
GROUP BY DATE(date)
ORDER BY day;


-- ── QUERY 2: Publisher Performance ───────────────────────────
SELECT
    publisher_id,
    COUNT(*)                                                AS total_impressions,
    SUM(won_auction)                                        AS won_auctions,
    ROUND(SUM(won_auction) * 100.0 / COUNT(*), 2)          AS win_rate_pct,
    SUM(clicks)                                             AS total_clicks,
    ROUND(SUM(clicks) * 100.0 / NULLIF(SUM(won_auction),0),3) AS ctr_pct,
    ROUND(SUM(revenue), 2)                                  AS total_revenue,
    ROUND(AVG(bid_price), 3)                                AS avg_bid
FROM ad_impressions
GROUP BY publisher_id
ORDER BY total_revenue DESC;


-- ── QUERY 3: Top 10 Campaigns by ROAS ────────────────────────
SELECT
    campaign_id,
    COUNT(*)                                                AS impressions,
    ROUND(SUM(revenue), 2)                                  AS revenue,
    ROUND(SUM(impression_cost), 2)                          AS cost,
    ROUND(SUM(revenue) / NULLIF(SUM(impression_cost), 0), 2) AS roas,
    SUM(clicks)                                             AS clicks,
    SUM(conversions)                                        AS conversions
FROM ad_impressions
WHERE won_auction = 1
GROUP BY campaign_id
ORDER BY roas DESC
LIMIT 10;


-- ── QUERY 4: A/B Test Comparison ─────────────────────────────
SELECT
    variant,
    COUNT(*)                                                AS impressions,
    ROUND(AVG(bid_price), 3)                                AS avg_bid,
    ROUND(SUM(revenue), 2)                                  AS total_revenue,
    ROUND(AVG(revenue), 4)                                  AS avg_revenue_per_imp,
    SUM(clicks)                                             AS total_clicks,
    ROUND(SUM(clicks) * 100.0 / COUNT(*), 3)               AS ctr_pct,
    SUM(conversions)                                        AS conversions,
    ROUND(SUM(conversions) * 100.0 / NULLIF(SUM(clicks),0),3) AS cvr_pct
FROM ad_impressions
WHERE won_auction = 1
GROUP BY variant;


-- ── QUERY 5: Conversion Funnel by Device ─────────────────────
SELECT
    device_type,
    COUNT(*)                                                AS impressions,
    SUM(won_auction)                                        AS won_auctions,
    SUM(clicks)                                             AS clicks,
    SUM(conversions)                                        AS conversions,
    ROUND(SUM(won_auction) * 100.0 / COUNT(*), 2)          AS imp_to_win_pct,
    ROUND(SUM(clicks) * 100.0 / NULLIF(SUM(won_auction),0),2) AS win_to_click_pct,
    ROUND(SUM(conversions) * 100.0 / NULLIF(SUM(clicks),0),2) AS click_to_conv_pct
FROM ad_impressions
GROUP BY device_type
ORDER BY impressions DESC;


-- ── QUERY 6: Revenue by User Segment and Ad Type ─────────────
SELECT
    user_segment,
    ad_type,
    COUNT(*)                                                AS impressions,
    ROUND(SUM(revenue), 2)                                  AS revenue,
    SUM(conversions)                                        AS conversions,
    ROUND(AVG(revenue), 4)                                  AS avg_revenue_per_imp
FROM ad_impressions
WHERE won_auction = 1
GROUP BY user_segment, ad_type
ORDER BY revenue DESC;


-- ── QUERY 7: Window — Running Total Revenue by Day ────────────
SELECT
    DATE(date)                                              AS day,
    ROUND(SUM(revenue), 2)                                  AS daily_revenue,
    ROUND(SUM(SUM(revenue)) OVER (
        ORDER BY DATE(date)
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ), 2)                                                   AS cumulative_revenue,
    ROUND(SUM(revenue) - LAG(SUM(revenue)) OVER (
        ORDER BY DATE(date)
    ), 2)                                                   AS day_over_day_change
FROM ad_impressions
WHERE won_auction = 1
GROUP BY DATE(date)
ORDER BY day;


-- ── QUERY 8: Publisher Revenue Ranking (Window) ───────────────
SELECT
    publisher_id,
    ROUND(SUM(revenue), 2)                                  AS revenue,
    SUM(clicks)                                             AS clicks,
    RANK()         OVER (ORDER BY SUM(revenue) DESC)        AS revenue_rank,
    DENSE_RANK()   OVER (ORDER BY SUM(clicks)  DESC)        AS clicks_rank,
    ROUND(SUM(revenue) / SUM(SUM(revenue)) OVER () * 100, 2) AS revenue_share_pct
FROM ad_impressions
WHERE won_auction = 1
GROUP BY publisher_id;


-- ── QUERY 9: Data Quality Checks ─────────────────────────────
SELECT 'Negative bid prices'         AS issue, COUNT(*) AS count
FROM ad_impressions WHERE bid_price < 0
UNION ALL
SELECT 'Null country values',          COUNT(*) FROM ad_impressions WHERE country IS NULL
UNION ALL
SELECT 'Null revenue on won imps',     COUNT(*) FROM ad_impressions WHERE won_auction=1 AND revenue IS NULL
UNION ALL
SELECT 'Revenue > 0 on lost auctions', COUNT(*) FROM ad_impressions WHERE won_auction=0 AND revenue > 0
UNION ALL
SELECT 'Clicks on lost auctions',      COUNT(*) FROM ad_impressions WHERE won_auction=0 AND clicks > 0
UNION ALL
SELECT 'Conversions without clicks',   COUNT(*) FROM ad_impressions WHERE clicks=0 AND conversions > 0
UNION ALL
SELECT 'Duplicate impression_id',      COUNT(*) - COUNT(DISTINCT impression_id) FROM ad_impressions;


-- ── QUERY 10: Page Category Profitability ─────────────────────
SELECT
    page_category,
    COUNT(*)                                                AS impressions,
    ROUND(SUM(revenue), 2)                                  AS revenue,
    ROUND(SUM(impression_cost), 2)                          AS cost,
    ROUND(SUM(revenue) - SUM(impression_cost), 2)           AS profit,
    ROUND((SUM(revenue) - SUM(impression_cost))
          / NULLIF(SUM(impression_cost), 0) * 100, 2)       AS profit_margin_pct,
    ROUND(AVG(bid_price), 3)                                AS avg_bid
FROM ad_impressions
WHERE won_auction = 1
GROUP BY page_category
ORDER BY profit_margin_pct DESC;
