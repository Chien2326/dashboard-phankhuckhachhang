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
from plotly.subplots import make_subplots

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

# Danh mục chỉ số — dùng trên nhiều biểu đồ (đa chiều theo yêu cầu báo cáo)
SEGMENT_KPI_METRICS = [
    "Customer_Count",
    "Total_Revenue",
    "Avg_Revenue_per_Customer",
    "Avg_CLV",
    "Avg_Recency",
    "Avg_Frequency",
    "Avg_AOV",
    "Revenue_Share_Pct",
]
CHURN_KPI_METRICS = [
    "Customer_Count",
    "Total_Revenue",
    "Avg_CLV",
    "Avg_AOV",
    "Customer_Share_Pct",
]
MONTHLY_METRICS = [
    "Monthly_Revenue",
    "Order_Count",
    "Active_Customers",
    "Avg_Line_Revenue",
]
TREND_METRICS = ["Revenue", "Orders", "Customers"]
PRODUCT_METRICS = ["Total_Quantity", "Total_Revenue", "Order_Count", "Customer_Count"]
CUSTOMER_NUMERIC_METRICS = [
    "Recency",
    "Frequency",
    "Monetary",
    "Total_Score",
    "CLV",
    "AOV",
    "Total_Products",
    "Avg_Basket_Size",
    "Purchase_Interval_Days",
    "Monetary_per_Product",
    "Unique_Products",
]
CUSTOMER_HOVER_EXTRA = [
    "Segment",
    "Churn_Risk",
    "Value_Tier",
    "R_Score",
    "F_Score",
    "M_Score",
    "Next_Action",
    "Top_Product",
]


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


