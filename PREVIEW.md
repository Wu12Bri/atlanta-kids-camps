# Preview: camp calendar picks and Invite friends

Branch `group-invites` is rebased on `origin/main` (`0158aaf`, including the Dec 17 recheck and the split `.github/workflows/pages.yml`). The signup Worker is **not** deployed. `main` is not updated.

## What a parent sees

**Add to your calendar** is on every camp card (home directory, `/cobb/`, `/classes/`, town and search pages, and camp detail pages). It opens **Pick a date**:

- Published 2027 weeks are one-tap options when `sessions` exist.
- **Make custom** is always there (start date, optional end date, optional note), including when 2027 dates are not posted.

If they are already signed in, the week or custom date is saved on their account. If not, the dialog asks: “Enter your email to save this to your camp calendar — no password needed.” The pick is stored in `localStorage` (`akc_pending_calendar`) and saved after they open the magic-link on this device. The line **We don’t hold spots — register directly with the camp** stays in the dialog.

Camp detail pages still have the weekday Google Calendar link and Apple/Outlook `.ics` download (Eastern time, `RRULE` on the published weekdays, all-day with “Hours not posted yet — check with the camp” when hours are missing).

**My camp calendar** lists saved weeks and custom dates, keeps the `.ics` download and the private feed, and has **Invite friends**. That picker uses a saved item or **Make custom** (camp, birthday party, playdate, or event) and opens Fair Play’s invite site. Nothing on this site emails invitees.

The handoff base is one constant, `INVITE_BASE_URL`, currently `https://akc-invites.atlantakidscamps.workers.dev`:

- saved camp week: `/new?camp=<slug>&week=<YYYY-MM-DD>`
- custom: `/new?type=<camp|party|playdate|event>&title=<...>&date=<...>`

Change `INVITE_BASE_URL` in `account/account.js` when Fair Play confirms the `atlantakidscamps.com` path.

## Worker (not deployed)

`tools/signup-worker.js` adds `POST /me/calendar` and `POST /me/calendar/remove`. Items are `camp`, `event`, or `party`. A published week must match `data.json`. Custom dates do not. `GET /me` and the private `.ics` feed include the items. Existing `saved_camps` rows are unchanged; saving a published week also keeps that camp on the account.

Migration (do not apply to production until you choose to launch the Worker):

`tools/migrations/0001_calendar_items.sql`

```bash
npx wrangler d1 migrations apply akc-accounts --remote --config tools/wrangler.toml
npx wrangler deploy --config tools/wrangler.toml
```

Apply the migration before the deploy. Until then, the new buttons call the live Worker and get an error, because that table is not in production yet. Merging to `main` publishes the pages only.

## Checks

- `python3 tools/check_weekdays.py` — 0 wrong (40 registration dates, 67 weekday labels).
- `python3 tools/check_calendar.py` — 34 camps with sessions, 20 with hours, 192 weeks, 0 problems.
- Local Worker only (not deployed): saved a published School of Rock week and a custom party, rejected a date that is not a published week, and saw both items on the `.ics` feed. No sign-in email was sent.
