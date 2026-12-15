# %% [markdown]
# # Online Retail Sales Data Analysis Using Python
#
# **Dataset:** [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail),
# transactions of a UK-based online retailer from December 2010 to December 2011.
#
# **Workflow:** load → clean → engineer features → explore → analyse countries → visualise → conclude.

# %% [markdown]
# ## 0. Setup

# %%
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

import matplotlib

if "ipykernel" not in sys.modules:  # plain script: save charts without opening windows
    matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

try:
    from IPython.display import display
except ImportError:
    display = print

try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:  # __file__ does not exist inside Jupyter
    BASE_DIR = Path.cwd()

DATA_PATH = Path(os.environ.get("ONLINE_RETAIL_PATH", BASE_DIR / "data" / "Online Retail.xlsx"))
DATA_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
CHART_DIR = BASE_DIR / "visualizations"
OUTPUT_DIR = BASE_DIR / "outputs"
CHART_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

RANDOM_STATE = 42
BAR_COLOR = "#2a78d6"

pd.set_option("display.float_format", lambda value: f"{value:,.2f}")
pd.set_option("display.width", 140)
sns.set_theme(style="whitegrid", rc={"grid.color": "#e8e8e6", "axes.edgecolor": "#c9c9c5",
                                     "figure.facecolor": "white", "axes.titleweight": "bold",
                                     "axes.titlesize": 14, "axes.labelsize": 11})

# %% [markdown]
# ## 1. Data Loading
# If the Excel file is not in `data/`, it is downloaded from UCI.

# %%
REQUIRED_COLUMNS = ["InvoiceNo", "StockCode", "Description", "Quantity",
                    "InvoiceDate", "UnitPrice", "CustomerID", "Country"]


def download_dataset(target: Path) -> None:
    """Download the official UCI archive and extract the Excel file."""
    target.parent.mkdir(parents=True, exist_ok=True)
    archive = target.parent / "online_retail.zip"
    try:
        print(f"Downloading dataset from {DATA_URL} ...")
        urllib.request.urlretrieve(DATA_URL, archive)
        with zipfile.ZipFile(archive) as bundle:
            target.write_bytes(bundle.read("Online Retail.xlsx"))
    except (OSError, KeyError, zipfile.BadZipFile) as error:
        raise FileNotFoundError(
            f"Could not download the dataset ({error}).\n"
            f"Download it manually from https://archive.ics.uci.edu/dataset/352/online+retail "
            f"and place 'Online Retail.xlsx' at: {target}"
        ) from error
    finally:
        archive.unlink(missing_ok=True)


def load_data(path: Path) -> pd.DataFrame:
    """Load the Excel file and confirm that the expected columns are present."""
    if not path.exists():
        download_dataset(path)
    print("Reading Excel file (this can take a minute or two) ...")
    frame = pd.read_excel(path, engine="openpyxl", dtype={"InvoiceNo": str, "StockCode": str})
    missing = sorted(set(REQUIRED_COLUMNS) - set(frame.columns))
    if missing:
        raise ValueError(f"The file is missing required columns: {missing}")
    if frame.empty:
        raise ValueError("The file contains no records.")
    return frame


raw_data = load_data(DATA_PATH)

# %%
print("First five rows")
display(raw_data.head())
print(f"Shape: {raw_data.shape[0]:,} rows x {raw_data.shape[1]} columns")
print("Columns:", list(raw_data.columns))
print("\nData types")
display(raw_data.dtypes.to_frame("dtype"))

# %% [markdown]
# ### 10% random sample
# A fixed `random_state` gives the same sample on every run. It is useful for quick inspection.
# All business figures below use the **full** cleaned data, so that totals are not understated.

# %%
sample_data = raw_data.sample(frac=0.10, random_state=RANDOM_STATE)
print(f"Sample size: {len(sample_data):,} rows")
display(sample_data.head())

# %% [markdown]
# ## 2. Data Cleaning

# %%
missing_summary = pd.DataFrame({
    "missing_values": raw_data.isna().sum(),
    "percent": raw_data.isna().mean() * 100,
})
display(missing_summary)
print(f"Exact duplicate rows: {raw_data.duplicated().sum():,}")

