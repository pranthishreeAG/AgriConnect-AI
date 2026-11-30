USE agriconnect_db;

-- Optional demo-only records. Prices below are synthetic examples, not live market data.
-- Re-running this script will not add duplicate crop/market/date rows.
INSERT INTO market_prices
    (crop_name, market_name, district, state, min_price, max_price,
     modal_price, price_unit, recorded_date, source)
SELECT demo.crop_name, demo.market_name, demo.district, 'Karnataka',
       demo.min_price, demo.max_price, demo.modal_price, 'quintal', demo.recorded_date,
       'AgriConnect demo sample - synthetic, not live'
FROM (
    SELECT 'Tomato' crop_name, 'Bengaluru APMC' market_name, 'Bengaluru Urban' district,
           1800 min_price, 2400 max_price, 2100 modal_price, '2026-11-27' recorded_date
    UNION ALL SELECT 'Tomato', 'Bengaluru APMC', 'Bengaluru Urban', 1900, 2500, 2200, '2026-11-28'
    UNION ALL SELECT 'Tomato', 'Bengaluru APMC', 'Bengaluru Urban', 2000, 2600, 2300, '2026-11-29'
    UNION ALL SELECT 'Tomato', 'Mysuru APMC', 'Mysuru', 1700, 2300, 2000, '2026-11-27'
    UNION ALL SELECT 'Tomato', 'Mysuru APMC', 'Mysuru', 1800, 2400, 2100, '2026-11-28'
    UNION ALL SELECT 'Tomato', 'Mysuru APMC', 'Mysuru', 1900, 2500, 2200, '2026-11-29'
    UNION ALL SELECT 'Onion', 'Bengaluru APMC', 'Bengaluru Urban', 2200, 2800, 2500, '2026-11-27'
    UNION ALL SELECT 'Onion', 'Bengaluru APMC', 'Bengaluru Urban', 2100, 2700, 2400, '2026-11-28'
    UNION ALL SELECT 'Onion', 'Bengaluru APMC', 'Bengaluru Urban', 2000, 2600, 2300, '2026-11-29'
    UNION ALL SELECT 'Onion', 'Mysuru APMC', 'Mysuru', 2300, 2900, 2600, '2026-11-27'
    UNION ALL SELECT 'Onion', 'Mysuru APMC', 'Mysuru', 2200, 2800, 2500, '2026-11-28'
    UNION ALL SELECT 'Onion', 'Mysuru APMC', 'Mysuru', 2100, 2700, 2400, '2026-11-29'
    UNION ALL SELECT 'Ragi', 'Bengaluru APMC', 'Bengaluru Urban', 3100, 3700, 3400, '2026-11-27'
    UNION ALL SELECT 'Ragi', 'Bengaluru APMC', 'Bengaluru Urban', 3200, 3800, 3500, '2026-11-28'
    UNION ALL SELECT 'Ragi', 'Bengaluru APMC', 'Bengaluru Urban', 3300, 3900, 3600, '2026-11-29'
    UNION ALL SELECT 'Ragi', 'Mysuru APMC', 'Mysuru', 3000, 3600, 3300, '2026-11-27'
    UNION ALL SELECT 'Ragi', 'Mysuru APMC', 'Mysuru', 3100, 3700, 3400, '2026-11-28'
    UNION ALL SELECT 'Ragi', 'Mysuru APMC', 'Mysuru', 3200, 3800, 3500, '2026-11-29'
    UNION ALL SELECT 'Maize', 'Bengaluru APMC', 'Bengaluru Urban', 1900, 2300, 2100, '2026-11-27'
    UNION ALL SELECT 'Maize', 'Bengaluru APMC', 'Bengaluru Urban', 1950, 2350, 2150, '2026-11-28'
    UNION ALL SELECT 'Maize', 'Bengaluru APMC', 'Bengaluru Urban', 2000, 2400, 2200, '2026-11-29'
    UNION ALL SELECT 'Maize', 'Mysuru APMC', 'Mysuru', 1850, 2250, 2050, '2026-11-27'
    UNION ALL SELECT 'Maize', 'Mysuru APMC', 'Mysuru', 1900, 2300, 2100, '2026-11-28'
    UNION ALL SELECT 'Maize', 'Mysuru APMC', 'Mysuru', 1950, 2350, 2150, '2026-11-29'
) AS demo
WHERE NOT EXISTS (
    SELECT 1 FROM market_prices existing
    WHERE LOWER(existing.crop_name) = LOWER(demo.crop_name)
      AND LOWER(existing.market_name) = LOWER(demo.market_name)
      AND existing.recorded_date = demo.recorded_date
);
