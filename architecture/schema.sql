-- Proposed migration 001 for an empty SQLite database. All *_ms values are UTC epoch milliseconds.
-- Set foreign_keys and busy_timeout on EVERY connection, including those opened by the web process.
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 3000;
PRAGMA journal_mode = DELETE;
BEGIN IMMEDIATE;

CREATE TABLE sources (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL CHECK (kind IN ('rss','atom','github','status')),
  endpoint TEXT NOT NULL UNIQUE CHECK (endpoint LIKE 'https://%'),
  priority INTEGER NOT NULL DEFAULT 50 CHECK (priority BETWEEN 1 AND 100),
  enabled INTEGER NOT NULL DEFAULT 0 CHECK (enabled IN (0,1)),
  etag TEXT,
  last_modified TEXT,
  last_ok_ms INTEGER
) STRICT;

CREATE TABLE runs (
  id INTEGER PRIMARY KEY,
  slot_ms INTEGER NOT NULL UNIQUE,
  started_ms INTEGER NOT NULL,
  finished_ms INTEGER,
  state TEXT NOT NULL CHECK (state IN ('running','ok','partial','failed')),
  lease_token TEXT,
  lease_until_ms INTEGER,
  attempt INTEGER NOT NULL DEFAULT 1 CHECK (attempt BETWEEN 1 AND 3),
  error_code TEXT,
  CHECK (finished_ms IS NULL OR finished_ms >= started_ms),
  CHECK ((state='running' AND finished_ms IS NULL AND lease_token IS NOT NULL AND lease_until_ms IS NOT NULL)
      OR (state<>'running' AND finished_ms IS NOT NULL AND lease_token IS NULL AND lease_until_ms IS NULL))
) STRICT;
CREATE UNIQUE INDEX one_active_run ON runs(state) WHERE state='running';
CREATE INDEX published_slots ON runs(slot_ms DESC) WHERE state IN ('ok','partial');

CREATE TABLE run_sources (
  run_id INTEGER NOT NULL REFERENCES runs(id),
  source_id TEXT NOT NULL REFERENCES sources(id),
  outcome TEXT NOT NULL CHECK (outcome IN ('ok','unchanged','degraded','failed')),
  http_status INTEGER CHECK (http_status BETWEEN 100 AND 599),
  attempts INTEGER NOT NULL CHECK (attempts BETWEEN 1 AND 3),
  fetched INTEGER NOT NULL DEFAULT 0 CHECK (fetched >= 0),
  admitted INTEGER NOT NULL DEFAULT 0 CHECK (admitted BETWEEN 0 AND fetched),
  duration_ms INTEGER NOT NULL CHECK (duration_ms >= 0),
  error_code TEXT,
  PRIMARY KEY (run_id,source_id)
) STRICT;
CREATE INDEX source_history ON run_sources(source_id, run_id DESC);

-- One story groups coverage of one event. A new software version is a different event.
CREATE TABLE stories (
  id INTEGER PRIMARY KEY,
  event_key TEXT NOT NULL UNIQUE,
  category TEXT NOT NULL CHECK (category IN ('saas','software','ai','cloud','incident')),
  first_seen_ms INTEGER NOT NULL
) STRICT;

-- An article is a source document. Repeated incident updates may reuse the same URL.
CREATE TABLE articles (
  id INTEGER PRIMARY KEY,
  story_id INTEGER NOT NULL REFERENCES stories(id),
  source_id TEXT NOT NULL REFERENCES sources(id),
  external_id TEXT NOT NULL,
  canonical_url TEXT NOT NULL UNIQUE CHECK (canonical_url LIKE 'https://%'),
  original_ms INTEGER NOT NULL,
  first_seen_ms INTEGER NOT NULL,
  verified_ms INTEGER NOT NULL,
  UNIQUE (source_id,external_id),
  UNIQUE (id,story_id),
  CHECK (original_ms <= first_seen_ms)
) STRICT;
CREATE INDEX articles_by_story ON articles(story_id,source_id);

-- Only a first publication or material change earns a new edition. The latest edition wins.
CREATE TABLE editions (
  id INTEGER PRIMARY KEY,
  story_id INTEGER NOT NULL REFERENCES stories(id),
  article_id INTEGER NOT NULL,
  run_id INTEGER NOT NULL REFERENCES runs(id),
  change_key TEXT NOT NULL,
  change_type TEXT NOT NULL CHECK (change_type IN ('new','update')),
  kind TEXT NOT NULL CHECK (kind IN ('report','forecast','announcement','release','incident')),
  headline TEXT NOT NULL CHECK (length(trim(headline)) BETWEEN 1 AND 300),
  summary TEXT NOT NULL CHECK (length(trim(summary)) BETWEEN 1 AND 600),
  event_ms INTEGER NOT NULL CHECK (event_ms >= 0),
  incident_state TEXT,
  affected_service TEXT,
  region TEXT,
  FOREIGN KEY (article_id,story_id) REFERENCES articles(id,story_id),
  UNIQUE(story_id,change_key),
  UNIQUE(run_id,story_id),
  CHECK ((kind='incident' AND incident_state IS NOT NULL AND affected_service IS NOT NULL)
      OR (kind<>'incident' AND incident_state IS NULL AND affected_service IS NULL AND region IS NULL))
) STRICT;
CREATE UNIQUE INDEX first_edition ON editions(story_id) WHERE change_type='new';
CREATE INDEX recent_editions ON editions(event_ms DESC,id DESC);
CREATE INDEX story_history ON editions(story_id,event_ms DESC,id DESC);

-- Store short operational identifiers, not article bodies, query strings or provider response dumps.
CREATE TABLE rejections (
  id INTEGER PRIMARY KEY,
  run_id INTEGER NOT NULL,
  source_id TEXT NOT NULL,
  item_ref TEXT NOT NULL,
  reason TEXT NOT NULL CHECK(reason IN
    ('age','future','bad_time','off_topic','bad_link','duplicate','unchanged','bad_record','needs_review')),
  FOREIGN KEY (run_id,source_id) REFERENCES run_sources(run_id,source_id)
) STRICT;
CREATE INDEX rejected_by_run ON rejections(run_id,source_id,reason);

-- Apply the freshness window at query time using one bound :now_ms for both counts and rows.
-- This view is NOT an unfiltered HTTP endpoint. Running and failed batches never appear.
CREATE VIEW published_cards AS
SELECT e.id AS edition_id, e.story_id, e.run_id, e.headline, e.summary, e.event_ms,
       e.event_ms+86400000 AS expires_ms, e.change_type, e.kind, e.incident_state,
       e.affected_service, e.region, s.category, a.canonical_url, a.original_ms,
       p.id AS source_id, p.name AS publisher
FROM editions e JOIN stories s ON s.id=e.story_id
JOIN articles a ON a.id=e.article_id JOIN sources p ON p.id=a.source_id
JOIN runs r ON r.id=e.run_id AND r.state IN ('ok','partial')
WHERE NOT EXISTS (
  SELECT 1 FROM editions n JOIN runs nr ON nr.id=n.run_id
  WHERE n.story_id=e.story_id AND nr.state IN ('ok','partial')
    AND (n.event_ms,n.id)>(e.event_ms,e.id)
);

PRAGMA user_version = 1;
COMMIT;
