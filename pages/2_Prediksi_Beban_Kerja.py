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
from utils.data_loader import load_claim_data, load_workload_data
from utils.prediction import (
    forecast_claim_volume,
    calculate_workload_fte,
    analyze_empirical_workload,
    build_workload_template_bytes
)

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

# -----------------------------------------------------------------------------
# SIDEBAR: UPLOAD DATA BEBAN KERJA
# -----------------------------------------------------------------------------
st.sidebar.markdown("### 📂 Upload Data")

uploaded_workload_file = st.sidebar.file_uploader(
    "Upload Data Beban Kerja Petugas (.xlsx)",
    type=["xlsx", "xls"],
    key="uploader_beban_kerja",
    help="Unggah file Excel beban kerja petugas koder untuk kalibrasi otomatis parameter WISN & analisis beban staf."
)

st.sidebar.download_button(
    label="📥 Download Template Beban Kerja (.xlsx)",
    data=build_workload_template_bytes(),
    file_name="template_data_beban_kerja.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True,
    help="Unduh contoh format Excel beban kerja yang sesuai dengan sistem STRYX."
)

# Load claim data (default data/data_klaim.xlsx)
try:
    df = load_claim_data()
except Exception as e:
    st.error(f"Gagal membaca data klaim: {str(e)}")
    st.stop()

# Load workload data (uploaded or default data/data_beban_kerja.xlsx if available)
workload_df = None
emp_stats = {}
try:
    workload_df = load_workload_data(uploaded_workload_file)
    if workload_df is not None:
        emp_stats = analyze_empirical_workload(workload_df)
except Exception as e:
    st.sidebar.error(f"Format file beban kerja tidak valid: {str(e)}")
    workload_df = None

# Determine default WISN parameters (calibrated from empirical data if available, else defaults)
default_minutes = int(np.clip(round(emp_stats.get("avg_minutes", 20.0)), 5, 60)) if emp_stats else 20
default_hours = int(np.clip(round(emp_stats.get("avg_working_hours", 140.0) / 5) * 5, 100, 180)) if emp_stats else 140
default_staff = int(np.clip(emp_stats.get("active_staff", 4), 1, 30)) if emp_stats else 4

st.sidebar.markdown("---")
st.sidebar.markdown("### ⚙️ Konfigurasi Standar Kerja (WISN)")
if emp_stats:
    st.sidebar.caption("Parameter default di bawah telah dikalibrasi otomatis dari dataset beban kerja. Anda tetap dapat menggesernya untuk simulasi:")
else:
    st.sidebar.caption("Sesuaikan parameter waktu pelayanan koding dan kapasitas kerja bulanan:")

# Interactive sliders for WISN calculation
avg_minutes = st.sidebar.slider(
    "Waktu Rata-rata per Berkas Klaim (Menit)",
    min_value=5,
    max_value=60,
    value=default_minutes,
    step=1,
    help="Standar waktu verifikasi & koding berkas rekam medis rawat inap per episode."
)

working_hours = st.sidebar.slider(
    "Jam Kerja Efektif per Petugas / Bulan",
    min_value=100,
    max_value=180,
    value=default_hours,
    step=5,
    help="Standar jam kerja produktif per staf koder/bulan (rata-rata 7 jam/hari x 20 hari kerja = 140 jam)."
)

