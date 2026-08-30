import streamlit as st
import pandas as pd
import plotly.express as px


# ---------------------------------------------------------
# Page configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="Bank Transaction Analyzer",
    page_icon="💰",
    layout="wide"
)


# ---------------------------------------------------------
# Category keywords
# ---------------------------------------------------------
CATEGORY_KEYWORDS = {
    "UBER": "Transport",
    "GROCERY": "Food",
    "Garden": "Home & Garden",
    "Food": "Food",
    "Kitchen": "Home & Kitchen",
    "Outdoor": "Outdoor & Sports",
    "Sports": "Outdoor & Sports",
    "Computers": "Electronics",
    "Health": "Health & Beauty",
    "Music": "Entertainment",
    "Automotive": "Automotive",
    "Baby": "Baby Products",
    "Home": "Home Goods",
    "Books": "Books & Media",
}


# ---------------------------------------------------------
# Categorization function
# ---------------------------------------------------------
def categorize_transaction(description):
    if pd.isna(description):
        return "Unknown"

    description = str(description).lower()

    for keyword, category in CATEGORY_KEYWORDS.items():
        if keyword.lower() in description:
            return category

    return "Other"


# ---------------------------------------------------------
# Clean and prepare uploaded data
# ---------------------------------------------------------
def prepare_data(df):

    # Handle the column names in your original CSV
    df.rename(
        columns={
            "descreption": "description",
            "data": "Date"
        },
        inplace=True
    )

    # Make column names lowercase except Date
    # This makes the app a little more robust
    column_map = {col: col.strip() for col in df.columns}
    df.rename(columns=column_map, inplace=True)

    # Check required columns
    required_columns = {"description", "Date", "amount"}

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing required columns: {', '.join(missing)}"
        )

    # Convert Date
    df["Date"] = pd.to_datetime(
        df["Date"],
        format="%d/%m/%Y",
        errors="coerce"
    )

    # Convert amount to numeric
    df["amount"] = (
        df["amount"]
        .astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )

    df["amount"] = pd.to_numeric(
        df["amount"],
        errors="coerce"
    )

    # Categorize transactions
    df["transaction_category"] = (
        df["description"]
        .apply(categorize_transaction)
    )

    # Remove rows where Date or amount couldn't be parsed
    df = df.dropna(subset=["Date", "amount"])

    # Month column
    df["year_month"] = df["Date"].dt.to_period("M").astype(str)

    return df


# ---------------------------------------------------------
# App title
# ---------------------------------------------------------
st.title("💰 Bank Transaction Analyzer")

st.markdown(
    """
    Upload a bank transaction CSV to automatically categorize
    transactions and explore spending patterns.
    """
)


# ---------------------------------------------------------
# Sidebar - file upload
# ---------------------------------------------------------
st.sidebar.header("Upload Data")

uploaded_file = st.sidebar.file_uploader(
    "Choose a CSV file",
    type=["csv"]
)


# ---------------------------------------------------------
# Stop until a file is uploaded
# ---------------------------------------------------------
if uploaded_file is None:

    st.info("👈 Upload a CSV file from the sidebar to begin.")

    st.markdown(
        """
        ### Expected columns

        Your CSV should contain:

        - `Date` (or `data`)
        - `description` (or `descreption`)
        - `amount`

        Example:

        | Date | description | amount |
        |---|---|---:|
        | 01/01/2026 | UBER TRIP | $25.50 |
        | 02/01/2026 | GROCERY STORE | $85.20 |
        | 03/01/2026 | MUSIC SUBSCRIPTION | $12.99 |
        """
    )

    st.stop()


# ---------------------------------------------------------
# Load CSV
# ---------------------------------------------------------
try:

    df = pd.read_csv(uploaded_file)

    df = prepare_data(df)

except Exception as e:

    st.error(f"Could not process the CSV: {e}")

    st.stop()


# ---------------------------------------------------------
# Sidebar - category filter
# ---------------------------------------------------------
st.sidebar.header("Filters")

categories = sorted(
    df["transaction_category"].dropna().unique()
)

