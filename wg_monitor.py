#!/usr/bin/env python3
"""WG-Gesucht new-listing monitor. See README.md for setup and usage."""

import json
import os
import re
import sys
import requests
from bs4 import BeautifulSoup

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "wg_monitor_config.json")
STATE_FILE = os.path.join(SCRIPT_DIR, "seen_listings.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
}


def load_config():
    if not os.path.exists(CONFIG_FILE):
        print(f"ERROR: {CONFIG_FILE} not found. See README.md for the expected format.")
        sys.exit(1)

    with open(CONFIG_FILE, "r") as f:
        config = json.load(f)

    token = config.get("telegram_bot_token", "")
    chat_id = config.get("telegram_chat_id", "")
    search_urls = config.get("search_urls", [])

    if "YOUR_" in token or "YOUR_" in chat_id or not search_urls:
        print(f"ERROR: please fill in telegram_bot_token, telegram_chat_id and search_urls in {CONFIG_FILE}.")
        sys.exit(1)

    return token, chat_id, search_urls


def load_seen_ids():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return set(json.load(f))
    return set()


def save_seen_ids(ids):
    with open(STATE_FILE, "w") as f:
        json.dump(sorted(ids), f)


def fetch_listings(search_url):
    """Fetch the search page and return a list of dicts: id, title, url, price."""
    resp = requests.get(search_url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    listings = []
    # WG-Gesucht listing rows typically carry an id like "liste-details-listing-XXXXXXX"
    rows = soup.select("div.wgg_card[id^='liste-details-ad-']")

    for row in rows:
        raw_id = row.get("id", "")
        listing_id = raw_id.replace("liste-details-ad-", "").strip()
        if not listing_id:
            continue

        link_tag = row.select_one("a[href*='.html']")
        href = link_tag["href"] if link_tag else ""
        if href and not href.startswith("http"):
            href = "https://www.wg-gesucht.de/" + href.lstrip("/")

        title_tag = row.select_one(".truncate_title, h3, .headline")
        if title_tag and title_tag.get_text(strip=True):
            title = title_tag.get_text(strip=True)
        elif link_tag:
            title = link_tag.get_text(strip=True) or "New listing"
        else:
            title = "New listing"

        card_text = row.get_text(" ", strip=True)
        price_match = re.search(r"\d{2,4}\s?€", card_text)
        price = price_match.group(0) if price_match else ""

        listings.append({
            "id": listing_id,
            "title": title,
            "url": href,
            "price": price,
        })

    return listings


def send_telegram(token, chat_id, message):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    resp = requests.post(url, data={
        "chat_id": chat_id,
        "text": message,
        "disable_web_page_preview": False,
    }, timeout=15)
    if not resp.ok:
        print(f"Telegram send failed: {resp.status_code} {resp.text}", file=sys.stderr)


def main():
    token, chat_id, search_urls = load_config()

    seen_ids = load_seen_ids()
    first_run = len(seen_ids) == 0

    all_listings = []
    for search in search_urls:
        try:
            all_listings.extend(fetch_listings(search["url"]))
        except Exception as e:
            print(f"Error fetching listings for {search.get('name', search['url'])}: {e}", file=sys.stderr)

    if not all_listings:
        print("No listings parsed - page structure may have changed, or no results match your filters.")
        return

    current_ids = {l["id"] for l in all_listings}
    new_ids = current_ids - seen_ids

    if first_run:
        # Don't spam notifications for everything that already exists on first run;
        # just record the baseline.
        save_seen_ids(current_ids)
        print(f"First run: recorded {len(current_ids)} existing listings as baseline. "
              f"You'll be notified about NEW ones from the next run onward.")
        return

    if new_ids:
        for l in all_listings:
            if l["id"] in new_ids:
                msg = f"🏠 New WG-Gesucht listing!\n{l['title']}\n{l['price']}\n{l['url']}"
                send_telegram(token, chat_id, msg)
                print(f"Notified: {l['title']}")
        save_seen_ids(current_ids | seen_ids)
    else:
        print("No new listings.")


if __name__ == "__main__":
    main()