current_staff = st.sidebar.number_input(
    "Jumlah Petugas Koder Aktif Saat Ini",
    min_value=1,
    max_value=30,
    value=default_staff,
    step=1,
    help="Jumlah staf koder / verifikator klaim yang saat ini tersedia di unit Casemix."
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 📌 Status Integrasi Data")
st.sidebar.success(f"✅ Data Klaim Terhubung ({len(df):,} episode)")

if emp_stats:
    sumber_bk = "Unggahan Kustom" if uploaded_workload_file is not None else "File Lokal (`data_beban_kerja.xlsx`)"
    st.sidebar.success(f"✅ Data Beban Kerja {sumber_bk} Aktif ({len(workload_df):,} baris, {emp_stats['active_staff']} petugas)")
else:
    st.sidebar.info("ℹ️ Mode Standar WISN Default Aktif (Unggah `data_beban_kerja.xlsx` di atas jika sudah siap).")

# Header
render_header(
    title="PREDIKSI BEBAN KERJA & SDM",
    subtitle="Proyeksi tren volume pelayanan klaim ke depan, estimasi kebutuhan beban kerja verifikasi, dan rekomendasi kuota staf koder berbasis Workload Indicators of Staffing Need (WISN).",
    badge="MODUL 2"
)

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

    # 5. Empirical Staff Workload Breakdown (when data_beban_kerja.xlsx is uploaded or present)
    st.markdown("---")
    if emp_stats:
        st.markdown("#### 👥 Analisis Beban Kerja Empiris per Petugas")
        st.caption(
            f"Ringkasan performa dan pemerataan beban kerja berdasarkan data aktual ({emp_stats['period_count']} periode, total {emp_stats['total_files']:,} berkas selesai)."
        )

        col_e1, col_e2, col_e3, col_e4 = st.columns(4)
        with col_e1:
            render_metric_card(
                label="Kecepatan Aktual Rata-rata",
                value=f"{emp_stats['avg_minutes']:.1f} Mnt",
                delta="Per Berkas Klaim",
                delta_type="neutral",
                sublabel="Terkalibrasi ke Sidebar WISN"
            )
        with col_e2:
            render_metric_card(
                label="Jam Efektif Rata-rata",
                value=f"{emp_stats['avg_working_hours']:.1f} Jam",
                delta="Per Petugas / Bulan",
                delta_type="neutral",
                sublabel="Kapasitas Reguler Aktual"
            )
        with col_e3:
            render_metric_card(
                label="Akumulasi Jam Lembur",
                value=f"{emp_stats['total_lembur']:.1f} Jam",
                delta="Perlu Evaluasi" if emp_stats['total_lembur'] > 0 else "Nihil",
                delta_type="negative" if emp_stats['total_lembur'] > 10 else "positive",
                sublabel="Total Seluruh Periode"
            )
        with col_e4:
            render_metric_card(
                label="Total Berkas Backlog",
                value=f"{emp_stats['total_backlog']} Berkas",
                delta="Tertunda" if emp_stats['total_backlog'] > 0 else "Terselesaikan",
                delta_type="negative" if emp_stats['total_backlog'] > 0 else "positive",
                sublabel="Sisa Berkas Belum Selesai"
            )

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

        staff_df = emp_stats["staff_summary_df"]
        col_g1, col_g2 = st.columns([1.2, 1])

        with col_g1:
            fig_staff = px.bar(
                staff_df,
                x="NAMA_PETUGAS",
                y="UTILISASI_PERSEN",
                color="STATUS_BEBAN",
                text="UTILISASI_PERSEN",
                color_discrete_map={
                    "Overload": "#f72585",
                    "Optimal": "#00f5d4",
                    "Underutilized": "#9d4edd"
                },
                hover_data=["PERAN", "TOTAL_BERKAS", "TOTAL_JAM_LEMBUR", "TOTAL_BACKLOG"]
            )
            fig_staff.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            fig_staff.add_hline(y=100, line_dash="dot", line_color="#f72585", annotation_text="Batas Kapasitas 100%")
            layout_staff = plotly_defaults.copy()
            layout_staff.update(
                height=360,
                title_text="Tingkat Utilisasi Beban Kerja per Petugas (%)",
                xaxis_title="Nama Petugas",
                yaxis_title="Utilisasi Kapasitas (%)"
            )
            fig_staff.update_layout(layout_staff)
            st.plotly_chart(fig_staff, use_container_width=True)

        with col_g2:
            st.markdown("##### Rincian Beban Kerja Petugas")
            display_staff = staff_df[[
                "NAMA_PETUGAS", "PERAN", "TOTAL_BERKAS", "RATA_MENIT_BERKAS",
                "TOTAL_JAM_LEMBUR", "TOTAL_BACKLOG", "UTILISASI_PERSEN", "STATUS_BEBAN"
            ]].copy()
            display_staff["RATA_MENIT_BERKAS"] = display_staff["RATA_MENIT_BERKAS"].round(1)
            display_staff["UTILISASI_PERSEN"] = display_staff["UTILISASI_PERSEN"].apply(lambda v: f"{v:.1f}%")

            st.dataframe(
                display_staff,
                column_config={
                    "NAMA_PETUGAS": "Petugas",
                    "PERAN": "Peran",
                    "TOTAL_BERKAS": "Selesai",
                    "RATA_MENIT_BERKAS": "Mnt/Berkas",
                    "TOTAL_JAM_LEMBUR": "Lembur (Jam)",
                    "TOTAL_BACKLOG": "Backlog",
                    "UTILISASI_PERSEN": "Utilisasi",
                    "STATUS_BEBAN": "Status"
                },
                hide_index=True,
                use_container_width=True,
                height=320
            )
    else:
        st.markdown("#### 📂 Integrasi Data Beban Kerja Petugas (`data_beban_kerja.xlsx`)")
        st.info(
            "Saat ini halaman berjalan menggunakan **Mode Standar WISN Default**. "
            "Jika dataset Excel beban kerja petugas sudah selesai dibuat, unggah melalui panel **Upload Data** di sidebar sebelah kiri "
            "(atau simpan ke `data/data_beban_kerja.xlsx`) untuk mengaktifkan kalibrasi otomatis dan visualisasi beban kerja per petugas."
        )

