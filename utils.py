# utils.py

import re

PRICE_RE = re.compile(r"\$[\d,]+(?:\.\d+)?(?:[MBT]?)")
PCT_RE = re.compile(r"[-+]?\d{1,3}(?:\.\d+)?%")
MARKETCAP_RE = re.compile(r"\$[\d,]+(?:\.\d+)?[MBT]?")

def parse_price(price_str):
    """Convert price string like $45,000.23 into float (USD)."""
    if not price_str:
        return None
    try:
        s = price_str.replace("$", "").replace(",", "").upper()
        multiplier = 1.0
        if s.endswith("B"):
            multiplier = 1_000_000_000
            s = s[:-1]
        elif s.endswith("M"):
            multiplier = 1_000_000
            s = s[:-1]
        return float(s) * multiplier
    except Exception:
        return None

def parse_pct(pct_str):
    """Convert percentage string like -1.23% into float."""
    if not pct_str:
        return None
    try:
        return float(pct_str.replace("%", "").replace("+", ""))
    except Exception:
        return None

def parse_row_text(row_text):
    """
    Extracts coin name, price, % change, and market cap from table row text.
    """
    lines = [ln.strip() for ln in row_text.splitlines() if ln.strip()]
    name = None
    price = None
    pct_24h = None
    market_cap = None

    if len(lines) >= 2:
        parts = lines[1].split()
        if len(parts) > 1 and parts[-1].isupper() and len(parts[-1]) <= 5:
            name = " ".join(parts[:-1])
        else:
            name = lines[1]

    prices = PRICE_RE.findall(row_text)
    pcts = PCT_RE.findall(row_text)
    mcaps = MARKETCAP_RE.findall(row_text)

    if prices:
        price = prices[0]
    if pcts:
        pct_24h = pcts[0]
    if mcaps:
        market_cap = mcaps[-1]

    return {
        "name": name,
        "price": price,
        "pct_24h": pct_24h,
        "market_cap": market_cap
    }

def filter_records(records, min_price=None, min_pct_24h=None):
    """Filter scraped records by price and/or 24h % change."""
    out = []
    for r in records:
        price_val = parse_price(r.get("price"))
        pct_val = parse_pct(r.get("pct_24h"))

        if min_price is not None and (price_val is None or price_val < min_price):
            continue
        if min_pct_24h is not None and (pct_val is None or pct_val < min_pct_24h):
            continue
        out.append(r)
    return out
