#!/usr/bin/env python3
"""Print listings ordered for the nightly refresh.

Sort key is next_check when present, otherwise last_checked. Between-seasons
listings with a due or missing next_check appear first so they get rechecked
before listings that were verified more recently.
"""
import json
import os
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(R, "tools"))
import offering_state as offering

D = json.load(open(f"{R}/data.json"))
C = D["camps"]
today = offering.today_iso()


def sort_key(c):
    due = c.get("next_check") or c.get("last_checked") or ""
    between = 0 if offering.between_seasons(c, today) else 1
    return (due, between, c.get("name") or "")


def main():
    rows = sorted(C, key=sort_key)
    print(f"recheck queue as of {today}: {len(rows)} listings")
    print("due\tslug\tbetween_seasons\tlast_checked\tnext_check\tname")
    for c in rows:
        due = c.get("next_check") or c.get("last_checked") or ""
        flag = "yes" if offering.between_seasons(c, today) else "no"
        print(
            f"{due}\t{c.get('slug') or ''}\t{flag}\t{c.get('last_checked') or ''}\t"
            f"{c.get('next_check') or ''}\t{c.get('name') or ''}"
        )


if __name__ == "__main__":
    main()
