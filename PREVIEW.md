# Preview: camp-week calendar

This branch adds weekday-and-time calendar buttons on camp pages, and an **Invite friends** link to the separate invite site at `https://akc-invites.atlantakidscamps.workers.dev`. It does not change the signup Worker. Launch is a merge to `main` (GitHub Pages). No D1 migration and no Worker deploy.

## What a parent sees

On each camp page that has published `sessions` still ahead (33 camps today), a parent picks one week and can:

- open **Google Calendar** for that week’s real weekdays and hours (`ctz=America/New_York` and `recur=RRULE:FREQ=DAILY;BYDAY=…;COUNT=…` when hours are published)
- download **Apple / Outlook (.ics)** for the same week
- follow **Invite friends** to `https://akc-invites.atlantakidscamps.workers.dev/new?camp=<listing slug>&week=<YYYY-MM-DD>`

The week in that link updates when the picker changes. If no week is selected, `week` is omitted. Camps with no sessions do not show the widget.

Under the buttons: **We don’t hold spots — register with the camp.**

Days are the weekdays inside the session’s published start and end. Weekends are left out. A Tuesday–Friday holiday week (Josh Powell, June 1–4, 2027) is `BYDAY=TU,WE,TH,FR`. Hours come from `hours_start` / `hours_end` when both are valid `HH:MM` values (18 of those 33 camps). Otherwise the event is all-day and the page says **Hours not posted yet — check with the camp**.

The Summer Planner still points at Invite friends on the camp page. My camp calendar’s on-page calendar and downloaded `.ics` use the same weekday/hour rules. The signup Worker’s private feed is unchanged.

## Launch

Merge this branch to `main`. GitHub Pages publishes the camp pages and `calendar.js`. Nothing else has to be deployed.

## Checks

- `python3 tools/check_weekdays.py` — 0 wrong.
- `python3 tools/check_calendar.py` — 33 camps with sessions, 18 with hours, 188 weeks, 0 problems, including the Invite friends URL (with `week`, and without it when no date is passed). `.ics` files parse with the Python `icalendar` package.

## Still worth a decision

1. Published Saturdays and Sunday starts (a few 4-H, theatre, and film sessions) are omitted. Say if those camps should keep the weekend days the provider listed.
2. Hours are one pair per camp. A note such as “Rookies 9am–noon” does not change the calendar when `hours_start` / `hours_end` are the full camp day.
3. A Monday inside a published range is included. The calendar does not guess that a holiday is closed.
