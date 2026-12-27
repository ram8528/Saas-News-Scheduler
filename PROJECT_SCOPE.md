# Live News Scheduler — Project scope

Give one reader a web dashboard that answers three questions every two hours on weekdays. What changed in SaaS and software? When was it published? Where can I read the original?

## Delivery and freshness

| Requirement | Dashboard behavior |
| --- | --- |
| **Delivery** | Update the web dashboard automatically, even when the browser is closed. Refresh open pages when a new batch is ready. |
| **Weekdays** | Monday through Friday, India Standard Time (Asia/Kolkata). Run at 8 AM, 10 AM, noon, 2 PM, 4 PM, 6 PM and 8 PM. That gives 7 checks per weekday and 35 per week. |
| **Freshness** | Show only articles published less than 24 hours ago. Apply the limit when collecting and displaying articles. Remove expired items even while a page stays open. |
| **After hours** | Keep the dashboard readable between runs. After Friday at 8 PM, the next check is Monday at 8 AM. It can include Sunday stories published after 8 AM IST. Older weekend news expires before that check. |

## News coverage

| Topic | Include |
| --- | --- |
| **SaaS and business** | Product launches, plan or price changes, funding, acquisitions and enterprise adoption in India and worldwide. |
| **Software and AI** | Developer tools, AI applications, cloud platforms, open-source releases and AMD software or driver updates. |
| **Service incidents** | Significant outages and recoveries with an official incident URL, affected service, region when known and current status. |

## Scope boundaries

**Proposed first release.** One private dashboard with English-language coverage. Test free feeds and permitted APIs from sources such as Inc42, GitHub Releases and Mistral AI Status. Coverage depends on the sources that pass review.

**Excluded content.** Skip generic hardware news, stock tips, reposts and ads.

**Later options.** Email or messaging alerts, saved searches, multiple users, longer archives, weekend runs and paid news feeds.

## Dashboard layout

Illustrative Monday view using a real incident update. Each headline and “Open original” link opens the publisher’s page in a new tab. “Copy URL” copies the same direct link.

