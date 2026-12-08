# Customer Segmentation using RFM Analysis

Syntecxhub Data Analysis Internship - Task 2, Project 1.

Customers of the Adventure Works internet-sales dataset are scored on **Recency, Frequency and Monetary** value and placed into 11 business segments (Champions, Loyal, At Risk, ...) so each group can get the right marketing action.

![Dashboard](charts/0_rfm_dashboard_overview.png)

> The image above is generated with Python (matplotlib). The interactive Power BI version is in `powerbi/` (open the `.pbip` file; see `powerbi/HOW_TO_OPEN.txt`). It has 4 pages: Customer Demographics, Customer Segmentation, Customer Details and Segment Descriptions.

## Dataset
AdventureWorksDW (`FactInternetSales`, `DimCustomer`, `DimGeography`, `DimProduct`), plus the Syntecxhub RFM segment mapping table.
- 60,398 order lines | 27,659 orders | 18,484 customers
- Orders from 2005-07-01 to 2008-07-31 | total sales $29,358,677.89

## Method
1. **Clean** (`01_prepare_data.py`): checked nulls, duplicates and non-positive amounts (none were found), joined customer, country and product names.
2. **RFM metrics** (`02_rfm_analysis.py`) per customer:
   - Recency = days between the last order and the reference date **2008-08-01** (last order date + 1 day; lower is better)
   - Frequency = number of distinct orders
   - Monetary = total sales amount
3. **Scores 1-5** using the 20/40/60/80th percentiles (same as Excel PERCENTILE.INC). Recency is reversed so 5 = most recent.
   - Recency cut-offs: [73.0, 133.0, 206.0, 288.0]
   - Frequency cut-offs: [1.0, 1.0, 1.0, 2.0]
   - Monetary cut-offs: [39.98, 91.97, 1155.48, 3271.93]
4. **RFM score** = R, F, M joined (e.g. 5-4-5 = 545), then mapped to a segment with `data/RFM_segment_mapping.xlsx`.

## Results
| Segment | Customers | % cust. | Sales | % sales | Avg recency (days) | Avg orders | Avg spend |
|---|---|---|---|---|---|---|---|
| Champions | 1,694 | 9.2% | $8,305,982 | 28.3% | 75 | 2.5 | $4,903 |
| Loyal | 1,798 | 9.7% | $6,204,044 | 21.1% | 135 | 2.1 | $3,451 |
| Potential Loyalist | 977 | 5.3% | $131,315 | 0.5% | 83 | 3.0 | $134 |
| Promising | 2,577 | 13.9% | $2,945,251 | 10.0% | 105 | 1.0 | $1,143 |
| New Customers | 3,238 | 17.5% | $116,386 | 0.4% | 96 | 1.0 | $36 |
| About To Sleep | 1,124 | 6.1% | $344,528 | 1.2% | 210 | 1.0 | $307 |
| Hibernating Customers | 1,455 | 7.9% | $59,569 | 0.2% | 248 | 1.0 | $41 |
| Need Attention | 287 | 1.6% | $40,170 | 0.1% | 133 | 2.0 | $140 |
| At Risk | 1,846 | 10.0% | $7,259,713 | 24.7% | 273 | 2.1 | $3,933 |
| Cannot Lose Them | 2,048 | 11.1% | $3,893,318 | 13.3% | 428 | 1.1 | $1,901 |
| Lost Customers | 1,440 | 7.8% | $58,400 | 0.2% | 327 | 1.0 | $41 |

## Key findings
- Top 20% of customers generate **66.4%** of sales; top 10% generate 40.3%.
- **Champions + Loyal** are only ~19% of customers but about 49% of sales.
- **At Risk + Cannot Lose Them** hold about 38% of sales: the biggest win-back opportunity.
- 62.9% of customers bought only once, so repeat-purchase campaigns matter.
- New Customers are the largest group (3,238) but add only 0.4% of sales so far.

## Recommended action per segment
- **Champions** (Best customers): Reward with loyalty programs, exclusive previews, or priority access to new products/services.
- **Loyal** (Best customers): Maintain engagement through personalized communication, loyalty programs, and occasional rewards.
- **Potential Loyalist** (Growing): Nurture with personalized offers, recognition, and incentives to solidify their loyalty.
- **Promising** (Growing): Encourage further engagement with special offers, tailored content, or invitations to loyalty programs.
- **New Customers** (Growing): Onboard with welcome emails, educational content, or incentives for repeat purchases.
- **About To Sleep** (Needs a nudge): Send personalized re-engagement campaigns, offer discounts or reminders about their previous activity.
- **Hibernating Customers** (Needs a nudge): Reactivate through targeted campaigns, reminders of past purchases, or enticing offers.
- **Need Attention** (Needs a nudge): Monitor closely, offer encouragement to stay engaged with personalized recommendations or support.
- **At Risk** (High risk): Offer incentives such as loyalty rewards or exclusive promotions to encourage retention.
- **Cannot Lose Them** (High risk): Provide VIP treatment, personalized outreach, or exclusive offers to rekindle their loyalty.
- **Lost Customers** (Lost): Conduct win-back campaigns or surveys to understand reasons for disengagement and address concerns.

## Charts
`charts/` holds 9 PNGs: dashboard overview, customers/sales by segment, average R/F/M, share of customers vs sales, recency x frequency heatmap, gender/age, country, and the Pareto curve.

## Data-quality notes
- The mapping table lists scores 231, 241 and 251 under both *About To Sleep* and *Hibernating*; the first (About To Sleep) is kept.
- Segment names differ in case between the two sheets ("Hibernating customers" vs "Hibernating Customers"); they are normalised.
- Because most customers ordered once or twice, the frequency percentiles tie (cut-offs 1,1,1,2), so F scores are only 1, 4 and 5. This is a property of the data, not a bug.
- Reference date is fixed rather than TODAY() so results are reproducible; segments are identical either way because it only shifts recency by a constant.

## Run it yourself
```
pip install -r requirements.txt
python 01_prepare_data.py path/to/AdventureWorksDW.xlsx   # optional: cleaned CSVs are included
python 02_rfm_analysis.py
```

## Folder
```
01_prepare_data.py       step 1: clean + join
02_rfm_analysis.py       step 2: RFM, segments, charts, summary
requirements.txt
data/                    clean_sales.csv, clean_customers.csv, rfm_customers.csv,
                         rfm_segment_summary.csv, summary_stats.json, RFM_segment_mapping.xlsx
charts/                  9 PNG charts + dashboard
powerbi/                 Power BI project (.pbip) with 4 report pages
LINKEDIN_POST.txt        post text
```

Author: Aditya Soni
