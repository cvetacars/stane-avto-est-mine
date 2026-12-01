#!/usr/bin/env python3
"""Avto.net monitor: pošlje ntfy push, ko se pojavi nov oglas, ki ustreza filtrom."""
import json
import os
import re
import sys
from pathlib import Path

import requests
from bs4 import BeautifulSoup

try:
    from curl_cffi import requests as cffi_requests  # posnema pravi Chrome
except ImportError:
    cffi_requests = None

BASE = "https://www.avto.net"
HERE = Path(__file__).parent
SEEN_FILE = HERE / "seen.json"
SEARCHES_FILE = HERE / "searches.json"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()

DAMAGE_WORDS = ["poškodovan", "poskodovan", "karambol", "za dele", "okvara",
                "pokvarjen", "nevozen", "udarjen", "havarirano", "havariran"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleGeckoWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "sl-SI,sl;q=0.9,en;q=0.8",
}


def fetch(url: str) -> str:
    if cffi_requests is not None:
        r = cffi_requests.get(url, impersonate="chrome", timeout=30)
    else:
        r = requests.get(url, headers=HEADERS, timeout=30)
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code} za {url[:80]}")
    r.encoding = r.encoding or "windows-1250"
    text = r.text
    if "captcha" in text.lower() and "Details.asp" not in text:
        raise RuntimeError("avto.net je vrnil captcha/blokado")
    return text


def num(pattern: str, text: str):
    m = re.search(pattern, text, re.I)
    if not m:
        return None
    return int(m.group(1).replace(".", ""))


def parse(html: str):
    soup = BeautifulSoup(html, "html.parser")
    rows = soup.select("div.GO-Results-Row")
    items = {}
    if rows:
        for row in rows:
            a = row.select_one("a[href*='Details.asp']")
            if not a:
                continue
            items[extract_id(a["href"])] = (row, a["href"])
    else:  # rezerva: poišči povezave direktno
        for a in soup.select("a[href*='Details.asp']"):
            container = a.find_parent("div") or a
            items[extract_id(a["href"])] = (container, a["href"])
    out = []
    for ad_id, (node, href) in items.items():
        if not ad_id:
            continue
        text = " ".join(node.get_text(" ", strip=True).split())
        title_el = node.select_one(".GO-Results-Naziv") or node.select_one("a")
        title = title_el.get_text(" ", strip=True) if title_el else "Oglas"
        link = href if href.startswith("http") else BASE + "/" + href.lstrip("./").lstrip("/")
        if "/Ads/" not in link:
            link = f"{BASE}/Ads/details.asp?id={ad_id}"
        out.append({
            "id": ad_id,
            "title": title,
            "text": text,
            "link": link,
            "price": num(r"(\d{1,3}(?:\.\d{3})*)\s*€", text),
            "km": num(r"(\d{1,3}(?:\.\d{3})*)\s*km", text),
        })
    return out


def extract_id(href: str):
    m = re.search(r"id=(\d+)", href)
    return m.group(1) if m else None


def passes(ad, cfg) -> bool:
    low = (ad["title"] + " " + ad["text"]).lower()
    for bad in cfg.get("title_exclude", []):
        if bad.lower() in ad["title"].lower():
            return False
    if cfg.get("no_damage") and any(w in low for w in DAMAGE_WORDS):
        return False
    # Varnostna mreža; glavne filtre dela že URL na avto.net
    if cfg.get("max_price") and ad["price"] and ad["price"] > cfg["max_price"]:
        return False
    if cfg.get("max_km") and ad["km"] and ad["km"] > cfg["max_km"]:
        return False
    return True


def notify(title: str, body: str, link: str):
    if not NTFY_TOPIC:
        print("NTFY_TOPIC ni nastavljen:", title, body)
        return
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=body.encode("utf-8"),
        headers={
            "Title": title.encode("utf-8"),
            "Click": link,
            "Priority": "high",
            "Tags": "car",
        },
        timeout=20,
    ).raise_for_status()


def main():
    searches = json.loads(SEARCHES_FILE.read_text(encoding="utf-8"))
    first_run = not SEEN_FILE.exists()
    seen = set(json.loads(SEEN_FILE.read_text())) if not first_run else set()
    errors = 0

    for cfg in searches:
        name = cfg["name"]
        try:
            ads = parse(fetch(cfg["url"]))
        except Exception as e:  # noqa: BLE001
            print(f"[{name}] napaka: {e}", file=sys.stderr)
            errors += 1
            continue
        print(f"[{name}] najdenih oglasov: {len(ads)}")
        for ad in ads:
            key = f"{name}:{ad['id']}"
            if key in seen:
                continue
            seen.add(key)
            if first_run or not passes(ad, cfg):
                continue
            price = f"{ad['price']:,} €".replace(",", ".") if ad["price"] else "cena ?"
            km = f"{ad['km']:,} km".replace(",", ".") if ad["km"] else "km ?"
            notify(f"Nov oglas: {ad['title']}", f"{price} | {km}\n{ad['text'][:220]}", ad["link"])
            print(f"  -> poslano: {ad['title']}")

    SEEN_FILE.write_text(json.dumps(sorted(seen)), encoding="utf-8")
    if first_run:
        print("Prvi zagon: obstoječi oglasi so shranjeni, obvestila bodo za nove.")
    if errors == len(searches):
        sys.exit(1)


if __name__ == "__main__":
    main()
