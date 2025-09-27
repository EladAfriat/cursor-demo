-- Count total rows
SELECT COUNT(*) AS total_rows FROM financial_news_events;

-- Sample a few high-impact events
SELECT Date, Headline, Sector, Impact_Level, Index_Change_Percent
FROM financial_news_events
WHERE Impact_Level = 'High'
ORDER BY Date DESC
LIMIT 5;

-- Average index change percent by sector (exclude NULLs)
SELECT Sector,
       ROUND(AVG(Index_Change_Percent), 3) AS avg_index_change
FROM financial_news_events
WHERE Index_Change_Percent IS NOT NULL
GROUP BY Sector
ORDER BY avg_index_change DESC
LIMIT 10;

-- Top sources by article count
SELECT Source, COUNT(*) AS articles
FROM financial_news_events
GROUP BY Source
ORDER BY articles DESC
LIMIT 10;