selected_categories = st.sidebar.multiselect(
    "Select categories",
    options=categories,
    default=categories
)


# Apply category filter
filtered_df = df[
    df["transaction_category"].isin(selected_categories)
].copy()


# ---------------------------------------------------------
# Date filter
# ---------------------------------------------------------
min_date = df["Date"].min().date()
max_date = df["Date"].max().date()

selected_dates = st.sidebar.date_input(
    "Date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if len(selected_dates) == 2:

    start_date, end_date = selected_dates

    filtered_df = filtered_df[
        (filtered_df["Date"].dt.date >= start_date)
        & (filtered_df["Date"].dt.date <= end_date)
    ]


# ---------------------------------------------------------
# Dashboard metrics
# ---------------------------------------------------------
st.subheader("Overview")

total_transactions = len(filtered_df)
total_spending = filtered_df["amount"].sum()
average_transaction = (
    filtered_df["amount"].mean()
    if total_transactions > 0
    else 0
)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Transactions",
        f"{total_transactions:,}"
    )

with col2:
    st.metric(
        "Total Amount",
        f"${total_spending:,.2f}"
    )

with col3:
    st.metric(
        "Average Transaction",
        f"${average_transaction:,.2f}"
    )


# ---------------------------------------------------------
# Show filtered data
# ---------------------------------------------------------
st.subheader("Transactions")

st.dataframe(
    filtered_df[
        [
            "Date",
            "description",
            "amount",
            "transaction_category"
        ]
    ].sort_values("Date", ascending=False),
    use_container_width=True,
    hide_index=True
)


# ---------------------------------------------------------
# Category spending
# ---------------------------------------------------------
st.subheader("Spending by Category")

if not filtered_df.empty:

    category_spending = (
        filtered_df
        .groupby("transaction_category")["amount"]
        .sum()
        .reset_index()
        .sort_values("amount", ascending=False)
    )

    fig_category = px.bar(
        category_spending,
        x="transaction_category",
        y="amount",
        color="transaction_category",
        title="Total Amount by Category",
        labels={
            "transaction_category": "Category",
            "amount": "Total Amount ($)"
        },
        text_auto=".2f"
    )

    fig_category.update_layout(
        showlegend=False,
        xaxis_tickangle=-45
    )

    st.plotly_chart(
        fig_category,
        use_container_width=True
    )

else:
    st.warning("No transactions match the selected filters.")


# ---------------------------------------------------------
# Monthly spending
# ---------------------------------------------------------
st.subheader("Monthly Spending Trend")

if not filtered_df.empty:

    spending_per_month = (
        filtered_df
        .groupby("year_month")["amount"]
        .sum()
        .reset_index()
    )

    fig_monthly = px.line(
        spending_per_month,
        x="year_month",
        y="amount",
        markers=True,
        title="Monthly Spending Trend",
        labels={
            "year_month": "Month",
            "amount": "Total Amount ($)"
        }
    )

    fig_monthly.update_layout(
        hovermode="x unified"
    )

    st.plotly_chart(
        fig_monthly,
        use_container_width=True
    )


# ---------------------------------------------------------
# Monthly spending by category
# ---------------------------------------------------------
st.subheader("Monthly Spending by Category")

if not filtered_df.empty:

    monthly_category = (
        filtered_df
        .groupby(
            ["year_month", "transaction_category"]
        )["amount"]
        .sum()
        .reset_index()
    )

    fig_monthly_category = px.bar(
        monthly_category,
        x="year_month",
        y="amount",
        color="transaction_category",
        barmode="group",
        title="Monthly Spending by Category",
        labels={
            "year_month": "Month",
            "amount": "Total Amount ($)",
            "transaction_category": "Category"
        }
    )

    st.plotly_chart(
        fig_monthly_category,
        use_container_width=True
    )


# ---------------------------------------------------------
# Download filtered data
# ---------------------------------------------------------
st.subheader("Export")

csv_data = filtered_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Download Filtered Transactions",
    data=csv_data,
    file_name="filtered_transactions.csv",
    mime="text/csv"
)