def _minmax_scale(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    scaled = df[cols].astype(float).copy()
    for col in cols:
        lo, hi = scaled[col].min(), scaled[col].max()
        scaled[col] = (scaled[col] - lo) / (hi - lo) if hi > lo else 0.5
    return scaled


def _available_cols(df: pd.DataFrame, cols: list[str]) -> list[str]:
    return [c for c in cols if c in df.columns]


def _metric_catalog() -> pd.DataFrame:
    rows = [
        ("Segment KPI", ", ".join(SEGMENT_KPI_METRICS), len(SEGMENT_KPI_METRICS)),
        ("Churn KPI", ", ".join(CHURN_KPI_METRICS), len(CHURN_KPI_METRICS)),
        ("Doanh thu tháng", ", ".join(MONTHLY_METRICS), len(MONTHLY_METRICS)),
        ("Xu hướng segment", ", ".join(TREND_METRICS), len(TREND_METRICS)),
        ("Sản phẩm", ", ".join(PRODUCT_METRICS), len(PRODUCT_METRICS)),
        ("Khách hàng (RFM+)", ", ".join(CUSTOMER_NUMERIC_METRICS), len(CUSTOMER_NUMERIC_METRICS)),
    ]
    return pd.DataFrame(rows, columns=["Nhóm dữ liệu", "Chỉ số", "Số lượng"])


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
            hover_data=_available_cols(cust_sample, CUSTOMER_NUMERIC_METRICS + CUSTOMER_HOVER_EXTRA),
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


def render_kpi_cards(
    segment_kpi: pd.DataFrame,
    churn_kpi: pd.DataFrame,
    monthly_revenue: pd.DataFrame,
) -> None:
    total_customers = int(segment_kpi["Customer_Count"].sum())
    total_revenue = float(segment_kpi["Total_Revenue"].sum())
    avg_clv = float(
        (segment_kpi["Avg_CLV"] * segment_kpi["Customer_Count"]).sum() / total_customers
    )
    avg_aov = float(
        (segment_kpi["Avg_AOV"] * segment_kpi["Customer_Count"]).sum() / total_customers
    )
    avg_freq = float(
        (segment_kpi["Avg_Frequency"] * segment_kpi["Customer_Count"]).sum() / total_customers
    )
    avg_recency = float(
        (segment_kpi["Avg_Recency"] * segment_kpi["Customer_Count"]).sum() / total_customers
    )
    top_segment = segment_kpi.loc[segment_kpi["Total_Revenue"].idxmax(), "Segment"]
    high_churn = int(churn_kpi.loc[churn_kpi["Churn_Risk"] == "High", "Customer_Count"].sum())
    peak_month = monthly_revenue.loc[monthly_revenue["Monthly_Revenue"].idxmax(), "Invoice_Month"]
    peak_orders = int(monthly_revenue["Order_Count"].sum())

    total_metrics = (
        len(SEGMENT_KPI_METRICS)
        + len(CHURN_KPI_METRICS)
        + len(MONTHLY_METRICS)
        + len(TREND_METRICS)
        + len(PRODUCT_METRICS)
        + len(CUSTOMER_NUMERIC_METRICS)
    )
    st.caption(f"Dashboard tổng hợp **{total_metrics}+ chỉ số nghiệp vụ** trên biểu đồ & bảng phân tích.")

    r1c1, r1c2, r1c3, r1c4 = st.columns(4)
    r1c1.metric("Tổng khách hàng", f"{total_customers:,}")
    r1c2.metric("Tổng doanh thu", f"£{total_revenue:,.0f}")
    r1c3.metric("CLV trung bình", f"£{avg_clv:,.2f}")
    r1c4.metric("AOV trung bình", f"£{avg_aov:,.2f}")

    r2c1, r2c2, r2c3, r2c4 = st.columns(4)
    r2c1.metric("Frequency TB", f"{avg_freq:.1f}")
    r2c2.metric("Recency TB (ngày)", f"{avg_recency:.0f}")
    r2c3.metric("KH churn High", f"{high_churn:,}")
    r2c4.metric("Segment dẫn đầu", top_segment)

    r3c1, r3c2, r3c3, r3c4 = st.columns(4)
    r3c1.metric("Tháng đỉnh doanh thu", str(peak_month))
    r3c2.metric("Tổng đơn (toàn kỳ)", f"{peak_orders:,}")
    r3c3.metric(
        "Tỷ trọng segment lớn nhất",
        f"{segment_kpi['Revenue_Share_Pct'].max():.1f}%",
    )
    r3c4.metric("Số nhóm segment", f"{len(segment_kpi)}")


def render_multimetric_tab(
    segment_kpi_f: pd.DataFrame,
    churn_kpi: pd.DataFrame,
    monthly_revenue: pd.DataFrame,
    segment_trend_f: pd.DataFrame,
    top_products: pd.DataFrame,
    customers: pd.DataFrame | None,
    top_n: int,
    sample_size: int,
) -> None:
    st.subheader("Phân tích đa chỉ số (Multi-metric Analytics)")
    st.caption(
        "Mỗi biểu đồ kết hợp nhiều trục/kích thước/màu/hover — thể hiện độ sâu phân tích RFM & KPI kinh doanh."
    )

    with st.expander("Danh mục chỉ số trên dashboard", expanded=False):
        st.dataframe(_metric_catalog(), use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)

    seg_metrics = _available_cols(segment_kpi_f, SEGMENT_KPI_METRICS)
    seg_scaled = _minmax_scale(segment_kpi_f, seg_metrics)
    seg_parallel = pd.concat(
        [segment_kpi_f[["Segment"]].reset_index(drop=True), seg_scaled.reset_index(drop=True)],
        axis=1,
    )

    with col1:
        fig_parallel = px.parallel_coordinates(
            seg_parallel,
            dimensions=seg_metrics,
            color="Avg_CLV" if "Avg_CLV" in seg_parallel.columns else seg_metrics[0],
            color_continuous_scale="Viridis",
            title=f"Parallel coordinates — {len(seg_metrics)} chỉ số / segment",
            labels={m: m.replace("_", " ") for m in seg_metrics},
        )
        fig_parallel.update_layout(height=480)
        st.plotly_chart(fig_parallel, use_container_width=True)

    with col2:
        seg_radar_scaled = _minmax_scale(segment_kpi_f, seg_metrics)
        fig_radar = go.Figure()
        for idx, row in segment_kpi_f.iterrows():
            scaled_row = seg_radar_scaled.loc[idx, seg_metrics].tolist()
            fig_radar.add_trace(
                go.Scatterpolar(
                    r=scaled_row + [scaled_row[0]],
                    theta=seg_metrics + [seg_metrics[0]],
                    name=row["Segment"],
                    line=dict(color=SEGMENT_COLORS.get(row["Segment"], "#7f8c8d")),
                    fill="toself",
                    opacity=0.55,
                )
            )
        fig_radar.update_layout(
            title=f"Radar — so sánh {len(seg_metrics)} KPI theo segment",
            polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
            height=480,
            showlegend=True,
        )
        st.plotly_chart(fig_radar, use_container_width=True)

    # Heatmap tương quan giữa các chỉ số segment
    corr = segment_kpi_f[seg_metrics].corr(numeric_only=True)
    fig_heat = px.imshow(
        corr,
        text_auto=".2f",
        aspect="auto",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title=f"Ma trận tương quan ({len(seg_metrics)}×{len(seg_metrics)} chỉ số segment)",
    )
    fig_heat.update_layout(height=420)
    st.plotly_chart(fig_heat, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        melted_seg = segment_kpi_f.melt(
            id_vars=["Segment"],
            value_vars=_available_cols(
                segment_kpi_f, ["Total_Revenue", "Avg_CLV", "Avg_AOV", "Avg_Frequency"]
            ),
            var_name="Chi_so",
            value_name="Gia_tri",
        )
        fig_group = px.bar(
            melted_seg,
            x="Segment",
            y="Gia_tri",
            color="Chi_so",
            barmode="group",
            title="So sánh đồng thời 4 KPI chính theo segment",
            labels={"Gia_tri": "Giá trị", "Chi_so": "Chỉ số"},
        )
        fig_group.update_layout(height=440)
        st.plotly_chart(fig_group, use_container_width=True)

    with col4:
        fig_churn_bubble = px.scatter(
            churn_kpi,
            x="Customer_Count",
            y="Total_Revenue",
            size="Avg_CLV",
            color="Churn_Risk",
            text="Customer_Share_Pct",
            title="Churn: Số KH × Doanh thu × CLV (màu=rủi ro, nhãn=% KH)",
            labels={
                "Customer_Count": "Số khách hàng",
                "Total_Revenue": "Doanh thu (£)",
                "Avg_CLV": "CLV TB",
            },
            color_discrete_map=CHURN_COLORS,
            size_max=55,
            hover_data=CHURN_KPI_METRICS,
        )
        fig_churn_bubble.update_traces(textposition="top center")
        st.plotly_chart(fig_churn_bubble, use_container_width=True)

    fig_multi = make_subplots(
        rows=2,
        cols=2,
        subplot_titles=MONTHLY_METRICS,
        vertical_spacing=0.12,
        horizontal_spacing=0.08,
    )
    colors = ["#3498db", "#e74c3c", "#9b59b6", "#f39c12"]
    for idx, metric in enumerate(MONTHLY_METRICS):
        row, col = divmod(idx, 2)
        fig_multi.add_trace(
            go.Scatter(
                x=monthly_revenue["Invoice_Month"],
                y=monthly_revenue[metric],
                mode="lines+markers",
                name=metric,
                line=dict(color=colors[idx]),
                hovertemplate=f"Tháng %{{x}}<br>{metric}: %{{y:,.2f}}<extra></extra>",
            ),
            row=row + 1,
            col=col + 1,
        )
    fig_multi.update_layout(
        height=520,
        title_text=f"Panel {len(MONTHLY_METRICS)} chỉ số vận hành theo tháng",
        showlegend=False,
    )
    st.plotly_chart(fig_multi, use_container_width=True)

    # Xu hướng segment: 3 chỉ số trên cùng biểu đồ (trục phụ)
    fig_trend_multi = make_subplots(specs=[[{"secondary_y": True}]])
    fig_trend_multi.add_trace(
        go.Scatter(
            x=segment_trend_f["Invoice_Month"],
            y=segment_trend_f["Revenue"],
            mode="lines+markers",
            name="Revenue",
            line=dict(width=2),
        ),
        secondary_y=False,
    )
    fig_trend_multi.add_trace(
        go.Scatter(
            x=segment_trend_f["Invoice_Month"],
            y=segment_trend_f["Orders"],
            mode="lines+markers",
            name="Orders",
            line=dict(dash="dot"),
        ),
        secondary_y=True,
    )
    fig_trend_multi.add_trace(
        go.Scatter(
            x=segment_trend_f["Invoice_Month"],
            y=segment_trend_f["Customers"],
            mode="lines+markers",
            name="Customers",
            line=dict(dash="dash"),
        ),
        secondary_y=True,
    )
    fig_trend_multi.update_layout(
        title="Revenue + Orders + Customers (2 trục Y)",
        height=420,
        hovermode="x unified",
    )
    fig_trend_multi.update_yaxes(title_text="Doanh thu (£)", secondary_y=False)
    fig_trend_multi.update_yaxes(title_text="Orders / Customers", secondary_y=True)
    st.plotly_chart(fig_trend_multi, use_container_width=True)

    if customers is not None:
        cust_cols = _available_cols(customers, CUSTOMER_NUMERIC_METRICS)
        cust_f = customers.copy()
        if "Segment" in cust_f.columns:
            cust_sample = _sample_df(cust_f, sample_size)
            hover_extra = _available_cols(cust_sample, CUSTOMER_HOVER_EXTRA)

            fig_matrix = px.scatter_matrix(
                cust_sample,
                dimensions=cust_cols[: min(8, len(cust_cols))],
                color="Segment" if "Segment" in cust_sample.columns else None,
                title=f"Scatter matrix — {min(8, len(cust_cols))} chỉ số / khách hàng",
                color_discrete_map=SEGMENT_COLORS,
                height=720,
            )
            fig_matrix.update_traces(diagonal_visible=False, showupperhalf=False)
            st.plotly_chart(fig_matrix, use_container_width=True)

            sunburst_cols = _available_cols(cust_sample, ["Segment", "Churn_Risk", "Value_Tier"])
            if len(sunburst_cols) >= 2:
                fig_sun = px.sunburst(
                    cust_sample,
                    path=sunburst_cols,
                    values="Monetary",
                    color="CLV" if "CLV" in cust_sample.columns else "Monetary",
                    color_continuous_scale="YlGnBu",
                    title="Sunburst: Segment → Churn → Value Tier (giá trị = Monetary)",
                    hover_data=hover_extra,
                )
                fig_sun.update_layout(height=520)
                st.plotly_chart(fig_sun, use_container_width=True)

            fig_cust_bubble = px.scatter(
                cust_sample,
                x="Recency",
                y="Frequency",
                size="Monetary",
                color="Segment",
                symbol="Churn_Risk" if "Churn_Risk" in cust_sample.columns else None,
                facet_col="Value_Tier" if "Value_Tier" in cust_sample.columns else None,
                title="RFM bubble: 6+ chiều (x,y,size,màu,symbol,facet)",
                labels={
                    "Recency": "Recency",
                    "Frequency": "Frequency",
                    "Monetary": "Monetary (£)",
                },
                color_discrete_map=SEGMENT_COLORS,
                hover_data=cust_cols + hover_extra,
                height=520,
            )
            st.plotly_chart(fig_cust_bubble, use_container_width=True)
    else:
        st.info("Cần `customer_segments` để hiển thị scatter matrix & sunburst đa chỉ số.")

    top_df = top_products.head(top_n)
    fig_treemap = px.treemap(
        top_df,
        path=["Description"],
        values="Total_Revenue",
        color="Total_Quantity",
        hover_data=PRODUCT_METRICS,
        color_continuous_scale="Blues",
        title=f"Treemap sản phẩm — {len(PRODUCT_METRICS)} chỉ số (màu=SL, size=DT)",
    )
    st.plotly_chart(fig_treemap, use_container_width=True)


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

    render_kpi_cards(segment_kpi_f, churn_kpi, monthly_revenue)

    customers = data.get("customer_segments")

    tab_overview, tab_multimetric, tab_revenue, tab_products, tab_3d, tab_tables = st.tabs(
        [
            "Tổng quan",
            "Đa chỉ số",
            "Doanh thu",
            "Sản phẩm",
            "Không gian 3D",
            "Bảng dữ liệu",
        ]
    )

    with tab_overview:
        col1, col2 = st.columns(2)

        with col1:
            seg_sorted = segment_kpi_f.sort_values("Total_Revenue", ascending=True)
            fig_seg = px.bar(
                seg_sorted,
                x="Total_Revenue",
                y="Segment",
                orientation="h",
                title=f"Doanh thu theo phân khúc ({len(SEGMENT_KPI_METRICS)} KPI/segment)",
                labels={"Total_Revenue": "Doanh thu (£)", "Segment": "Segment"},
                color="Avg_CLV",
                color_continuous_scale="Viridis",
                text=seg_sorted["Total_Revenue"].map(lambda v: f"£{v:,.0f}"),
                hover_data=SEGMENT_KPI_METRICS,
            )
            fig_seg.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig_seg, use_container_width=True)

        with col2:
            fig_pie = px.pie(
                segment_kpi_f,
                names="Segment",
                values="Revenue_Share_Pct",
                title="Tỷ trọng doanh thu (%) + hover KPI",
                color="Segment",
                color_discrete_map=SEGMENT_COLORS,
                hole=0.4,
                hover_data=[
                    "Customer_Count",
                    "Total_Revenue",
                    "Avg_CLV",
                    "Avg_AOV",
                    "Avg_Frequency",
                    "Avg_Recency",
                ],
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
                title=f"Churn risk ({len(CHURN_KPI_METRICS)} chỉ số hover)",
                color="Churn_Risk",
                color_discrete_map=CHURN_COLORS,
                hole=0.35,
                hover_data=CHURN_KPI_METRICS,
            )
            fig_churn.update_traces(textposition="inside", textinfo="percent+label")
            st.plotly_chart(fig_churn, use_container_width=True)

        with col4:
            fig_rfm = px.scatter(
                segment_kpi_f,
                x="Avg_Recency",
                y="Avg_Frequency",
                size="Total_Revenue",
                color="Segment",
                text="Avg_AOV",
                hover_data=SEGMENT_KPI_METRICS,
                title="RFM bubble segment: 8 KPI (x,y,size,màu,nhãn AOV,hover)",
                labels={
                    "Avg_Recency": "Recency TB (ngày)",
                    "Avg_Frequency": "Frequency TB",
                    "Total_Revenue": "Doanh thu",
                },
                color_discrete_map=SEGMENT_COLORS,
                size_max=50,
            )
            st.plotly_chart(fig_rfm, use_container_width=True)

    with tab_multimetric:
        render_multimetric_tab(
            segment_kpi_f,
            churn_kpi,
            monthly_revenue,
            segment_trend_f,
            top_products,
            customers,
            top_n,
            sample_3d,
        )

    with tab_revenue:
        fig_monthly = px.line(
            monthly_revenue,
            x="Invoice_Month",
            y="Monthly_Revenue",
            markers=True,
            title="Doanh thu theo tháng (hover đủ 4 chỉ số tháng)",
            labels={"Invoice_Month": "Tháng", "Monthly_Revenue": "Doanh thu (£)"},
            hover_data=MONTHLY_METRICS,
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
            title="Doanh thu theo segment & tháng (hover: Revenue, Orders, Customers)",
            labels={"Invoice_Month": "Tháng", "Revenue": "Doanh thu (£)", "Segment": "Segment"},
            color_discrete_map=SEGMENT_COLORS,
            hover_data=TREND_METRICS,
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
            title=f"Top {top_n} SP — màu=SL, hover {len(PRODUCT_METRICS)} chỉ số",
            labels={"Total_Revenue": "Doanh thu (£)", "Description": "Sản phẩm"},
            color="Total_Quantity",
            color_continuous_scale="Blues",
            hover_data=PRODUCT_METRICS,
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
