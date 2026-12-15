# Parent alert signup pipeline

## Resend resources (atlantakidscamps.com)
- Domain ID: `a7a2254a-d395-4404-b972-c5e92de07c08` (sending + receiving verified)
- Segment: `Atlanta Kids Camps parent alerts` / `e38b3e6f-a6e3-4fea-b39c-b9e70ea1b6bc`
- Inbox: `signup@atlantakidscamps.com` / `48975f7c-ffdf-48a0-8377-418587166db7`
- From for alerts: `Atlanta Kids Camps Alerts <alerts@atlantakidscamps.com>`
- Contact properties: `preferred_area`, `watched_camp`, `preferred_seasons`, `preferred_activities`
- Topics:
  - Camp registration alerts `57c56578-806b-4b34-9332-5251097c7e82` (default opt_in)
  - STEM / LEGO / coding `cc3e88f5-f25f-4ba1-9b37-dfdfeed406d9`
  - Sports and outdoors `541b94a0-f965-4e95-b71a-7fe8b6f1c566`
  - Arts and theatre `246f8b40-6bd7-4870-9375-6f0b7433fc2e`
  - Day camps `26a4e3c5-2e7a-4a0a-bd73-16a0540da7a0`
  - Free library and community `8eec2573-a1ae-4ba6-911b-ef093f96e767`
  - School-break camps `fe6c1592-a52e-4116-8718-3c79f9cb5299`

## Public form path (no new paid account)
Static site POSTs JSON to FormSubmit AJAX → FormSubmit emails `signup@atlantakidscamps.com` →
agent (camp sign-up scanner routine) reads the Resend inbox and upserts a Resend contact.

FormSubmit requires a one-time confirmation click on the first submission (activation email lands in the signup inbox).
After confirm, FormSubmit may provide a random alias URL — put that alias in `config.js` `signupEndpoint` so the address is not in page source.

## Processor steps (routine / agent)
1. `list-inbox-threads` on signup inbox (folder inbox, unread).
2. For each new FormSubmit / preference message, `get-inbox-thread-email` and parse EMAIL, CAMP, ACTIVITY, ACTIVITIES, SEASON, AREA, UNSUBSCRIBE, INTENT.
3. `create-contact` (or update) with:
   - segmentIds: `[e38b3e6f-a6e3-4fea-b39c-b9e70ea1b6bc]`
   - properties: preferred_area, watched_camp, preferred_seasons, preferred_activities
   - topics: always opt_in general alerts; opt_in matching category topics from ACTIVITIES; opt_out the rest
   - if UNSUBSCRIBE=yes → update contact `unsubscribed: true`
4. Mark thread read / label processed.
5. Parent alert *sends* still go to Bri for approval until she grants standing send permission.
6. Every outbound alert must include Resend `{{{RESEND_UNSUBSCRIBE_URL}}}` (broadcasts) or a List-Unsubscribe header + link to https://atlantakidscamps.com/preferences/

## Why FormSubmit
Resend has no public browser signup endpoint (no CORS; API key must stay server-side). No Cloudflare/Netlify/Vercel account exists on this box. FormSubmit needs no account and no card.

## Status notes (2026-11-05)
- FormSubmit.co returned HTTP 522 from this box during setup (service outage). Site form falls back to `mailto:signup@atlantakidscamps.com` when the relay fails.
- Optional upgrade: deploy `tools/signup-worker.js` on Cloudflare Workers (free) with a Resend API key secret, then point `signupEndpoint` at the worker. Needs Bri to create a free Cloudflare account + Resend API key (no card required for CF free tier).

## Cloudflare Worker (live 2026-11-05)
- Script: `atlanta-kids-camps-signup`
- URL: `https://atlanta-kids-camps-signup.atlantakidscamps.workers.dev`
- Secret: `RESEND_API_KEY` (Resend key name `atlanta-kids-camps-signup-worker`; value never committed)
- CORS: `https://atlantakidscamps.com` and `https://www.atlantakidscamps.com`
- Site `config.js` `signupEndpoint` points here with `signupMode: "ajax"`

