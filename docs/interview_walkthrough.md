# Interview walkthrough

This guide helps explain the actual rebuilt project. Use the numbers and
definitions below, and distinguish the executed Python work from SQL Server
and Power BI Desktop validation that has not been performed in this build.

## A 60–90 second explanation

> My project analyses customer segmentation and inactivity using UCI Online
> Retail II, a public retail transaction dataset. I worked with both years,
> covering around 1.07 million rows. The pipeline normalizes the data, removes
> duplicates, and excludes cancellations, missing customer IDs and invalid
> purchase values. That leaves 779,425 eligible lines from 5,878 customers.
>
> I calculate recency, distinct invoice frequency and monetary value for each
> customer, then apply transparent RFM rules to create six segments. I define
> churn as more than 90 days without a purchase at a fixed historical snapshot.
> About 50.85% of customers meet that rule. The main business finding is that
> 21.57% of customers in the Champions segment contribute 67.89% of observed
> positive sales.
>
> The repository contains reusable Python code, SQL Server equivalents,
> executed notebooks and an editable Power BI project. I also test the effect
> of different inactivity thresholds and calculate historical snapshots
> without using future transactions. My suggested next step is a controlled
> retention test, not a claim that an uplift has already happened.

The project was independently reconstructed with AI assistance after the
original working files were lost; do not describe its new implementation as
code written without assistance or imply a real client engagement.

## Concepts in simple Hinglish

### 1. RFM kya hai?

**R:** customer ne last purchase kitne din pehle ki? **F:** kitne alag orders
kiye? **M:** eligible purchases par total kitna spend kiya? Recent, frequent
aur high-value customer ko higher scores milte hain. Recency ka direction
ulta hai: kam days = better score.

### 2. Frequency mein rows count kyun nahi ki?

Ek invoice mein 10 products ho sakte hain. Woh 10 rows hain, lekin order ek hi
hai. Isliye frequency mein `nunique(invoice)` use kiya, `count(rows)` nahi.
Project mein 779,425 eligible lines aur 36,969 distinct invoices hain.

### 3. 90 days ko churn kyun bola?

Yeh transparent business assumption hai. Actual customer ne account cancel
kiya ya permanently chhoda, uska label dataset mein nahi hai. Isliye correct
phrase hai **“inactive for more than 90 days.”** Exactly 90 days par flag 0
hai; 91 days par 1.

### 4. Current date use kyun nahi ki?

Data 2009–2011 ka hai. Aaj ki date use karte toh sab customers inactive lagte.
Hum maximum valid transaction date ke next day, **10 December 2011**, par
evaluate karte hain. Isliye same dataset se same result reproduce hota hai.

### 5. Missing customer IDs ko fill kyun nahi kiya?

Unknown sale ko kisi real customer se confidently connect nahi kar sakte.
ID guess karte toh RFM galat hota. Customer analysis se exclude kiya aur
audit mein count diya. Iska trade-off: anonymous sales is project ke customer
sales total mein include nahi hain.

### 6. Revenue exact kya hai?

Positive eligible customer purchases ka total **£17,374,804.25**. Returns aur
cancellations exclude hain; isliye isko **net company revenue** ya profit
nahi bolna. Line value ko pence mein round karke integer sums use kiye.

### 7. Same frequency wale customers ko different score diya?

Nahi. Same value par same score milta hai. Continuous percentile cut points
use kiye; ties preserve hue. Isliye har score group exactly 20% customers ka
ho, zaroori nahi. Arbitrary row ordering se score change nahi hona chahiye.

### 8. At Risk segment aur At Risk lifecycle alag kyun hain?

Segment field mein At Risk **91–180 days** ka dormant group hai. Lifecycle
field mein At Risk **61–90 days** ka early-intervention group hai. Report
clearly label karta hai kaunsa field use ho raha hai. Interview mein bhi
range mention karo; sirf label bolne se ambiguity hoti hai.

### 9. Future leakage kaise avoid ki?

June ka historical churn calculate karte waqt July/December ke purchases
use nahi karte. Har month-end par us date tak ke customers aur unki last
known purchase li. Final incomplete December ko completed-month analysis se
exclude kiya.

### 10. Cohort retention ka meaning?

First observed purchase month ke customers ek cohort hain. M1 par us cohort
ke kitne customers ne purchase kiya, divided by original cohort size. Agar
customer M1 par nahi aaya aur M2 par aaya, M2 mein count hoga. Yeh activity
rate hai; permanent survival curve nahi.

### 11. Business ko recommendation kya doge?

Champions ki experience quality protect karo. 61–90-day group ke **513
customers** par controlled outreach test consider karo. Dormant customers
par blanket discounts se pehle cost aur expected value evaluate karo. Result
holdout se compare karo; sirf purchases aana campaign ka proof nahi.

### 12. Project ko test kaise kiya?

Eleven boundary/correctness tests, full-data row and revenue reconciliation,
all notebook code cells executed, aur Power BI source ke Microsoft-schema
checks. Python pipeline actual run hua. SQL Server native execution aur
Power BI Desktop open/refresh yahan verify nahi hua; unko verified bolna
tabhi jab actual application mein successfully test kar lo.

## Numbers to remember

| Question | Answer |
|---|---|
| Raw rows? | 1,067,371 |
| Eligible purchase lines? | 779,425 |
| Customers? | 5,878 |
| Distinct invoices? | 36,969 |
| Positive identified-customer sales? | £17,374,804.25 |
| Snapshot? | 10 December 2011 |
| >90-day inactive customers? | 2,989 (50.85%) |
| Champions? | 1,268 customers; 21.57% customer share; 67.89% sales share |
| Early-intervention lifecycle group? | 513 customers at 61–90 days |

If an interviewer challenges a definition, explain the trade-off. Do not
invent a model accuracy, a client outcome, a discount uplift or a claim that
these figures represent the real IKEA company.
