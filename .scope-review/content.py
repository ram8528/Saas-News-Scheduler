title = "Live News Scheduler — Project scope"
goal = ("Give one reader a web dashboard that answers three questions every two hours on weekdays. "
        "What changed in SaaS and software? When was it published? Where can I read the original?")
schedule = [
    ("Delivery", "Update the web dashboard automatically, even when the browser is closed. Refresh open pages when a new batch is ready."),
    ("Weekdays", "Monday through Friday, India Standard Time (Asia/Kolkata). Run at 8 AM, 10 AM, noon, 2 PM, 4 PM, 6 PM and 8 PM. That gives 7 checks per weekday and 35 per week."),
    ("Freshness", "Show only articles published less than 24 hours ago. Apply the limit when collecting and displaying articles. Remove expired items even while a page stays open."),
    ("After hours", "Keep the dashboard readable between runs. After Friday at 8 PM, the next check is Monday at 8 AM. It can include Sunday stories published after 8 AM IST. Older weekend news expires before that check.")
]
topics = [
    ("SaaS and business", "Product launches, plan or price changes, funding, acquisitions and enterprise adoption in India and worldwide."),
    ("Software and AI", "Developer tools, AI applications, cloud platforms, open-source releases and AMD software or driver updates."),
    ("Service incidents", "Significant outages and recoveries with an official incident URL, affected service, region when known and current status.")
]
constraints = [
    ("Proposed first release", "One private dashboard with English-language coverage. Test free feeds and permitted APIs from sources such as Inc42, GitHub Releases and Mistral AI Status. Coverage depends on the sources that pass review."),
    ("Excluded content", "Skip generic hardware news, stock tips, reposts and ads."),
    ("Later options", "Email or messaging alerts, saved searches, multiple users, longer archives, weekend runs and paid news feeds.")
]
ui = [
    ("1. Status bar", "SaaS & Software News\nLast check Mon 28 Dec, 8 AM IST. Next check 10 AM IST.\nShow the count of sources checked and any failures."),
    ("2. Feed views", "New this run (default)      Last 24 hours\nShow the count in each view. Order by publication time, newest first."),
    ("3. Filters", "Search headlines and summaries. Filter by topic or publisher. Offer a single action to clear filters."),
    ("4. Story card", "Mistral resolves a workflow deployment issue\nMistral AI, service incident, resolved\n27 Dec 2026, 9:31 AM IST\nNew managed deployments could not start. Existing deployments continued running.\n[Open original]      Copy URL"),
    ("5. More stories", "Show ten stories at a time. Load more without losing the current filters. On mobile, stack controls above one column of cards.")
]
ui_note = ("Illustrative Monday view using a real incident update. Each headline and “Open original” link opens "
           "the publisher’s page in a new tab. “Copy URL” copies the same direct link.")
