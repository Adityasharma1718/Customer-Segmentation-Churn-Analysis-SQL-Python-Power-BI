#!/usr/bin/env python3
"""Run the UCI Online Retail II pipeline from the repository root."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src"))

from retail_analytics.pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT/"data/raw/online_retail_II.xlsx")
    parser.add_argument("--project-root", type=Path, default=ROOT)
    parser.add_argument("--export-sql", action="store_true", help="Write SQL Server staging CSV (not committed).")
    parser.add_argument("--export-cleaned", action="store_true", help="Write full cleaned CSV gzip (not committed).")
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(f"Workbook not found: {args.input}. See data/README.md to download the official dataset.")
    run_pipeline(args.input, args.project_root, export_sql=args.export_sql, export_cleaned=args.export_cleaned)


if __name__ == "__main__":
    main()