## Welcome email (added 2026-11-13)
- Sent by the Worker itself right after a successful signup, from `Atlanta Kids Camps <signup@atlantakidscamps.com>` (reply-to the same inbox), subject "You're on the list: Atlanta Kids Camps alerts".
- Only for a **brand-new** contact (Worker looks the address up first; 404 = new), only for `INTENT=signup` from the site form (browser `Origin` present). Preference updates, unsubscribes and repeat signups never send it. Resend `Idempotency-Key` per address blocks double sends.
- Body (plain HTML + text) lists the parent's choices: watched camp, area, seasons, categories; links to https://atlantakidscamps.com/preferences/ and a signed one-click unsubscribe link.
- Unsubscribe: `GET <worker>/unsubscribe?e=<email>&t=<token>` shows a confirm button; `POST` (button or RFC 8058 one-click from `List-Unsubscribe-Post`) PATCHes the Resend contact to `unsubscribed: true`. Token = HMAC-SHA256(email) keyed by SHA-256 of `RESEND_API_KEY` (no extra secret; bad tokens get 400).
- A failed welcome send never fails the signup; the JSON response carries `welcome: true|false`.
- Redeploy: Cloudflare `PUT /accounts/{id}/workers/scripts/atlanta-kids-camps-signup` (multipart, `main_module: signup-worker.js`, `compatibility_date: 2024-11-05`, `keep_bindings: ["secret_text"]`) so `RESEND_API_KEY` is kept.
- Contacts that signed up before 2026-11-13 never got a welcome; there is no automatic backfill (any catch-up note goes to Bri for approval first).

## Alert path and preference matching (written down 2026-11-13)
1. **Scanner** (scheduled agent routine) rechecks provider pages, commits new official dates to `data.json` and a `scan-YYYY-MM-DD.json` log.
2. **Match** every new/changed date against the segment's contacts (non-unsubscribed). A contact matches a camp when EITHER
   - `watched_camp` equals the camp `name` (by-name match: always alert), OR
   - the camp's category maps to a topic the contact opted into (STEM / LEGO / coding, Sports and outdoors, Arts and theatre, Day camps, Free library and community, School-break camps) **and** the event's season is in `preferred_seasons` (blank = any) **and** the camp's county matches `preferred_area` ("Anywhere" or blank = all; metro-wide providers match every area).
   Interest tag → topic: stem→STEM; sports/tennis/swim/gym/outdoor/nature/horse/farm/survival→Sports and outdoors; art/theatre/dance→Arts and theatre; day→Day camps; library/free→Free library and community; break→School-break camps.
   Area → county: "Cobb (Marietta, Smyrna, Kennesaw, East Cobb)"→cobb; "North Fulton"→north-fulton; metro and day-trip camps match every area; "Atlanta / DeKalb"→atlanta.
3. **Draft** one email per contact (or a broadcast to a filtered segment) listing only that contact's matches, with official source links.
4. **Bri approves** the draft (no standing send permission yet).
5. **Send** from `Atlanta Kids Camps Alerts <alerts@atlantakidscamps.com>` with `{{{RESEND_UNSUBSCRIBE_URL}}}` or List-Unsubscribe + the preferences link.

Planned alerts wired to this rule:
| Event | Date | Camp county / tags | Matches |
|---|---|---|---|
| Josh Powell JPC Outpost (ages 9–12) | registration open now (opened Tue Nov 10, 2026 at noon) | cobb · day, nature | by name, or Day camps / Sports and outdoors + Summer + Cobb/Anywhere |
| Josh Powell Classic | Thu Jan 21, 2027 at noon | cobb · day, nature | same as above |
| Zoo Atlanta Summer Safari Camp | Fri Jan 22, 2027 | atlanta · day, farm, stem | by name, or Day camps / Sports and outdoors / STEM + Summer + Atlanta/DeKalb/Anywhere |

