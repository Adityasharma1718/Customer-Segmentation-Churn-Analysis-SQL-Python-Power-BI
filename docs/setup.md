# Setup and reproduction

## Choose the route you need

| Goal | Required actions |
|---|---|
| Review findings immediately | Read README, `reports/`, saved notebook outputs and preview images |
| Open Power BI | Download the entire repo, configure its local path, open `powerbi/Retail.pbip`, refresh |
| Reproduce all calculations | Install Python dependencies, download the official workbook and run the pipeline |
| Use SQL Server | Generate the staging CSV, then run `sql/01` through `sql/05` in a dedicated database |
| Rebuild charts and notebooks | Use committed processed CSVs and JSON reports; raw workbook not required |

## Python environment

Use Python 3.11 or 3.12; Python 3.12 was used for the verified run.
Create a virtual environment and activate it as shown in the root README.
Then run:

```bash
python -m pip install -r requirements.txt
```

The code uses pandas, NumPy and openpyxl for data processing, Matplotlib for
figures, and Jupyter packages for notebook execution. `jsonschema` is required
only to repeat Power BI static schema checks.

## Reproduce the analytical outputs

Run commands from the repository root:

```bash
python scripts/download_data.py
python scripts/run_analysis.py --export-sql --export-cleaned
python -m unittest discover -s tests -v
python scripts/render_assets.py
python scripts/build_notebooks.py
```

The first command downloads the original ~44 MB workbook and verifies its
SHA-256. The analysis reads **both** sheets, not just the first year. Expect
several minutes of Excel parsing and enough memory for roughly a million
transaction rows. The command prints a progress line before reading and
again when calculation begins.

Without `--export-sql` or `--export-cleaned`, only compact analytical outputs
and audits are written. The optional staging CSV and cleaned transaction
gzip are useful for database loading and detailed inspection; they are
reproducible local artifacts and are ignored by Git.

| Output | Purpose |
|---|---|
| `data/processed/customer_rfm.csv` | Complete eligible customer population |
| Other `data/processed/*.csv` | Monthly, segment, country, sensitivity, historical and cohort summaries |
| `reports/*.json` | Metrics, exclusion reconciliation, score boundaries and source fingerprint |
| `assets/*.png` | Data-derived analytical previews |
| `notebooks/*.ipynb` | Explanatory notebooks with executed outputs |

The source manifest records workbook SHA-256
`bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`.

## Working with notebooks

The committed notebooks already contain executed outputs. They use the full
customer/aggregate exports and audited metadata, so reviewers can open and
rerun them without repeatedly parsing the raw workbook. The first notebook
also inspects a deterministic **1,000-line sample**, clearly separated from
the full-data headline calculations.

For a browser notebook UI, install JupyterLab separately if needed:

```bash
python -m pip install jupyterlab
python -m jupyterlab
```

`scripts/build_notebooks.py` regenerates and executes both notebooks through
a Python Jupyter kernel by default. Its default transport is local TCP. Unix environments
that do not expose local TCP interfaces can use:

```bash
python scripts/build_notebooks.py --transport ipc
```

If the host permits neither local TCP nor IPC sockets, execute the same cells
with the in-process IPython shell:

```bash
python scripts/build_notebooks.py --executor inprocess
```

This is the route used for the committed outputs. All code and assertions
actually execute; Matplotlib figures are captured from their real canvases.
The notebook metadata records the execution engine. No browser-based Jupyter
UI or network kernel transport is claimed to have been tested in that host.

## Power BI

The report imports the committed CSVs; no SQL Server connection is required
for the default report. Run:

```powershell
python powerbi/configure_data_path.py
```

Then open `powerbi/Retail.pbip` in standard Power BI Desktop for Windows and
refresh. The configuration command changes only the model's `BaseFolder`
parameter. If you move the repository, rerun the command. If you do not want
to run Python, enter the repository root in Power Query's `BaseFolder`
parameter manually. See [the full Power BI guide](../powerbi/README.md).

Native Desktop validation has not been performed. The report definitions
have been schema-checked; that does not replace a successful Desktop refresh.

## SQL Server

The SQL path targets SQL Server 2017+ because it uses UTF-8 CSV bulk import.
Set the database and CSV path as documented in [sql/README.md](../sql/README.md).
A bulk-import path is interpreted on the SQL Server host, which may differ
from the machine running the SQL client. Run in a dedicated analytics
database because the scripts replace the project's `retail` tables.

SQL scripts have been statically reviewed against Python's definitions and
expected results. They have not been executed on a native SQL Server instance
in this build.

## Common troubleshooting

| Symptom | Check |
|---|---|
| `ModuleNotFoundError` | Activate `.venv`, then install `requirements.txt` using the same `python` command |
| No workbook found | Run `scripts/download_data.py`; do not substitute UCI's one-year Online Retail dataset |
| Download checksum mismatch | Verify the source version; do not silently accept a changed workbook |
| Excel parsing appears slow | It reads over one million rows; allow several minutes |
| Headline counts differ after editing rules | Review the exclusion audit, threshold and snapshot definition, then regenerate all outputs together |
| Power BI CSV path failure | Reconfigure `BaseFolder` after extracting or moving the repository |
| SQL bulk import denied | Check the SQL Server service account's access to the server-side file path |

## Execution status

See [`reports/validation.md`](../reports/validation.md) for precisely what was
run, what passed and what still requires the corresponding native application.
