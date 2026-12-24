#!/usr/bin/env python3
"""
ending_soon_digest.py

Emails you a once-a-day digest of ShopGoodwill listings that match your saved
advanced searches AND are ending within the next N hours (default 26).

Built on top of scottmconway/shopgoodwill-scripts: it reuses that repo's
`Shopgoodwill` client (shopgoodwill.py) for querying + timestamp parsing, and
reuses its config.json `saved_queries` section for your searches. Drop this
file into the root of a clone/fork of that repo.

No ShopGoodwill login is required for this script -- public item search works
unauthenticated. (Bidding is a separate concern; see the repo's bid_sniper.)

Confirm ONE thing before trusting the output: the field names below. Run
    python ending_soon_digest.py --debug
once; it prints the keys of a real listing so you can verify END_TIME_FIELD
and the price candidates match what the API actually returns today.
"""

import argparse
import json
import os
import re
import smtplib
import sys
import traceback
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from html import escape

from shopgoodwill import Shopgoodwill

# --- Field names in a search-result item. Verify with --debug. ---------------
ITEM_ID_FIELD = "itemId"
TITLE_FIELD = "title"
END_TIME_FIELD = "endTime"          # timestamp string, parsed via the client
# First present + non-null price key wins:
PRICE_FIELD_CANDIDATES = ["currentPrice", "minBidAmount",
                          "discountedBuyNowPrice", "buyNowPrice"]
BIDS_FIELD = "numberOfBids"         # optional; shown if present

ITEM_URL = "https://shopgoodwill.com/item/{item_id}"


def load_config(path):
    with open(path) as fh:
        return json.load(fh)


def get_price(item):
    for key in PRICE_FIELD_CANDIDATES:
        val = item.get(key)
        if val not in (None, ""):
            try:
                return float(val)
            except (TypeError, ValueError):
                return None
    return None


def humanize_delta(delta):
    total_min = int(delta.total_seconds() // 60)
    hours, minutes = divmod(max(total_min, 0), 60)
    return f"{hours}h {minutes:02d}m"


def prune_seen(seen, now):
    """Drop items whose auction end time is already in the past."""
    kept = {}
    for item_id, end_iso in seen.items():
        try:
            if datetime.fromisoformat(end_iso) > now:
                kept[item_id] = end_iso
        except ValueError:
            pass
    return kept


def collect_matches(sgw, saved_queries, now, cutoff, max_price_by_query,
                    stop_at_cutoff=False, max_pages=None, skip_title=None,
                    keep_title=None):
    """Return list of match dicts across all queries, filtered by end window."""
    matches = []
    found = set()

    def past_cutoff(item):
        """Searches are sorted ending-soonest, so later pages end later still."""
        try:
            return sgw.convert_timestamp_to_datetime(
                item[END_TIME_FIELD]) > cutoff
        except Exception:
            return False

    for name, query in saved_queries.items():
        try:
            results = sgw.get_query_results(
                query,
                stop_when=past_cutoff if stop_at_cutoff else None,
                max_pages=max_pages)
        except Exception as exc:  # one bad query shouldn't kill the run
            print(f"[warn] query '{name}' failed: {exc}", file=sys.stderr)
            continue

        cap = max_price_by_query.get(name)
        for item in results:
            raw_end = item.get(END_TIME_FIELD)
            if not raw_end:
                continue
            try:
                end_dt = sgw.convert_timestamp_to_datetime(raw_end)
            except Exception:
                continue

            if not (now < end_dt <= cutoff):
                continue

            price = get_price(item)
            if cap is not None and price is not None and price > cap:
                continue

            title = str(item.get(TITLE_FIELD) or "")
            if (skip_title and re.search(skip_title, title, re.I)
                    and not (keep_title
                             and re.search(keep_title, title, re.I))):
                continue

            # the same auction can match more than one search
            if item.get(ITEM_ID_FIELD) in found:
                continue
            found.add(item.get(ITEM_ID_FIELD))

            matches.append({
                "query": name,
                "item_id": item.get(ITEM_ID_FIELD),
                "title": item.get(TITLE_FIELD, "(untitled)"),
                "price": price,
                "bids": item.get(BIDS_FIELD),
                "end_dt": end_dt,
            })
    matches.sort(key=lambda m: m["end_dt"])
    return matches


def build_email_html(matches, now, label, show_utc=False):
    rows = []
    for m in matches:
        url = ITEM_URL.format(item_id=m["item_id"])
        price = f"${m['price']:.2f}" if m["price"] is not None else "—"
        bids = f" · {m['bids']} bid(s)" if m.get("bids") is not None else ""
        left = humanize_delta(m["end_dt"] - now)
        end_local = m["end_dt"].astimezone().strftime("%a %-I:%M %p")
        utc = (m["end_dt"].astimezone(timezone.utc)
               .strftime(" · ends at %Y-%m-%dT%H:%MZ") if show_utc else "")
        rows.append(
            f"<li style='margin:0 0 12px'>"
            f"<a href='{escape(url)}'>{escape(str(m['title']))}</a><br>"
            f"<span style='color:#555;font-size:13px'>"
            f"{price}{bids} · ends in {left} (≈{end_local}){utc} · "
            f"<em>{escape(m['query'])}</em></span></li>"
        )
    body = "".join(rows)
    return (
        f"<div style='font-family:system-ui,Arial,sans-serif'>"
        f"<p><strong>{escape(label)}</strong> — {len(matches)} item(s) "
        f"matching your searches:</p>"
        f"<ul style='list-style:none;padding:0'>{body}</ul></div>"
    )


def send_email(html, subject):
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ["SMTP_USER"]
    password = os.environ["SMTP_PASS"]
    to_addr = os.environ.get("EMAIL_TO", user)
    from_addr = os.environ.get("EMAIL_FROM", user)

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.set_content("This digest is best viewed as HTML.")
    msg.add_alternative(html, subtype="html")

    with smtplib.SMTP(host, port) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)


