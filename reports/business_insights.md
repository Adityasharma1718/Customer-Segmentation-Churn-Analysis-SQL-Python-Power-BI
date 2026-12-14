# Business findings and recommended next steps

**Population:** 5,878 customers with at least one eligible identified purchase.
**Observation window:** 1 December 2009–9 December 2011.
**Snapshot:** 10 December 2011.
**Value basis:** positive customer purchases in GBP, after exclusions; not net
revenue or profit. All figures come from the [executed metrics](metrics.json)
and [processed customer table](../data/processed/customer_rfm.csv).

## Executive interpretation

The observed business has a concentrated customer-value distribution and a
large inactive group. The most practical response is to separate service
protection for valuable active customers, early intervention before the
90-day threshold, and selective win-back tests for dormant customers. The
data supports these priorities; it does not establish the impact of an
actual campaign.

## 1. Protect a concentrated source of value

Champions account for **1,268 customers (21.57%)** and **£11,795,212.16 (67.89%)**
of positive customer sales. Their average observed value is **£9,302.22**,
compared with **£2,955.90** for the whole eligible customer population.

**Proposed action:** prioritize a reliable buying experience, relevant
replenishment or seasonal recommendations, and rapid support for high-value
repeat customers. Segment concentration alone does not justify blanket
discounts. A discount can shift timing or subsidize an order that would have
happened anyway.

## 2. Separate early intervention from reactivation

At the snapshot:

| Lifecycle state | Customers | Definition |
|---|---:|---|
| Active | 2,376 | Last eligible purchase within 60 days |
| At Risk | 513 | Last eligible purchase 61–90 days ago |
| Churned / inactive | 2,989 | Last eligible purchase more than 90 days ago |

**Proposed action:** start with the 513-customer early-intervention group.
Within it, prioritize customers with meaningful historical purchase value
and plausible recurring purchase needs. Test a reminder or relevant
recommendation before testing a price incentive.

The 2,989 inactive customers previously contributed **£3,391,383.65** in
positive sales. This is historical spend, **not forecast lost revenue** and
not an amount a win-back campaign can be assumed to recover.

## 3. Use six segments for differentiated treatment

| Segment | Customers | Customer share | Positive sales | Sales share | Suggested test |
|---|---:|---:|---:|---:|---|
| Champions | 1,268 | 21.57% | £11,795,212.16 | 67.89% | Protect experience; relevant offers without default discounting |
| Loyal | 355 | 6.04% | £970,783.52 | 5.59% | Broaden relevant assortment or reorder convenience |
| New | 123 | 2.09% | £38,826.92 | 0.22% | Help a first purchase turn into a second purchase |
| Needs Attention | 1,143 | 19.45% | £1,178,598.00 | 6.78% | Tailor contact to value and recent behaviour |
| At Risk | 588 | 10.00% | £1,054,571.21 | 6.07% | Selective 91–180-day win-back experiment |
| Lost | 2,401 | 40.85% | £2,336,812.44 | 13.45% | Low-cost, limited tests; avoid high contact/discount expense |

Segment rules are ordered and mutually exclusive. The RFM **At Risk** segment
uses 91–180 days and is already inactive under the >90-day rule; the
**lifecycle At Risk** group in the previous section uses 61–90 days. These
labels refer to different fields, not conflicting calculations.

**4,255 customers (72.39%)** have more than one distinct invoice during the
observation window. This is an observed repeat-purchase share, not a monthly
retention rate.

## 4. Treat churn as an explicit operational definition

| Inactivity threshold | Flagged customers | Share of 5,878 customers |
|---:|---:|---:|
| More than 30 days | 4,250 | 72.30% |
| More than 60 days | 3,502 | 59.58% |
| More than 90 days | 2,989 | 50.85% |
| More than 120 days | 2,760 | 46.95% |
| More than 180 days | 2,401 | 40.85% |

The rate changes substantially with the rule. A giftware retailer can have
seasonal or occasional customers, so a 90-day absence is not proof of a
permanent exit. Review purchase cycles and outreach economics before
operationalizing the threshold. No observed churn label is available to
calculate prediction accuracy.

## 5. Use time and country comparisons carefully

The monthly sales view includes a partial **December 2011 (1–9 December)**.
The historical churn and cohort tables exclude it so incomplete periods are
not mistaken for weak retention. Historical snapshots use only transactions
known by their own as-of date, avoiding future-information leakage.

The United Kingdom accounts for **5,350 customers** and **£14,389,436.46** when
each customer's full history is allocated to their latest purchase country.
Some other country populations are very small: for example, EIRE has only
four customers under this definition. Their rates are sensitive to one or
two customers and should not be presented as stable market-level evidence.

Monthly sales uses transaction country; customer summaries use latest
customer country. See the [methodology](../docs/methodology.md) before
combining those views.

## Suggested retention experiment

Use the 61–90-day lifecycle group as the first candidate pool. Exclude people
who should not be contacted using the actual business's consent and contact
records; these records are not present in this public dataset. Randomly
assign eligible customers to a treatment group and a holdout before any
contact. Keep the primary outcome and observation window fixed in advance.

Measure **incremental repeat purchasing and contribution margin** between
groups. Track contact cost, discount cost and opt-outs. Compare outcomes by
historical value bands only if sample sizes support that comparison. Do not
claim a campaign worked merely because some contacted customers purchased.

No campaign was run for this portfolio project. Customer prioritization is a
recommendation, and no realized uplift, recovered revenue or cost savings are
claimed.

## Reproducibility and limitations

- The raw source has 1,067,371 rows; **779,425** remain after the documented
  sequential exclusions. Missing-ID purchases and returns are outside the
  chosen customer-sales population.
- Exact-duplicate removal assumes identical business rows are duplicate
  records because a unique line-item ID is absent.
- RFM thresholds and six segments are explainable rules, not proof that six
  natural customer clusters exist.
- Historical value is not predicted lifetime value. Cohorts measure activity
  and allow customers to return after a lapse.
- These old observations from one retailer are an educational case, not a
  current forecast for another business.

**Source:** [Chen (2012), Online Retail II, UCI](https://doi.org/10.24432/C5CG6D),
CC BY 4.0. Calculations: [Python pipeline](../src/retail_analytics/pipeline.py).
