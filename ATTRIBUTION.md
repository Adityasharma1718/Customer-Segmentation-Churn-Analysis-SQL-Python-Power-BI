# Sources and attribution

## Data

Chen, D. (2012). **Online Retail II** [Dataset]. UCI Machine Learning Repository.
DOI: [10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D).

- [Official dataset page](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- [Official download](https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip)
- License: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)
- Currency: pounds sterling (GBP).
- Observation window: 1 December 2009 to 9 December 2011.
- The source describes a UK non-store retailer selling giftware, including wholesale customers. It does not identify this as IKEA company data.

The processed CSVs in `data/processed/` are adaptations: we normalize types,
remove exact duplicate business rows, exclude missing customer identifiers,
cancellations and nonpositive quantities/prices, aggregate positive sales, and
derive RFM scores and inactivity flags. These transformations and limitations
are documented in [methodology](docs/methodology.md). Original source data is
downloaded on demand rather than duplicated in Git history. Customer IDs are
the anonymized identifiers supplied by the dataset; no names or contact
details are added.

## Learning reference

The project brief was inspired by [Mansi Goel's customer analytics tutorial
repository](https://github.com/the-mansi-goel/IKEA), which the portfolio owner
previously followed. This repository is an independently reconstructed
implementation with newly written Python, SQL, report definitions and
documentation. The tutorial's dashboard artwork, documents and code are not
redistributed. Its reported KPIs are not used as calculation targets.

The analysis here makes its own explicit choices about exclusions, tied RFM
scores, customer geography and time boundaries; its results can therefore
differ from the tutorial.

## Implementation references

- [pandas: Excel input](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html)
- [Microsoft: Power BI Desktop projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview)
- [Microsoft: Power BI enhanced report format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report)
- [Microsoft: SQL Server documentation](https://learn.microsoft.com/en-us/sql/t-sql/language-reference)

## Ownership and representation

Portfolio: **Aditya Sharma**. Rebuilt with AI assistance; the complete
implementation and assumptions are available for inspection. This is an
educational analysis, not a client engagement or evidence of a deployed
retention campaign. Proposed actions have not been tested in a business.
The project does not imply an affiliation with UCI, IKEA or the tutorial
author. Code and documentation are MIT-licensed; dataset terms remain CC BY 4.0.
