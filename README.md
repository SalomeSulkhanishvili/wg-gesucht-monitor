# WG-Gesucht Apartment Search Bot

This repository contains a monitor script that automatically checks WG-Gesucht search pages and sends Telegram notifications when new listings appear.

## What it does

- Reads one or more WG-Gesucht search URLs from `wg_monitor_config.json`
- Tracks already-seen listing IDs in `seen_listings.json`
- Sends a Telegram message for each newly found listing
- Avoids duplicate notifications by preserving state between runs

## Configuration

All runtime details belong in `wg_monitor_config.json`, which is gitignored and never committed:

- `telegram_bot_token`: your bot token
- `telegram_chat_id`: your chat ID or group ID
- `search_urls`: a list of WG-Gesucht URLs to monitor

Use `wg_monitor_config.example.json` as the template. Copy it to `wg_monitor_config.json` (the `.example` suffix must be removed — the script only reads `wg_monitor_config.json`) and fill in your real token, chat id, and search URLs:

```bash
cp wg_monitor_config.example.json wg_monitor_config.json
```

## Setup

1. `pip install requests beautifulsoup4 --break-system-packages`
2. Fill in `wg_monitor_config.json` (see Configuration above).
3. Test manually: `python3 wg_monitor.py`
4. Add to crontab (`crontab -e`):
   ```
   */3 * * * * /usr/bin/python3 /path/to/wg_monitor.py >> /path/to/wg_monitor.log 2>&1
   ```
   The `3` in `*/3 * * * *` is the interval in minutes — this example runs every 3 minutes. Each run is a single check, not a long-running loop, so change the `3` to whatever interval you want (e.g. `*/5` for every 5 minutes, `*/10` for every 10). Avoid going much below every 2 minutes so you don't hammer WG-Gesucht's site.

## How to get a search URL

Go to wg-gesucht.de, set up your search filters (city, price, room type, etc.) as normal, run the search, then copy the URL from your browser's address bar into `wg_monitor_config.json`.

## Usage

Run the monitor manually or with cron:

```bash
python3 wg_monitor.py
```

On first run, existing listings are recorded as baseline and only new listings are notified on future runs.

## Git ignore

- `seen_listings.json` is ignored so local state is not committed
- `wg_monitor_config.json` is ignored so credentials stay private

## Notes

- WG-Gesucht has no official API; this parses their HTML, which can change/break without notice, and is against their Terms of Service. Use at your own risk, keep the polling interval reasonable (don't hammer the site), and expect to need occasional maintenance if their markup changes.