| Screen order | What the reader sees |
| --- | --- |
| **1. Status bar** | SaaS & Software News<br>Last check Mon 28 Dec, 8 AM IST. Next check 10 AM IST.<br>Show the count of sources checked and any failures. |
| **2. Feed views** | New this run (default)      Last 24 hours<br>Show the count in each view. Order by publication time, newest first. |
| **3. Filters** | Search headlines and summaries. Filter by topic or publisher. Offer a single action to clear filters. |
| **4. Story card** | Mistral resolves a workflow deployment issue<br>Mistral AI, service incident, resolved<br>27 Dec 2026, 9:31 AM IST<br>New managed deployments could not start. Existing deployments continued running.<br>[Open original](https://status.mistral.ai/incidents/36fc1095-8a41-451f-8c84-c7712612414f)      Copy URL |
| **5. More stories** | Show ten stories at a time. Load more without losing the current filters. On mobile, stack controls above one column of cards. |

## What enters the feed

| Situation | Selection rule |
| --- | --- |
| **New and late stories** | Scan the last 24 hours on every run. Start with all eligible stories. Later batches show previously unseen stories and substantive updates, including items that appeared late in a feed. |
| **Repeated coverage** | Keep one story for the same event across outlets. Prefer a primary source. Treat a confirmed change such as a service recovery as an update to that story. A corrected typo never resets the clock. |
| **Publication evidence** | Require a working direct URL and a verifiable publication time with a time zone. Label forecasts, vendor announcements and incident updates. For incidents, use the latest substantive update time and display it in IST. |
| **Quiet or failed run** | If nothing qualifies, display “No new articles” and the next check. If some sources fail, identify them. If all fail, retain unexpired articles, flag the failed check and show the last successful refresh. |

## Work plan for discovery and news collection

Estimate for one full-stack developer with part-time product review. Allow 13 working days, including a two-day pilot, assuming source access and hosting are available. Each phase builds on the previous one.

### Phase 1. Confirm scope and sources

Day 1, led by the product manager.

**1.1  Define coverage**

- [ ] Choose examples to include in each topic.
- [ ] List exclusions and label borderline examples.

**1.2  Check sources**

- [ ] Test feeds from publishers, release pages and status sites.
- [ ] Record access rules, time zones, limits and fallback sources.

**1.3  Review layout**

- [ ] Walk through a first visit and a repeat visit.
- [ ] Confirm private access, hosting and the cost limit.

**Completion check.** The reader can review a sample digest and the team has a tested source list for all three topics.

### Phase 2. Collect and store articles

Days 2–3, led by the backend developer.

**2.1  Connect feeds**

- [ ] Read approved RSS feeds, APIs and status updates.
- [ ] Set timeouts and retry temporary failures within source limits.

**2.2  Normalize records**

- [ ] Save title, source, article URL, category and summary.
- [ ] Keep publication time in UTC, first seen time and source ID.

**2.3  Keep run history**

- [ ] Save one run record with per-source counts and errors.
- [ ] Link each selected story to its batch and original source.

**Completion check.** A test run collects all three topics and preserves the source URL and timestamp after a restart.

### Phase 3. Select fresh, distinct news

Days 4–5, led by the backend developer.

**3.1  Validate entries**

- [ ] Check topic fit, direct links and original publication times.
- [ ] Reject future, missing, ambiguous and expired dates.

**3.2  Group stories**

- [ ] Remove tracking parameters and match identical URLs.
- [ ] Compare company, event and version across publishers.

**3.3  Prepare cards**

- [ ] Summarize the primary report in one factual sentence.
- [ ] Tag new developments and save a reason for each exclusion.

**Completion check.** A replay produces no duplicate cards. A late article appears once. Two versions of a product remain distinct.

## Work plan for the dashboard and launch

The dashboard can use sample data while collection is being tested. Connect the live feed before the scheduling tests and run the pilot only after those tests pass.

### Phase 4. Build the web dashboard

Days 6–8, led by the web developer.

**4.1  Serve the feed**

- [ ] Return latest additions and all unexpired stories.
- [ ] Expose run health and enforce single-reader access.

**4.2  Build the layout**

- [ ] Add status, filters, counts, cards and pagination.
- [ ] Support keyboard navigation and mobile screens.

**4.3  Connect actions**

- [ ] Open the source in a new tab and copy its direct URL.
- [ ] Handle empty results, expiry and partial or failed checks.

**Completion check.** A reader can find a story, open the original and copy its URL from a phone or a desktop browser.

### Phase 5. Schedule and recover runs

Days 9–10, led by the backend developer.

**5.1  Set the clock**

- [ ] Run on the server at the seven weekday times in IST.
- [ ] Calculate the next check across evenings and weekends.

**5.2  Prevent repeats**

- [ ] Assign a unique slot ID and block overlapping jobs.
- [ ] Retry failed reads twice with a delay and reuse the slot ID.

**5.3  Publish safely**

- [ ] Publish available results together and refresh open tabs.
- [ ] Log failures and recover missed, unexpired stories next run.

**Completion check.** A simulated week produces 35 scheduled slots with the browser closed. Replaying a slot never doubles a batch.

### Phase 6. Test, pilot and launch

Days 11–13, led by the developer and product manager.

**6.1  Test edge cases**

- [ ] Run the acceptance tests against controlled examples.
- [ ] Verify filters, source quality and mobile access with the reader.

**6.2  Pilot privately**

- [ ] Deploy to a private host and run for two full weekdays.
- [ ] Review 14 scheduled checks and investigate each failure.

**6.3  Hand over**

- [ ] Document source changes, retries, backups and rollback.
- [ ] Review pilot results and record a launch or hold decision.

**Completion check.** The pilot meets the release criteria and the operator can restore the last working version.

## Acceptance tests and launch decision

Run these checks before the pilot. Use a controlled clock so the team can test a full week, late arrivals and expiry in minutes. All times below are IST.

| Test | Scenario | Expected result |
| --- | --- | --- |
| **Schedule** | Simulate a week, including Friday at 8 PM. | Exactly 35 checks. Monday at 8 AM follows Friday at 8 PM. No weekend runs. |
| **Age boundary** | At 10 AM, test yesterday at 10 AM and 10:01 AM. | Only the 10:01 AM story qualifies. It disappears one minute later, even on an open tab. |
| **Late discovery** | At noon, find a 9 AM article absent from the 10 AM feed. | It appears in the noon batch once and remains in the 24-hour view until it expires. |
| **Story identity** | Replay a tracked URL, a syndicated article and a new version. | The first two share one card. The new version gets its own card. |
| **Incident update** | Replay an outage, a spelling correction and a confirmed recovery. | Only recovery returns the incident to the new view, with an update label and time. |
| **Source quality** | Supply a broken link, an undated post and a valid article. | Only the valid article appears. Open and Copy URL both lead to its publisher. |
| **Run health** | Simulate no results, one failed feed and all feeds failing. | The reader can distinguish all three states. A failed check cannot erase valid stories. |
| **Access and retry** | Visit without access, then restart an interrupted job. | Private content stays protected. One scheduled slot produces at most one published batch. |

## Release criteria

**Pilot targets.** Account for all 14 checks. Publish at least 13 within five minutes of their scheduled time. Resolve every failure before launch. Check all pilot links and timestamps for validity.

**Editorial review.** Review 20 sample stories, using test examples if news is sparse. At least 18 must fit the chosen topics. Allow zero expired cards, duplicate events or unsupported claims in the sample.

**Operations.** Deliver the private dashboard, source list, schedule settings, test report and recovery guide. If a release check fails, hold launch, fix the issue and repeat the affected tests.
