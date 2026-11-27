import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from utils.ui import (
    apply_custom_css,
    render_header,
    render_metric_card,
    render_smart_alert,
    get_plotly_layout_defaults
)
from utils.data_loader import load_claim_data
from utils.prediction import forecast_claim_volume, calculate_workload_fte

# Page configuration
st.set_page_config(
    page_title="STRYX - Workload Prediction",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply global dark futuristic stylesheet
apply_custom_css()

# Sidebar branding & navigation info
st.sidebar.markdown(
    """
    <div style="padding: 0.5rem 0 1rem 0;">
        <span style="font-size: 1.4rem; font-weight: 800; background: linear-gradient(135deg, #ffffff 0%, #c77dff 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">STRYX</span>
        <span style="font-size: 0.75rem; color: #a7a2bd; display: block; letter-spacing: 0.05em;">STAFFING & WORKLOAD INTELLIGENCE</span>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.markdown("### ⚙️ Konfigurasi Standar Kerja (WISN)")
st.sidebar.caption("Sesuaikan parameter waktu pelayanan koding dan kapasitas kerja bulanan:")

# Interactive sliders for WISN calculation
avg_minutes = st.sidebar.slider(
    "Waktu Rata-rata per Berkas Klaim (Menit)",
    min_value=5,
    max_value=60,
    value=20,
    step=1,
    help="Standar waktu verifikasi & koding berkas rekam medis rawat inap per episode."
)

working_hours = st.sidebar.slider(
    "Jam Kerja Efektif per Petugas / Bulan",
    min_value=100,
    max_value=180,
    value=140,
    step=5,
    help="Standar jam kerja produktif per staf koder/bulan (rata-rata 7 jam/hari x 20 hari kerja = 140 jam)."
)

current_staff = st.sidebar.number_input(
    "Jumlah Petugas Koder Aktif Saat Ini",
    min_value=1,
    max_value=30,
    value=4,
    step=1,
    help="Jumlah staf koder / verifikator klaim yang saat ini tersedia di unit Casemix."
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 📌 Status Integrasi Data")
st.sidebar.success("✅ Data Historis Klaim Terhubung (`data_klaim.xlsx`)")
st.sidebar.info("ℹ️ Mode Standar WISN Aktif (Menunggu `data_beban_kerja.xlsx` tahap berikutnya).")

# Header
render_header(
    title="PREDIKSI BEBAN KERJA & SDM",
    subtitle="Proyeksi tren volume pelayanan klaim ke depan, estimasi kebutuhan beban kerja verifikasi, dan rekomendasi kuota staf koder berbasis Workload Indicators of Staffing Need (WISN).",
    badge="MODUL 2"
)

# Load claim data
try:
    df = load_claim_data()
except Exception as e:
    st.error(f"Gagal membaca data klaim: {str(e)}")
    st.stop()

# Run forecasting
forecast_result = forecast_claim_volume(df, forecast_periods=3)
plotly_defaults = get_plotly_layout_defaults()

if forecast_result:
    hist_df = forecast_result["historical_df"]
    fut_df = forecast_result["forecast_df"]
    combined = forecast_result["combined_df"]
    trend_dir = forecast_result.get("trend_direction", "Stabil")

    # 1. Top Highlights
    next_month_row = fut_df.iloc[0]
    predicted_volume = int(next_month_row["VOLUME"])

    # Calculate Workload FTE for next month
    workload_eval = calculate_workload_fte(
        claim_volume=predicted_volume,
        avg_minutes_per_claim=avg_minutes,
        working_hours_per_month=working_hours,
        current_staff_count=current_staff
    )

    # 2. Executive Cards
    st.markdown("#### Proyeksi Beban Kerja Periode Mendatang (" + next_month_row["BULAN_NAMA"] + ")")
    
    col_w1, col_w2, col_w3, col_w4 = st.columns(4)
    with col_w1:
        render_metric_card(
            label="Proyeksi Volume Klaim",
            value=f"{predicted_volume} Berkas",
            delta=f"Tren {trend_dir}",
            delta_type="positive" if trend_dir == "Meningkat" else "neutral",
            sublabel=f"Periode {next_month_row['BULAN_NAMA']}"
        )
    with col_w2:
        render_metric_card(
            label="Kebutuhan Jam Kerja",
            value=f"{workload_eval['total_hours_needed']:.1f} Jam",
            delta=f"@{avg_minutes} mnt/berkas",
            delta_type="neutral",
            sublabel="Total Waktu Koding Bulanan"
        )
    with col_w3:
        gap_sign = "+" if workload_eval['staff_gap'] > 0 else ""
        render_metric_card(
            label="Kebutuhan Staf (FTE)",
            value=f"{workload_eval['fte_needed']:.2f} FTE",
            delta=f"Rekomendasi: {workload_eval['fte_recommended']} Org",
            delta_type="positive" if workload_eval['staff_gap'] >= 0 else "negative",
            sublabel=f"Staf Saat Ini: {workload_eval['current_staff']} Org"
        )
    with col_w4:
        util_rate = workload_eval["utilization_rate"]
        render_metric_card(
            label="Beban Kapasitas Staf",
            value=f"{util_rate:.1f}%",
            delta=workload_eval["status"].split(" ")[0],
            delta_type=workload_eval["status_color"],
            sublabel="Tingkat Utilisasi Kerja"
        )

    # Status Recommendation Banner
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    render_smart_alert(
        title=f"Rekomendasi Penugasan: {workload_eval['status']}",
        message=workload_eval["recommendation"],
        alert_type=workload_eval["status_color"]
    )

    st.markdown("---")

    # 3. Forecast Chart & History
    col_fc1, col_fc2 = st.columns([1.5, 1])

    with col_fc1:
        st.markdown("#### Proyeksi Volume Klaim 3 Bulan ke Depan")
        
        fig_fc = go.Figure()

        # Historical Line
        fig_fc.add_trace(
            go.Scatter(
                x=hist_df["BULAN_NAMA"],
                y=hist_df["VOLUME"],
                mode="lines+markers+text",
                name="Volume Historis",
                text=hist_df["VOLUME"],
                textposition="top center",
                line=dict(color="#9d4edd", width=3),
                marker=dict(size=8, color="#c77dff")
            )
        )

        # Forecast Line
        # Connect last historical to first forecast point
        connect_x = [hist_df["BULAN_NAMA"].iloc[-1]] + fut_df["BULAN_NAMA"].tolist()
        connect_y = [hist_df["VOLUME"].iloc[-1]] + fut_df["VOLUME"].tolist()

        fig_fc.add_trace(
            go.Scatter(
                x=connect_x,
                y=connect_y,
                mode="lines+markers+text",
                name="Proyeksi Prediksi",
                text=[""] + fut_df["VOLUME"].tolist(),
                textposition="top center",
                line=dict(color="#00f5d4", width=3, dash="dash"),
                marker=dict(size=8, color="#00f5d4", symbol="star")
            )
        )

        layout_fc = plotly_defaults.copy()
        layout_fc.update(
            height=380,
            title_text="Tren Volume Berkas Klaim (Historis vs Model Prediksi)",
            xaxis_title="Periode Pelayanan",
            yaxis_title="Volume Berkas Klaim"
        )
        fig_fc.update_layout(layout_fc)
        st.plotly_chart(fig_fc, use_container_width=True)

    with col_fc2:
        st.markdown("#### Tabel Rincian Proyeksi")
        combined_table = combined.copy()
        combined_table.columns = ["Periode", "Nama Periode", "Volume Berkas", "Status Data"]
        st.dataframe(
            combined_table[["Nama Periode", "Volume Berkas", "Status Data"]],
            column_config={
                "Nama Periode": "Periode",
                "Volume Berkas": "Volume (Episode)",
                "Status Data": "Kategori"
            },
            hide_index=True,
            use_container_width=True,
            height=330
        )

    # 4. What-If Scenario Simulator
    st.markdown("---")
    st.markdown("#### Simulasi Lonjakan Volume Pelayanan (What-If Analysis)")
    st.markdown("Simulasikan dampak jika terjadi lonjakan kasus tidak terduga (misalnya epidemi musiman atau penambahan kuota tempat tidur) terhadap beban kerja petugas koder.")

    surge_pct = st.slider(
        "Simulasi Kenaikan Volume Pasien / Klaim (%):",
        min_value=-30,
        max_value=100,
        value=20,
        step=5,
        format="%d%%"
    )

    sim_volume = int(predicted_volume * (1 + surge_pct / 100.0))
    sim_eval = calculate_workload_fte(
        claim_volume=sim_volume,
        avg_minutes_per_claim=avg_minutes,
        working_hours_per_month=working_hours,
        current_staff_count=current_staff
    )

    col_sim1, col_sim2, col_sim3 = st.columns(3)
    with col_sim1:
        st.markdown(
            f"""
            <div class="stryx-metric-card">
                <div class="stryx-metric-label">Volume Hasil Simulasi ({surge_pct:+}%)</div>
                <div class="stryx-metric-value">{sim_volume} Berkas</div>
                <div style="font-size: 0.8rem; color: #a7a2bd; margin-top: 0.3rem;">Baseline: {predicted_volume} berkas</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with col_sim2:
        st.markdown(
            f"""
            <div class="stryx-metric-card">
                <div class="stryx-metric-label">Total Jam Kerja Koding</div>
                <div class="stryx-metric-value">{sim_eval['total_hours_needed']:.1f} Jam</div>
                <div style="font-size: 0.8rem; color: #a7a2bd; margin-top: 0.3rem;">Beban per Petugas: {sim_eval['total_hours_needed']/current_staff:.1f} Jam</div>
            </div>
            """,
            unsafe_allow_html=True
        )
    with col_sim3:
        sim_color = "#f72585" if sim_eval['staff_gap'] < 0 else "#00f5d4"
        st.markdown(
            f"""
            <div class="stryx-metric-card">
                <div class="stryx-metric-label">Kebutuhan Staf Optimal</div>
                <div class="stryx-metric-value" style="color: {sim_color};">{sim_eval['fte_recommended']} Petugas</div>
                <div style="font-size: 0.8rem; color: #a7a2bd; margin-top: 0.3rem;">Status: <b>{sim_eval['status']}</b></div>
            </div>
            """,
            unsafe_allow_html=True
        )
