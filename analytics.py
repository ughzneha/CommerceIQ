"""Data validation, SQLite aggregation, and business analysis."""
import sqlite3
import numpy as np
import pandas as pd

FIELDS = ["order_id", "date", "customer_id", "product", "category", "region", "quantity", "unit_price", "unit_cost"]
TEXT = ["order_id", "customer_id", "product", "category", "region"]

def clean_orders(raw):
    missing = set(FIELDS) - set(raw.columns)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    df = raw[FIELDS].copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.normalize()
    for col in TEXT:
        df[col] = df[col].astype("string").str.strip().replace("", pd.NA)
    for col in ["quantity", "unit_price", "unit_cost"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    valid = df.notna().all(axis=1) & np.isfinite(df[["quantity","unit_price","unit_cost"]]).all(axis=1)
    valid &= (df.quantity > 0) & (df.quantity % 1 == 0) & (df.unit_price >= 0) & (df.unit_cost >= 0)
    df = df.loc[valid].copy()
    if df.empty:
        raise ValueError("No valid order lines remain.")
    df["quantity"] = df.quantity.astype(int)
    df["revenue"] = df.quantity * df.unit_price
    df["profit"] = df.quantity * (df.unit_price - df.unit_cost)
    return df, len(raw) - len(df)

def kpis(df):
    revenue = float(df.revenue.sum())
    profit = float(df.profit.sum())
    orders = int(df.order_id.nunique())
    return dict(revenue=revenue, profit=profit, orders=orders,
                customers=int(df.customer_id.nunique()),
                aov=revenue/orders if orders else 0,
                margin=100*profit/revenue if revenue else 0)

def aggregate(df, group):
    if group not in ("product", "category", "region"):
        raise ValueError("Unsupported grouping")
    with sqlite3.connect(":memory:") as con:
        df[["order_id", group, "quantity", "revenue", "profit"]].to_sql("orders", con, index=False)
        return pd.read_sql_query(f"""SELECT {group}, SUM(quantity) AS units,
            COUNT(DISTINCT order_id) AS orders, SUM(revenue) AS revenue,
            SUM(profit) AS profit FROM orders GROUP BY {group}
            ORDER BY revenue DESC""", con)

def monthly(df):
    if df.empty:
        return pd.DataFrame(columns=["month","revenue","profit"])
    return (df.set_index("date")[["revenue","profit"]].resample("MS").sum()
            .rename_axis("month").reset_index())

def segments(df):
    """Transparent rule-based RFM segments using the end of the filtered period."""
    if df.empty:
        return pd.DataFrame(columns=["customer_id","recency","frequency","monetary","segment"])
    end = df.date.max() + pd.Timedelta(days=1)
    rfm = df.groupby("customer_id").agg(last=("date","max"), frequency=("order_id","nunique"),
                                        monetary=("revenue","sum")).reset_index()
    rfm["recency"] = (end - rfm["last"]).dt.days
    rfm["segment"] = np.select(
        [(rfm.recency > 90), (rfm.frequency >= 3) & (rfm.monetary >= rfm.monetary.median()),
         (rfm.frequency == 1)], ["At risk","High value","One-time"], default="Returning")
    return rfm.drop(columns="last")

def forecast(df, months=3):
    """Fit linear trend to complete interior months; hold out last two for MAE."""
    from sklearn.linear_model import LinearRegression
    series = monthly(df).iloc[1:-1].reset_index(drop=True)
    if len(series) < 6:
        return None, None
    x = np.arange(len(series)).reshape(-1,1)
    y = series.revenue.to_numpy()
    evaluator = LinearRegression().fit(x[:-2], y[:-2])
    mae = float(np.abs(y[-2:] - np.maximum(0, evaluator.predict(x[-2:]))).mean())
    model = LinearRegression().fit(x,y)
    # Start in the month following the last complete month.
    dates = pd.date_range(series.month.iloc[-1] + pd.offsets.MonthBegin(1), periods=months+1, freq="MS")
    preds = np.maximum(0, model.predict(np.arange(len(series), len(series)+months+1).reshape(-1,1)))
    return pd.DataFrame({"month": dates[1:], "revenue": preds[1:]}), mae
