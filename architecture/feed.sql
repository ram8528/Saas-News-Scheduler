-- One page. Bind every parameter, including null optional filters.
-- Use one short read transaction with a shared clock and batch ID for page and counts.
SELECT *
FROM published_cards
WHERE event_ms <= :now_ms AND event_ms > :now_ms - 86400000
  AND (:view = 'day' OR (:view = 'latest' AND run_id = :batch_id))
  AND (:category IS NULL OR category = :category)
  AND (:source IS NULL OR source_id = :source)
  AND (:q IS NULL OR instr(lower(headline),lower(:q)) > 0 OR instr(lower(summary),lower(:q)) > 0)
  AND (:before_ms IS NULL OR (event_ms,edition_id) < (:before_ms,:before_id))
ORDER BY event_ms DESC, edition_id DESC
LIMIT :take;
