#!/usr/bin/env python3
"""Print one auction's current price and end time. Read-only: no login, no bids."""

import argparse
import json
import time
from datetime import datetime, timezone

from shopgoodwill import Shopgoodwill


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("item_id", type=int)
    args = ap.parse_args()
    sgw = Shopgoodwill()

    for attempt in range(3):
        try:
            item = sgw.get_item_info(args.item_id)
            break
        except Exception:
            if attempt == 2:
                raise
            time.sleep(4)

    info = summarize(item, sgw, datetime.now(timezone.utc))
    print("BID_CHECK " + json.dumps(info))


if __name__ == "__main__":
    main()
