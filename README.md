# CommerceIQ – E-commerce Intelligence Dashboard

A Python analytics application for exploring order-level sales, product performance, customer segments and revenue trends.

## Features
- Filter by date, category and geographic region.
- Revenue, gross profit, margin, distinct order count, customer count and average order value.
- Interactive Plotly visualizations and SQL-powered product/region summaries.
- Rule-based RFM customer segmentation.
- Monthly linear trend forecast with a chronological two-month holdout MAE.
- Upload a compatible CSV and export filtered data and summaries.

## Run locally
Requires Python 3.10+ and pip. Open Terminal in this project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed in Terminal. The bundled fictional dataset runs immediately, without credentials or external services.

## Data model

Each row represents one order line. An order can contain several products; order and customer IDs are counted distinctly.

| Column | Meaning |
|---|---|
| order_id | Order identifier |
| date | Order date in YYYY-MM-DD format |
| customer_id | Anonymous customer ID |
| product | Product name |
| category | Product category |
| region | Sales region |
| quantity | Positive integer units |
| unit_price | Selling price per unit (USD) |
| unit_cost | Cost per unit (USD) |

Sample data is simulated using a seeded random generator, and is not Daraz data or real customer data. Generate it again with `python generate_data.py`. Invalid rows are excluded and reported. Duplicate lines are not removed automatically because repeating lines may represent valid purchases. Do not upload private customer data to a public deployment.

## Metric definitions
- Revenue = quantity × unit price.
- Gross profit = quantity × (unit price − unit cost); excludes taxes, shipping, refunds, operating expenses and overhead.
- Average order value = filtered revenue / distinct filtered orders. For product/category filters, this is the selected portion of the order.
- RFM uses recency, distinct purchase frequency and monetary spend. Segment thresholds are intentionally simple and depend on the current filter.
- Forecast is a baseline linear model, not a production demand prediction. First and last months are removed to avoid partial-period training. The final two interior months form a chronological evaluation set; the model is then refit on all interior months to predict the future. It assumes zero sales for missing interior months and does not model seasonality.

## Project structure
```
app.py                Streamlit user interface
analytics.py          Validation, calculations, SQLite queries, RFM, forecast
generate_data.py      Reproducible synthetic dataset generator
data/                 Sample order data
tests/                Unit tests
.github/workflows/    Automated test configuration
```

## Testing
```bash
python -m unittest discover -s tests -v
```

## Next steps for a portfolio version
Try the dashboard using several filter combinations, verify metrics manually, and add a feature you implement yourself (such as year-over-year growth, retention cohorts, or category-level forecasting). Document your implementation choices and add your own screenshots. This project was initially scaffolded with AI assistance; update this note to accurately describe your own contributions as you develop it.

## Publish to GitHub

Create a new empty repository called `commerceiq` on GitHub. In this project directory, run:

```bash
git init -b main
git add .
git commit -m "Initialize CommerceIQ analytics dashboard"
git remote add origin https://github.com/YOUR_USERNAME/commerceiq.git
git push -u origin main
```

Replace YOUR_USERNAME with your account name. GitHub authentication is required. Alternatively, use the repository's Upload files option and upload the extracted project files (not the ZIP itself). Do not publish secrets, private data, or confidential employer information.
