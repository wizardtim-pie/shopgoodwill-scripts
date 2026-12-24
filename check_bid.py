#!/usr/bin/env python3
"""Print current prices and end times for auctions. Read-only: no login, no bids."""

import argparse
import json
import sys
import time
from datetime import datetime, timezone

from shopgoodwill import Shopgoodwill

MAX_ITEMS = 60


def summarize(item, sgw, now):
    """Pick out the few public fields a bid reminder needs."""
    end = sgw.convert_timestamp_to_datetime(item["endTime"])
    return {
        "item_id": item.get("itemId"),
        "title": item.get("title"),
        "current_price": item.get("currentPrice"),
        "minimum_bid": item.get("minimumBid"),
        "bids": item.get("numberOfBids"),
        "ends_at_utc": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "minutes_left": round((end - now).total_seconds() / 60, 1),
    }


def fetch(sgw, item_id):
    """Get one item, retrying a couple of times on a hiccup."""
    for attempt in range(3):
        try:
            return sgw.get_item_info(item_id)
        except Exception:
            if attempt == 2:
                raise
            time.sleep(4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("item_ids", help="one item number, or several with commas")
    args = ap.parse_args()
    ids = [
        int(x) for x in dict.fromkeys(args.item_ids.replace(" ", "").split(",")) if x
    ]
    if not 1 <= len(ids) <= MAX_ITEMS:
        ap.error(f"give 1 to {MAX_ITEMS} item numbers")
    sgw = Shopgoodwill()

    prices, failed = {}, []
    for n, item_id in enumerate(ids):
        if n:
            time.sleep(0.5)
        try:
            info = summarize(fetch(sgw, item_id), sgw, datetime.now(timezone.utc))
        except Exception as e:
            if len(ids) == 1:
                raise
            print(f"BID_CHECK_FAILED {item_id} {type(e).__name__}")
            failed.append(str(item_id))
            continue
        print("BID_CHECK " + json.dumps(info))
        end = datetime.strptime(info["ends_at_utc"], "%Y-%m-%dT%H:%M:%SZ")
        end_ms = int(end.replace(tzinfo=timezone.utc).timestamp() * 1000)
        prices[str(item_id)] = [info["current_price"], info["minimum_bid"], end_ms]

    # One compact line, so a whole batch can be copied to the board at once.
    print(
        "PRICES " + json.dumps({"p": prices, "failed": failed}, separators=(",", ":"))
    )
    if not prices:
        sys.exit(1)


if __name__ == "__main__":
    main()
