"""
Dashboard Streamlit — đọc KPI từ data/3_curated/ (Parquet hoặc looker_csv/).

Chạy từ thư mục gốc dự án:
    streamlit run src/dashboard_streamlit.py
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CURATED_DIR = PROJECT_ROOT / "data" / "3_curated"
CSV_DIR = CURATED_DIR / "looker_csv"

DATASETS = {
    "segment_kpi": "Phân khúc khách hàng",
    "churn_kpi": "Rủi ro churn",
    "monthly_revenue": "Doanh thu theo tháng",
    "segment_monthly_trend": "Xu hướng theo segment",
    "top_products": "Sản phẩm bán chạy",
    "customer_segments": "Chi tiết khách hàng",
}

SEGMENT_COLORS = {
    "VIP/Champions": "#2ecc71",
    "Loyal Customers": "#3498db",
    "At Risk": "#f39c12",
    "Lost Customers": "#e74c3c",
}

CHURN_COLORS = {
    "Low": "#27ae60",
    "Medium": "#f39c12",
    "High": "#c0392b",
}


def _load_dataset(name: str) -> pd.DataFrame | None:
    parquet_path = CURATED_DIR / f"{name}.parquet"
    csv_path = CSV_DIR / f"{name}.csv"

    if parquet_path.exists():
        return pd.read_parquet(parquet_path)
    if csv_path.exists():
        return pd.read_csv(csv_path)
    return None


@st.cache_data(show_spinner=False)
def load_all_datasets() -> dict[str, pd.DataFrame]:
    loaded = {}
    for name in DATASETS:
        df = _load_dataset(name)
        if df is not None:
            loaded[name] = df
    return loaded


def _missing_data_message(missing: list[str]) -> None:
    st.error(
        "Chưa có dữ liệu KPI. Chạy pipeline trước:\n\n"
        "```powershell\npython src/main_pipeline.py\n```\n\n"
        f"Thiếu: {', '.join(missing)}"
    )


def _sample_df(df: pd.DataFrame, max_rows: int, seed: int = 42) -> pd.DataFrame:
    if len(df) <= max_rows:
        return df
    return df.sample(n=max_rows, random_state=seed)


def _layout_3d(fig: go.Figure, height: int = 520) -> go.Figure:
    fig.update_layout(
        height=height,
        scene=dict(aspectmode="cube"),
        margin=dict(l=0, r=0, t=50, b=0),
    )
    return fig


def render_3d_tab(
    segment_kpi_f: pd.DataFrame,
    segment_trend_f: pd.DataFrame,
    top_products: pd.DataFrame,
    customers: pd.DataFrame | None,
    selected_segments: list[str],
    top_n: int,
    sample_size: int,
) -> None:
    st.subheader("Không gian 3D — phân tích RFM & kinh doanh")
    st.caption(
        "Xoay / phóng to biểu đồ bằng chuột. "
        "Biểu đồ khách hàng dùng mẫu ngẫu nhiên để trình duyệt chạy mượt."
    )

    col_a, col_b = st.columns(2)

    with col_a:
        fig_seg_3d = px.scatter_3d(
            segment_kpi_f,
            x="Avg_Recency",
            y="Avg_Frequency",
            z="Avg_CLV",
            size="Customer_Count",
            color="Segment",
            title="Segment trong không gian RFM+ (TB theo nhóm)",
            labels={
                "Avg_Recency": "Recency TB",
                "Avg_Frequency": "Frequency TB",
                "Avg_CLV": "CLV TB (£)",
            },
            color_discrete_map=SEGMENT_COLORS,
            size_max=40,
            hover_data=["Total_Revenue", "Avg_AOV", "Revenue_Share_Pct"],
        )
        _layout_3d(fig_seg_3d)
        st.plotly_chart(fig_seg_3d, use_container_width=True)

    with col_b:
        fig_bar_3d = go.Figure(
            data=[
                go.Scatter3d(
                    x=segment_kpi_f["Avg_Recency"],
                    y=segment_kpi_f["Avg_Frequency"],
                    z=segment_kpi_f["Total_Revenue"],
                    mode="markers+text",
                    text=segment_kpi_f["Segment"],
                    textposition="top center",
                    marker=dict(
                        size=segment_kpi_f["Customer_Count"].clip(lower=10) / 50,
                        color=[SEGMENT_COLORS.get(s, "#95a5a6") for s in segment_kpi_f["Segment"]],
                        opacity=0.85,
                        line=dict(width=1, color="white"),
                    ),
                    hovertemplate=(
                        "<b>%{text}</b><br>"
                        "Recency TB: %{x:.1f}<br>"
                        "Frequency TB: %{y:.1f}<br>"
                        "Doanh thu: £%{z:,.0f}<extra></extra>"
                    ),
                )
            ],
            layout=dict(
                title="Doanh thu theo vị trí RFM (bubble 3D)",
                scene=dict(
                    xaxis_title="Recency TB (ngày)",
                    yaxis_title="Frequency TB",
                    zaxis_title="Tổng doanh thu (£)",
                    aspectmode="cube",
                ),
                height=520,
            ),
        )
        st.plotly_chart(fig_bar_3d, use_container_width=True)

    if customers is not None and {"Recency", "Frequency", "Monetary", "Segment"}.issubset(customers.columns):
        cust_f = customers[customers["Segment"].isin(selected_segments)]
        cust_sample = _sample_df(cust_f, sample_size)

        fig_rfm_3d = px.scatter_3d(
            cust_sample,
            x="Recency",
            y="Frequency",
            z="Monetary",
            color="Segment",
            opacity=0.65,
            title=f"Không gian RFM từng khách hàng (mẫu {len(cust_sample):,} điểm)",
            labels={
                "Recency": "Recency (ngày)",
                "Frequency": "Frequency",
                "Monetary": "Monetary (£)",
            },
            color_discrete_map=SEGMENT_COLORS,
            hover_data=["Customer ID", "CLV", "Churn_Risk", "Value_Tier"]
            if "CLV" in cust_sample.columns
            else ["Customer ID"],
        )
        _layout_3d(fig_rfm_3d, height=560)
        st.plotly_chart(fig_rfm_3d, use_container_width=True)
    else:
        st.info("Chưa có `customer_segments` — chạy pipeline để bật biểu đồ RFM 3D theo từng khách hàng.")

    col_c, col_d = st.columns(2)

    with col_c:
        trend = segment_trend_f.copy()
        trend["Month_Index"] = pd.Categorical(trend["Invoice_Month"]).codes
        fig_trend_3d = px.scatter_3d(
            trend,
            x="Month_Index",
            y="Revenue",
            z="Customers",
            color="Segment",
            title="Xu hướng segment theo thời gian (3D)",
            labels={
                "Month_Index": "Chỉ số tháng",
                "Revenue": "Doanh thu (£)",
                "Customers": "Số KH",
            },
            color_discrete_map=SEGMENT_COLORS,
            hover_data=["Invoice_Month", "Orders"],
        )
        fig_trend_3d.update_layout(
            scene=dict(
                xaxis=dict(
                    tickmode="array",
                    tickvals=sorted(trend["Month_Index"].unique()),
                    ticktext=sorted(trend["Invoice_Month"].unique()),
                )
            )
        )
        _layout_3d(fig_trend_3d)
        st.plotly_chart(fig_trend_3d, use_container_width=True)

    with col_d:
        top_3d = top_products.head(top_n)
        fig_prod_3d = px.scatter_3d(
            top_3d,
            x="Total_Quantity",
            y="Total_Revenue",
            z="Customer_Count",
            color="Total_Revenue",
            title=f"Top {top_n} sản phẩm — không gian số lượng / doanh thu / KH",
            labels={
                "Total_Quantity": "Số lượng",
                "Total_Revenue": "Doanh thu (£)",
                "Customer_Count": "Số khách mua",
            },
            color_continuous_scale="Viridis",
            hover_name="Description",
        )
        _layout_3d(fig_prod_3d)
        st.plotly_chart(fig_prod_3d, use_container_width=True)

    # Surface: mật độ doanh thu theo tháng × segment (lưới 3D)
    pivot = segment_trend_f.pivot_table(
        index="Invoice_Month",
        columns="Segment",
        values="Revenue",
        aggfunc="sum",
    ).fillna(0)
    months = pivot.index.tolist()
    segs = pivot.columns.tolist()
    x_idx = list(range(len(months)))
    y_idx = list(range(len(segs)))
    z_matrix = pivot.values.T

    fig_surface = go.Figure(
        data=[
            go.Surface(
                x=x_idx,
                y=y_idx,
                z=z_matrix,
                colorscale="Viridis",
                colorbar=dict(title="Doanh thu (£)"),
            )
        ],
        layout=dict(
            title="Bề mặt 3D — doanh thu theo tháng & segment",
            scene=dict(
                xaxis=dict(
                    title="Tháng",
                    tickmode="array",
                    tickvals=x_idx,
                    ticktext=months,
                ),
                yaxis=dict(
                    title="Segment",
                    tickmode="array",
                    tickvals=y_idx,
                    ticktext=segs,
                ),
                zaxis_title="Doanh thu (£)",
                aspectmode="manual",
                aspectratio=dict(x=1.5, y=1, z=0.6),
            ),
            height=560,
        ),
    )
    st.plotly_chart(fig_surface, use_container_width=True)


def render_kpi_cards(segment_kpi: pd.DataFrame) -> None:
    total_customers = int(segment_kpi["Customer_Count"].sum())
    total_revenue = float(segment_kpi["Total_Revenue"].sum())
    avg_clv = float(
        (segment_kpi["Avg_CLV"] * segment_kpi["Customer_Count"]).sum() / total_customers
    )
    top_segment = segment_kpi.loc[segment_kpi["Total_Revenue"].idxmax(), "Segment"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tổng khách hàng", f"{total_customers:,}")
    c2.metric("Tổng doanh thu", f"£{total_revenue:,.0f}")
    c3.metric("CLV trung bình", f"£{avg_clv:,.2f}")
    c4.metric("Segment dẫn đầu", top_segment)


def main() -> None:
    st.set_page_config(
        page_title="RFM Dashboard",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.title("📊 RFM Customer Analytics Dashboard")
    st.caption("Nguồn dữ liệu: `data/3_curated/` — cập nhật sau mỗi lần chạy pipeline")

    data = load_all_datasets()
    required = ["segment_kpi", "churn_kpi", "monthly_revenue", "segment_monthly_trend", "top_products"]
    missing = [n for n in required if n not in data]
    if missing:
        _missing_data_message(missing)
        return

    segment_kpi = data["segment_kpi"]
    churn_kpi = data["churn_kpi"]
    monthly_revenue = data["monthly_revenue"]
    segment_trend = data["segment_monthly_trend"]
    top_products = data["top_products"]

    with st.sidebar:
        st.header("Bộ lọc")
        segments = sorted(segment_kpi["Segment"].unique().tolist())
        selected_segments = st.multiselect(
            "Segment",
            options=segments,
            default=segments,
        )
        top_n = st.slider("Top sản phẩm", min_value=5, max_value=50, value=20, step=5)
        sample_3d = st.slider(
            "Điểm 3D (mẫu khách hàng)",
            min_value=500,
            max_value=8000,
            value=2500,
            step=500,
        )
        if st.button("Làm mới dữ liệu", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

    if not selected_segments:
        st.warning("Chọn ít nhất một segment ở sidebar.")
        return

    segment_kpi_f = segment_kpi[segment_kpi["Segment"].isin(selected_segments)]
    segment_trend_f = segment_trend[segment_trend["Segment"].isin(selected_segments)]

    render_kpi_cards(segment_kpi_f)

    customers = data.get("customer_segments")

    tab_overview, tab_revenue, tab_products, tab_3d, tab_tables = st.tabs(
        ["Tổng quan", "Doanh thu", "Sản phẩm", "Không gian 3D", "Bảng dữ liệu"]
    )

    with tab_overview:
        col1, col2 = st.columns(2)

        with col1:
            fig_seg = px.bar(
                segment_kpi_f.sort_values("Total_Revenue", ascending=True),
                x="Total_Revenue",
                y="Segment",
                orientation="h",
                title="Doanh thu theo phân khúc",
                labels={"Total_Revenue": "Doanh thu (£)", "Segment": "Segment"},
                color="Segment",
                color_discrete_map=SEGMENT_COLORS,
                text=segment_kpi_f.sort_values("Total_Revenue", ascending=True)["Total_Revenue"].map(
                    lambda v: f"£{v:,.0f}"
                ),
            )
            fig_seg.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig_seg, use_container_width=True)

        with col2:
            fig_pie = px.pie(
                segment_kpi_f,
                names="Segment",
                values="Revenue_Share_Pct",
                title="Tỷ trọng doanh thu (%)",
                color="Segment",
                color_discrete_map=SEGMENT_COLORS,
                hole=0.4,
            )
            fig_pie.update_traces(textposition="inside", textinfo="percent+label")
            fig_pie.update_layout(height=400)
            st.plotly_chart(fig_pie, use_container_width=True)

        col3, col4 = st.columns(2)

        with col3:
            fig_churn = px.pie(
                churn_kpi,
                names="Churn_Risk",
                values="Customer_Count",
                title="Phân bổ khách hàng theo rủi ro churn",
                color="Churn_Risk",
                color_discrete_map=CHURN_COLORS,
                hole=0.35,
            )
            fig_churn.update_traces(textposition="inside", textinfo="percent+label")
            st.plotly_chart(fig_churn, use_container_width=True)

        with col4:
            fig_rfm = px.scatter(
                segment_kpi_f,
                x="Avg_Recency",
                y="Avg_Frequency",
                size="Customer_Count",
                color="Segment",
                hover_data=["Avg_CLV", "Avg_AOV", "Total_Revenue"],
                title="Recency vs Frequency (kích thước = số KH)",
                labels={
                    "Avg_Recency": "Recency TB (ngày)",
                    "Avg_Frequency": "Frequency TB",
                },
                color_discrete_map=SEGMENT_COLORS,
            )
            st.plotly_chart(fig_rfm, use_container_width=True)

    with tab_revenue:
        fig_monthly = px.line(
            monthly_revenue,
            x="Invoice_Month",
            y="Monthly_Revenue",
            markers=True,
            title="Doanh thu theo tháng",
            labels={"Invoice_Month": "Tháng", "Monthly_Revenue": "Doanh thu (£)"},
        )
        fig_monthly.update_layout(hovermode="x unified", height=420)
        st.plotly_chart(fig_monthly, use_container_width=True)

        col_a, col_b = st.columns(2)
        with col_a:
            fig_orders = px.bar(
                monthly_revenue,
                x="Invoice_Month",
                y="Order_Count",
                title="Số đơn hàng theo tháng",
                labels={"Invoice_Month": "Tháng", "Order_Count": "Số đơn"},
                color_discrete_sequence=["#3498db"],
            )
            st.plotly_chart(fig_orders, use_container_width=True)
        with col_b:
            fig_active = px.bar(
                monthly_revenue,
                x="Invoice_Month",
                y="Active_Customers",
                title="Khách hàng hoạt động theo tháng",
                labels={"Invoice_Month": "Tháng", "Active_Customers": "Số KH"},
                color_discrete_sequence=["#9b59b6"],
            )
            st.plotly_chart(fig_active, use_container_width=True)

        fig_trend = px.line(
            segment_trend_f,
            x="Invoice_Month",
            y="Revenue",
            color="Segment",
            markers=True,
            title="Doanh thu theo segment & tháng",
            labels={"Invoice_Month": "Tháng", "Revenue": "Doanh thu (£)", "Segment": "Segment"},
            color_discrete_map=SEGMENT_COLORS,
        )
        fig_trend.update_layout(hovermode="x unified", height=450)
        st.plotly_chart(fig_trend, use_container_width=True)

    with tab_products:
        top_df = top_products.head(top_n).sort_values("Total_Revenue", ascending=True)
        fig_top = px.bar(
            top_df,
            x="Total_Revenue",
            y="Description",
            orientation="h",
            title=f"Top {top_n} sản phẩm theo doanh thu",
            labels={"Total_Revenue": "Doanh thu (£)", "Description": "Sản phẩm"},
            color="Total_Revenue",
            color_continuous_scale="Blues",
        )
        fig_top.update_layout(showlegend=False, height=max(400, top_n * 22))
        st.plotly_chart(fig_top, use_container_width=True)

        col_q, col_r = st.columns(2)
        with col_q:
            fig_qty = px.bar(
                top_df.sort_values("Total_Quantity", ascending=True).tail(min(15, top_n)),
                x="Total_Quantity",
                y="Description",
                orientation="h",
                title="Top sản phẩm theo số lượng",
                labels={"Total_Quantity": "Số lượng", "Description": "Sản phẩm"},
                color_discrete_sequence=["#1abc9c"],
            )
            st.plotly_chart(fig_qty, use_container_width=True)
        with col_r:
            st.dataframe(
                top_products.head(top_n)[
                    ["Description", "Total_Quantity", "Total_Revenue", "Order_Count", "Customer_Count"]
                ],
                use_container_width=True,
                hide_index=True,
            )

    with tab_3d:
        render_3d_tab(
            segment_kpi_f,
            segment_trend_f,
            top_products,
            customers,
            selected_segments,
            top_n,
            sample_3d,
        )

    with tab_tables:
        for name, label in DATASETS.items():
            if name not in data:
                continue
            with st.expander(label, expanded=name == "segment_kpi"):
                st.dataframe(data[name], use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
