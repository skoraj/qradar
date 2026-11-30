#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Eksport regul QRadar (bez building blockow) do CSV: RuleID, Rule_Name, Rule_Enabled
# Python 3.6+, tylko biblioteka standardowa

import csv
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

# === KONFIGURACJA ===
QRADAR_HOST = "qradar-aio.anwim.net"
SEC_TOKEN   = "WKLEJ-TUTAJ-TOKEN"
API_VERSION = "22.0"
OUTPUT_FILE = "qradar_rules.csv"
PAGE_SIZE   = 500
# ====================

# wylaczona weryfikacja certyfikatu (custom cert)
SSL_CTX = ssl._create_unverified_context()

BASE_URL = "https://{}/api/analytics/rules?fields={}&filter={}".format(
    QRADAR_HOST,
    urllib.parse.quote("id,name,enabled,building_block"),
    urllib.parse.quote("building_block=false"))


def get_page(start, end):
    req = urllib.request.Request(BASE_URL, headers={
        "SEC": SEC_TOKEN,
        "Version": API_VERSION,
        "Accept": "application/json",
        "Range": "items={}-{}".format(start, end),
    })
    with urllib.request.urlopen(req, context=SSL_CTX, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        content_range = resp.headers.get("Content-Range", "")
    m = re.search(r"/(\d+)\s*$", content_range)
    total = int(m.group(1)) if m else None
    return data, total


def main():
    rules = []
    start = 0
    total = None
    try:
        while True:
            page, total_hdr = get_page(start, start + PAGE_SIZE - 1)
            if total_hdr is not None:
                total = total_hdr
            if not page:
                break
            rules.extend(page)
            start += PAGE_SIZE
            if total is not None and start >= total:
                break
            if len(page) < PAGE_SIZE:
                break
    except urllib.error.HTTPError as e:
        sys.stderr.write("HTTP {}: {}\n".format(e.code, e.read().decode("utf-8", "replace")))
        sys.exit(1)
    except urllib.error.URLError as e:
        sys.stderr.write("Blad polaczenia: {}\n".format(e.reason))
        sys.exit(1)

    # zabezpieczenie, gdyby filtr po stronie API nie zadzialal
    rules = [r for r in rules if not r.get("building_block")]
    rules.sort(key=lambda r: r.get("id", 0))

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
        w.writerow(["RuleID", "Rule_Name", "Rule_Enabled"])
        for r in rules:
            w.writerow([
                r.get("id"),
                r.get("name", ""),
                "true" if r.get("enabled") else "false",
            ])

    print("Zapisano {} regul (bez building blockow) do {}".format(len(rules), OUTPUT_FILE))


if __name__ == "__main__":
    main()
