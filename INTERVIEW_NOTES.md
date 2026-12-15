# Interview Notes

## 30-second explanation
"I analysed the UCI Online Retail dataset, over five lakh transactions from a UK online retailer,
using Python. I cleaned the data by handling missing values, cancellations and invalid quantities
and prices, created a Revenue column, and then analysed sales by country, product and month.
I presented the results with Matplotlib and Seaborn charts and turned them into business
recommendations."

## Questions you may be asked
**Why keep rows without CustomerID?** Country and product revenue do not depend on it, and dropping
them would remove a large share of real sales. A customer-level analysis would need to exclude them.

**How did you handle cancellations?** I removed invoices starting with `C`. That alone leaves the
original sale in the data, so I also matched cancellations to sales to estimate the overstatement.

**Why did you keep duplicates?** There is no line ID, so I cannot prove a repeated row is an error.
I reported the count instead. To change this, call `drop_duplicates()` before cleaning.

**Why take a 10% sample but analyse everything?** The sample is for quick inspection. Totals and
rankings from a sample would be understated or unstable.

**Why a log scale?** Sales are highly skewed; on a linear axis the small values would be invisible.

**Why is December 2011 marked partial?** The data ends early in that month, so it cannot be compared
with full months.

**Mean or median order value?** Report both. A few very large orders pull the mean upward.

**What would you do next?** RFM customer segmentation, net revenue after returns, and forecasting
with more years of data.

## Before the interview
Open `outputs/results_summary.md` and learn the top country and its share, the best products,
the peak month and one recommendation.
