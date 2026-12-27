# Live News Scheduler — Technical plan

Architecture proposal 1.0, prepared 27 December 2026 for the [dashboard preferences and PM scope](PROJECT_SCOPE.md).

**Decision.** Build a single-reader dashboard with two small Node.js processes and one local SQLite file. One process serves the website. The other collects news on a schedule and exits. Develop on the HP laptop. For dependable weekday delivery, run both processes on the same always-on host. Closing the browser never stops collection.

**Schedule.** Monday through Friday at 8 AM, 10 AM, noon, 2 PM, 4 PM, 6 PM and 8 PM IST. Seven checks a day, 35 per week. Every item must be less than 24 hours old. The product provides summaries and original article URLs.

**Design package.** [Database migration](architecture/schema.sql), [feed query](architecture/feed.sql), [OpenAPI contract](architecture/openapi.json) and [offline design checks](architecture/check-design.mjs). These are planning artifacts. No application, cloud service or scheduled job has been activated.

## 1. Laptop readiness

**Verdict — suitable for development and a local pilot.** The main constraints are current memory pressure and sleep settings. These are measurements from this Windows session on 27 December 2026. Free memory and disk capacity vary.

| Component | Measured on this laptop | Decision |
|---|---|---|
| Platform | HP Laptop 15s-gr0xxx, Windows 11 Home Single Language, x64, build 26200 | Native Windows development is suitable. |
| CPU | AMD Ryzen 3 3250U, 2 cores, 4 logical processors | Keep collection concurrency low. No GPU work is planned. |
| Memory | 8 GiB installed, about 5.94 GiB visible to Windows. Two samples showed 0.59 and 0.38 GiB available. | Close idle applications before building. Aim for about 1.5 GiB of headroom as a provisional planning target. |
| Storage | D drive 306.3 GiB free, C drive 107.7 GiB free, both NTFS | Use the D drive workspace. Reserve 1 GiB initially for data and logs, then measure pilot growth. |
| Clock and scheduler | India Standard Time, UTC+05:30. Windows Task Scheduler running automatically. | Local pilot is possible. No changes were made to the service. |
| Power | Sleep after 20 minutes on AC, 5 on battery. Wake timers enabled on AC, disabled on battery. | Local jobs can be missed during sleep, shutdown or loss of connectivity. Test an actual wake before relying on it. |
| Browser and editor | Chrome 159, Edge 159 and VS Code 1.151.1 detected | Use either installed browser. Mobile browser testing remains part of the pilot. |

### Installation checklist

