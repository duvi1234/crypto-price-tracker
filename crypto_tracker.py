import os
import argparse
import csv
import datetime
from pathlib import Path
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager

from config import COINMARKETCAP_URL, DEFAULT_CSV_PATH, DEFAULT_TOP_N, WAIT_TIMEOUT, WINDOW_SIZE
from utils import parse_row_text, filter_records

def init_driver(headless=True):
    options = webdriver.ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument(f"--window-size={WINDOW_SIZE}")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def scrape_top_n(driver, n=10):
    driver.get(COINMARKETCAP_URL)
    try:
        WebDriverWait(driver, WAIT_TIMEOUT).until(
            EC.presence_of_all_elements_located((By.XPATH, "//table//tbody/tr"))
        )
    except TimeoutException:
        raise RuntimeError("Timeout waiting for coin table.")

    rows = driver.find_elements(By.XPATH, "//table//tbody/tr")
    data = []
    for i, row in enumerate(rows[:n]):
        parsed = parse_row_text(row.text)
        parsed["rank"] = i + 1
        parsed["timestamp_utc"] = datetime.datetime.utcnow().isoformat()
        data.append(parsed)
    return data



from pathlib import Path
import csv

def append_to_csv(records, csv_path):
    file = Path(csv_path)
    file.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ["timestamp_utc", "rank", "name", "price", "pct_24h", "market_cap"]

    # Check if file exists and is non-empty
    write_header = not file.exists() or file.stat().st_size == 0

    with file.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        # Write the header if the file is empty or missing
        if write_header:
            writer.writeheader()

        # Write each record
        for r in records:
            writer.writerow({
                "timestamp_utc": r.get("timestamp_utc"),
                "rank": r.get("rank"),
                "name": r.get("name"),
                "price": r.get("price"),
                "pct_24h": r.get("pct_24h"),
                "market_cap": r.get("market_cap")
            })



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Cryptocurrency Price Tracker")
    parser.add_argument("--headless", action="store_true", help="Run in headless mode")
    parser.add_argument("--top-n", type=int, default=DEFAULT_TOP_N, help="Number of top coins to scrape")
    parser.add_argument("--csv", default=DEFAULT_CSV_PATH, help="CSV file path")
    parser.add_argument("--min-price", type=float, help="Minimum price filter (USD)")
    parser.add_argument("--min-pct", type=float, help="Minimum 24h % change filter")
    parser.add_argument("--print", action="store_true", help="Print table to console")
    args = parser.parse_args()

    driver = init_driver(headless=args.headless)
    try:
        records = scrape_top_n(driver, n=args.top_n)
        if args.min_price or args.min_pct:
            records = filter_records(records, args.min_price, args.min_pct)
        if args.print:
            print(pd.DataFrame(records))
        append_to_csv(records, args.csv)
        print(f"✅ Appended {len(records)} rows to {args.csv}")
    finally:
        driver.quit()
