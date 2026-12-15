# Preview: camp-week calendar and group invites

This branch is a preview for the owner. It is not on `main`, the Worker is not deployed, and the D1 migration has not been applied to production. Nothing on this branch sends email.

## What you can try

On a camp page that has published `sessions` in `data.json` (33 camps), a parent can pick one camp week and:

- add it to **Google Calendar** (the link uses `ctz=America/New_York` and `recur=RRULE:FREQ=DAILY;BYDAY=…;COUNT=…` when the camp has published hours)
- download an **Apple / Outlook .ics** file for that same week
- tap **Invite friends**, enter a first name or nickname and an optional note, and get a link to share themselves

The days are the weekdays inside that session’s published start and end. Weekends are left out. A holiday week stored as Tuesday–Friday (for example Josh Powell, June 1–4, 2027) becomes `BYDAY=TU,WE,TH,FR`. Hours come from `hours_start` / `hours_end` when both are valid `HH:MM` values (18 of those 33 camps). When they are missing, the week is an all-day event and the page says **Hours not posted yet — check with the camp**.

The invite link is `/invite/?id=<unguessable id>`. Friends see the camp, week, days and times, location, price note, the official camp link, and this line:

> Atlanta Kids Camps doesn’t hold spots — each family registers directly with the camp.

They can say **I’m in** (first name, optional kid count), **Maybe**, or **Can’t make it**, then use the same calendar buttons. The organizer’s private manage link (a separate token, only in the URL hash) lists first names, and can remove an RSVP or close the invite. The site never collects an email or phone number for an RSVP, and it never emails the friends.

Signing in is optional. If a valid My camp calendar session is present, the invite is linked to that account. Deleting the account clears the link and leaves the invite in place.

Invites stop accepting RSVPs 30 days after the camp week ends. The next read deletes the stored names and the note.

The Summer Planner mentions **Invite friends** and, on each matching camp, links to that camp’s week section.

My camp calendar’s `.ics` download and the private Worker feed (`GET /ics/<token>.ics`) use the same weekday recurrence for published sessions, folded to RFC 5545 (CRLF, 75 octets, escaped text, UID, DTSTAMP, `VTIMEZONE:America/New_York` when the event has hours). Sign-up dates and Planner covered/gap weeks stay all-day.

## Try it locally

From the repo root, on this branch:

```bash
npx wrangler d1 execute akc-accounts --local --persist-to /tmp/akc-d1 --config tools/wrangler.toml --file tools/accounts-schema.sql
npx wrangler d1 migrations apply akc-accounts --local --persist-to /tmp/akc-d1 --config tools/wrangler.toml
npx wrangler dev --config tools/wrangler.toml --port 8787 --ip 127.0.0.1 --persist-to /tmp/akc-d1
```

In another terminal:

```bash
python3 -m http.server 8080 --bind 127.0.0.1
```

Open a camp that has sessions, for example `http://127.0.0.1:8080/camps/school-of-rock-east-cobb-music-camps/#week-cal`. In the browser console, once, on that localhost origin:

```js
localStorage.setItem("akc_api_override", "http://127.0.0.1:8787")
```

Reload. Invite links then talk to the local Worker. Production `config.js` is unchanged, so the live site still points at the current Worker.

`tools/check_calendar.py` checks every published session: weekday lists, Google URLs (Python and `calendar.js` must match), and `.ics` files parsed with the Python `icalendar` package (`pip install icalendar`). `tools/check_weekdays.py` is unchanged and should still report 0 wrong.

## How to launch (owner only)

Do these in order. Do not deploy the Worker before the migration, or invite routes will 500.

1. Read the decisions below and the privacy note.
2. Apply the migration to production D1 database `akc-accounts` (binding `DB`):

   ```bash
   npx wrangler d1 migrations apply akc-accounts --remote --config tools/wrangler.toml
   ```

   That runs `tools/migrations/0001_invites.sql` only (`invites`, `invite_rsvps`, `invite_rate`). It does not rebuild the existing account tables.

3. Deploy the Worker with Wrangler so `calendar.js` is bundled with `tools/signup-worker.js`:

   ```bash
   npx wrangler deploy --config tools/wrangler.toml
   ```

   A single-file upload of `signup-worker.js` alone will not start, because the Worker imports `../calendar.js`. The existing `RESEND_API_KEY` secret must stay on the script. Wrangler’s config names the same script, `atlanta-kids-camps-signup`. Confirm the deploy kept the secret and the `DB` binding before relying on sign-in or alerts.

4. Merge this branch into `main` so GitHub Pages publishes the camp pages, `calendar.js`, `/invite/`, and the Planner copy. The static pages call the Worker URL already in `config.js`. No `config.js` change is required for production.

5. Smoke-test one camp week (Google link and `.ics`) and one invite on the live site. Still do not expect the site to email anyone.

## Decisions for the owner

1. **Weekend days inside a published range are omitted.** A few sessions include a Saturday or start on Sunday (Cobb 4-H, some theatre weeks, Camp Flix). The calendar uses Monday–Friday only. Say if overnight or film camps should keep those published weekend days.
2. **Hours are one pair per camp, not per session.** School of Rock’s page says Rookies are half day (9am–noon) while `hours_start`/`hours_end` are 09:00–15:00. Every week uses 9am–3pm. Per-session hours would be a later change, and only where the provider page states them.
3. **Times buried in a dates sentence are not parsed.** If `hours_start`/`hours_end` are empty, the week is all-day even when the prose mentions a clock time. That avoids inventing a structured hour.
4. **Older `hours_year` values are still used**, with the sentence “Hours shown were published for YEAR; confirm YEAR hours with the camp.” No camp that has 2027 sessions currently has an older `hours_year`.
5. **A Monday inside a published range is a camp day.** July 5, 2027 is included when the session dates include it. The calendar does not guess that a holiday Monday is closed unless the session itself starts Tuesday or ends Thursday.
6. **Privacy page is unchanged.** Invites store a first name (organizer and each RSVP), an optional note, an optional kid count, the camp week, and a hashed IP for rate limits, until 30 days after the week. The privacy page should say that before launch.
7. **Localhost is allowed by CORS** (`http://localhost` and `http://127.0.0.1` on any port) so this preview works. It does not allow other origins. Say if that should be removed before the production deploy.
8. **Invites snapshot the camp text at creation.** A later correction in `data.json` does not rewrite an invite that already exists.
9. **Passed weeks are hidden** at page-build time, same idea as the registration-date links that no longer offer a calendar add after the date. Re-run `python3 tools/sync_pages.py` as weeks pass.

## What was checked here

- `python3 tools/check_weekdays.py` — 0 wrong.
- `python3 tools/check_calendar.py` — 33 camps with sessions, 18 with hours, 188 weeks, 0 problems. `.ics` parsed with `icalendar`. Lines are CRLF and at most 75 octets.
- Local Worker (`wrangler dev`) and the static site. Created an invite, opened it, RSVP’d as two friends (I’m in, and Maybe), removed one RSVP, and closed the invite. A name containing `@` is rejected. An invite whose week ended in 2020 returns 410 and the stored names are deleted.
- Downloaded `.ics` for School of Rock, week of June 21, 2027: `DTSTART` 09:00 America/New_York, `DTEND` 15:00, `RRULE:FREQ=DAILY;BYDAY=MO,TU,WE,TH,FR;COUNT=5`.
- Google’s template URL for that week returned HTTP 302. Josh Powell’s June 1–4 week is all-day `BYDAY=TU,WE,TH,FR;COUNT=4` with no `ctz`.
- No production D1 command, no `wrangler deploy`, no email.