| Tool | Finding | Action |
|---|---|---|
| Node.js | x64 v22.19.0 works. Its built-in SQLite module raised an experimental warning. | The design tests work today. Standardize development and production on the current [Node 26 LTS](https://nodejs.org/en/download) patch before implementing the app. The version checked was 26.15.1. |
| npm and Git | npm 11.21.3, registry ping passed. Git 2.56.0.windows.2. | Ready. Use npm.cmd from PowerShell. |
| SQLite | Built-in SQLite 3.50.4 passed an on-disk write/read test. No sqlite3 command found. | Use the Node driver. A separate database installation and GUI are optional. Check the bundled version again after upgrading Node. |
| Web app packages | No package.json or node_modules in the project. The npm registry returned metadata for the proposed packages. | Install locally during project initialization. No global framework or compiler is needed. |
| Other tools | No Docker, PostgreSQL client or global TypeScript compiler on PATH. Python points at a Windows alias. A pip file exists, but a working Python runtime was not confirmed. | None is required for this stack. Avoid running extra services on a memory-constrained laptop. |
| Web port | A temporary HTTP server on 127.0.0.1 port 3100 returned a successful response and was closed. | Suitable local default. Check for a port conflict at startup. |

The [Node release list](https://nodejs.org/en/about/previous-releases) includes both 22 and 26 in LTS. The proposed major upgrade is a project baseline decision. The [Node SQLite API](https://nodejs.org/api/sqlite.html) is at release-candidate status in the checked Node 26 release. Isolate it behind a small repository module, pin the tested runtime in deployment and rerun the checks on upgrades. If other projects depend on Node 22, select Node 26 per project before changing any machine-wide default.

## 2. System architecture

```text
Reader on laptop or phone
        |
        v
HTTPS and reader authentication (hosted only)
        |
        v
Fastify web process on loopback ---- read only ----+
  static dashboard and four JSON routes            |
                                                    v
                                            SQLite on local disk
                                                    ^
OS scheduler ---> collector CLI ---> validate ------+
                     |               group events   one short commit
                     |               prepare cards
                     v
              RSS / Atom, GitHub Releases, incident APIs
```

Keep the app, collector and database on one host. The website never fetches publishers during a page request. A collection failure leaves the last published data available until its own expiration. The dashboard can be closed for the entire day.

| Layer | Proposed choice | Responsibility and reason |
|---|---|---|
| UI | Semantic HTML, responsive CSS, browser JavaScript modules | One screen with tabs, search, filters and article cards. No build server or large client framework. |
| API | Node.js 26 LTS, JavaScript ESM, Fastify 5 and @fastify/static 11 | Serve a dedicated public directory and read-only routes. Use [Fastify validation](https://fastify.dev/docs/latest/Reference/Validation-and-Serialization/) for request limits and declared response fields. |
| Collection | Node fetch, fast-xml-parser 5, html-to-text 10 | Handle RSS and Atom, JSON APIs and plain text summaries. Use source facts and short templates. No paid AI service is needed. |
| Storage | Built-in node:sqlite, STRICT tables, prepared statements | One writer and small indexed reads. Keep synchronous database work short. Default to rollback journaling and a three-second busy timeout. |
| Scheduling | Windows Task Scheduler for a pilot or a Linux systemd timer for production | A one-shot worker per slot. Only one scheduler is enabled for the live database. |
| Testing | Built-in node:test, Fastify inject, controlled clock and recorded fixtures | Test the pipeline without using live feeds on every run. Use real feeds for a separate preflight and pilot. |

### Proposed module layout

```text
src/
  server.mjs              web startup and loopback binding
  collect.mjs             one scheduled collection, exit code and logging
  connectors/             rss-atom.mjs, github.mjs, incidents.mjs
  pipeline/               time, eligibility, link checking, grouping, summary
  db/                     migration runner, run leases, feed repository
  routes/                 status, stories, sources, runs
  time/                   shared IST slot and next-check calculations
public/                   index.html, app.mjs, styles.css
config/                   reviewed sources and topic rules
var/                      private runtime data, excluded from Git
test/                     fixtures, contract tests, fake clock, browser tests
ops/                      Windows task definition, systemd units and runbook
```

## 3. News sources and external APIs

**Live preflight.** The following checks used public requests from this laptop without API keys. A 200 response establishes access at test time. Before enabling a source, check permitted use, publication timestamps, retention and direct links. Keep a per-source switch. No paid news aggregator is assumed.

| Coverage | Candidate endpoint and observed result | How to use it |
|---|---|---|
| Indian SaaS and startups | [Inc42 RSS](https://inc42.com/feed/) returned 24 entries | Filter out unrelated startup stories. Read each item’s link and pubDate. |
| International business and AI | [TechCrunch RSS](https://techcrunch.com/feed/) returned 20 entries | Use the main feed with topic rules. The enterprise-only feed returned older material in this check. |
| Software and AMD | [Phoronix RSS](https://www.phoronix.com/rss.php) returned 32 entries. [BleepingComputer RSS](https://www.bleepingcomputer.com/feed/) returned 15. | Include developer tools, drivers, releases and relevant service news. Exclude unrelated hardware, promotional offers and stock coverage. |
| Official releases | [Shotcut example](https://api.github.com/repos/mltframework/shotcut/releases?per_page=10) returned 10 releases | Keep a small approved repository list. Use published_at, html_url, tag_name and release ID. Mark preview releases and skip drafts. |
| Service availability | [Postman](https://status.postman.com/api/v2/incidents.json) and [Cloudflare](https://www.cloudflarestatus.com/api/v2/incidents.json) returned JSON. Sample incident pages also returned 200. | Read incident_updates and status. Save the final provider incident URL after checking the destination. |
| Candidate on hold | [Mistral incidents](https://status.mistral.ai/api/v2/incidents.json) returned 50 records. The linked incident page returned HTTP 403 to the collector. | Keep disabled pending reliable direct-link verification. Record the coverage gap. |

### Connector contract

- **RSS and Atom.** Read one permitted feed per source per slot. Parse RSS item pubDate or Atom entry published with an explicit offset. A channel build time or an edit time cannot establish publication. Keep GUID or Atom ID, falling back to the canonical URL. For feeds shorter than 24 hours, use permitted pagination if available. Flag a possible coverage gap when a full feed ends inside the window.
- **GitHub.** Use GET /repos/{owner}/{repo}/releases?per_page=10 with a descriptive User-Agent, Accept application/vnd.github+json and [API version 2026-03-10](https://docs.github.com/en/rest/about-the-rest-api/api-versions). Follow pagination as needed within a request budget. The [public unauthenticated limit](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) is 60 requests per IP per hour. Start with at most 10 repositories and a shared budget of 30 calls per hour including retries. Read remaining quota and reset headers. A token is optional for greater coverage. [Release fields](https://docs.github.com/en/rest/releases/releases#list-releases).
- **Incidents.** Use the provider’s GET /api/v2/incidents.json endpoint, as documented by [Postman](https://status.postman.com/api) and [Cloudflare](https://www.cloudflarestatus.com/api). Identify the incident by provider and incident ID. Use the provider update ID and display_at or created_at for a confirmed change. If no change exists, use the initial report. Preserve original and effective times. Do not infer a region or outage duration.
- **Failure budget.** Start with three simultaneous source requests and two concurrent link checks. Cap each request at eight seconds and each decoded feed at 2 MiB. Retry timeouts, 429 and transient server errors at most twice with backoff and jitter. Respect Retry-After. Stop at the batch deadline. Never retry an access denial as a transient fault.

## 4. Refresh sequence and news quality

1. **Claim a slot.** Calculate the expected IST slot on the server, store its UTC instant, then claim it under a short write transaction. Skip a completed or currently leased slot. Record a new attempt for an eligible abandoned slot.
2. **Collect independently.** Load enabled sources. Send If-None-Match or If-Modified-Since when supported. Treat HTTP 304 as a successful unchanged check. Do not advance source validators until their results and decisions are committed. After a transient validation failure, leave the validator unchanged so a later run can re-read that feed.
3. **Check freshness.** Require a time zone and a verifiable timestamp. Use UTC milliseconds internally. A story is visible if its event time is greater than now minus 86,400,000 ms and less than or equal to now. Reject future, undated or expired records. Repeat this test immediately before publishing and when reading the feed.
4. **Check topic and link.** Apply category rules for SaaS, software, AI, cloud and incidents. Skip job boards, price speculation, ads, hardware-only stories and generic roundups. Validate the article URL, follow at most three approved redirects and save the final publisher URL. Try HEAD where supported, then a bounded GET if HEAD is unsupported. Defer inaccessible articles. Never publish a search result, home page or feed URL as the original.
5. **Group coverage.** Strip tracking parameters and fragments while keeping identifying query parameters. Match the canonical URL or stable provider ID first. A release uses repository and version. An incident uses provider and incident ID. For general reporting, compare normalized company, product, action and event date. Require strong evidence before merging. Prefer official release notes or the original report. Record the reason for each rejected item.
6. **Prepare one card per story.** Pick the most reliable source before inserting the first edition. Prefer a primary source over syndication, then the lower configured priority number. Write one plain-text factual sentence using the verified facts. Label announcements, forecasts, reports, releases and incidents. A new outlet or typo cannot refresh an old event. Keep separate software versions distinct.
7. **Publish atomically.** Within a single short SQLite transaction, verify the lease, write articles, editions, per-source outcomes, exclusions and validators, then finish the run. Do network I/O outside transactions. Roll back on error and record a failed check separately. Commit only one edition per story per batch.
8. **Refresh readers.** Ask for status every 60 seconds while the page is visible and on focus. If the last published ID changes, reload the active view while retaining filters. Schedule removal at the earliest expiresAt, recompute on resume and use serverTime to correct client clock drift.

### Edge cases that affect the reader

| Situation | Expected dashboard behavior |
|---|---|
| First collection | All eligible articles from the last 24 hours can appear in the new view. |
| Noon run finds a 9 AM article missed at 10 AM | Include it once at noon. It still expires at 9 AM the next day. |
| Multiple publishers cover one release | Link the best source. Extra sources may be stored as evidence without creating another edition. |
| A service recovers | A confirmed recovery can create an update on the same story. Use the recovery timestamp and label the card as updated. A routine edit never renews eligibility. |
| All sources succeed with zero additions | Publish a successful empty batch. Show “No new articles” and the next check. Keep the rolling view available. |
| Some sources fail | Publish results from healthy sources as partial. Name unavailable sources and expose the last fully successful time. |
| All sources fail | Record failure, leave the last published ID unchanged, flag stale coverage and expire remaining cards on time. |
| Weekend | Friday 8 PM to Monday 8 AM is a 60-hour gap. Monday can include items published after Sunday 8 AM IST. Some weekend articles will never appear. |

## 5. Database design

Use one database file outside the public directory, with local disk access only. The [initial schema](architecture/schema.sql) defines seven tables, indexes, uniqueness rules and a published_cards view. Initialize an empty database once. Apply future migrations in order by PRAGMA user_version. Enable [foreign keys](https://www.sqlite.org/foreignkeys.html) and set the busy timeout on every connection.

| Table | Primary key and relationships | Purpose and critical rule |
|---|---|---|
| sources | Text ID such as inc42. Unique endpoint and name. | Approved publisher, adapter, priority, enabled flag and HTTP cache validators. New sources start disabled. |
| runs | Integer ID. Unique slot_ms. | State, actual start and finish, attempt number, lease token and deadline. One active run across all slots. |
| run_sources | Composite key of run ID and source ID. | Per-source result, attempts, HTTP status, timing and counts. Report degraded coverage separately from hard failure. |
| stories | Integer ID. Unique event_key. | Stable identity, category and first discovery. An event can have several articles and editions. |
| articles | Integer ID. Foreign keys to stories and sources. | Unique canonical URL and unique provider item ID within a source. Store original, first-seen and verification timestamps separately. |
| editions | Integer ID. References a run and an article in the same story. | One initial edition, one change key per story and at most one edition per story per run. Keep headline, summary, label and optional incident details. |
| rejections | Integer ID. References a run_sources pair. | A short item reference and reason for filtering. Avoid storing full bodies or sensitive URLs. |

```text
sources  1 ── * run_sources * ── 1 runs
                     │               │
                     └─ * rejections └─ * editions

sources  1 ── * articles  1 ── * editions
stories  1 ── * articles
stories  1 ── * editions
```

### Reading and writing consistently

- **Write coordination.** Use [BEGIN IMMEDIATE](https://www.sqlite.org/lang_transaction.html) for short claims and the final commit. Use a fresh random token for each claim. Before publishing, require the same active token and an unexpired lease. A stale worker cannot commit after takeover. A unique index blocks two active workers.
- **Read path.** The view selects the latest published edition per story. The [parameterized feed query](architecture/feed.sql) enforces expiration and filters. Get the newest ok or partial run by slot, counts and rows in one read transaction. Bind omitted filters to null. The web process uses a read-only connection. No raw database access is exposed.
- **Pagination.** Order by event_ms and edition ID descending. Fetch limit plus one rows, return at most limit and encode the final returned tuple, batch ID and filter identity into an opaque cursor. Validate all parts and bind parameters. Reject an outdated batch with 409 and restart at page one. Recalculate expiry on every page.
- **Boundaries.** Topic matching, URL safety and timestamp validity are collector responsibilities. The SQL view alone does not enforce age. Do not issue unrestricted queries from a route. The starter search uses SQLite’s built-in lower and literal substring matching for English text. Revisit Unicode search if coverage expands.
- **History.** Public visibility is always under 24 hours. As a proposed internal policy, retain decisions for 14 days and runs and event keys for 90 days. Keep records still referenced by active stories. Prune expired data from dependent tables first, then parent tables, in small transactions. Retain the event identity of ongoing incidents until closed.

## 6. Dashboard API

The [OpenAPI 3.0.3 contract](architecture/openapi.json) defines the request parameters, field types, nullable values, response codes and production authentication. Use same-origin JSON with Cache-Control set to private, no-store. All API times are ISO 8601 UTC strings. The browser formats them in Asia/Kolkata.

| Method and route | Inputs | Returns |
|---|---|---|
| GET /api/v1/status | None | Server time, next slot, last attempt, last published batch, last full success, failed and degraded sources and overdue flag. |
| GET /api/v1/stories | view=latest or day, category, source, q, limit, cursor | Both filtered counts, a page of cards and next cursor. Default 10, maximum 50. Limit search text to 100 characters. |
| GET /api/v1/sources | None | Enabled publisher IDs, display names, adapter types and last successful check for filters. |
| GET /api/v1/runs | limit, default 7, maximum 35 | Recent slot outcomes, attempt count, numbers added or updated and source issues. |

### Example request and response

This historical fixture shows a Tuesday 8 AM IST batch with one [Shotcut release](https://github.com/mltframework/shotcut/releases/tag/v26.11.15). The GitHub publication timestamp is real. The run and card IDs are illustrative.

```http
GET /api/v1/stories?view=day&category=software&limit=10
```

```json
{
  "view": "day",
  "asOf": "2026-11-17T02:31:00Z",
  "batchId": 42,
  "latestCount": 1,
  "dayCount": 1,
  "items": [
    {
      "storyId": 81,
      "editionId": 207,
      "runId": 42,
      "headline": "Shotcut 26.11.15 fixes a video import crash",
      "summary": "The release fixes a drag-and-drop crash when automatic track creation is enabled and the editor suggests conversion.",
      "url": "https://github.com/mltframework/shotcut/releases/tag/v26.11.15",
      "sourceId": "github-shotcut",
      "publisher": "Shotcut on GitHub",
      "category": "software",
      "kind": "release",
      "change": "new",
      "publishedAt": "2026-11-16T21:01:18Z",
      "eventAt": "2026-11-16T21:01:18Z",
      "expiresAt": "2026-11-17T21:01:18Z",
      "incidentState": null,
      "affectedService": null,
      "region": null
    }
  ],
  "nextCursor": null
}
```

Use 200 with an empty collection for a quiet run. Return 400 for a malformed request, 401 at the authentication proxy, 409 for stale pagination, 503 if storage is unavailable and 500 for unexpected failures. Application errors contain code, message and requestId. Keep stack traces private. Source failures are part of the status response, not a reason to return a server error for a readable feed.

### Dashboard behavior

Show the latest check, next check and source health above two tabs, **New this run** and **Last 24 hours**. Add topic, publisher and search filters. Each card links its title and Open original action to the same verified URL, offers Copy URL, and displays time, publisher, category and a one-sentence summary. Use ten cards per page, a keyboard-accessible Load more button and a single-column mobile layout. Preserve focus on refresh. If a running job is late, keep the last published cards visible with their ages.

## 7. Scheduler and recovery

**Authoritative time zone.** Use Asia/Kolkata for the product calendar and UTC for every stored instant. In production, use an explicit [systemd calendar](https://www.freedesktop.org/software/systemd/man/latest/systemd.time.html) timer with the following proposed configuration. The [timer](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html) starts a one-shot collector service. A separate service keeps the web server running.

```ini
[Timer]
OnCalendar=Mon..Fri *-*-* 08,10,12,14,16,18,20:00:00 Asia/Kolkata
AccuracySec=10s
Persistent=false
Unit=live-news-collect.service
```

For a UTC-only five-field cron host the equivalent expression is `30 2,4,6,8,10,12,14 * * 1-5`. Choose one trigger mechanism. Confirm the next 35 occurrence times on the chosen production host before rollout.

**Windows alternative.** Create one [scheduled task](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/schtasks-create) with seven weekly triggers for Monday through Friday. Use the absolute Node executable, the collector entry file as an argument and the project root as the working directory. Run with limited privileges. Prevent overlapping instances and start the web server separately. A [wake setting](https://learn.microsoft.com/en-us/windows/win32/taskschd/tasksettings-waketorun) can be tested on AC if desired. Do not assume it will work on battery. Detect a changed system time zone during preflight.

**Missed and interrupted checks.** Restrict automatic starts to the scheduled slot and its five-minute processing window. Set a four-minute collection budget, reserve the remaining minute for commit and reporting, and use a 60-second lease renewed every 20 seconds. A supervisor may restart a failed worker at most twice within the same window using the same slot. When reclaiming an expired running row, first close it as failed and increment the attempt on reuse. Ignore a retry after a published success or partial result. A retry must clear only the unpublished attempt’s per-source diagnostics before rewriting them.

If the host is off, show an overdue flag on resume and record missed slots as failed with error code MISSED_SLOT during reconciliation. Record detection time as the start and finish for those synthetic rows. Start reconciliation only from the configured activation date. No extra weekend checks or replay flood. The next scheduled scan covers still-eligible articles and discloses missed coverage.

## 8. Installation and deployment

### Ready to run now

From the project folder, these commands verify the environment and run the offline design checks. No npm package installation is needed for these checks.

```powershell
Set-Location -LiteralPath 'D:\Live News Scheduler'
node.exe --version
npm.cmd --version
git.exe --version
node.exe --test .\architecture\check-design.mjs
```

### Planned project setup

After selecting Node 26 LTS x64, rerun the checks. At implementation time, initialize a private package if no package.json exists. Proposed PowerShell commands are shown below. They have not been run.

```powershell
npm.cmd init -y
npm.cmd pkg set private=true --json
npm.cmd pkg set type=module "engines.node=>=26.15.1 <27"
npm.cmd install --save-exact fastify@5 @fastify/static@11 fast-xml-parser@5 html-to-text@10
```

Review dependency versions and commit the resulting package-lock.json with the project. Use `npm.cmd ci` on a clean Windows checkout and `npm ci --omit=dev` on the deployment host. Add scripts for migration, development, tests, the web server and the one-shot collector when those entry points exist. Keep the live database, local settings, credentials, logs and node_modules out of version control. Do not replace the project’s future package file just to rerun setup.

| Setting | Proposed default | Responsibility |
|---|---|---|
| HOST and PORT | 127.0.0.1 and 3100 | Web process only. No direct public listener. |
| DATABASE_PATH | Absolute path to var/news.sqlite | Same file path for migrations, web and collector. Never use a synced folder or network share. |
| NEWS_TIME_ZONE and ACTIVE_FROM | Asia/Kolkata and the first intended slot | Worker and dashboard share one schedule definition. |
| SOURCE_CONFIG | config/sources.json | Approved publishers, hosts, topics, source priorities and enabled flags. |
| GITHUB_TOKEN | Unset for initial pilot | Optional collector secret only. Never return it to the browser. |
| LOG_LEVEL | info | Record slot, request ID, counts, latency and sanitized error codes. |

### Hosted release

- **Hosting decision.** Start with one always-on Linux machine, persistent local storage and outbound HTTPS. A starting estimate is one virtual CPU, 1–2 GiB RAM and 10 GiB disk. Measure actual memory, disk use and run times before fixing capacity. Hosting and a domain may cost money. Neither has been provisioned.
- **Private access.** Put [Caddy HTTPS](https://caddyserver.com/docs/automatic-https) in front of the loopback service. Apply [basic_auth](https://caddyserver.com/docs/caddyfile/directives/basic_auth) with a strong, unique password and a Caddy-generated password hash to every hosted route. Limit failed login attempts at the hosting edge. Strip the Authorization header before proxying. Serve static files only from public/. A local-only pilot can stay on loopback without public DNS.
- **Safe collection.** Use a publisher host allowlist, HTTPS only and a bounded redirect count. Restrict outbound traffic to permitted public destinations, including DNS resolution and redirect targets. Reject embedded credentials and private destinations. The browser cannot supply fetch targets. Follow [OWASP’s outbound request guidance](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html). Reject XML document type declarations, disable custom entity processing and render plain text using textContent.
- **Backups.** Once a day, after 8 PM IST, use [VACUUM INTO](https://www.sqlite.org/lang_vacuum.html) to make a new snapshot. Keep seven daily copies off the host with restricted access. Run an integrity and foreign-key check on a restored test copy before launch. Target recovery within two hours and at most 24 hours of data loss. Verify the actual retention and recovery times in the pilot.
- **Observability and rollback.** Track expected versus actual slots, feed failures, age rejections, duplicates, unverified links and duration. Mark the dashboard overdue five minutes after the expected slot if no check completed. A terminal failure gets a separate error banner. Save a pre-migration backup. To roll back, pause the timer, stop writers, restore the previous release and compatible database, check the feed and enable one timer.

## 9. Build sequence and release gates

The [PM plan](PROJECT_SCOPE.md) estimates 13 working days for one full-stack developer with part-time product review. This assumes approved sources and hosting access are ready. The following outputs turn that estimate into engineering checkpoints.

| Phase | Proposed work | Exit evidence |
|---|---|---|
| 1. Day 1 | Confirm access rules, source selection, hosting and Node target. | Approved hosts, sample articles in all three coverage areas and a passing runtime check. |
| 2. Days 2–3 | Build migrations, adapters, request limits and per-source run records. | A fixture from each adapter survives a process restart with original URL and time. |
| 3. Days 4–5 | Implement eligibility, canonicalization, event grouping, incident updates and summaries. | Boundary tests, a second identical run with no new cards, distinct version tests and a late arrival. |
| 4. Days 6–8 | Implement the four routes and responsive UI. Add reader authentication on the private pilot host. | Verify both tabs, counts, keyboard navigation, pagination, URL copying, mobile layout, 401 and 409 handling. |
| 5. Days 9–10 | Install one trigger, lease renewal, error recovery, logs and snapshot routine. | Simulate a week. Test closed browser, crash, missed slot, partial coverage, zero results and a restored backup. |
| 6. Days 11–13 | Run the acceptance suite, then two full pilot weekdays. | Record 14 checks, publish at least 13 within five minutes and resolve all failures. Verify every pilot URL and timestamp. |

**Editorial gate.** Review 20 stories with at least 18 on topic. Require zero duplicates, expired cards and unsupported claims in that sample. Verify failed checks do not erase usable data. Hold launch until failed checks are fixed and rerun.

**Verified during planning.** A temporary loopback HTTP check, an on-disk SQLite write/read, npm registry access and the source probes in section 3 succeeded where noted. The design’s eight offline checks passed on the installed Node 22.19.0. The machine-readable API passed validation against the [OpenAPI 3.0 schema](https://spec.openapis.org/oas/3.0/schema/2024-10-18). The tests exercise design fixtures, not an implemented scheduler.

**Remaining decisions before launch.** Confirm permitted source use, the hosted or laptop-only operating model, any monthly spending limit and who holds the reader credential. The selected Node 26 build, application packages, actual scheduled execution, hosted authentication and recovery targets still require an implementation pilot.
