# Online Retail Sales Data Analysis Using Python

Data cleaning, exploratory analysis, business metrics and visualisation of the
[UCI Online Retail Dataset](https://archive.ics.uci.edu/dataset/352/online+retail):
500,000+ transactions of a UK-based online retailer, December 2010 to December 2011.

## Features
- Loads the original Excel file, with automatic download and clear error messages
- Reproducible 10% random sample
- Cleaning with a step-by-step log of rows removed
- Revenue, year, month and day features
- KPIs, top products and revenue by country
- Check for sales that were later cancelled
- Six charts saved as PNG
- Insights and recommendations generated from the calculated values

## Tech stack
Python 3.9+, Pandas, NumPy, Matplotlib, Seaborn, Jupyter Notebook

## Project structure
```
Online_Retail_Analysis/
├── Online_Retail_Analysis.ipynb
├── Online_Retail_Analysis.py
├── requirements.txt
├── README.md
├── data/              # Excel file goes here (not committed)
├── visualizations/    # generated PNG charts
└── outputs/           # generated CSV tables and results_summary.md
```

## Installation
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Execution
1. Download the dataset from the UCI page, unzip it and put `Online Retail.xlsx` in `data/`
   (or let the code download it).
2. Run the notebook: `jupyter notebook Online_Retail_Analysis.ipynb`, then **Run All**.
3. Or run the script: `python Online_Retail_Analysis.py`

A file stored elsewhere can be used by setting the `ONLINE_RETAIL_PATH` environment variable.

## Method
| Step | Rule |
|---|---|
| Missing data | Drop rows lacking invoice, product, quantity, date, price or country; keep blank `CustomerID` |
| Cancellations | Drop invoices starting with `C` |
| Adjustments | Drop invoices starting with `A` |
| Invalid values | Drop quantity ≤ 0 and unit price ≤ 0 |
| Duplicates | Counted and kept (no line ID to prove they are errors) |
| Product ranking | Excludes postage, fees, manual entries and vouchers |
| Revenue | `Quantity × UnitPrice`, in GBP, on the full cleaned data |

## Results
| Output | File |
|---|---|
| Insights and recommendations | `outputs/results_summary.md` |
| Country table | `outputs/country_sales.csv` |
| Monthly sales | `outputs/monthly_sales.csv` |
| Top products | `outputs/top_products_by_units.csv`, `outputs/top_products_by_revenue.csv` |
| Cleaning log | `outputs/cleaning_log.csv` |
| Charts | `visualizations/*.png` |

## Limitations
One year of data, gross revenue (partial returns not netted off) and no cost or profit information.

## Dataset citation
Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5BW33 (CC BY 4.0)

## Visualizations

### 1. Top 10 Countries by Revenue
![Top 10 Countries by Revenue](./visualizations/01_top10_countries_revenue.png)

### 2. Revenue Distribution
![Revenue Distribution](./visualizations/02_revenue_distribution.png)

### 3. Monthly Sales Trend
![Monthly Sales Trend](./visualizations/03_monthly_sales_trend.png)

### 4. Top 10 Products by Units Sold
![Top 10 Products by Units Sold](./visualizations/04_top10_products_units.png)

### 5. Top 10 Products by Revenue
![Top 10 Products by Revenue](./visualizations/05_top10_products_revenue.png)

### 6. Country-wise Sales Comparison
![Country-wise Sales Comparison](./visualizations/06_country_comparison.png)