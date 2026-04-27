from datetime import date, timedelta
import pandas as pd
import streamlit as st
import altair as alt

st.set_page_config(
    page_title="AI Spend Dashboard",
    page_icon=":material/psychology:",
    layout="wide",
)

CHART_HEIGHT = 340
PRESET_RANGES = {
    "7D": 7, "14D": 14, "30D": 30, "60D": 60, "90D": 90,
    "QTD": "QTD", "MTD": "MTD", "YTD": "YTD", "Custom": "Custom",
}

AI_SERVICES = [
    "AI Functions (AISQL)",
    "Cortex Agents",
    "Cortex Analyst",
    "Cortex Search",
    "Cortex Code (CLI)",
    "Cortex Code (Snowsight)",
    "Snowflake Intelligence",
    "Model Training (Fine-Tuning)",
    "Provisioned Throughput (PTU)",
]

SERVICE_ICONS = {
    "AI Functions (AISQL)": ":material/functions:",
    "Cortex Agents": ":material/smart_toy:",
    "Cortex Analyst": ":material/analytics:",
    "Cortex Search": ":material/search:",
    "Cortex Code (CLI)": ":material/terminal:",
    "Cortex Code (Snowsight)": ":material/code:",
    "Snowflake Intelligence": ":material/psychology:",
    "Model Training (Fine-Tuning)": ":material/model_training:",
    "Provisioned Throughput (PTU)": ":material/speed:",
}


def get_conn():
    try:
        return st.connection("snowflake")
    except Exception as e:
        st.error(f"Failed to connect to Snowflake: {e}")
        st.stop()