## Parent accounts + My camp calendar (added 2026-11-16)
- Optional and passwordless. Page: `/account/` (`account/account.js`). Same Worker (`atlanta-kids-camps-signup`), new D1 database **`akc-accounts`** (`7271bbde-22aa-4550-afc5-c8ce22c1b6cf`) bound as `DB`; schema in `tools/accounts-schema.sql`.
- Sign-in: `POST /auth/request {email}` emails a one-time link from `signup@` (subject "Your Atlanta Kids Camps sign-in link"). The link is `https://atlantakidscamps.com/account/#login=<token>`; the token is HMAC-signed (key = SHA-256 of `"akc-login-v1:" + RESEND_API_KEY`), expires in 15 minutes and is single-use (hashed nonce in `used_links`). The token is in the URL fragment so it never reaches servers or link scanners. Max 1 link/minute and 5/hour per address (hashed address in `link_requests`, pruned after 24 h); the response never reveals whether an account exists. Every sign-in email has a signed one-click unsubscribe link + List-Unsubscribe headers.
- `POST /auth/verify {token}` creates the account on first use and links an existing alert contact by email (imports its `watched_camp` as a saved camp with alerts on; an unsubscribed contact starts paused). Returns a 30-day session token (stored hashed in `sessions`; kept in the browser's `localStorage.akc_session`).
- Session endpoints (Bearer): `GET /me`, `POST /me/camps {camp, alert_open, alert_remind}` (camp must exist in the live `data.json`, max 100), `POST /me/camps/remove`, `POST /me/planner` (Summer Planner sync, ≤16 KB), `POST /me/alerts {area, activities, seasons}` (updates the Resend contact + topics), `POST /me/pause {paused}` (D1 `paused` + Resend `unsubscribed`), `POST /me/delete` (deletes the Resend contact, then all D1 rows; returns counts), `POST /auth/logout`.
- Calendar feed: `GET /ics/<ics_token>.ics` = saved camps' published 2027 `sessions` + `reg_dates` from the live `data.json`, plus Planner covered and gap weeks. A session is a weekday recurrence (RRULE) at `hours_start`/`hours_end` in America/New_York when both are published, otherwise all-day on those weekdays. Weekends inside a session range are left off. Undated camps are left off (the page lists them as "not announced yet").
- `data.json` field `reg_dates` (list of `{date, label}`) holds announced sign-up dates only; `tools/check_weekdays.py` fails if a date is not in that camp's `registration` text.
- **Preference changes now need proof of control**: `POST /` with `INTENT=preference_update` or `UNSUBSCRIBE=yes` needs `t` (the signed token from any email link, same as unsubscribe) or a signed-in session for the same address, otherwise 401. Emails link to `/preferences/?e=…&t=…`. An anonymous `signup` for an address already on the list returns `{existing:true}` and changes nothing (no re-subscribe, no welcome).
- Unsubscribe links also set `paused = 1` on a matching account.
- **Alert matching (step 2 above) adds:** a contact also matches a camp when its account has that camp in `saved_camps` with `alert_open = 1` (sign-up opens) or `alert_remind = 1` (reminder before the sign-up date), and the account is not `paused` and the Resend contact is not unsubscribed. Sends still go to Bri for approval first.
- Backups: live code before this change is in `/workspace/worker-backup/live-before-accounts-20261116.js` (sha256 4882aa0d…) with its settings JSON.

## Group invites (not launched — see PREVIEW.md)
- Same Worker and D1 database. New tables in `tools/migrations/0001_invites.sql` (`invites`, `invite_rsvps`, `invite_rate`). Apply that migration before deploying this Worker version. The Worker imports `calendar.js`; deploy with Wrangler so the import is bundled (`npx wrangler deploy --config tools/wrangler.toml`). A single-file upload of `signup-worker.js` alone will not start.
- `POST /invites` does not send email. The parent shares `/invite/?id=<id>` themselves. The manage token is returned once and stored only as a SHA-256 hash. RSVPs are a first name, a status (`in` / `maybe` / `out`), and an optional kid count. No email or phone field.
- Invites stop accepting RSVPs 30 days after the camp week ends; the next read deletes the names. Rate limits are per hashed IP. Signing in is optional; a valid session stores `account_id` and account delete clears that link without deleting the invite.
