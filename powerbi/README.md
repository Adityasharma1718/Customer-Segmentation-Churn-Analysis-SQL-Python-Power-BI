# Power BI report project

An editable **Power BI Project (`Retail.pbip`)** with three report pages, an import semantic model, a corporate navy/teal theme, and 14 DAX measures. The report connects to the actual analysis exports in `data/processed/`.

**Validation status:** the PBIP/PBIR documents have been checked against Microsoft's published JSON schemas, with additional checks for visual field bindings, page bounds and CSV headers. Power BI Desktop is not available in the build environment, so opening, rendering, DAX/M execution and refresh in Desktop remain unverified. This repository does not contain a `.pbix` binary or claim to contain screenshots exported from Desktop.

## Open the report

1. Download or clone the **whole repository** and extract it to a short local path, for example `C:\projects\churn-analytics`. Keep `data/processed/` and `powerbi/` together. The committed CSVs are sufficient for this report; the raw workbook is needed only to rerun the analytics.
2. In a terminal at the repository root, run:

   ```powershell
   python powerbi/configure_data_path.py
   ```

   This sets the `BaseFolder` Power Query parameter to the current checkout. It changes only that parameter in `Retail.SemanticModel/model.bim`.
3. Open `powerbi/Retail.pbip` in current **Power BI Desktop for Windows**. If your installed version lists **Power BI Project (.pbip)** or **Enhanced report format (PBIR)** in Preview features, enable the relevant options and restart Desktop. The Report Server-specific Desktop edition is not supported for PBIP.
4. Select **Home → Refresh**. The CSV imports populate the semantic model. A project without a local data cache opens with its model definition but needs a refresh before displaying data.
5. Review all three pages. To create a binary copy, use **File → Save as → Power BI file (`.pbix`)** after a successful refresh.

Alternative path setup: open **Transform data → Edit parameters** and set `BaseFolder` to the folder containing this repository's `data` directory. Use a path such as `C:/projects/churn-analytics`, without a trailing slash.

To restore the portable placeholder before sharing a modified checkout:

```powershell
python powerbi/configure_data_path.py --reset
```

## Report pages

| Page | Contents | Interaction scope |
|---|---|---|
| **Executive Overview** | Customer count, positive sales, inactivity rate, average customer value, monthly sales, segment mix and snapshot date | Each summary view stands alone; cross-filtering is disabled to avoid mixing snapshot and historical populations |
| **Customer Segments** | Country and segment slicers, selected-customer KPIs, segment sales/count bars and a performance table | Slicers and selections filter the snapshot `Customers` table on this page |
| **Retention and Churn** | Inactive customer count, 61–90-day intervention group, inactive customers' past sales, historical inactivity, threshold sensitivity and lifecycle mix | Historical and sensitivity tables remain independent; no customer selection is implied |

The report uses 30 built-in visuals, including text panels and slicers. It contains no external custom visuals.

## Semantic model and data grain

| Imported table | Source | Grain |
|---|---|---|
| `Customers` | `customer_rfm.csv` | One identified customer at the fixed final snapshot |
| `MonthlySales` | `monthly_sales.csv` | Transaction month × transaction country |
| `HistoricalChurn` | `historical_churn.csv` | One completed month-end, using only purchases observed by that date |
| `Sensitivity` | `churn_sensitivity.csv` | One inactivity threshold applied to the final customer snapshot |

There are intentionally **no relationships between these aggregate tables**. A final-snapshot segment cannot correctly filter a historical rate without recomputing the historical customer population. A monthly `active_customers` count also cannot be summed across months to obtain unique customers. These nonadditive columns are hidden; explicit measures supply the visuals.

The model uses the documented **TMSL `model.bim`** format. The report uses **PBIR** page/visual JSON. Both are editable text and are referenced by `Retail.pbip`; no generated cache or computer-specific local settings are committed.

## Metric definitions

- **Positive Sales:** sum of customer `monetary` amounts after the documented cleaning rules. It excludes cancellations, returns, zero/negative values and unidentified customers. It is neither net revenue nor profit.
- **Customers:** rows in the unique-customer snapshot table. Country means the customer's latest eligible purchase country.
- **Average Customer Value:** positive sales divided by customers. It is a historical average, not predicted customer lifetime value.
- **Churn Rate:** customers with `recency_days > 90` divided by all customers in the current snapshot selection. Exactly 90 days is not churned.
- **Reengagement Candidates:** customers whose recency is 61–90 days, inclusive. This lifecycle group differs from the RFM segment named `At Risk`, which uses 91–180 days under the project's segment rules.
- **Churned Historical Sales:** previous positive sales from currently churn-flagged customers. This does not estimate future lost revenue or the return from a campaign.
- **Historical Churn Rate:** recalculated using the customers and transactions available at each completed month-end. It is a prevalence measure; it is not the percentage of customers who churned during that month. The final partial month is omitted.
- **Threshold Churn Rate:** recomputed for each inactivity threshold, keeping the final customer population fixed. This line describes how an operational rule changes the count; it does not identify an optimal threshold.

The model never uses `TODAY()`. Its snapshot is anchored to the historical dataset, so opening it years later does not incorrectly mark everyone inactive.

## Editable source files

| File or folder | Purpose |
|---|---|
| `Retail.pbip` | Open this shortcut in Desktop |
| `Retail.Report/definition/` | Page layouts, built-in visuals, field bindings and interaction settings |
| `Retail.SemanticModel/model.bim` | Imported tables, data types, M queries, parameter and DAX measures |
| `queries/*.pq` | Readable copies of the four Power Query imports |
| `measures.dax` | Readable measure reference; measures are already installed in the model |
| `theme.json` | Reusable theme; the report's registered theme is in its `StaticResources` folder |
| `configure_data_path.py` | Configure the local CSV location |
| `validate_project.py` | Repeat structural validation |

Changing the reference `.pq` or `.dax` files does not automatically update the model. Edit the corresponding query or measure in Desktop or `model.bim` as well. Likewise, changing `theme.json` requires importing that theme in Desktop or updating its registered copy.

## Repeat the static validation

```bash
python -m pip install jsonschema
python powerbi/validate_project.py
```

The validator downloads only public Microsoft schemas and caches them in the system temporary directory. Successful schema validation is useful but cannot establish that a Desktop version will refresh or render the report correctly.

## Troubleshooting

- **CSV path not found:** run the configuration command again after moving the checkout, or edit `BaseFolder` in Power Query.
- **Empty cards on first open:** refresh the imported tables. If errors remain, inspect Power Query's error details instead of filling missing results manually.
- **Unsupported project/report format:** update standard Power BI Desktop and check the relevant project/PBIR feature setting.
- **Unexpected rate when filtering:** use the Customer Segments page for country or segment filtering. Historical and sensitivity views have their own populations by design.
- **Refresh type errors:** rerun the repository's Python pipeline and validate the CSV contracts. Do not silently coerce malformed values to zero.

## Microsoft references

- [Power BI Desktop projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) — project opening, local paths, caches and PBIX conversion.
- [Project report folder and PBIR](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) — supported report definition structure and public schemas.
- [Project semantic model folder](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset) — supported TMSL/TMDL layouts and refresh without a data cache.
- [Semantic model definition](https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/definitions/semantic-model-definition) — model.bim structure.
- [Microsoft JSON schemas](https://github.com/microsoft/json-schemas) — validation contracts.