def safe_query(conn, sql):
    try:
        df = conn.query(sql)
        df.columns = df.columns.str.lower()
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=600, show_spinner=False)
def load_ai_overview(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    sql = f"""
    WITH aisql AS (
        SELECT 'AI Functions (AISQL)' AS service, DATE(USAGE_TIME) AS ds,
            ROUND(SUM(TOKEN_CREDITS), 4) AS credits, SUM(TOKENS) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_AISQL_USAGE_HISTORY
        WHERE USAGE_TIME >= '{start}' AND USAGE_TIME < '{end}'
        GROUP BY ds
    ),
    agents AS (
        SELECT 'Cortex Agents' AS service, DATE(START_TIME) AS ds,
            ROUND(SUM(TOKEN_CREDITS), 4) AS credits, SUM(TOKENS) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_AGENT_USAGE_HISTORY
        WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
        GROUP BY ds
    ),
    analyst AS (
        SELECT 'Cortex Analyst' AS service, DATE(START_TIME) AS ds,
            ROUND(SUM(CREDITS), 4) AS credits, SUM(REQUEST_COUNT) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_ANALYST_USAGE_HISTORY
        WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
        GROUP BY ds
    ),
    search AS (
        SELECT 'Cortex Search' AS service, USAGE_DATE AS ds,
            ROUND(SUM(CREDITS), 4) AS credits, SUM(TOKENS) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_SEARCH_DAILY_USAGE_HISTORY
        WHERE USAGE_DATE >= '{start}' AND USAGE_DATE < '{end}'
        GROUP BY ds
    ),
    code_cli AS (
        SELECT 'Cortex Code (CLI)' AS service, DATE(USAGE_TIME) AS ds,
            ROUND(SUM(TOKEN_CREDITS), 4) AS credits, SUM(TOKENS) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_CLI_USAGE_HISTORY
        WHERE USAGE_TIME >= '{start}' AND USAGE_TIME < '{end}'
        GROUP BY ds
    ),
    code_ss AS (
        SELECT 'Cortex Code (Snowsight)' AS service, DATE(USAGE_TIME) AS ds,
            ROUND(SUM(TOKEN_CREDITS), 4) AS credits, SUM(TOKENS) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY
        WHERE USAGE_TIME >= '{start}' AND USAGE_TIME < '{end}'
        GROUP BY ds
    ),
    si AS (
        SELECT 'Snowflake Intelligence' AS service, DATE(START_TIME) AS ds,
            ROUND(SUM(TOKEN_CREDITS), 4) AS credits, SUM(TOKENS) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.SNOWFLAKE_INTELLIGENCE_USAGE_HISTORY
        WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
        GROUP BY ds
    ),
    ft AS (
        SELECT 'Model Training (Fine-Tuning)' AS service, DATE(START_TIME) AS ds,
            ROUND(SUM(TOKEN_CREDITS), 4) AS credits, SUM(TOKENS) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_FINE_TUNING_USAGE_HISTORY
        WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
        GROUP BY ds
    ),
    ptu AS (
        SELECT 'Provisioned Throughput (PTU)' AS service, DATE(INTERVAL_START_TIME) AS ds,
            ROUND(SUM(PTU_CREDITS), 4) AS credits, SUM(PTU_COUNT) AS tokens
        FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_PROVISIONED_THROUGHPUT_USAGE_HISTORY
        WHERE INTERVAL_START_TIME >= '{start}' AND INTERVAL_START_TIME < '{end}'
        GROUP BY ds
    )
    SELECT * FROM aisql
    UNION ALL SELECT * FROM agents
    UNION ALL SELECT * FROM analyst
    UNION ALL SELECT * FROM search
    UNION ALL SELECT * FROM code_cli
    UNION ALL SELECT * FROM code_ss
    UNION ALL SELECT * FROM si
    UNION ALL SELECT * FROM ft
    UNION ALL SELECT * FROM ptu
    ORDER BY ds, service
    """
    return safe_query(conn, sql)


@st.cache_data(ttl=600, show_spinner=False)
def load_aisql_by_function(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT FUNCTION_NAME,
        ROUND(SUM(TOKEN_CREDITS), 4) AS total_credits,
        SUM(TOKENS) AS total_tokens,
        COUNT(DISTINCT QUERY_ID) AS total_queries
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_AISQL_USAGE_HISTORY
    WHERE USAGE_TIME >= '{start}' AND USAGE_TIME < '{end}'
    GROUP BY FUNCTION_NAME ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_aisql_by_model(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT MODEL_NAME,
        ROUND(SUM(TOKEN_CREDITS), 4) AS total_credits,
        SUM(TOKENS) AS total_tokens,
        COUNT(DISTINCT QUERY_ID) AS total_queries
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_AISQL_USAGE_HISTORY
    WHERE USAGE_TIME >= '{start}' AND USAGE_TIME < '{end}'
    GROUP BY MODEL_NAME ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_aisql_by_user(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT u.NAME AS user_name,
        ROUND(SUM(h.TOKEN_CREDITS), 4) AS total_credits,
        SUM(h.TOKENS) AS total_tokens,
        COUNT(DISTINCT h.QUERY_ID) AS total_queries
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_AISQL_USAGE_HISTORY h
    LEFT JOIN SNOWFLAKE.ACCOUNT_USAGE.USERS u ON TRY_CAST(h.USER_ID AS NUMBER) = u.USER_ID
    WHERE h.USAGE_TIME >= '{start}' AND h.USAGE_TIME < '{end}'
    GROUP BY user_name ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_agents_by_agent(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT AGENT_DATABASE_NAME, AGENT_SCHEMA_NAME, AGENT_NAME,
        ROUND(SUM(TOKEN_CREDITS), 4) AS total_credits,
        SUM(TOKENS) AS total_tokens,
        COUNT(DISTINCT REQUEST_ID) AS request_count,
        COUNT(DISTINCT USER_NAME) AS unique_users
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_AGENT_USAGE_HISTORY
    WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
    GROUP BY AGENT_DATABASE_NAME, AGENT_SCHEMA_NAME, AGENT_NAME ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_agents_by_user(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT USER_NAME,
        ROUND(SUM(TOKEN_CREDITS), 4) AS total_credits,
        SUM(TOKENS) AS total_tokens,
        COUNT(DISTINCT REQUEST_ID) AS request_count
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_AGENT_USAGE_HISTORY
    WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
    GROUP BY USER_NAME ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_analyst_by_user(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT USERNAME AS user_name,
        ROUND(SUM(CREDITS), 4) AS total_credits,
        SUM(REQUEST_COUNT) AS request_count,
        ROUND(SUM(CREDITS) / NULLIF(SUM(REQUEST_COUNT), 0), 6) AS avg_credits_per_request
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_ANALYST_USAGE_HISTORY
    WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
    GROUP BY USERNAME ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_search_by_service(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT DATABASE_NAME, SCHEMA_NAME, SERVICE_NAME, CONSUMPTION_TYPE,
        ROUND(SUM(CREDITS), 4) AS total_credits,
        SUM(TOKENS) AS total_tokens
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_SEARCH_DAILY_USAGE_HISTORY
    WHERE USAGE_DATE >= '{start}' AND USAGE_DATE < '{end}'
    GROUP BY DATABASE_NAME, SCHEMA_NAME, SERVICE_NAME, CONSUMPTION_TYPE
    ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_code_cli_by_user(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT u.NAME AS user_name,
        ROUND(SUM(h.TOKEN_CREDITS), 4) AS total_credits,
        SUM(h.TOKENS) AS total_tokens,
        COUNT(DISTINCT h.REQUEST_ID) AS request_count
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_CLI_USAGE_HISTORY h
    LEFT JOIN SNOWFLAKE.ACCOUNT_USAGE.USERS u ON h.USER_ID = u.USER_ID
    WHERE h.USAGE_TIME >= '{start}' AND h.USAGE_TIME < '{end}'
    GROUP BY user_name ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_code_snowsight_by_user(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT u.NAME AS user_name,
        ROUND(SUM(h.TOKEN_CREDITS), 4) AS total_credits,
        SUM(h.TOKENS) AS total_tokens,
        COUNT(DISTINCT h.REQUEST_ID) AS request_count
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_CODE_SNOWSIGHT_USAGE_HISTORY h
    LEFT JOIN SNOWFLAKE.ACCOUNT_USAGE.USERS u ON h.USER_ID = u.USER_ID
    WHERE h.USAGE_TIME >= '{start}' AND h.USAGE_TIME < '{end}'
    GROUP BY user_name ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_si_by_instance(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT SNOWFLAKE_INTELLIGENCE_NAME,
        ROUND(SUM(TOKEN_CREDITS), 4) AS total_credits,
        SUM(TOKENS) AS total_tokens,
        COUNT(DISTINCT REQUEST_ID) AS request_count,
        COUNT(DISTINCT USER_NAME) AS unique_users
    FROM SNOWFLAKE.ACCOUNT_USAGE.SNOWFLAKE_INTELLIGENCE_USAGE_HISTORY
    WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
    GROUP BY SNOWFLAKE_INTELLIGENCE_NAME ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_si_by_user(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT USER_NAME,
        ROUND(SUM(TOKEN_CREDITS), 4) AS total_credits,
        SUM(TOKENS) AS total_tokens,
        COUNT(DISTINCT REQUEST_ID) AS request_count
    FROM SNOWFLAKE.ACCOUNT_USAGE.SNOWFLAKE_INTELLIGENCE_USAGE_HISTORY
    WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
    GROUP BY USER_NAME ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_ft_by_model(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT MODEL_NAME,
        ROUND(SUM(TOKEN_CREDITS), 4) AS total_credits,
        SUM(TOKENS) AS total_tokens
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_FINE_TUNING_USAGE_HISTORY
    WHERE START_TIME >= '{start}' AND START_TIME < '{end}'
    GROUP BY MODEL_NAME ORDER BY total_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_ptu_by_model(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT MODEL_NAME, CLOUD_SERVICE_PROVIDER,
        ROUND(SUM(PTU_CREDITS), 4) AS total_ptu_credits,
        SUM(PTU_COUNT) AS total_ptu_hours
    FROM SNOWFLAKE.ACCOUNT_USAGE.CORTEX_PROVISIONED_THROUGHPUT_USAGE_HISTORY
    WHERE INTERVAL_START_TIME >= '{start}' AND INTERVAL_START_TIME < '{end}'
    GROUP BY MODEL_NAME, CLOUD_SERVICE_PROVIDER ORDER BY total_ptu_credits DESC
    """)


@st.cache_data(ttl=600, show_spinner=False)
def load_metering_ai_services(start: str, end: str) -> pd.DataFrame:
    conn = get_conn()
    return safe_query(conn, f"""
    SELECT service_type,
        ROUND(SUM(credits_used), 2) AS total_credits,
        ROUND(SUM(credits_used) / NULLIF(SUM(SUM(credits_used)) OVER (), 0) * 100, 1) AS pct_of_total
    FROM SNOWFLAKE.ACCOUNT_USAGE.METERING_HISTORY
    WHERE start_time >= '{start}' AND start_time < '{end}'
        AND service_type ILIKE ANY ('%AI%', '%CORTEX%', '%INTELLIGENCE%', '%SEARCH%')
    GROUP BY service_type ORDER BY total_credits DESC
    """)


def make_line_chart(df, x, y, color, height=CHART_HEIGHT):
    if df.empty:
        return alt.Chart(pd.DataFrame()).mark_text(text="No data").properties(height=height)
    return (
        alt.Chart(df).mark_line(point=True).encode(
            x=alt.X(f"{x}:T", title=None),
            y=alt.Y(f"{y}:Q", title="Credits"),
            color=alt.Color(f"{color}:N", legend=alt.Legend(orient="bottom")),
            tooltip=[
                alt.Tooltip(f"{x}:T", title="Date", format="%Y-%m-%d"),
                alt.Tooltip(f"{color}:N"),
                alt.Tooltip(f"{y}:Q", format=",.4f"),
            ],
        ).properties(height=height).interactive()
    )


def make_bar(df, x, y, height=CHART_HEIGHT, horizontal=False):
    if df.empty:
        return alt.Chart(pd.DataFrame()).mark_text(text="No data").properties(height=height)
    if horizontal:
        return (
            alt.Chart(df).mark_bar().encode(
                y=alt.Y(f"{x}:N", sort="-x", title=None),
                x=alt.X(f"{y}:Q", title="Credits"),
                color=alt.Color(f"{x}:N", legend=None),
                tooltip=[alt.Tooltip(f"{x}:N"), alt.Tooltip(f"{y}:Q", format=",.4f")],
            ).properties(height=height)
        )
    return (
        alt.Chart(df).mark_bar().encode(
            x=alt.X(f"{x}:N", sort="-y", title=None),
            y=alt.Y(f"{y}:Q", title="Credits"),
            color=alt.Color(f"{x}:N", legend=None),
            tooltip=[alt.Tooltip(f"{x}:N"), alt.Tooltip(f"{y}:Q", format=",.4f")],
        ).properties(height=height)
    )


def render_detail_section(title, df, chart_col, value_col):
    if df.empty:
        st.info(f"No {title} data for this period.")
        return
    st.altair_chart(make_bar(df, chart_col, value_col, horizontal=True), use_container_width=True)
    st.dataframe(df, use_container_width=True, hide_index=True)


get_conn()

with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.markdown("# :material/psychology: AI Spend Dashboard")
    if st.button(":material/restart_alt: Refresh", type="tertiary"):
        st.cache_data.clear()
        st.rerun()

with st.sidebar:
    st.header(":material/filter_alt: Filters")
    preset = st.pills("Quick Select", list(PRESET_RANGES.keys()), default="30D", key="time_preset")
    today = date.today()
    val = PRESET_RANGES.get(preset, 30)
    if val == "QTD":
        quarter_month = ((today.month - 1) // 3) * 3 + 1
        default_start = date(today.year, quarter_month, 1)
        default_end = today
    elif val == "MTD":
        default_start = date(today.year, today.month, 1)
        default_end = today
    elif val == "YTD":
        default_start = date(today.year, 1, 1)
        default_end = today
    elif val == "Custom":
        default_start = today - timedelta(days=30)
        default_end = today
    else:
        default_start = today - timedelta(days=val)
        default_end = today

    if preset == "Custom":
        date_range = st.date_input(
            "Date Range",
            value=(default_start, default_end),
            max_value=today,
            key="custom_dates",
        )
        if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
            start_date, end_date = date_range
        else:
            start_date, end_date = default_start, default_end
    else:
        start_date, end_date = default_start, default_end

    st.caption(f":material/date_range: {start_date} to {end_date}  ({(end_date - start_date).days} days)")

start_str = start_date.isoformat()
end_str = end_date.isoformat()

with st.spinner("Loading AI spend data..."):
    overview_df = load_ai_overview(start_str, end_str)

if overview_df.empty:
    st.warning("No AI spend data found for the selected period. This could mean no AI services have been used, or ACCOUNT_USAGE views may have up to a 2-hour latency.")
    st.stop()

summary = overview_df.groupby("service").agg(total_credits=("credits", "sum"), total_tokens=("tokens", "sum")).reset_index().sort_values("total_credits", ascending=False)
total_credits = summary["total_credits"].sum()
active_services = len(summary[summary["total_credits"] > 0])
total_tokens = summary["total_tokens"].sum()

daily_total = overview_df.groupby("ds")["credits"].sum().reset_index()
daily_total.columns = ["ds", "credits"]
if len(daily_total) >= 2:
    recent_half = len(daily_total) // 2
    first_half_avg = daily_total.head(recent_half)["credits"].mean()
    second_half_avg = daily_total.tail(recent_half)["credits"].mean()
    if first_half_avg > 0:
        trend_pct = round((second_half_avg - first_half_avg) / first_half_avg * 100, 1)
        trend_str = f"{'+' if trend_pct >= 0 else ''}{trend_pct}%"
    else:
        trend_str = "N/A"
else:
    trend_str = "N/A"

sparkline_vals = daily_total["credits"].tolist()[-14:] if len(daily_total) > 1 else None

with st.container(horizontal=True):
    st.metric("Total AI Credits", f"{total_credits:,.4f}", border=True,
              chart_data=sparkline_vals, chart_type="line")
    st.metric("Active AI Services", f"{active_services}", border=True)
    st.metric("Total Tokens / Requests", f"{total_tokens:,.0f}", border=True)
    st.metric("Period Trend", trend_str, border=True)

col1, col2 = st.columns(2)

with col1:
    with st.container(border=True):
        st.markdown("**Credits by AI Service (Daily Trend)**")
        st.altair_chart(make_line_chart(overview_df, "ds", "credits", "service"), use_container_width=True)

with col2:
    with st.container(border=True):
        st.markdown("**Credits by AI Service (Total)**")
        chart_summary = summary[summary["total_credits"] > 0].copy()
        st.altair_chart(make_bar(chart_summary, "service", "total_credits", horizontal=True), use_container_width=True)

metering_df = load_metering_ai_services(start_str, end_str)
if not metering_df.empty:
    with st.container(border=True):
        st.markdown("**AI-Related Service Types (Metering History)**")
        st.dataframe(metering_df, use_container_width=True, hide_index=True)

st.divider()
st.subheader(":material/zoom_in: Service Deep Dive")

selected_service = st.pills(
    "Select an AI Service to drill into",
    options=AI_SERVICES,
    format_func=lambda s: f"{SERVICE_ICONS.get(s, '')} {s}",
    default=None,
)

if selected_service == "AI Functions (AISQL)":
    st.markdown("### :material/functions: AI Functions (AISQL)")
    tab1, tab2, tab3 = st.tabs(["By Function", "By Model", "By User"])
    with tab1:
        render_detail_section("AI Functions by Function", load_aisql_by_function(start_str, end_str), "function_name", "total_credits")
    with tab2:
        render_detail_section("AI Functions by Model", load_aisql_by_model(start_str, end_str), "model_name", "total_credits")
    with tab3:
        render_detail_section("AI Functions by User", load_aisql_by_user(start_str, end_str), "user_name", "total_credits")

elif selected_service == "Cortex Agents":
    st.markdown("### :material/smart_toy: Cortex Agents")
    tab1, tab2 = st.tabs(["By Agent", "By User"])
    with tab1:
        render_detail_section("Agents by Agent", load_agents_by_agent(start_str, end_str), "agent_name", "total_credits")
    with tab2:
        render_detail_section("Agents by User", load_agents_by_user(start_str, end_str), "user_name", "total_credits")

elif selected_service == "Cortex Analyst":
    st.markdown("### :material/analytics: Cortex Analyst")
    render_detail_section("Analyst by User", load_analyst_by_user(start_str, end_str), "user_name", "total_credits")

elif selected_service == "Cortex Search":
    st.markdown("### :material/search: Cortex Search")
    render_detail_section("Search by Service", load_search_by_service(start_str, end_str), "service_name", "total_credits")

elif selected_service == "Cortex Code (CLI)":
    st.markdown("### :material/terminal: Cortex Code (CLI)")
    render_detail_section("Code CLI by User", load_code_cli_by_user(start_str, end_str), "user_name", "total_credits")

elif selected_service == "Cortex Code (Snowsight)":
    st.markdown("### :material/code: Cortex Code (Snowsight)")
    render_detail_section("Code Snowsight by User", load_code_snowsight_by_user(start_str, end_str), "user_name", "total_credits")

elif selected_service == "Snowflake Intelligence":
    st.markdown("### :material/psychology: Snowflake Intelligence")
    tab1, tab2 = st.tabs(["By Instance", "By User"])
    with tab1:
        render_detail_section("SI by Instance", load_si_by_instance(start_str, end_str), "snowflake_intelligence_name", "total_credits")
    with tab2:
        render_detail_section("SI by User", load_si_by_user(start_str, end_str), "user_name", "total_credits")

elif selected_service == "Model Training (Fine-Tuning)":
    st.markdown("### :material/model_training: Model Training (Fine-Tuning)")
    render_detail_section("Fine-Tuning by Model", load_ft_by_model(start_str, end_str), "model_name", "total_credits")

elif selected_service == "Provisioned Throughput (PTU)":
    st.markdown("### :material/speed: Provisioned Throughput (PTU)")
    render_detail_section("PTU by Model", load_ptu_by_model(start_str, end_str), "model_name", "total_ptu_credits")

st.divider()
st.caption(f"Data from SNOWFLAKE.ACCOUNT_USAGE views | {start_date} to {end_date} | Up to 2-hour latency")