url = "https://status.mistral.ai/incidents/36fc1095-8a41-451f-8c84-c7712612414f"
conditions = [
    ("New and late stories", "Scan the last 24 hours on every run. Start with all eligible stories. Later batches show previously unseen stories and substantive updates, including items that appeared late in a feed."),
    ("Repeated coverage", "Keep one story for the same event across outlets. Prefer a primary source. Treat a confirmed change such as a service recovery as an update to that story. A corrected typo never resets the clock."),
    ("Publication evidence", "Require a working direct URL and a verifiable publication time with a time zone. Label forecasts, vendor announcements and incident updates. For incidents, use the latest substantive update time and display it in IST."),
    ("Quiet or failed run", "If nothing qualifies, display “No new articles” and the next check. If some sources fail, identify them. If all fail, retain unexpired articles, flag the failed check and show the last successful refresh.")
]
phases = [
    ("Confirm scope and sources", "Day 1", "Product manager", [
        ("Define coverage", "Choose examples to include in each topic.", "List exclusions and label borderline examples."),
        ("Check sources", "Test feeds from publishers, release pages and status sites.", "Record access rules, time zones, limits and fallback sources."),
        ("Review layout", "Walk through a first visit and a repeat visit.", "Confirm private access, hosting and the cost limit.")
    ], "The reader can review a sample digest and the team has a tested source list for all three topics."),
    ("Collect and store articles", "Days 2–3", "Backend developer", [
        ("Connect feeds", "Read approved RSS feeds, APIs and status updates.", "Set timeouts and retry temporary failures within source limits."),
        ("Normalize records", "Save title, source, article URL, category and summary.", "Keep publication time in UTC, first seen time and source ID."),
        ("Keep run history", "Save one run record with per-source counts and errors.", "Link each selected story to its batch and original source.")
    ], "A test run collects all three topics and preserves the source URL and timestamp after a restart."),
    ("Select fresh, distinct news", "Days 4–5", "Backend developer", [
        ("Validate entries", "Check topic fit, direct links and original publication times.", "Reject future, missing, ambiguous and expired dates."),
        ("Group stories", "Remove tracking parameters and match identical URLs.", "Compare company, event and version across publishers."),
        ("Prepare cards", "Summarize the primary report in one factual sentence.", "Tag new developments and save a reason for each exclusion.")
    ], "A replay produces no duplicate cards. A late article appears once. Two versions of a product remain distinct."),
    ("Build the web dashboard", "Days 6–8", "Web developer", [
        ("Serve the feed", "Return latest additions and all unexpired stories.", "Expose run health and enforce single-reader access."),
        ("Build the layout", "Add status, filters, counts, cards and pagination.", "Support keyboard navigation and mobile screens."),
        ("Connect actions", "Open the source in a new tab and copy its direct URL.", "Handle empty results, expiry and partial or failed checks.")
    ], "A reader can find a story, open the original and copy its URL from a phone or a desktop browser."),
    ("Schedule and recover runs", "Days 9–10", "Backend developer", [
        ("Set the clock", "Run on the server at the seven weekday times in IST.", "Calculate the next check across evenings and weekends."),
        ("Prevent repeats", "Assign a unique slot ID and block overlapping jobs.", "Retry failed reads twice with a delay and reuse the slot ID."),
        ("Publish safely", "Publish available results together and refresh open tabs.", "Log failures and recover missed, unexpired stories next run.")
    ], "A simulated week produces 35 scheduled slots with the browser closed. Replaying a slot never doubles a batch."),
    ("Test, pilot and launch", "Days 11–13", "Developer and product manager", [
        ("Test edge cases", "Run the acceptance tests against controlled examples.", "Verify filters, source quality and mobile access with the reader."),
        ("Pilot privately", "Deploy to a private host and run for two full weekdays.", "Review 14 scheduled checks and investigate each failure."),
        ("Hand over", "Document source changes, retries, backups and rollback.", "Review pilot results and record a launch or hold decision.")
    ], "The pilot meets the release criteria and the operator can restore the last working version.")
]
acceptance = [
    ("Schedule", "Simulate a week, including Friday at 8 PM.", "Exactly 35 checks. Monday at 8 AM follows Friday at 8 PM. No weekend runs."),
    ("Age boundary", "At 10 AM, test yesterday at 10 AM and 10:01 AM.", "Only the 10:01 AM story qualifies. It disappears one minute later, even on an open tab."),
    ("Late discovery", "At noon, find a 9 AM article absent from the 10 AM feed.", "It appears in the noon batch once and remains in the 24-hour view until it expires."),
    ("Story identity", "Replay a tracked URL, a syndicated article and a new version.", "The first two share one card. The new version gets its own card."),
    ("Incident update", "Replay an outage, a spelling correction and a confirmed recovery.", "Only recovery returns the incident to the new view, with an update label and time."),
    ("Source quality", "Supply a broken link, an undated post and a valid article.", "Only the valid article appears. Open and Copy URL both lead to its publisher."),
    ("Run health", "Simulate no results, one failed feed and all feeds failing.", "The reader can distinguish all three states. A failed check cannot erase valid stories."),
    ("Access and retry", "Visit without access, then restart an interrupted job.", "Private content stays protected. One scheduled slot produces at most one published batch.")
]
release = [
    ("Pilot targets", "Account for all 14 checks. Publish at least 13 within five minutes of their scheduled time. Resolve every failure before launch. Check all pilot links and timestamps for validity."),
    ("Editorial review", "Review 20 sample stories, using test examples if news is sparse. At least 18 must fit the chosen topics. Allow zero expired cards, duplicate events or unsupported claims in the sample."),
    ("Operations", "Deliver the private dashboard, source list, schedule settings, test report and recovery guide. If a release check fails, hold launch, fix the issue and repeat the affected tests.")
]
