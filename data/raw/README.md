# Raw data

Run from the repository root:

```bash
python scripts/download_data.py
```

This downloads the official UCI Online Retail II archive and extracts
`online_retail_II.xlsx` here. The workbook contains two sheets and 1,067,371
source rows. The downloader verifies the workbook SHA-256 recorded in
`reports/source_manifest.json`. Large raw files are intentionally ignored by
Git; the source and license are in [ATTRIBUTION.md](../../ATTRIBUTION.md).

If the UCI download is unavailable, download the workbook from the official
dataset page, place it at this exact location, and run the analysis. Do not
replace it with the smaller one-year Online Retail dataset (UCI 352).
