import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from utils.ui import (
    apply_custom_css,
    render_header,
    render_metric_card,
    render_smart_alert,
    format_idr,
    get_plotly_layout_defaults
)
from utils.data_loader import load_claim_data, build_claim_template_bytes
from utils.calculations import (
    calculate_kpi_summary,
    get_monthly_trends,
    get_selisih_distribution,
    get_top_diagnosis,
    get_cost_components,
    detect_risk_cases,
    generate_smart_alerts,
    generate_efficiency_recommendations
)

# Page configuration
st.set_page_config(
    page_title="STRYX - Claim Monitoring",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply global dark futuristic stylesheet
apply_custom_css()

# ===================== SIDEBAR =====================
st.sidebar.markdown(
    """
    <div style="padding: 0.5rem 0 1rem 0;">
        <span style="font-size: 1.4rem; font-weight: 800; color: #FFFFFF; letter-spacing: 0.04em;">STRYX</span>
        <span style="font-size: 0.75rem; color: #B1E7EA; display: block; letter-spacing: 0.05em;">HOSPITAL CLAIM INTELLIGENCE</span>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.markdown("### Upload Data")
uploaded_file = st.sidebar.file_uploader(
    "Upload File Excel Klaim (.xlsx)",
    type=["xlsx", "xls"],
    help="Unggah file data klaim sesuai format template STRYX."
)

st.sidebar.download_button(
    label="📥 Download Template Data Klaim (.xlsx)",
    data=build_claim_template_bytes(),
    file_name="template_data_klaim.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    use_container_width=True,
    help="Unduh contoh format Excel data klaim yang sesuai dengan sistem STRYX."
)

# Load data (uploaded or default)
try:
    if uploaded_file is not None:
        raw_df = load_claim_data(uploaded_file)
        st.sidebar.success(f"File kustom dimuat: {len(raw_df):,} episode")
    else:
        raw_df = load_claim_data()
        st.sidebar.info(f"Dataset bawaan aktif: {len(raw_df):,} episode")
except Exception as err:
    st.error(f"Terjadi kesalahan saat memuat data: {str(err)}")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.markdown("### Filter Dashboard")

# 1. Filter Periode (Bulan)
available_months = sorted(raw_df["BULAN"].dropna().unique().tolist())
month_display_map = raw_df.drop_duplicates("BULAN").set_index("BULAN")["BULAN_NAMA"].to_dict()

selected_months = st.sidebar.multiselect(
    "Periode Bulan",
    options=available_months,
    default=available_months,
    format_func=lambda x: month_display_map.get(x, x),
    help="Pilih satu atau beberapa bulan pelayanan rawat inap."
)

# 2. Filter Kelas Rawat
available_classes = sorted(raw_df["KELAS_RAWAT"].dropna().unique().tolist())
selected_classes = st.sidebar.multiselect(
    "Kelas Perawatan",
    options=available_classes,
    default=available_classes
)

# 3. Filter Diagnosis (Top list or All)
available_diags = sorted(raw_df["DIAGLIST"].dropna().unique().tolist())
selected_diags = st.sidebar.multiselect(
    "Diagnosis ICD-10",
    options=available_diags,
    default=[],
    help="Biarkan kosong untuk memilih seluruh diagnosis."
)

# 4. Filter Status Keluar
available_status = sorted(raw_df["DISCHARGE_STATUS"].dropna().unique().tolist())
selected_status = st.sidebar.multiselect(
    "Status Pasien Keluar",
    options=available_status,
    default=available_status
)

# 5. Filter ICU & Ventilator
col_f1, col_f2 = st.sidebar.columns(2)
with col_f1:
    icu_filter = st.selectbox("Kasus ICU", ["Semua", "Ya", "Tidak"])
with col_f2:
    vent_filter = st.selectbox("Ventilator", ["Semua", "Ya", "Tidak"])

# 6. Filter DPJP
available_dpjp = sorted(raw_df["DPJP"].dropna().unique().tolist())
selected_dpjp = st.sidebar.multiselect(
    "Dokter DPJP",
    options=available_dpjp,
    default=[],
    help="Biarkan kosong untuk memilih semua DPJP."
)

# Reset Button
if st.sidebar.button("Reset Semua Filter", use_container_width=True):
    st.rerun()

# ===================== LOGIKA FILTER =====================
filtered_df = raw_df.copy()

if selected_months:
    filtered_df = filtered_df[filtered_df["BULAN"].isin(selected_months)]

if selected_classes:
    filtered_df = filtered_df[filtered_df["KELAS_RAWAT"].isin(selected_classes)]

if selected_diags:
    filtered_df = filtered_df[filtered_df["DIAGLIST"].isin(selected_diags)]

if selected_status:
    filtered_df = filtered_df[filtered_df["DISCHARGE_STATUS"].isin(selected_status)]

if icu_filter == "Ya":
    filtered_df = filtered_df[filtered_df["ICU_INDIKATOR"] == 1]
elif icu_filter == "Tidak":
    filtered_df = filtered_df[filtered_df["ICU_INDIKATOR"] == 0]

if vent_filter == "Ya":
    filtered_df = filtered_df[filtered_df["VENT_HOUR"] > 0]
elif vent_filter == "Tidak":
    filtered_df = filtered_df[filtered_df["VENT_HOUR"] == 0]

if selected_dpjp:
    filtered_df = filtered_df[filtered_df["DPJP"].isin(selected_dpjp)]

# Verify if empty after filtering
if filtered_df.empty:
    st.warning("Tidak ada data klaim yang sesuai dengan kriteria filter yang Anda pilih. Silakan sesuaikan kembali pilihan filter di sidebar.")
    st.stop()

# Pre-calculate shared metrics
kpis = calculate_kpi_summary(filtered_df)
plotly_defaults = get_plotly_layout_defaults()

# ===================== HEADER =====================
render_header(
    title="MONITORING KLAIM & RISIKO",
    subtitle=f"Monitoring performa keuangan klaim rumah sakit, analisis disparitas tarif INA-CBG, dan evaluasi beban pelayanan medis (Total Data Terfilter: {len(filtered_df):,} episode).",
    badge="MODUL 1"
)

# ===================== NAVIGASI TAB =====================
tab_overview, tab_selisih, tab_beban, tab_risiko, tab_rekomendasi = st.tabs([
    "Ringkasan & Peringatan",
    "Analisis Selisih Tarif",
    "Beban Pelayanan Klinis",
    "Peta Risiko & Audit Klaim",
    "Rekomendasi Efisiensi"
])

# ===================== TAB 1: RINGKASAN & PERINGATAN =====================
with tab_overview:
    # 1. Smart Alerts Container (Requirement #12)
    alerts = generate_smart_alerts(filtered_df)
    if alerts:
        with st.expander(f"Notifikasi Cerdas & Peringatan Risiko ({len(alerts)} Isu Terdeteksi)", expanded=True):
            for alert in alerts:
                render_smart_alert(
                    title=alert["title"],
                    message=alert["message"],
                    alert_type=alert["type"]
                )

    # 2. Top KPI Scorecards (Requirement #3)
    st.markdown("#### Indikator Kinerja Utama (Executive KPI Cards)")
    
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    
    with col1:
        render_metric_card(
            label="Total Kasus JKN",
            value=f"{kpis['total_kasus']:,}".replace(",", "."),
            delta=f"{kpis['total_kasus']/len(raw_df)*100:.1f}% data",
            delta_type="neutral",
            sublabel="Episode Rawat Inap"
        )
    with col2:
        render_metric_card(
            label="Tarif Rumah Sakit",
            value=format_idr(kpis["total_tarif_rs"], compact=True),
            delta="Tagihan RS",
            delta_type="neutral",
            sublabel=format_idr(kpis["total_tarif_rs"])
        )
    with col3:
        render_metric_card(
            label="Tarif INA-CBG",
            value=format_idr(kpis["total_tarif_inacbg"], compact=True),
            delta=f"Rasio {kpis['approval_ratio']:.1f}%",
            delta_type="positive" if kpis["approval_ratio"] >= 90 else "negative",
            sublabel="Plafon Klaim Disetujui"
        )
    with col4:
        selisih_val = kpis["total_selisih"]
        delta_label = f"{kpis['persen_selisih']:+.1f}% Gap"
        delta_type = "negative" if selisih_val > 0 else "positive"
        render_metric_card(
            label="Total Selisih Tarif",
            value=format_idr(selisih_val, compact=True),
            delta=delta_label,
            delta_type=delta_type,
            sublabel="Tarif RS - INA-CBG"
        )
    with col5:
        render_metric_card(
            label="Rata-rata LOS",
            value=f"{kpis['rata_los']:.1f} Hari",
            delta="Lama Rawat",
            delta_type="neutral",
            sublabel="Length of Stay Rata-rata"
        )
    with col6:
        render_metric_card(
            label="Kasus Rawat ICU",
            value=f"{kpis['total_icu']} Kasus",
            delta=f"{kpis['persen_icu']:.1f}% Kasus",
            delta_type="negative" if kpis["persen_icu"] > 15 else "neutral",
            sublabel="Utilisasi Ruang Intensif"
        )

    st.markdown("<div style='height: 15px;'></div>", unsafe_allow_html=True)

    # 3. Tren Bulanan Kasus, Nominal, dan Selisih Tarif (Requirement #4)
    st.markdown("#### Tren Kasus, Klaim, dan Selisih Tarif per Bulan")
    
    trends = get_monthly_trends(filtered_df)
    
    if not trends.empty and len(trends) > 1:
        # Create dual-axis Plotly Chart
        fig_trend = make_subplots(specs=[[{"secondary_y": True}]])

        # Bar: Tarif RS
        fig_trend.add_trace(
            go.Bar(
                x=trends["BULAN_NAMA"],
                y=trends["TARIF_RS"],
                name="Tarif RS (Tagihan)",
                marker_color="#3A534D",
                opacity=0.9,
                hovertemplate="Tarif RS: Rp %{y:,.0f}<extra></extra>"
            ),
            secondary_y=False
        )

        # Bar: Tarif INA-CBG
        fig_trend.add_trace(
            go.Bar(
                x=trends["BULAN_NAMA"],
                y=trends["TARIF_INACBG"],
                name="Tarif INA-CBG (Paket)",
                marker_color="#58A67F",
                opacity=0.9,
                hovertemplate="Tarif INA-CBG: Rp %{y:,.0f}<extra></extra>"
            ),
            secondary_y=False
        )

        # Line: Selisih Tarif (Secondary Axis)
        fig_trend.add_trace(
            go.Scatter(
                x=trends["BULAN_NAMA"],
                y=trends["SELISIH_TARIF"],
                name="Selisih Tarif (RS - CBG)",
                mode="lines+markers+text",
                text=[format_idr(val, compact=True) for val in trends["SELISIH_TARIF"]],
                textposition="top center",
                textfont=dict(color="#E11D48", size=11),
                line=dict(color="#E11D48", width=3, dash="dot"),
                marker=dict(size=8, color="#E11D48", symbol="diamond"),
                hovertemplate="Selisih: Rp %{y:,.0f}<extra></extra>"
            ),
            secondary_y=True
        )

        layout_trend = plotly_defaults.copy()
        layout_trend.update(
            barmode="group",
            height=420,
            title_text="Perbandingan Finansial Bulanan: Tagihan RS vs INA-CBG vs Selisih",
            yaxis_title="Nominal Klaim (IDR)",
            yaxis2=dict(
                title="Nominal Selisih (IDR)",
                showgrid=False,
                zeroline=True,
                zerolinecolor="rgba(225, 29, 72, 0.35)",
                tickfont=dict(color="#9F1239"),
                title_font=dict(color="#9F1239")
            )
        )
        fig_trend.update_layout(layout_trend)
        st.plotly_chart(fig_trend, use_container_width=True)

        # Ringkasan Kenaikan/Penurunan Bulanan (Table Cards)
        st.markdown("##### Perbandingan Kenaikan/Penurunan Antar Periode (Month-over-Month)")
        col_t1, col_t2, col_t3 = st.columns(3)
        for idx, row in trends.iterrows():
            col_target = [col_t1, col_t2, col_t3][idx % 3]
            with col_target:
                kasus_mom = f"{row['KASUS_MOM']:+.1f}%" if pd.notna(row['KASUS_MOM']) else "Baseline"
                selisih_mom = f"{row['SELISIH_MOM']:+.1f}%" if pd.notna(row['SELISIH_MOM']) else "Baseline"
                st.markdown(
                    f"""
                    <div class="stryx-metric-card" style="margin-bottom: 0.8rem;">
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <span style="font-weight: 700; color: #1B312D; font-size: 0.96rem; font-family: 'Poppins', sans-serif;">{row['BULAN_NAMA']}</span>
                            <span class="stryx-badge">{row['JUMLAH_KASUS']} Kasus</span>
                        </div>
                        <div style="margin-top: 0.55rem; font-size: 0.84rem; color: #5C7971;">
                            <div>• Total RS: <b style="color: #1B312D;">{format_idr(row['TARIF_RS'], compact=True)}</b></div>
                            <div>• Total CBG: <b style="color: #1B312D;">{format_idr(row['TARIF_INACBG'], compact=True)}</b></div>
                            <div>• Selisih: <b style="color: {'#9F1239' if row['SELISIH_TARIF'] > 0 else '#386D55'};">{format_idr(row['SELISIH_TARIF'], compact=True)}</b> ({selisih_mom})</div>
                            <div>• Rata-rata LOS: <b style="color: #1B312D;">{row['RATA_LOS']:.1f} hari</b> | ICU: <b style="color: #1B312D;">{row['KASUS_ICU']} kasus</b></div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
    else:
        st.info("Pilih minimal dua bulan pada filter periode untuk melihat visualisasi perbandingan tren bulanan.")

# # ===================== TAB 2: ANALISIS SELISIH TARIF =====================

with tab_selisih:
    st.markdown("#### Analisis Disparitas & Distribusi Selisih Tarif")
    
    dist_info = get_selisih_distribution(filtered_df)
    summary_dist = dist_info["summary_df"]
    stats_dist = dist_info["stats"]

    # 1. Distribusi Selisih Tarif Cards & Donut Chart (Requirement #5)
    col_d1, col_d2 = st.columns([1, 1.3])
    
    with col_d1:
        st.markdown("##### Komposisi Status Selisih Tarif")
        if not summary_dist.empty:
            color_map = {
                "Positif (Tarif RS > INA-CBG)": "#E11D48",
                "Negatif (Tarif RS < INA-CBG)": "#58A67F",
                "Nol (Tarif RS = INA-CBG)": "#6FD2D9"
            }
            fig_pie = px.pie(
                summary_dist,
                names="Kategori",
                values="Jumlah_Kasus",
                hole=0.6,
                color="Kategori",
                color_discrete_map=color_map
            )
            layout_pie = plotly_defaults.copy()
            layout_pie.update(
                height=320,
                margin=dict(l=10, r=10, t=20, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5)
            )
            fig_pie.update_layout(layout_pie)
            fig_pie.update_traces(
                textposition='inside',
                textinfo='percent+label',
                hovertemplate="<b>%{label}</b><br>Jumlah: %{value} kasus<br>Persentase: %{percent}<extra></extra>"
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    with col_d2:
        st.markdown("##### Ringkasan Dampak Finansial")
        for _, row in summary_dist.iterrows():
            is_pos = "Positif" in row["Kategori"]
            is_neg = "Negatif" in row["Kategori"]
            badge_color = "#9F1239" if is_pos else ("#386D55" if is_neg else "#45878A")
            desc = "Tagihan RS melebihi plafon INA-CBG (Potensi Defisit RS)" if is_pos else (
                "Tagihan RS di bawah INA-CBG (Efisiensi Biaya / Surplus RS)" if is_neg else "Klaim seimbang sempurna"
            )
            st.markdown(
                f"""
                <div class="stryx-metric-card" style="margin-bottom: 0.6rem; padding: 0.9rem 1.1rem;">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-weight: 700; color: {badge_color};">{row['Kategori']}</span>
                        <span style="font-weight: 800; font-size: 1.08rem; color: #1B312D;">{row['Jumlah_Kasus']} Kasus ({row['Persentase']:.1f}%)</span>
                    </div>
                    <div style="font-size: 0.82rem; color: #5C7971; margin-top: 0.2rem;">{desc}</div>
                    <div style="font-size: 0.95rem; font-weight: 700; color: #1B312D; margin-top: 0.35rem;">
                        Akumulasi: <span style="color: {badge_color};">{format_idr(row['Total_Nominal'])}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("---")

    # 2. Ranking Top 10 Diagnosis Interaktif (Requirement #6 & #7)
    st.markdown("#### Ranking Top 10 Diagnosis")
    
    sort_choice = st.radio(
        "Pilih Kriteria Pengurutan Diagnosis:",
        options=[
            ("selisih_terbesar", "Selisih Tarif Terbesar (RS > INA-CBG)"),
            ("total_tarif", "Total Biaya Pelayanan Tertinggi (TOTAL_TARIF)"),
            ("kasus_terbanyak", "Jumlah Episode Kasus Terbanyak"),
            ("selisih_negatif", "Selisih Tarif Negatif (Surplus Tertinggi)")
        ],
        format_func=lambda x: x[1],
        horizontal=True
    )

    top_diag_df = get_top_diagnosis(filtered_df, sort_by=sort_choice[0], top_n=10)

    if not top_diag_df.empty:
        col_g1, col_g2 = st.columns([1.4, 1])

        with col_g1:
            # Dynamic bar chart
            metric_col = (
                "TOTAL_SELISIH" if sort_choice[0] in ["selisih_terbesar", "selisih_negatif"]
                else ("TOTAL_TARIF_PELAYANAN" if sort_choice[0] == "total_tarif" else "JUMLAH_KASUS")
            )
            metric_title = (
                "Total Selisih Tarif (IDR)" if sort_choice[0] in ["selisih_terbesar", "selisih_negatif"]
                else ("Total Biaya Pelayanan (IDR)" if sort_choice[0] == "total_tarif" else "Jumlah Episode Kasus")
            )
            bar_color = "#E11D48" if sort_choice[0] == "selisih_terbesar" else ("#58A67F" if sort_choice[0] == "selisih_negatif" else "#3A534D")

            fig_top = px.bar(
                top_diag_df[::-1],
                x=metric_col,
                y="KODE_ICD",
                orientation="h",
                hover_data=["NAMA_DIAGNOSIS", "JUMLAH_KASUS", "TOTAL_TARIF_RS", "TOTAL_TARIF_INACBG", "TOTAL_SELISIH"],
                text=metric_col
            )
            fig_top.update_traces(
                marker_color=bar_color,
                texttemplate="%{x:,.0f}" if "TARIF" in metric_col or "SELISIH" in metric_col else "%{x}",
                textposition="outside"
            )
            layout_top = plotly_defaults.copy()
            layout_top.update(
                height=420,
                title_text=f"10 Diagnosis Utama Berdasarkan {sort_choice[1]}",
                xaxis_title=metric_title,
                yaxis_title="Kode ICD-10"
            )
            fig_top.update_layout(layout_top)
            st.plotly_chart(fig_top, use_container_width=True)

        with col_g2:
            st.markdown("##### Detail Data Diagnosis")
            table_display = top_diag_df[["KODE_ICD", "NAMA_DIAGNOSIS", "JUMLAH_KASUS", "TOTAL_TARIF_RS", "TOTAL_TARIF_INACBG", "TOTAL_SELISIH"]].copy()
            table_display["TOTAL_TARIF_RS"] = table_display["TOTAL_TARIF_RS"].apply(lambda v: format_idr(v, compact=True))
            table_display["TOTAL_TARIF_INACBG"] = table_display["TOTAL_TARIF_INACBG"].apply(lambda v: format_idr(v, compact=True))
            table_display["TOTAL_SELISIH"] = table_display["TOTAL_SELISIH"].apply(lambda v: format_idr(v, compact=True))
            
            st.dataframe(
                table_display,
                column_config={
                    "KODE_ICD": "Kode",
                    "NAMA_DIAGNOSIS": "Diagnosis",
                    "JUMLAH_KASUS": "Kasus",
                    "TOTAL_TARIF_RS": "Tarif RS",
                    "TOTAL_TARIF_INACBG": "Tarif CBG",
                    "TOTAL_SELISIH": "Selisih"
                },
                hide_index=True,
                use_container_width=True,
                height=380
            )

    # 3. Analisis Komposisi Komponen Biaya Pelayanan
    st.markdown("---")
    st.markdown("#### Distribusi Rincian Komponen Biaya Pelayanan Riil")
    cost_df = get_cost_components(filtered_df)
    
    col_c1, col_c2 = st.columns([1.2, 1])
    with col_c1:
        fig_cost = px.bar(
            cost_df,
            x="Nominal",
            y="Komponen",
            orientation="h",
            text="Persentase",
            color="Persentase",
            color_continuous_scale=["#C3E4F8", "#6FD2D9", "#58A67F", "#3A534D"]
        )
        fig_cost.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        layout_cost = plotly_defaults.copy()
        layout_cost.update(
            height=320,
            title_text="Kontribusi Komponen Pelayanan Terhadap Biaya Riil RS",
            xaxis_title="Nominal Biaya (IDR)",
            coloraxis_showscale=False
        )
        fig_cost.update_layout(layout_cost)
        st.plotly_chart(fig_cost, use_container_width=True)

    with col_c2:
        st.markdown("##### Tabel Rincian Biaya Riil")
        cost_table = cost_df.copy()
        cost_table["Nominal"] = cost_table["Nominal"].apply(lambda v: format_idr(v))
        cost_table["Persentase"] = cost_table["Persentase"].apply(lambda v: f"{v:.2f}%")
        st.dataframe(cost_table, hide_index=True, use_container_width=True, height=260)

# ===================== TAB: BEBAN PELAYANAN KLINIS =====================
with tab_beban:
    st.markdown("#### Pemantauan Beban Pelayanan Klinis Rawat Inap")
    
    col_b1, col_b2 = st.columns(2)
    
    # 1. Distribusi LOS (Lama Rawat)
    with col_b1:
        st.markdown("##### Distribusi Lama Rawat Inap (Length of Stay / LOS)")
        fig_los = px.histogram(
            filtered_df,
            x="LOS",
            nbins=16,
            color_discrete_sequence=["#45878A"],
            marginal="box"
        )
        layout_los = plotly_defaults.copy()
        layout_los.update(
            height=340,
            xaxis_title="Lama Rawat (Hari)",
            yaxis_title="Frekuensi Kasus"
        )
        fig_los.update_layout(layout_los)
        st.plotly_chart(fig_los, use_container_width=True)

    # 2. Utilisasi Ruang Intensif (ICU & Ventilator)
    with col_b2:
        st.markdown("##### Utilisasi ICU & Jam Ventilator")
        icu_summary = pd.DataFrame({
            "Kategori": ["Pasien ICU", "Non-ICU"],
            "Kasus": [
                (filtered_df["ICU_INDIKATOR"] == 1).sum(),
                (filtered_df["ICU_INDIKATOR"] == 0).sum()
            ]
        })
        fig_icu = px.pie(
            icu_summary,
            names="Kategori",
            values="Kasus",
            hole=0.55,
            color="Kategori",
            color_discrete_map={"Pasien ICU": "#E11D48", "Non-ICU": "#4E869D"}
        )
        layout_icu = plotly_defaults.copy()
        layout_icu.update(height=340)
        fig_icu.update_layout(layout_icu)
        st.plotly_chart(fig_icu, use_container_width=True)

    st.markdown("---")
    
    # 3. Distribusi Beban Kasus & Finansial Berdasarkan Dokter DPJP
    st.markdown("##### Distribusi Kasus Berdasarkan Dokter Penanggung Jawab Pelayanan (DPJP)")
    dpjp_agg = filtered_df.groupby("DPJP").agg(
        TOTAL_KASUS=("TARIF_RS", "count"),
        TOTAL_TARIF_RS=("TARIF_RS", "sum"),
        TOTAL_INACBG=("TARIF_INACBG", "sum"),
        TOTAL_SELISIH=("SELISIH_TARIF", "sum"),
        RATA_LOS=("LOS", "mean"),
        KASUS_ICU=("ICU_INDIKATOR", "sum")
    ).reset_index().sort_values("TOTAL_KASUS", ascending=False)

    col_dp1, col_dp2 = st.columns([1.3, 1])
    with col_dp1:
        fig_dpjp = px.bar(
            dpjp_agg,
            x="DPJP",
            y="TOTAL_KASUS",
            color="TOTAL_SELISIH",
            color_continuous_scale=["#C3E4F8", "#6FD2D9", "#58A67F", "#3A534D"],
            text="TOTAL_KASUS"
        )
        layout_dpjp = plotly_defaults.copy()
        layout_dpjp.update(
            height=340,
            xaxis_title="Nama Dokter DPJP",
            yaxis_title="Jumlah Episode Pasien"
        )
        fig_dpjp.update_layout(layout_dpjp)
        st.plotly_chart(fig_dpjp, use_container_width=True)

    with col_dp2:
        dpjp_table = dpjp_agg.copy()
        dpjp_table["TOTAL_SELISIH"] = dpjp_table["TOTAL_SELISIH"].apply(lambda v: format_idr(v, compact=True))
        dpjp_table["TOTAL_TARIF_RS"] = dpjp_table["TOTAL_TARIF_RS"].apply(lambda v: format_idr(v, compact=True))
        dpjp_table["RATA_LOS"] = dpjp_table["RATA_LOS"].apply(lambda v: f"{v:.1f} hari")
        
        st.dataframe(
            dpjp_table,
            column_config={
                "DPJP": "Dokter DPJP",
                "TOTAL_KASUS": "Kasus",
                "TOTAL_TARIF_RS": "Tarif RS",
                "TOTAL_SELISIH": "Selisih",
                "RATA_LOS": "Rata LOS",
                "KASUS_ICU": "ICU"
            },
            hide_index=True,
            use_container_width=True,
            height=320
        )

# ===================== TAB 4: PETA RISIKO KLAIM & AUDIT BERKAS =====================

with tab_risiko:
    st.markdown("#### Peta Risiko Klaim & Deteksi Anomali Berkas")
    st.markdown("Identifikasi dini kasus-kasus rawat inap dengan karakteristik ekstrem (LOS panjang, disparitas tarif besar, ICU, dan pemakaian ventilator) yang memerlukan verifikasi klinis atau audit koding lanjutan.")

    risk_df = detect_risk_cases(filtered_df)

    # 1. Summary Cards Risiko
    r_high = (risk_df["TINGKAT_RISIKO"] == "Tinggi (Audit Prioritas)").sum()
    r_med = (risk_df["TINGKAT_RISIKO"] == "Sedang (Waspada)").sum()
    r_low = (risk_df["TINGKAT_RISIKO"] == "Rendah (Normal)").sum()

    col_r1, col_r2, col_r3 = st.columns(3)
    with col_r1:
        render_metric_card("Kasus Risiko Tinggi", f"{r_high} Episode", f"{r_high/len(risk_df)*100:.1f}%", "negative", "Prioritas Audit Koding & DPJP")
    with col_r2:
        render_metric_card("Kasus Risiko Sedang", f"{r_med} Episode", f"{r_med/len(risk_df)*100:.1f}%", "neutral", "Perlu Review Tambahan")
    with col_r3:
        render_metric_card("Kasus Risiko Standar", f"{r_low} Episode", f"{r_low/len(risk_df)*100:.1f}%", "positive", "Klaim dalam Batas Normal")

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # 2. Scatter Plot Matrix Risiko: Sumbu X = LOS, Sumbu Y = Selisih Tarif
    fig_scatter = px.scatter(
        risk_df,
        x="LOS",
        y="SELISIH_TARIF",
        color="TINGKAT_RISIKO",
        size="TOTAL_TARIF",
        hover_data=["SEP", "DIAGLIST", "DPJP", "KELAS_RAWAT", "ICU_LABEL", "VENT_HOUR", "DISCHARGE_STATUS"],
        color_discrete_map={
            "Tinggi (Audit Prioritas)": "#E11D48",
            "Sedang (Waspada)": "#F59E0B",
            "Rendah (Normal)": "#58A67F"
        }
    )
    layout_scatter = plotly_defaults.copy()
    layout_scatter.update(
        height=450,
        title_text="Matriks Kuadran Risiko: Lama Rawat (LOS) vs Selisih Tarif (Ukuran Bubble = Total Biaya Pelayanan)",
        xaxis_title="Lama Rawat Inap / LOS (Hari)",
        yaxis_title="Nominal Selisih Tarif (IDR)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    fig_scatter.update_layout(layout_scatter)
    st.plotly_chart(fig_scatter, use_container_width=True)

    st.markdown("---")

    # 3. Tabel Detail Berkas Perlu Audit
    st.markdown("##### Daftar Berkas Klaim yang Perlu Dievaluasi Lebih Lanjut")
    
    filter_risk_level = st.selectbox(
        "Filter Berdasarkan Tingkat Risiko:",
        options=["Semua Risiko", "Tinggi (Audit Prioritas)", "Sedang (Waspada)", "Rendah (Normal)"]
    )
    
    table_audit = risk_df.copy()
    if filter_risk_level != "Semua Risiko":
        table_audit = table_audit[table_audit["TINGKAT_RISIKO"] == filter_risk_level]

    cols_show = [
        "SEP", "ADMISSION_DATE", "DIAGLIST", "KELAS_RAWAT", "DPJP", 
        "LOS", "ICU_LABEL", "VENT_HOUR", "TARIF_RS", "TARIF_INACBG", 
        "SELISIH_TARIF", "TINGKAT_RISIKO", "ALASAN_RISIKO"
    ]
    
    display_audit = table_audit[cols_show].copy()
    display_audit["ADMISSION_DATE"] = display_audit["ADMISSION_DATE"].dt.strftime("%Y-%m-%d")
    
    st.dataframe(
        display_audit,
        column_config={
            "SEP": "Nomor SEP",
            "ADMISSION_DATE": "Tgl Masuk",
            "DIAGLIST": "Diagnosis",
            "KELAS_RAWAT": "Kelas",
            "DPJP": "DPJP",
            "LOS": "LOS (Hr)",
            "ICU_LABEL": "ICU",
            "VENT_HOUR": "Ventilator (Jam)",
            "TARIF_RS": st.column_config.NumberColumn("Tarif RS", format="Rp %d"),
            "TARIF_INACBG": st.column_config.NumberColumn("Tarif CBG", format="Rp %d"),
            "SELISIH_TARIF": st.column_config.NumberColumn("Selisih", format="Rp %d"),
            "TINGKAT_RISIKO": "Risiko",
            "ALASAN_RISIKO": "Temuan Klinis / Risiko"
        },
        hide_index=True,
        use_container_width=True,
        height=380
    )

    # Download Button
    csv_data = display_audit.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Download Daftar Audit Klaim (.CSV)",
        data=csv_data,
        file_name="stryx_audit_klaim.csv",
        mime="text/csv"
    )

# ===================== TAB 5: REKOMENDASI EFISIENSI =====================

with tab_rekomendasi:
    st.markdown("#### Rekomendasi Peningkatan Efisiensi & Kendali Biaya")
    st.markdown("Insight strategis berbasis analitik data klaim untuk mendukung Tim Kendali Mutu & Kendali Biaya (KMKB) Rumah Sakit.")

    recs = generate_efficiency_recommendations(filtered_df)

    for i, rec in enumerate(recs):
        st.markdown(
            f"""
            <div class="stryx-glass-container" style="border-left: 4px solid #58A67F; margin-bottom: 1rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">
                    <span style="font-size: 1.05rem; font-weight: 700; color: #1B312D; font-family: 'Poppins', sans-serif;">{rec['title']}</span>
                    <span class="stryx-badge">{rec['category']}</span>
                </div>
                <p style="color: #3A534D; font-size: 0.92rem; line-height: 1.55; margin: 0;">{rec['text']}</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    # Matriks Efisiensi Biaya per Diagnosis
    st.markdown("##### Matriks Potensi Efisiensi: 5 Diagnosis Defisit Tertinggi")
    top_deficit = get_top_diagnosis(filtered_df, sort_by="selisih_terbesar", top_n=5)
    
    if not top_deficit.empty:
        col_m1, col_m2 = st.columns([1, 1])
        with col_m1:
            fig_def = px.bar(
                top_deficit,
                x="KODE_ICD",
                y=["TOTAL_TARIF_RS", "TOTAL_TARIF_INACBG"],
                barmode="group",
                title="Perbandingan Tarif RS vs INA-CBG pada Top Defisit",
                color_discrete_map={"TOTAL_TARIF_RS": "#3A534D", "TOTAL_TARIF_INACBG": "#58A67F"}
            )
            layout_def = plotly_defaults.copy()
            layout_def.update(height=320)
            fig_def.update_layout(layout_def)
            st.plotly_chart(fig_def, use_container_width=True)

        with col_m2:
            st.markdown(
                """
                <div class="stryx-metric-card" style="height: 320px; display: flex; flex-direction: column; justify-content: center;">
                    <div style="font-weight: 700; color: #386D55; font-size: 1rem; margin-bottom: 0.6rem; font-family: 'Poppins', sans-serif;">🎯 Rekomendasi Intervensi:</div>
                    <ul style="color: #3A534D; font-size: 0.88rem; line-height: 1.65; margin: 0; padding-left: 1.2rem;">
                        <li>Lakukan audit klinis berkala terhadap peresepan obat paten vs generik pada kasus-kasus fraktur dan infeksi berat.</li>
                        <li>Pastikan kodifikasi INA-CBG menggunakan diagnosis sekunder yang akurat untuk mengklaim Severity Level yang sesuai.</li>
                        <li>Bahas bersama Komite Medis dan KSM terkait mengenai variasi biaya operasi antar dokter DPJP.</li>
                    </ul>
                </div>
                """,
                unsafe_allow_html=True
            )
