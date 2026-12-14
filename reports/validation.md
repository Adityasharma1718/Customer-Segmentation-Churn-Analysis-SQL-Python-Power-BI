# Validation record

**Build reviewed:** 14 December 2026. **Analytical snapshot:** 10 December 2011.
These dates serve different purposes: the build date is when the repository
was reconstructed; the snapshot is the fixed historical date used for RFM.

## Executed checks

| Check | Result | Evidence |
|---|---|---|
| Official workbook retrieval and fingerprint | Passed | `source_manifest.json`; verified SHA-256 matches `data_quality.json` |
| Full two-sheet Python pipeline | Passed | 1,067,371 raw rows; 779,425 eligible lines; `metrics.json` |
| Analytical unit tests | **11 passed** | `python -m unittest discover -s tests -v` |
| Cleaning reconciliation | Passed | Exclusions plus retained rows exactly equal input rows |
| Monetary reconciliation | Passed | Customer, segment and monthly totals all equal **1,737,480,425 pence** |
| Customer and invoice integrity | Passed | 5,878 unique customers; 36,969 invoices; no invoice shared across customer IDs |
| RFM bounds and boundary flag | Passed | Scores 1–5; all 14 actual customers at exactly 90 days are unflagged |
| Historical and cohort time boundaries | Passed | Final completed month is November 2011; no future cohort periods are fabricated |
| Notebook execution | **13 code cells passed across two notebooks** | Actual cell execution with in-process IPython; outputs saved and nbformat validated |
| Figure generation | Passed | Both previews rendered from actual processed tables and visually reviewed |
| Power BI source validation | Passed | **39 Microsoft-schema documents**, **30 visuals**, **4 CSV contracts**, field bindings and bounds |
| Power BI path configuration | Passed | Configure → reset roundtrip; portable parameter placeholder restored |

## Unit-test coverage

Tests target material analytical risks rather than just checking that a file
exists: sequential exclusions, exact duplicate definitions, penny rounding,
distinct-invoice frequency, equal-value score ties, the strict 90-day boundary,
latest-country tie-breaking, rejection of future data in an RFM snapshot,
historical leakage, and unobserved/incomplete cohort periods.

The notebooks reproduce all published customer scores and segment labels,
recalculate inactivity counts at five thresholds, and check monetary totals.
The first notebook includes an explicitly labelled synthetic edge-case demo;
that demo does not feed any headline result.

## Full-data and source-level inspection

- Retained line values, customer values, segment totals and monthly totals
  agree in integer pence.
- No retained row has a missing customer identifier or a nonpositive price.
- Every observed invoice belongs to one customer; the sum of customer
  frequencies equals the unique invoice count on this dataset.
- No eligible line lies on or near a half-cent rounding midpoint.
- The original workbook's 1,067,371 date cells were inspected for fractional
  seconds after Excel millisecond conversion; none were found.
- Shared strings contain no carriage returns or line feeds. This makes the
  SQL staging export's second-level dates and newline normalization safe for
  the actual source values.

## Checks that require a native application

| Component | What was done | What was not verified |
|---|---|---|
| SQL Server | Scripts reviewed against the Python definitions, source types and actual expected outputs; database quality checks supplied | Execution on a native SQL Server instance, import permissions and SQL optimizer/runtime behaviour |
| Power BI Desktop | Public JSON schemas, model/visual field references, CSV types/headers and report bounds checked | Opening, DAX/M execution, refresh, rendering and saving as `.pbix` in Desktop |

Schema validity is not equivalent to a successful Desktop refresh. The
Power BI report intentionally contains no invented cache or fake `.pbix`
binary. Follow [`powerbi/README.md`](../powerbi/README.md) for first opening.

## Notebook execution method

This build host did not permit local kernel TCP/IPC socket connections. The
same Python code cells were therefore run in an **in-process IPython shell**,
with real stdout, DataFrame displays and Matplotlib canvas outputs captured
into standard nbformat notebooks. Every cell completed without an execution
error; notebook metadata records the engine. A browser-based Jupyter UI and
network kernel transport were not tested here.

To repeat exactly this execution route:

```bash
python scripts/build_notebooks.py --executor inprocess
```

On a normal desktop, `python scripts/build_notebooks.py` uses the standard
Jupyter kernel path instead.

## Tested numerical environment

| Dependency | Version |
|---|---|
| Python | 3.12.16 |
| pandas | 2.2.3 |
| NumPy | 2.3.5 |
| openpyxl | 3.1.5 |
| Matplotlib | 3.10.8 |
| nbformat | 5.11.1 |

`requirements.txt` specifies compatible version ranges. The workbook
fingerprint and documented rules fix the input and calculation contract;
the recorded environment supports comparison if a future dependency update
changes behaviour.

## Repeat the key checks

```bash
python -m unittest discover -s tests -v
python scripts/run_analysis.py
python scripts/build_notebooks.py --executor inprocess
python scripts/render_assets.py
python powerbi/validate_project.py
```

Power BI schema validation requires `jsonschema` and access to Microsoft's
public schemas; see its guide for a local cache option.
