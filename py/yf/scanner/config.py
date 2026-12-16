"""Paths and settings.

Everything that changes lives in one settings file (JSON). Today that is only the ARS date.
On the VPS the admin Settings page of the reports site writes it, so no SSH is needed.

Environment variables (all optional; local defaults sit under py/yf/data/):
  SCANNER_HOME      cache, results and state          (VPS: /var/lib/scanner)
  SCANNER_SITE      where the HTML pages are written   (VPS: /var/www/reports/scans)
  SCANNER_SETTINGS  the settings JSON                  (VPS: /var/www/reports/scan-settings.json)
"""
import json
import os
from datetime import date
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
HOME = Path(os.environ.get("SCANNER_HOME", PKG_DIR.parent / "data"))
CACHE = HOME / "cache"
PRICES = CACHE / "prices"
RESULTS = HOME / "results"
SITE = Path(os.environ.get("SCANNER_SITE", HOME / "site"))
SETTINGS_FILE = Path(os.environ.get("SCANNER_SETTINGS", HOME / "settings.json"))

# StockScans sector mapping shipped with the code (refresh by replacing the file).
SECTOR_MAP = PKG_DIR / "stock_sector_mapping.csv"

BENCHMARK = "^NSEI"          # Nifty 50 on Yahoo
UNIVERSE_NAME = "Nifty Total Market"
UNIVERSE_URLS = [
    "https://www.niftyindices.com/IndexConstituent/ind_niftytotalmarket_list.csv",
    "https://nsearchives.nseindia.com/content/indices/ind_niftytotalmarket_list.csv",
]

DEFAULTS = {"ars_date": "2024-05-10"}


def settings():
    """Settings with defaults filled in. A missing or broken file falls back to the defaults."""
    s = dict(DEFAULTS)
    try:
        s.update(json.loads(SETTINGS_FILE.read_text()))
    except (FileNotFoundError, ValueError):
        pass
    date.fromisoformat(s["ars_date"])  # fail loudly on a malformed date
    return s


def ensure_dirs():
    for d in (PRICES, RESULTS, SITE):
        d.mkdir(parents=True, exist_ok=True)
