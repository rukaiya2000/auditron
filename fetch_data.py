"""
fetch_data.py — fetch raw 10-K prose from SEC EDGAR into data/raw/.

This script ONLY produces the raw-prose source files (data/raw/*.txt). It does
NOT label data and it does NOT write data/dataset.jsonl.

The gold dataset's (metric, value, period) reference triples are the eval's
measurement instrument and must be hand-verified, so they live in
build_dataset.py — the single source of truth for data/dataset.jsonl. An earlier
version of this script auto-extracted labels from fragmented inline-XBRL; that
produced unreliable gold labels (footnote markers as metrics, years as values,
wrong period headers) and was abandoned. See build_dataset.py.

Pipeline:
  1. Find each company's most recent 10-K via the EDGAR Submissions API
  2. Download the primary inline-XBRL (iXBRL) filing document
  3. Extract the "Results of Operations" (Item 7 MD&A) section text
  4. Write it to data/raw/{slug}_{industry}_results.txt for hand-labeling

Run:  uv run python fetch_data.py
"""

import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

EDGAR_HEADERS = {
    "User-Agent": "rukaiyak2000@gmail.com",
    "Accept-Encoding": "gzip, deflate",
}

RAW_DIR = Path("data/raw")

# (slug, cik, industry) — the companies whose raw 10-K prose we fetch.
# Difficulty stratification and labeling happen by hand in build_dataset.py.
COMPANIES = [
    ("apple",    "0000320193", "tech"),
    ("walmart",  "0000104169", "retail"),
    ("jpmorgan", "0000019617", "finance"),
    ("exxon",    "0000034088", "energy"),
    ("jnj",      "0000200406", "healthcare"),
]

# ---------------------------------------------------------------------------
# EDGAR helpers
# ---------------------------------------------------------------------------

def edgar_get(url: str, timeout: int = 60) -> requests.Response:
    time.sleep(0.4)
    resp = requests.get(url, headers=EDGAR_HEADERS, timeout=timeout)
    resp.raise_for_status()
    return resp


def get_latest_10k(cik: str) -> dict:
    data = edgar_get(f"https://data.sec.gov/submissions/CIK{cik}.json").json()
    recent = data["filings"]["recent"]
    for i, form in enumerate(recent["form"]):
        if form == "10-K":
            return {
                "entity": data["name"],
                "accession": recent["accessionNumber"][i],
                "filed": recent["filingDate"][i],
                "primary_doc": recent["primaryDocument"][i],
            }
    raise ValueError(f"No 10-K found for CIK {cik}")


def filing_doc_url(cik: str, accession: str, doc: str) -> str:
    clean = accession.replace("-", "")
    return f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{clean}/{doc}"


# ---------------------------------------------------------------------------
# HTML → clean text helpers
# ---------------------------------------------------------------------------

def download_and_parse(url: str) -> list[str]:
    """Download an iXBRL 10-K document and return lines of clean text."""
    html = edgar_get(url, timeout=120).text
    soup = BeautifulSoup(html, "html.parser")
    raw = soup.get_text(separator="\n", strip=True)
    return [l.strip() for l in raw.split("\n")]


def find_section_bounds(lines: list[str]) -> tuple[int, int]:
    """
    Return (start, end) line indices for the Results of Operations section
    (Item 7 MD&A narrative, not the table of contents mention).
    """
    # Start: the Item 7 narrative opener (unique phrase)
    start_markers = [
        "This Item generally discusses",
        "The following discussion should be read in conjunction",
        "The following results of operations discussion",
        "Management's discussion of operations",
    ]
    start = -1
    for i, l in enumerate(lines):
        if any(m.lower() in l.lower() for m in start_markers):
            start = i
            break

    if start == -1:
        # Fallback: find "Results of Operations" heading that's followed by financial content
        for i, l in enumerate(lines):
            if re.search(r'results\s+of\s+operations', l, re.I) and i + 5 < len(lines):
                lookahead = " ".join(lines[i:i+5])
                if re.search(r'\$|\bnet sales\b|\brevenue\b', lookahead, re.I):
                    start = i
                    break

    if start == -1:
        return 0, min(len(lines), 500)

    # End: next major section
    end_markers = [
        "Liquidity and Capital Resources",
        "LIQUIDITY AND CAPITAL RESOURCES",
        "Item 7A",
        "Quantitative and Qualitative Disclosures",
        "Off-Balance Sheet",
        "Contractual Obligations",
    ]
    end = len(lines)
    for i in range(start + 50, len(lines)):
        if any(m.lower() in lines[i].lower() for m in end_markers):
            end = i
            break

    return start, end


# ---------------------------------------------------------------------------
# Main pipeline — fetch raw prose only
# ---------------------------------------------------------------------------

def main(limit=None, only=None):
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    companies = COMPANIES
    if only:
        companies = [c for c in companies if c[0] == only]
    if limit:
        companies = companies[:limit]

    for slug, cik, industry in companies:
        print(f"\n{'=' * 55}")
        print(f"{slug.upper()} ({industry})")
        print("=" * 55)

        try:
            # 1. Get filing metadata
            filing = get_latest_10k(cik)
            print(f"Entity:  {filing['entity']}")
            print(f"Filing:  {filing['accession']} ({filing['filed']})")

            # 2. Download primary document
            url = filing_doc_url(cik, filing["accession"], filing["primary_doc"])
            print(f"Fetching {filing['primary_doc']}...")
            lines = download_and_parse(url)
            print(f"  {len(lines)} lines parsed")

            # 3. Find Results of Operations section
            start, end = find_section_bounds(lines)
            section_lines = lines[start:end]
            print(f"  Results section: lines {start}–{end} ({end - start} lines)")

            # 4. Save raw section for hand-labeling in build_dataset.py
            raw_path = RAW_DIR / f"{slug}_{industry}_results.txt"
            raw_path.write_text("\n".join(section_lines[:800]), encoding="utf-8")
            print(f"  Wrote {raw_path}")

        except Exception as exc_err:
            import traceback
            print(f"  ERROR: {exc_err}")
            traceback.print_exc()

    print(f"\n{'=' * 55}")
    print(f"Done. Raw prose in {RAW_DIR}/ — now hand-label in build_dataset.py.")


if __name__ == "__main__":
    import argparse

    slugs = [c[0] for c in COMPANIES]
    ap = argparse.ArgumentParser(description="Fetch raw 10-K prose into data/raw/.")
    ap.add_argument("--limit", type=int, default=None,
                    help="fetch only the first N companies (e.g. --limit 1 for just Apple)")
    ap.add_argument("--only", choices=slugs, default=None,
                    help="fetch only this one company by slug")
    args = ap.parse_args()
    main(limit=args.limit, only=args.only)
