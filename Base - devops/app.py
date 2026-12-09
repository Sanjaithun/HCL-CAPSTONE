
import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="SalesFlow Dashboard",
    page_icon="📊",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "sales.db"

st.title("📊 SalesFlow - ETL Analytics Dashboard")
st.caption("Sales data processed using Python ETL and SQLite")

@st.cache_data
def load_data():
    with sqlite3.connect(DATABASE) as conn:
        return pd.read_sql_query(
            "SELECT * FROM sales", conn
        )

try:
    df = load_data()

    # KPI calculations
    total_revenue = df["revenue"].sum()
    total_orders = df["order_id"].nunique()
    total_quantity = df["quantity"].sum()
    avg_order_value = (
        total_revenue / total_orders
        if total_orders else 0
    )

    # KPI cards
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Revenue", f"₹{total_revenue:,.0f}")
    col2.metric("Total Orders", f"{total_orders:,}")
    col3.metric("Units Sold", f"{total_quantity:,}")
    col4.metric("Average Order Value", f"₹{avg_order_value:,.0f}")

    st.divider()

    # Revenue by product
    st.subheader("Revenue by Product")

    product_sales = (
        df.groupby("product", as_index=False)["revenue"]
        .sum()
        .sort_values("revenue", ascending=False)
    )

    fig1 = px.bar(
        product_sales,
        x="product",
        y="revenue",
        color="product",
        title="Product-wise Revenue"
    )

    st.plotly_chart(fig1, use_container_width=True)

    # Revenue by region
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Revenue by Region")

        region_sales = (
            df.groupby("region", as_index=False)["revenue"]
            .sum()
        )

        fig2 = px.pie(
            region_sales,
            names="region",
            values="revenue",
            hole=0.4
        )

        st.plotly_chart(fig2, use_container_width=True)

    with col2:
        st.subheader("Revenue by Category")

        category_sales = (
            df.groupby("category", as_index=False)["revenue"]
            .sum()
        )

        fig3 = px.bar(
            category_sales,
            x="category",
            y="revenue",
            color="category"
        )

        st.plotly_chart(fig3, use_container_width=True)

    # Data table
    st.divider()
    st.subheader("Processed Sales Records")

    st.dataframe(df, use_container_width=True)

    st.success("Dashboard loaded successfully!")

except Exception as error:
    st.error(f"Dashboard error: {error}")
    st.info("Run python etl.py first to generate sales.db.")
