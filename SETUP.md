# ShopGoodwill ending-soon daily digest — setup

A once-a-day email of listings that match your saved searches **and** end within
the next ~26 hours. Runs free on GitHub Actions, no server, no ShopGoodwill login.

Built on top of [scottmconway/shopgoodwill-scripts](https://github.com/scottmconway/shopgoodwill-scripts):
this reuses that repo's `shopgoodwill.py` client and its `config.json` format.

## One-time setup

1. **Fork** scottmconway/shopgoodwill-scripts to your own GitHub account.
2. Add these files to your fork:
   - `ending_soon_digest.py` (repo root)
   - `.github/workflows/digest-daily.yml` (once-a-day planning email, ~26h window)
   - `.github/workflows/digest-endingsoon.yml` (intraday heads-up, ~4h window)
   - `config.json` (repo root — start from `config.example.json`)

   The two workflows share the same script and searches; they differ only in
   schedule, window, tier label, and seen-file — so each keeps its own memory
   of what it already sent and neither mutes the other.
3. **Build your searches.** For each thing you want to watch:
   - Go to https://shopgoodwill.com/search/advancedsearch and set up the search.
   - Open your browser's Network console, click Search, and find the POST to
     `/api/Search/ItemListing`. Copy its JSON request body.
   - Paste it into `config.json` under `saved_queries` with a friendly name.
   - (Optional) add a `max_price_by_query` cap for that name.
4. **Email secrets.** In your fork: Settings → Secrets and variables → Actions →
   New repository secret. Add:
   - `SMTP_USER` — your Gmail address
   - `SMTP_PASS` — a Gmail **App Password** (Google Account → Security →
     2-Step Verification → App passwords; this is NOT your normal password)
   - `EMAIL_TO` — where to send (can be the same Gmail address)
5. **Test it now.** Actions tab → the workflow → "Run workflow" (manual trigger).
   Check your inbox. To preview without sending, run locally:
   `python ending_soon_digest.py --dry-run`

## Verify the field names once (30 seconds)

The wrapper reads each listing's end time and price by field name. These are
stable but unofficial, so confirm them against a live response:

```
python ending_soon_digest.py --debug
```

It prints one real listing's fields. Check that `endTime` and one of the price
keys (`currentPrice`, `minBidAmount`, `discountedBuyNowPrice`, `buyNowPrice`)
appear. If the end-time key is named differently, update `END_TIME_FIELD` at the
top of `ending_soon_digest.py`.

## The two tiers

- **Daily digest** — once a day, everything matching that ends within ~26h.
  This is for planning: skim it with coffee, decide what's worth chasing.
- **Ending-soon alert** — every ~3h during waking hours, only matches ending
  within ~4h. This is your cue to open the app and set a max bid before close.

You bid manually. ShopGoodwill uses max/proxy bidding, so once you enter the
most you'll pay, it bids for you up to that — you don't have to watch the clock.
Tradeoff you're accepting: an item ending overnight (between the last evening
alert and morning) won't get a fresh ping, and a true last-second bidder can
still edge you out. For personal thrifting that's usually fine.

## Tuning

- **Window:** change `--window-hours 26` in `digest.yml`. 24 = tighter, 26 gives
  a small overlap so nothing slips between daily runs (the seen-list de-dupes it).
- **Send time:** the `cron: "0 12 * * *"` line is UTC. 12:00 UTC ≈ 8 AM Atlanta in
  summer, 7 AM in winter.
- **Twice a day:** add a second cron line if a once-daily email risks missing
  short-fuse items you'd actually bid on.

## Notes / limits

- Personal use only. Keep it to once or twice a day — it's a nonprofit's server,
  and low, polite volume is the whole point.
- This is an **unofficial** API. It can change without notice; the `--debug`
  step is your fast way to spot a field rename. Build expects occasional breakage.
- Handling/shipping isn't included in the price shown. The client has a
  `get_item_shipping_estimate(item_id, zip)` method if you later want true
  landed cost — it's an extra call per item, so add it only for a short list.
- Winning, not just spotting: pair with the repo's `bid_sniper` to auto-bid at
  the last minute, so the email is awareness and the bid fires on its own.