def main():
    ap = argparse.ArgumentParser(description="ShopGoodwill ending-soon digest")
    ap.add_argument("--config", default="./config.json")
    ap.add_argument("--window-hours", type=float, default=26.0,
                    help="include auctions ending within this many hours")
    ap.add_argument("--seen-file", default="./seen_ending_soon.json")
    ap.add_argument("--label", default="Ending soon",
                    help="tier label shown in the subject/intro "
                         "(e.g. 'Daily digest' vs 'Ending soon')")
    ap.add_argument("--stop-at-cutoff", action="store_true",
                    help="stop paging once listings end after the window; "
                         "needs searches sorted ending-soonest")
    ap.add_argument("--max-pages", type=int, default=None,
                    help="hard limit on result pages requested per search")
    ap.add_argument("--show-utc", action="store_true",
                    help="add each auction's exact UTC end time to the email")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the digest instead of emailing")
    ap.add_argument("--debug", action="store_true",
                    help="dump the keys of one real listing and exit")
    args = ap.parse_args()

    config = load_config(args.config)
    saved_queries = config.get("saved_queries", {})
    if not saved_queries:
        print("[error] no saved_queries in config", file=sys.stderr)
        sys.exit(1)

    auth_info = config.get("auth_info") or None
    sgw = Shopgoodwill(auth_info)

    if args.debug:
        first = next(iter(saved_queries.values()))
        results = sgw.get_query_results(first)
        if not results:
            print("Query returned no items; try a broader search.")
        else:
            print(json.dumps(results[0], indent=2, default=str))
        return

    # per-query price caps, if you add "max_price_by_query" to config.json
    max_price_by_query = config.get("max_price_by_query", {})

    now = datetime.now(timezone.utc)
    cutoff = now + timedelta(hours=args.window_hours)

    matches = collect_matches(sgw, saved_queries, now, cutoff,
                              max_price_by_query,
                              args.stop_at_cutoff, args.max_pages,
                              config.get("skip_title_regex"),
                              config.get("keep_title_regex"))

    # de-dupe against items already emailed on a previous run
    try:
        with open(args.seen_file) as fh:
            seen = json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        seen = {}
    seen = prune_seen(seen, now)

    fresh = [m for m in matches if str(m["item_id"]) not in seen]

    if not fresh:
        print("No new ending-soon matches; nothing to email.")
    else:
        html = build_email_html(fresh, now, args.label, args.show_utc)
        subject = f"ShopGoodwill · {args.label}: {len(fresh)} item(s)"
        if args.dry_run:
            print(subject)
            print(html)
        else:
            send_email(html, subject)
            print(f"Emailed {len(fresh)} item(s).")
        for m in fresh:
            seen[str(m["item_id"])] = m["end_dt"].isoformat()

    with open(args.seen_file, "w") as fh:
        json.dump(seen, fh)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
