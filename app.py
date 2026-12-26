"""CommerceIQ — Streamlit dashboard."""
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from analytics import clean_orders, kpis, aggregate, monthly, segments, forecast

st.set_page_config(page_title="CommerceIQ", page_icon="📊", layout="wide")
st.title("CommerceIQ")
st.caption("Commerce analytics · USD · Revenue, product and customer intelligence")

with st.sidebar:
    st.header("Explore")
    uploaded = st.file_uploader("Upload your order CSV", type=["csv"])
    st.caption("Demo data is synthetic. Uploaded files are analyzed in memory.")
    with st.expander("Required CSV fields"):
        st.code("order_id,date,customer_id,product,category,region,quantity,unit_price,unit_cost")
    try:
        source = uploaded if uploaded is not None else Path(__file__).parent/"data"/"sample_orders.csv"
        df, dropped = clean_orders(pd.read_csv(source, dtype={"order_id":str,"customer_id":str}))
    except (ValueError, OSError, pd.errors.ParserError) as error:
        st.error(f"Unable to load data: {error}")
        st.stop()
    if dropped:
        st.warning(f"Excluded {dropped:,} invalid order lines.")
    dates = st.date_input("Order date", (df.date.min().date(),df.date.max().date()),
                          min_value=df.date.min().date(), max_value=df.date.max().date())
    categories = st.multiselect("Categories",sorted(df.category.unique()),default=sorted(df.category.unique()))
    regions = st.multiselect("Regions",sorted(df.region.unique()),default=sorted(df.region.unique()))
    if len(dates) != 2:
        st.info("Select both start and end dates.")
        st.stop()
    filtered = df[df.date.between(pd.Timestamp(dates[0]),pd.Timestamp(dates[1])) & df.category.isin(categories) & df.region.isin(regions)]

if filtered.empty:
    st.warning("No orders match the current filters. Try expanding the date range or selecting categories and regions.")
    st.stop()
m = kpis(filtered)
for col,(label,val) in zip(st.columns(5),[("Revenue",f"${m['revenue']:,.0f}"),("Gross profit",f"${m['profit']:,.0f}"),
        ("Orders",f"{m['orders']:,}"),("Customers",f"{m['customers']:,}"),("Avg. order value",f"${m['aov']:,.2f}")]):
    col.metric(label,val)
st.caption(f"Gross margin: {m['margin']:.1f}% · {len(filtered):,} order lines")
overview, products, customers, predictions = st.tabs(["Overview","Products & regions","Customers","Forecast"])
palette = ["#2563eb","#0d9488","#f59e0b","#8b5cf6"]
with overview:
    series=monthly(filtered)
    fig=px.line(series,x="month",y=["revenue","profit"],markers=True,color_discrete_sequence=palette,
                labels={"month":"Month","value":"USD","variable":"Metric"})
    st.subheader("Monthly performance")
    st.plotly_chart(fig,use_container_width=True)
    left,right=st.columns(2)
    with left:
        st.subheader("Revenue by category")
        st.plotly_chart(px.pie(aggregate(filtered,"category"),names="category",values="revenue",hole=.55,
                               color_discrete_sequence=palette),use_container_width=True)
    with right:
        st.subheader("Revenue by region")
        st.plotly_chart(px.bar(aggregate(filtered,"region"),x="region",y="revenue",color_discrete_sequence=palette,
                               labels={"region":"Region","revenue":"Revenue (USD)"}),use_container_width=True)
with products:
    st.subheader("Product performance")
    p=aggregate(filtered,"product")
    st.plotly_chart(px.bar(p.head(10).sort_values("revenue"),x="revenue",y="product",orientation="h",
                           color_discrete_sequence=palette,labels={"revenue":"Revenue (USD)","product":"Product"}),use_container_width=True)
    st.dataframe(p,hide_index=True,use_container_width=True)
    st.subheader("Regional breakdown")
    st.dataframe(aggregate(filtered,"region"),hide_index=True,use_container_width=True)
    st.download_button("Download product report",p.to_csv(index=False),"product_report.csv","text/csv")
with customers:
    st.subheader("Customer segments")
    rfm=segments(filtered)
    summary=rfm.groupby("segment").agg(customers=("customer_id","count"),revenue=("monetary","sum")).reset_index()
    st.plotly_chart(px.bar(summary,x="segment",y="customers",color="segment",color_discrete_sequence=palette,
                            labels={"segment":"Segment","customers":"Customers"}),use_container_width=True)
    st.dataframe(summary,hide_index=True,use_container_width=True)
    st.caption("Segments use recency, order frequency and spending relative to the filtered period. Rules are heuristic, not learned.")
    st.dataframe(rfm.sort_values("monetary",ascending=False),hide_index=True,use_container_width=True)
    st.download_button("Download customer report",rfm.to_csv(index=False),"customer_report.csv","text/csv")
with predictions:
    st.subheader("Revenue forecast")
    horizon=st.slider("Months ahead",1,6,3)
    future,mae=forecast(filtered,horizon)
    if future is None:
        st.info("Select enough data for six complete interior months to calculate a forecast.")
    else:
        fig=go.Figure()
        fig.add_scatter(x=monthly(filtered).month,y=monthly(filtered).revenue,name="Observed",mode="lines+markers",line=dict(color=palette[0]))
        fig.add_scatter(x=future.month,y=future.revenue,name="Forecast",mode="lines+markers",line=dict(color=palette[1],dash="dash"))
        fig.update_layout(yaxis_title="Revenue (USD)",xaxis_title="Month")
        st.plotly_chart(fig,use_container_width=True)
        st.metric("Historical holdout MAE",f"${mae:,.0f}")
        st.caption("Linear trend baseline; excludes first and last months from training to reduce partial-month bias. MAE is evaluated on the final two training-period months. Seasonal patterns and promotions are not modeled; predictions are indicative only.")
        st.dataframe(future,hide_index=True,use_container_width=True)
st.divider()
st.download_button("Download filtered order data",filtered.to_csv(index=False),"filtered_orders.csv","text/csv")
