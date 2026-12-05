"""
Shared config for the pipeline (scripts 1, 2, 3). Override with env vars.
"""
import os
import re

# ---------------------------------------------------------------------------
# Run / season (used by scripts 1, 2, 3)
# ---------------------------------------------------------------------------
CITY = os.environ.get("CITY", "To")
YEAR_AND_SEASON = os.environ.get("YEAR_AND_SEASON", os.environ.get("SEASON", "2027s1To"))
RAW_DATA_DIR = os.environ.get("RAW_DATA_DIR", f"raw_data/{CITY}/{YEAR_AND_SEASON}")
pk_prefix = os.environ.get("PK_PREFIX", f"{YEAR_AND_SEASON}_%_")
# Only insert sessions on or after this date (e.g. start of current season)
STARTDATE_CUTOFF = os.environ.get("STARTDATE_CUTOFF", "2026-03-01")


def _latest_scrape_dir():
    """Path to the latest scrapedYYYYMMDD subfolder under RAW_DATA_DIR. Falls back to RAW_DATA_DIR if none."""
    if not os.path.isdir(RAW_DATA_DIR):
        return RAW_DATA_DIR
    subs = [
        d for d in os.listdir(RAW_DATA_DIR)
        if d.startswith("scraped") and os.path.isdir(os.path.join(RAW_DATA_DIR, d))
    ]
    if not subs:
        return RAW_DATA_DIR
    return os.path.join(RAW_DATA_DIR, sorted(subs)[-1])


# Alias so scripts 2 & 3 use the latest scrape run; script 1 writes into a new scrapedYYYYMMDD.
season = _latest_scrape_dir()

# ---------------------------------------------------------------------------
# Script 3: database
# ---------------------------------------------------------------------------
# Support DATABASE_URL (Neon/CI format) or DB_URL; fall back to local dev default.
# Force the psycopg2 driver regardless of what scheme the URL specifies (e.g. a
# provider-issued "postgresql+psycopg://" string): psycopg2 leaves bind params
# untyped, letting Postgres implicitly coerce them (e.g. str -> time); psycopg
# (v3) renders explicit ::VARCHAR casts on the same params, which Postgres then
# refuses to implicitly cast into typed columns like start_time/end_time.
_raw_db_url = os.environ.get("DATABASE_URL", os.environ.get("DB_URL", "postgresql://localhost:5432/dev"))
DB_URL = re.sub(r"^postgres(?:ql)?(?:\+\w+)?://", "postgresql+psycopg2://", _raw_db_url)


def _env_bool(name: str, default: bool = False) -> bool:
    """Parse common truthy env-var values (1/true/yes/on)."""
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "t", "yes", "y", "on"}


# Script 4 (4_db_to_json.py): default OUT_DIR is the website checkout next to this repo
# (see find_sibling_site_data_dir) when there is one; otherwise ./output. Override with
# env OUT_DIR. Writes flat JSON (latest export only).


def find_sibling_site_data_dir():
    """The website's public/data folder in a sibling checkout (any sibling directory
    with public/data/programs.json), or None. Local runs only -- CI sets OUT_DIR."""
    from pathlib import Path

    here = Path(__file__).resolve().parent
    for sibling in sorted(here.parent.iterdir()):
        candidate = sibling / "public" / "data"
        if sibling != here and (candidate / "programs.json").is_file():
            return candidate
    return None

# Script 4 export behavior:
# - False (default): export all sessions in DB matching season pattern.
# - True: export only sessions present in latest scrape run (config.season/dfcrs.csv).
EXPORT_LATEST_SCRAPE_ONLY = _env_bool("EXPORT_LATEST_SCRAPE_ONLY", True)