# %% [markdown]
# **Decisions**
#
# - `CustomerID` is often blank, but country and product analysis do not need it, so those rows are **kept**.
# - Rows missing an invoice number, product, quantity, date, price or country are removed.
# - Invoices starting with `C` are cancellations; those starting with `A` are accounting adjustments. Both are removed.
# - Exact duplicate rows are **kept**: the data has no line ID, so a repeated line may be a genuine repeat scan.

# %%
def standardise_types(frame: pd.DataFrame) -> pd.DataFrame:
    """Trim text and convert dates and numbers. Unparseable values become missing."""
    result = frame.copy()
    for column in ["InvoiceNo", "StockCode", "Description", "Country"]:
        text = result[column].astype("string").str.strip()
        result[column] = text.replace("", pd.NA)
    result["InvoiceDate"] = pd.to_datetime(result["InvoiceDate"], errors="coerce")
    result["Quantity"] = pd.to_numeric(result["Quantity"], errors="coerce")
    result["UnitPrice"] = pd.to_numeric(result["UnitPrice"], errors="coerce")
    return result


def clean_data(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply the cleaning rules in order and record how many rows each one removes."""
    log = [("Raw data", 0, len(frame))]

    def keep(data, mask, step):
        kept = data[mask.fillna(False).astype(bool)]
        log.append((step, len(data) - len(kept), len(kept)))
        return kept

    data = frame
    essential = ["InvoiceNo", "StockCode", "Description", "Quantity",
                 "InvoiceDate", "UnitPrice", "Country"]
    data = keep(data, data[essential].notna().all(axis=1), "Missing essential values")
    data = keep(data, ~data["InvoiceNo"].str.upper().str.startswith("C"), "Cancelled invoices")
    data = keep(data, ~data["InvoiceNo"].str.upper().str.startswith("A"), "Accounting adjustments")
    data = keep(data, data["Quantity"] > 0, "Zero or negative quantity")
    data = keep(data, data["UnitPrice"] > 0, "Zero or negative price")
    return data.copy(), pd.DataFrame(log, columns=["step", "rows_removed", "rows_remaining"])


typed_data = standardise_types(raw_data)
clean, cleaning_log = clean_data(typed_data)
if clean.empty:
    raise ValueError("No records remain after cleaning. Check the input file.")
clean["Quantity"] = clean["Quantity"].astype("int64")
clean["UnitPrice"] = clean["UnitPrice"].astype("float64")

display(cleaning_log)
print(f"Records before cleaning: {len(raw_data):,}")
print(f"Records after cleaning : {len(clean):,}")

# %% [markdown]
# ## 3. Feature Engineering

# %%
clean["Revenue"] = clean["Quantity"] * clean["UnitPrice"]
clean["Year"] = clean["InvoiceDate"].dt.year
clean["Month"] = clean["InvoiceDate"].dt.month
clean["Day"] = clean["InvoiceDate"].dt.day
clean["YearMonth"] = clean["InvoiceDate"].dt.to_period("M")
display(clean[["InvoiceNo", "Quantity", "UnitPrice", "Revenue", "InvoiceDate",
               "Year", "Month", "Day"]].head())

# %% [markdown]
# ## 4. Exploratory Data Analysis

# %%
total_revenue = clean["Revenue"].sum()
total_orders = clean["InvoiceNo"].nunique()
total_units = int(clean["Quantity"].sum())
order_values = clean.groupby("InvoiceNo")["Revenue"].sum()

kpis = pd.DataFrame({
    "Metric": ["Total revenue (GBP)", "Total orders", "Total units sold", "Distinct stock codes",
               "Identified customers", "Countries", "Mean order value (GBP)",
               "Median order value (GBP)"],
    "Value": [f"{total_revenue:,.2f}", f"{total_orders:,}", f"{total_units:,}",
              f"{clean['StockCode'].nunique():,}", f"{clean['CustomerID'].nunique():,}",
              f"{clean['Country'].nunique():,}", f"{order_values.mean():,.2f}",
              f"{order_values.median():,.2f}"],
})
display(kpis)
display(clean[["Quantity", "UnitPrice", "Revenue"]].describe())

# %% [markdown]
# ### Top-selling products
# Postage, fees, manual adjustments and gift vouchers are not products, so they are left out of
# the product ranking. They remain in the revenue totals.

# %%
NON_PRODUCT_CODES = {"POST", "DOT", "M", "D", "C2", "S", "B", "PADS", "CRUK",
                     "BANK CHARGES", "AMAZONFEE"}
codes = clean["StockCode"].str.upper()
is_product = ~(codes.isin(NON_PRODUCT_CODES) | codes.str.startswith("GIFT"))
print(f"Revenue from non-product lines: GBP {clean.loc[~is_product, 'Revenue'].sum():,.2f}")

products = clean[is_product].groupby("StockCode").agg(
    Description=("Description", lambda names: names.mode().iat[0]),
    UnitsSold=("Quantity", "sum"),
    Revenue=("Revenue", "sum"),
    Orders=("InvoiceNo", "nunique"),
)
top_by_units = products.nlargest(10, "UnitsSold")
top_by_revenue = products.nlargest(10, "Revenue")
print("\nTop 10 products by units sold")
display(top_by_units)
print("\nTop 10 products by revenue")
display(top_by_revenue)

# %% [markdown]
# ### Data-quality check: sales that were later cancelled
# Removing `C` invoices deletes the cancellation line, but the **original sale stays**.
# Here each cancellation is matched to a sale with the same customer, product, price and quantity
# to measure how much this could inflate revenue. It is an estimate: partial returns do not match.

# %%
MATCH_KEYS = ["CustomerID", "StockCode", "UnitPrice", "Quantity"]
cancelled = typed_data[typed_data["InvoiceNo"].str.startswith("C", na=False)
                       & typed_data["CustomerID"].notna()].copy()
cancelled["Quantity"] = -cancelled["Quantity"]
cancel_counts = cancelled.groupby(MATCH_KEYS).size().rename("cancellations").reset_index()
sales = clean[clean["CustomerID"].notna()].copy()
sales["occurrence"] = sales.groupby(MATCH_KEYS).cumcount()
matched = sales.merge(cancel_counts, on=MATCH_KEYS)
matched = matched[matched["occurrence"] < matched["cancellations"]]
matched_value = matched["Revenue"].sum()
print(f"Matched sale lines: {len(matched):,}, worth GBP {matched_value:,.2f} "
      f"({matched_value / total_revenue:.1%} of revenue)")
display(matched.nlargest(5, "Revenue")[["InvoiceNo", "Description", "Quantity",
                                        "UnitPrice", "Revenue", "Country"]])

# %% [markdown]
# ## 5. Business Analysis: revenue by country

# %%
country_sales = clean.groupby("Country").agg(
    Revenue=("Revenue", "sum"),
    Orders=("InvoiceNo", "nunique"),
    UnitsSold=("Quantity", "sum"),
    Customers=("CustomerID", "nunique"),
).sort_values("Revenue", ascending=False)
country_sales["AvgOrderValue"] = country_sales["Revenue"] / country_sales["Orders"]
country_sales["RevenueSharePct"] = country_sales["Revenue"] / total_revenue * 100
top_countries = country_sales.head(10)

print("Top 10 countries by total revenue (GBP)")
display(top_countries)
country_sales.to_csv(OUTPUT_DIR / "country_sales.csv")
top_by_units.to_csv(OUTPUT_DIR / "top_products_by_units.csv")
top_by_revenue.to_csv(OUTPUT_DIR / "top_products_by_revenue.csv")
cleaning_log.to_csv(OUTPUT_DIR / "cleaning_log.csv", index=False)

# %% [markdown]
# ## 6. Data Visualization
# Every chart is shown here and saved as a PNG in `visualizations/`.

# %%
def money(value, _position=None) -> str:
    """Format a number as a compact pound amount."""
    if abs(value) >= 1e6:
        return f"£{value / 1e6:,.1f}M"
    if abs(value) >= 1e3:
        return f"£{value / 1e3:,.1f}".removesuffix(".0") + "K"
    return f"£{value:,.0f}"


def count(value, _position=None) -> str:
    return f"{value:,.0f}"


def save_chart(figure, filename: str) -> None:
    figure.tight_layout()
    figure.savefig(CHART_DIR / filename, dpi=160, bbox_inches="tight")
    plt.show()
    plt.close(figure)


def ranked_bar_chart(values: pd.Series, title: str, xlabel: str, formatter, filename: str) -> None:
    """Horizontal bar chart, largest value at the top, with value labels."""
    figure, axis = plt.subplots(figsize=(11, 6))
    sns.barplot(x=values.to_numpy(), y=list(values.index), orient="h", color=BAR_COLOR, ax=axis)
    axis.bar_label(axis.containers[0], labels=[formatter(v) for v in values], padding=4, fontsize=9)
    axis.xaxis.set_major_formatter(FuncFormatter(formatter))
    axis.set(title=title, xlabel=xlabel, ylabel="")
    axis.margins(x=0.12)
    axis.grid(axis="y", visible=False)
    save_chart(figure, filename)


ranked_bar_chart(top_countries["Revenue"], "Top 10 Countries by Total Revenue",
                 "Revenue (GBP)", money, "01_top10_countries_revenue.png")

# %% [markdown]
# Order values are very skewed (a few huge orders), so a logarithmic x-axis is used.

# %%
figure, axes = plt.subplots(1, 2, figsize=(13, 5))
panels = [(clean["Revenue"], "Revenue per invoice line", "Invoice lines"),
          (order_values, "Revenue per order", "Orders")]
for axis, (values, title, ylabel) in zip(axes, panels):
    sns.histplot(x=values.to_numpy(), bins=50, log_scale=True, color=BAR_COLOR, ax=axis)
    axis.axvline(values.median(), color="#333333", linestyle="--", linewidth=1.5,
                 label=f"Median £{values.median():,.2f}")
    axis.set(title=title, xlabel="Revenue (GBP, log scale)", ylabel=ylabel)
    axis.yaxis.set_major_formatter(FuncFormatter(count))
    axis.legend()
save_chart(figure, "02_revenue_distribution.png")

# %% [markdown]
# A month is flagged as partial when the data starts after its first day or ends more than two
# days before its last day. Partial months must not be compared directly with full ones.

# %%
monthly = clean.groupby("YearMonth").agg(Revenue=("Revenue", "sum"),
                                         Orders=("InvoiceNo", "nunique"))
first_date, last_date = clean["InvoiceDate"].min(), clean["InvoiceDate"].max()
monthly["Partial"] = [
    (month == first_date.to_period("M") and first_date.day > 1)
    or (month == last_date.to_period("M") and last_date.day < month.days_in_month - 2)
    for month in monthly.index
]
display(monthly)
monthly.to_csv(OUTPUT_DIR / "monthly_sales.csv")

labels = [month.strftime("%b %Y") + ("*" if partial else "")
          for month, partial in zip(monthly.index, monthly["Partial"])]
figure, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
for axis, column, title, formatter in [(axes[0], "Revenue", "Monthly Revenue", money),
                                       (axes[1], "Orders", "Monthly Orders", count)]:
    sns.lineplot(x=labels, y=monthly[column].to_numpy(), marker="o", markersize=8,
                 linewidth=2, color=BAR_COLOR, sort=False, ax=axis)
    axis.yaxis.set_major_formatter(FuncFormatter(formatter))
    axis.set(title=title, ylabel=column)
    axis.set_ylim(bottom=0)
axes[1].set_xlabel(f"Month (* partial month; data runs {first_date:%d %b %Y} to {last_date:%d %b %Y})")
axes[1].tick_params(axis="x", rotation=45)
save_chart(figure, "03_monthly_sales_trend.png")

# %%
for table, column, title, xlabel, formatter, filename in [
    (top_by_units, "UnitsSold", "Top 10 Selling Products (Units)", "Units sold",
     count, "04_top10_products_units.png"),
    (top_by_revenue, "Revenue", "Top 10 Products by Revenue", "Revenue (GBP)",
     money, "05_top10_products_revenue.png"),
]:
    series = table.set_index(table["Description"] + " (" + table.index + ")")[column]
    ranked_bar_chart(series, title, xlabel, formatter, filename)

# %% [markdown]
# ### Country-wise comparison
# One country can dwarf the rest, so this chart uses a logarithmic scale and dots instead of bars.

# %%
figure, axes = plt.subplots(1, 2, figsize=(14, max(6, 0.28 * len(country_sales))), sharey=True)
for axis, column, title, formatter in [
    (axes[0], "Revenue", "Total revenue by country", money),
    (axes[1], "AvgOrderValue", "Average order value by country", money),
]:
    sns.scatterplot(x=country_sales[column].to_numpy(), y=list(country_sales.index),
                    color=BAR_COLOR, s=70, ax=axis)
    axis.set_xscale("log")
    low, high = country_sales[column].min(), country_sales[column].max()
    steps = (1.0,) if high / low > 100 else (1.0, 2.0, 5.0) if high / low > 3 else tuple(np.arange(1, 10, 0.5))
    axis.xaxis.set_major_locator(LogLocator(subs=steps))
    axis.xaxis.set_major_formatter(FuncFormatter(money))
    axis.xaxis.set_minor_formatter(NullFormatter())
    axis.set(title=title, xlabel="GBP (log scale)", ylabel="")
save_chart(figure, "06_country_comparison.png")

# %% [markdown]
# ## 7. Insights and Conclusion
# The text below is built from the calculated values, so it always matches the data that was loaded.

# %%
leader = country_sales.index[0]
leader_share = country_sales["RevenueSharePct"].iat[0]
others = country_sales.iloc[1:6]
full_months = monthly[~monthly["Partial"]]
if full_months.empty:
    full_months = monthly
peak_month, low_month = full_months["Revenue"].idxmax(), full_months["Revenue"].idxmin()
autumn = full_months[full_months.index.month.isin([9, 10, 11])]["Revenue"].mean()
rest = full_months[~full_months.index.month.isin([9, 10, 11, 12])]["Revenue"].mean()
best_units, best_revenue = top_by_units.iloc[0], top_by_revenue.iloc[0]

insights = [
    f"**Highest revenue:** {leader}, with £{country_sales['Revenue'].iat[0]:,.2f} "
    f"({leader_share:.1f}% of £{total_revenue:,.2f}).",
    f"**Next five markets:** " + ", ".join(
        f"{name} ({money(row.Revenue)})" for name, row in others.iterrows()) + ".",
    f"**Best seller by units:** {best_units['Description']} ({best_units['UnitsSold']:,.0f} units).",
    f"**Best product by revenue:** {best_revenue['Description']} ({money(best_revenue['Revenue'])}).",
    f"**Peak full month:** {peak_month.strftime('%B %Y')} ({money(full_months['Revenue'].max())}); "
    f"**lowest:** {low_month.strftime('%B %Y')} ({money(full_months['Revenue'].min())}).",
]
if pd.notna(autumn) and pd.notna(rest):
    insights.append(f"**Seasonality:** average monthly revenue was {money(autumn)} in Sep–Nov "
                    f"against {money(rest)} in other full months ({autumn / rest - 1:+.0%}).")
insights.append(f"**Data caveat:** about £{matched_value:,.0f} of sales match a later or earlier "
                f"cancellation, so revenue may be overstated by that amount.")

recommendations = [
    f"Reduce dependence on one market: {leader} gives {leader_share:.1f}% of revenue. "
    f"Test targeted campaigns in {', '.join(others.index[:3])}.",
    "Plan stock and staffing for the strongest months shown in the trend chart, "
    "and confirm the pattern with more than one year of data.",
    f"Keep the top products in stock, starting with {best_revenue['Description']}.",
    "Review large and cancelled orders before they are counted in sales reports.",
    "Record CustomerID at checkout to allow retention and customer-segment analysis.",
]

summary = ("# Results Summary\n\n## Insights\n\n" + "\n".join(f"- {item}" for item in insights)
           + "\n\n## Recommendations\n\n" + "\n".join(f"- {item}" for item in recommendations) + "\n")
(OUTPUT_DIR / "results_summary.md").write_text(summary, encoding="utf-8")
print(summary)

# %% [markdown]
# ## Limitations
#
# - About one year of data, so seasonality cannot be confirmed across years.
# - Revenue is gross sales: partial returns are not netted off.
# - There is no cost data, so profit cannot be measured.
