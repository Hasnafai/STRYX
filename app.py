import streamlit as st
import os
from utils.ui import (
    apply_custom_css,
    render_header,
    render_metric_card,
    format_idr,
    get_plotly_layout_defaults,
    get_logo_base64
)
from utils.data_loader import load_claim_data
from utils.calculations import calculate_kpi_summary

# Configure main app window
st.set_page_config(
    page_title="STRYX - Staffing Trend & Risk Intelligence eXplorer",
    layout="wide",
    initial_sidebar_state="expanded"
)

def show_beranda():
    # Apply global dark futuristic stylesheet
    apply_custom_css()

    # Sidebar info
    st.sidebar.markdown(
        """
        <div style="padding: 0.5rem 0 1rem 0;">
            <span style="font-size: 1.5rem; font-weight: 800; color: #FFFFFF; letter-spacing: 0.04em;">STRYX</span>
            <span style="font-size: 0.75rem; color: #B1E7EA; display: block; letter-spacing: 0.05em;">EXECUTIVE DASHBOARD PORTAL</span>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.sidebar.markdown(
        """
        ### Navigasi Modul
        Pilih modul analitik pada menu di atas:
        1. **Beranda**  
           Ringkasan eksekutif dan portal sistem.
        2. **Monitoring Klaim**  
           Monitoring klaim, disparitas tarif INA-CBG, beban klinis, peta risiko & audit.
        3. **Prediksi Beban Kerja**  
           Proyeksi volume klaim, estimasi beban kerja koder (WISN), dan rekomendasi SDM.
        """
    )

    st.sidebar.markdown("---")
    st.sidebar.markdown(
        """
        <div style="font-size: 0.78rem; color: #A7B7B2;">
            <b style="color: #FFFFFF;">STRYX v1.0.0</b><br>
            Staffing Trend & Risk Intelligence eXplorer<br>
            Developed for Hospital Casemix & KMKB Teams.
        </div>
        """,
        unsafe_allow_html=True
    )

    # Main Hero Banner
    logo_b64 = get_logo_base64()
    if logo_b64:
        hero_brand_html = (
            f'<div class="stryx-hero-logo-wrap">'
            f'<img src="data:image/png;base64,{logo_b64}" alt="STRYX Logo" class="stryx-hero-logo-img" />'
            f'</div>'
        )
    else:
        hero_brand_html = '<h1 style="font-size: 2.8rem; font-weight: 800; color: #1B312D; margin: 0.6rem 0 0.4rem 0;">STRYX</h1>'

    st.markdown(
        f"""
        <div style="padding: 2.2rem 2rem; background: linear-gradient(135deg, #FFFFFF 0%, #E5F7F8 55%, #DFF0FB 100%); border: 1px solid #B1E7EA; border-radius: 16px; box-shadow: 0 6px 24px rgba(27, 49, 45, 0.06); margin-bottom: 2rem;">
            <div class="stryx-badge">PREDICT THE LOAD, PREVENT THE RISK</div>
            {hero_brand_html}
            <p style="font-size: 1.15rem; color: #386D55; font-weight: 600; margin: 0 0 0.8rem 0;">Staffing Trend & Risk Intelligence eXplorer</p>
            <p style="color: #3A534D; max-width: 900px; font-size: 0.96rem; line-height: 1.65; margin: 0;">
                Platform analitik cerdas rumah sakit untuk memantau performa klaim JKN, mendeteksi risiko disparitas tarif INA-CBG, 
                dan meramalkan beban kerja petugas verifikator/koder secara presisi berdasarkan tren pelayanan historis.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Data Status Snapshot
    try:
        df = load_claim_data()
        kpis = calculate_kpi_summary(df)
        data_loaded = True
    except Exception as e:
        data_loaded = False
        kpis = {}

    if data_loaded:
        st.markdown("### Ringkasan Eksekutif Terkini")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            render_metric_card(
                label="Total Episode Klaim",
                value=f"{kpis['total_kasus']:,}".replace(",", "."),
                delta="Agustus - Oktober 2026",
                delta_type="neutral",
                sublabel="Basis Data Rawat Inap"
            )
        with col2:
            render_metric_card(
                label="Total Tagihan RS",
                value=format_idr(kpis["total_tarif_rs"], compact=True),
                delta="Tarif RS",
                delta_type="neutral",
                sublabel=format_idr(kpis["total_tarif_rs"])
            )
        with col3:
            render_metric_card(
                label="Total Plafon INA-CBG",
                value=format_idr(kpis["total_tarif_inacbg"], compact=True),
                delta=f"Approval {kpis['approval_ratio']:.1f}%",
                delta_type="positive",
                sublabel="Persetujuan Klaim BPJS"
            )
        with col4:
            render_metric_card(
                label="Akumulasi Selisih Tarif",
                value=format_idr(kpis["total_selisih"], compact=True),
                delta=f"{kpis['persen_selisih']:+.1f}% Disparitas",
                delta_type="negative" if kpis["total_selisih"] > 0 else "positive",
                sublabel="Tagihan RS > INA-CBG"
            )

    st.markdown("<div style='height: 25px;'></div>", unsafe_allow_html=True)

    # Module Navigation Cards
    st.markdown("### Modul Utama STRYX")

    col_m1, col_m2 = st.columns(2)

    with col_m1:
        st.markdown(
            """
            <div class="stryx-glass-container" style="height: 100%; border-top: 4px solid #3A534D;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.8rem;">
                    <span style="font-size: 1.2rem; font-weight: 700; color: #1B312D; font-family: 'Poppins', sans-serif;">Modul 1: Monitoring Klaim</span>
                    <span class="stryx-badge">OPERASIONAL & KEUANGAN</span>
                </div>
                <p style="color: #5C7971; font-size: 0.9rem; line-height: 1.6;">
                    Dashboard komprehensif untuk memantau performa klaim rumah sakit secara multidimensi:
                </p>
                <ul style="color: #3A534D; font-size: 0.88rem; line-height: 1.65; padding-left: 1.2rem;">
                    <li><b>Ringkasan & Peringatan:</b> KPI finansial, rasio persetujuan klaim, dan tren bulanan.</li>
                    <li><b>Analisis Selisih Tarif:</b> Distribusi kasus positif/negatif/nol dan ranking diagnosis.</li>
                    <li><b>Beban Pelayanan Klinis:</b> Utilisasi ICU, jam ventilator, lama rawat (LOS), dan DPJP.</li>
                    <li><b>Peta Risiko & Audit Klaim:</b> Deteksi kasus anomali ekstrem untuk prioritas evaluasi.</li>
                    <li><b>Rekomendasi Efisiensi:</b> Saran perbaikan kendali mutu dan biaya bagi tim Casemix.</li>
                </ul>
                <div style="margin-top: 1.2rem; font-size: 0.84rem; color: #386D55; font-weight: 600;">
                    Buka menu <b>Monitoring Klaim</b> pada navigasi di sidebar.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_m2:
        st.markdown(
            """
            <div class="stryx-glass-container" style="height: 100%; border-top: 4px solid #58A67F;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.8rem;">
                    <span style="font-size: 1.2rem; font-weight: 700; color: #1B312D; font-family: 'Poppins', sans-serif;">Modul 2: Prediksi Beban Kerja</span>
                    <span class="stryx-badge" style="color: #1A3A30; border-color: #A5CFBA; background: #E1EFE8;">PERENCANAAN SDM</span>
                </div>
                <p style="color: #5C7971; font-size: 0.9rem; line-height: 1.6;">
                    Modul peramalan beban kerja dan rekomendasi kebutuhan tenaga verifikator klaim berbasis metode WISN:
                </p>
                <ul style="color: #3A534D; font-size: 0.88rem; line-height: 1.65; padding-left: 1.2rem;">
                    <li><b>Peramalan Volume Klaim:</b> Model regresi tren time-series untuk memproyeksikan volume 1-3 bulan ke depan.</li>
                    <li><b>Kalkulator Beban Kerja (FTE):</b> Konversi volume berkas ke total jam kerja standar koding.</li>
                    <li><b>Rekomendasi Kuota Staf:</b> Penilaian status tim (Understaffed, Optimal, atau Overstaffed).</li>
                    <li><b>What-If Scenario Simulator:</b> Uji ketahanan tim saat menghadapi lonjakan volume klaim tidak terduga.</li>
                </ul>
                <div style="margin-top: 1.2rem; font-size: 0.84rem; color: #45878A; font-weight: 600;">
                    Buka menu <b>Prediksi Beban Kerja</b> pada navigasi di sidebar.
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("---")

    # Architectural & Methodological Highlights
    col_a1, col_a2 = st.columns([1, 1])
    with col_a1:
        st.markdown("#### Landasan Metodologi")
        st.markdown(
            """
            - **INA-CBG (Indonesia Case Base Groups):** Sistem tarif paket casemix berdasarkan diagnosis utama (ICD-10) dan prosedur tindakan (ICD-9-CM) yang mengelompokkan episode perawatan sejenis.
            - **WISN (Workload Indicators of Staffing Need):** Metodologi standar WHO dan Kemenkes RI untuk menghitung kebutuhan riil tenaga kesehatan dan koder rekam medis berbasis waktu kerja produktif.
            - **Risk Outlier Detection:** Pendekatan statistik berbasis deviasi interkuartil (IQR) dan batas toleransi varians finansial untuk mendeteksi potensi dispute klaim sejak dini.
            """
        )

    with col_a2:
        st.markdown("#### Keamanan & Integritas Data")
        st.markdown(
            """
            - Seluruh data nomor SEP dan DPJP dienkapsulasi dan diproses secara aman dalam memori lokal (*in-memory processing*).
            - Sistem mendukung *dynamic file upload* untuk analisis berkala tanpa menyimpan data pasien permanen di cloud publik.
            - Arsitektur modular memfasilitasi integrasi otomatis saat dataset lanjutan (`data_beban_kerja.xlsx`) telah rampung.
            """
        )

# Define pages for custom Indonesian navigation
page_beranda = st.Page(show_beranda, title="Beranda", default=True)
page_monitoring = st.Page("pages/1_Monitoring_Klaim.py", title="Monitoring Klaim")
page_prediksi = st.Page("pages/2_Prediksi_Beban_Kerja.py", title="Prediksi Beban Kerja")

pg = st.navigation({
    "Menu Utama": [page_beranda, page_monitoring, page_prediksi]
})
pg.run()
