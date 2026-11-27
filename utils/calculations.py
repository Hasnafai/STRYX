import pandas as pd
import numpy as np

def calculate_kpi_summary(df: pd.DataFrame) -> dict:
    """
    Calculate executive KPI cards summary from the filtered dataframe.
    """
    if df.empty:
        return {
            "total_kasus": 0,
            "total_tarif_rs": 0,
            "total_tarif_inacbg": 0,
            "total_selisih": 0,
            "persen_selisih": 0.0,
            "rata_los": 0.0,
            "total_icu": 0,
            "persen_icu": 0.0,
            "total_ventilator": 0,
            "total_meninggal": 0,
            "total_biaya_pelayanan": 0,
            "approval_ratio": 0.0
        }
    
    total_kasus = len(df)
    total_rs = float(df["TARIF_RS"].sum())
    total_cbg = float(df["TARIF_INACBG"].sum())
    total_selisih = float(df["SELISIH_TARIF"].sum())
    persen_selisih = (total_selisih / total_cbg * 100) if total_cbg > 0 else 0.0
    rata_los = float(df["LOS"].mean())
    total_icu = int(df["ICU_INDIKATOR"].sum())
    persen_icu = (total_icu / total_kasus * 100) if total_kasus > 0 else 0.0
    total_vent = int(df["VENT_HOUR"].sum())
    
    # Meninggal
    status_lower = df["DISCHARGE_STATUS"].str.lower()
    total_meninggal = int((status_lower == "meninggal").sum())
    
    total_biaya = float(df["TOTAL_TARIF"].sum())
    approval_ratio = (total_cbg / total_rs * 100) if total_rs > 0 else 0.0

    return {
        "total_kasus": total_kasus,
        "total_tarif_rs": total_rs,
        "total_tarif_inacbg": total_cbg,
        "total_selisih": total_selisih,
        "persen_selisih": persen_selisih,
        "rata_los": rata_los,
        "total_icu": total_icu,
        "persen_icu": persen_icu,
        "total_ventilator": total_vent,
        "total_meninggal": total_meninggal,
        "total_biaya_pelayanan": total_biaya,
        "approval_ratio": approval_ratio
    }

def get_monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate monthly trends of cases, RS tariff, INA-CBG tariff, selisih, and clinical load.
    """
    if df.empty or "BULAN" not in df.columns:
        return pd.DataFrame()

    trend = df.groupby(["BULAN", "BULAN_NAMA"]).agg(
        JUMLAH_KASUS=("TARIF_RS", "count"),
        TARIF_RS=("TARIF_RS", "sum"),
        TARIF_INACBG=("TARIF_INACBG", "sum"),
        SELISIH_TARIF=("SELISIH_TARIF", "sum"),
        TOTAL_TARIF=("TOTAL_TARIF", "sum"),
        RATA_LOS=("LOS", "mean"),
        KASUS_ICU=("ICU_INDIKATOR", "sum"),
        JAM_VENT=("VENT_HOUR", "sum")
    ).reset_index().sort_values("BULAN")

    # Calculate MoM growth rates
    trend["KASUS_MOM"] = trend["JUMLAH_KASUS"].pct_change() * 100
    trend["TARIF_RS_MOM"] = trend["TARIF_RS"].pct_change() * 100
    trend["SELISIH_MOM"] = trend["SELISIH_TARIF"].pct_change() * 100

    return trend

def get_selisih_distribution(df: pd.DataFrame) -> dict:
    """
    Calculate counts, percentages, and amounts for positive, negative, and zero discrepancy.
    """
    if df.empty:
        return {"summary_df": pd.DataFrame(), "stats": {}}

    counts = df["KATEGORI_SELISIH"].value_counts().reset_index()
    counts.columns = ["Kategori", "Jumlah_Kasus"]
    counts["Persentase"] = (counts["Jumlah_Kasus"] / len(df)) * 100

    # Aggregate amount by category
    nominal = df.groupby("KATEGORI_SELISIH")["SELISIH_TARIF"].sum().reset_index()
    nominal.columns = ["Kategori", "Total_Nominal"]

    summary = pd.merge(counts, nominal, on="Kategori")

    stats = {
        "max_positif": float(df[df["SELISIH_TARIF"] > 0]["SELISIH_TARIF"].max()) if (df["SELISIH_TARIF"] > 0).any() else 0.0,
        "max_negatif": float(df[df["SELISIH_TARIF"] < 0]["SELISIH_TARIF"].min()) if (df["SELISIH_TARIF"] < 0).any() else 0.0,
        "rata_selisih": float(df["SELISIH_TARIF"].mean()),
        "median_selisih": float(df["SELISIH_TARIF"].median())
    }

    return {"summary_df": summary, "stats": stats}

def get_top_diagnosis(df: pd.DataFrame, sort_by: str = "selisih_terbesar", top_n: int = 10) -> pd.DataFrame:
    """
    Rank diagnoses by different metrics.
    sort_by options:
    - 'selisih_terbesar': Highest positive discrepancy (RS > INA-CBG)
    - 'selisih_negatif': Highest negative discrepancy (Surplus RS, RS < INA-CBG)
    - 'total_tarif': Highest total healthcare cost (TOTAL_TARIF)
    - 'kasus_terbanyak': Most frequent cases
    """
    if df.empty:
        return pd.DataFrame()

    agg_df = df.groupby(["DIAGLIST", "KODE_ICD", "NAMA_DIAGNOSIS"]).agg(
        JUMLAH_KASUS=("TARIF_RS", "count"),
        TOTAL_TARIF_RS=("TARIF_RS", "sum"),
        TOTAL_TARIF_INACBG=("TARIF_INACBG", "sum"),
        TOTAL_SELISIH=("SELISIH_TARIF", "sum"),
        TOTAL_TARIF_PELAYANAN=("TOTAL_TARIF", "sum"),
        RATA_LOS=("LOS", "mean"),
        TOTAL_ICU=("ICU_INDIKATOR", "sum")
    ).reset_index()

    # Rata-rata selisih per kasus
    agg_df["RATA_SELISIH_KASUS"] = agg_df["TOTAL_SELISIH"] / agg_df["JUMLAH_KASUS"]

    if sort_by == "selisih_terbesar":
        agg_df = agg_df.sort_values("TOTAL_SELISIH", ascending=False)
    elif sort_by == "selisih_negatif":
        agg_df = agg_df.sort_values("TOTAL_SELISIH", ascending=True)
    elif sort_by == "total_tarif":
        agg_df = agg_df.sort_values("TOTAL_TARIF_PELAYANAN", ascending=False)
    elif sort_by == "kasus_terbanyak":
        agg_df = agg_df.sort_values("JUMLAH_KASUS", ascending=False)

    return agg_df.head(top_n)

def get_cost_components(df: pd.DataFrame) -> pd.DataFrame:
    """
    Extract the breakdown of clinical cost components.
    """
    components = {
        "Prosedur Bedah": "PROSEDUR_BEDAH",
        "Prosedur Non-Bedah": "PROSEDUR_NON_BEDAH",
        "Obat-obatan": "OBAT",
        "Laboratorium": "LABORATORIUM",
        "Radiologi": "RADIOLOGI",
        "Pelayanan Darah": "PELAYANAN_DARAH",
        "Rehabilitasi Medik": "REHABILITASI"
    }

    data = []
    total_biaya = df["TOTAL_TARIF"].sum() if not df.empty else 1.0

    for label, col in components.items():
        val = float(df[col].sum()) if col in df.columns else 0.0
        pct = (val / total_biaya * 100) if total_biaya > 0 else 0.0
        data.append({
            "Komponen": label,
            "Nominal": val,
            "Persentase": pct
        })

    comp_df = pd.DataFrame(data).sort_values("Nominal", ascending=False)
    return comp_df

def detect_risk_cases(df: pd.DataFrame) -> pd.DataFrame:
    """
    Identify and flag high-risk cases for hospital claim audits.
    Flags cases based on extreme selisih, abnormal LOS, ICU, and ventilator usage.
    """
    if df.empty:
        return pd.DataFrame()

    risk_df = df.copy()

    # Dynamic thresholds based on statistics
    los_threshold = max(10, risk_df["LOS"].mean() + 1.5 * risk_df["LOS"].std())
    selisih_abs = risk_df["SELISIH_TARIF"].abs()
    selisih_threshold = selisih_abs.mean() + 1.8 * selisih_abs.std()

    # Indicator checks
    risk_df["RISK_LOS"] = risk_df["LOS"] > los_threshold
    risk_df["RISK_SELISIH"] = risk_df["SELISIH_TARIF"].abs() > selisih_threshold
    risk_df["RISK_ICU"] = risk_df["ICU_INDIKATOR"] == 1
    risk_df["RISK_VENT"] = risk_df["VENT_HOUR"] > 0

    # Calculate composite Risk Score
    # Selisih ekstrem (+3), ICU (+2), Ventilator (+2), LOS Ekstrem (+2), Non-Pulang status (+1)
    score = (
        risk_df["RISK_SELISIH"].astype(int) * 3 +
        risk_df["RISK_ICU"].astype(int) * 2 +
        risk_df["RISK_VENT"].astype(int) * 2 +
        risk_df["RISK_LOS"].astype(int) * 2 +
        (~risk_df["DISCHARGE_STATUS"].isin(["Pulang"])).astype(int) * 1
    )
    risk_df["RISK_SCORE"] = score

    # Classify Risk Level
    conditions = [
        risk_df["RISK_SCORE"] >= 5,
        risk_df["RISK_SCORE"] >= 3,
        risk_df["RISK_SCORE"] < 3
    ]
    labels = ["Tinggi (Audit Prioritas)", "Sedang (Waspada)", "Rendah (Normal)"]
    risk_df["TINGKAT_RISIKO"] = np.select(conditions, labels, default="Rendah (Normal)")

    # Construct Risk Reasons summary text
    def build_reasons(row):
        reasons = []
        if row["RISK_SELISIH"]:
            reasons.append("Selisih Tarif Ekstrem")
        if row["RISK_LOS"]:
            reasons.append(f"LOS Tinggi ({row['LOS']} hari)")
        if row["RISK_ICU"]:
            reasons.append(f"Perawatan ICU ({row['ICU_LOS']} hari)")
        if row["RISK_VENT"]:
            reasons.append(f"Ventilator ({row['VENT_HOUR']} jam)")
        if row["DISCHARGE_STATUS"] != "Pulang":
            reasons.append(f"Status: {row['DISCHARGE_STATUS']}")
        return ", ".join(reasons) if reasons else "Dalam batas normal"

    risk_df["ALASAN_RISIKO"] = risk_df.apply(build_reasons, axis=1)

    return risk_df

def generate_smart_alerts(df: pd.DataFrame) -> list:
    """
    Generate proactive notifications and automated risk alerts.
    Corresponds to Requirement #12 (Notifikasi Terbaru).
    """
    alerts = []
    if df.empty:
        return alerts

    # 1. Peningkatan Selisih Bulanan
    trend = get_monthly_trends(df)
    if len(trend) >= 2:
        last_month = trend.iloc[-1]
        prev_month = trend.iloc[-2]
        
        selisih_growth = last_month["SELISIH_MOM"]
        if pd.notna(selisih_growth) and selisih_growth > 5:
            alerts.append({
                "type": "warning",
                "title": f"Peningkatan Selisih Tarif Periode {last_month['BULAN_NAMA']}",
                "message": f"Total selisih tarif naik sebesar <b>{selisih_growth:+.1f}%</b> dibandingkan bulan sebelumnya ({prev_month['BULAN_NAMA']}). Perlu audit koding pada berkas bulan ini."
            })

        # Peningkatan Rata-rata LOS
        los_diff = last_month["RATA_LOS"] - prev_month["RATA_LOS"]
        if los_diff > 0.15:
            alerts.append({
                "type": "info",
                "title": f"Kenaikan Rata-rata LOS ({last_month['BULAN_NAMA']})",
                "message": f"Rata-rata lama rawat inap meningkat dari {prev_month['RATA_LOS']:.1f} hari menjadi <b>{last_month['RATA_LOS']:.1f} hari</b>."
            })

    # 2. Diagnosis dengan Selisih Terbesar
    top_selisih = get_top_diagnosis(df, sort_by="selisih_terbesar", top_n=1)
    if not top_selisih.empty:
        diag = top_selisih.iloc[0]
        alerts.append({
            "type": "danger",
            "title": f"Diagnosis Selisih Terbesar: {diag['KODE_ICD']}",
            "message": f"<b>{diag['NAMA_DIAGNOSIS']}</b> mencatatkan total selisih tertinggi sebesar <b>Rp {diag['TOTAL_SELISIH']:,.0f}</b> dari {diag['JUMLAH_KASUS']} kasus."
        })

    # 3. Kasus dengan Nilai Tarif / Selisih Ekstrem
    max_selisih_row = df.loc[df["SELISIH_TARIF"].idxmax()]
    if max_selisih_row["SELISIH_TARIF"] > 5_000_000:
        alerts.append({
            "type": "warning",
            "title": f"Kasus Outlier Terdeteksi: SEP {max_selisih_row['SEP']}",
            "message": f"Diagnosis <b>{max_selisih_row['DIAGLIST']}</b> memiliki gap pengajuan vs INA-CBG sebesar <b>Rp {max_selisih_row['SELISIH_TARIF']:,.0f}</b> (DPJP: {max_selisih_row['DPJP']})."
        })

    # 4. Utilisasi ICU dan Ventilator Kritis
    icu_cases = df[df["ICU_INDIKATOR"] == 1]
    if len(icu_cases) > 0:
        vent_cases = df[df["VENT_HOUR"] > 0]
        alerts.append({
            "type": "info",
            "title": "Monitoring Ruang Intensif (ICU & Ventilator)",
            "message": f"Terdeteksi <b>{len(icu_cases)} kasus ICU</b> ({len(icu_cases)/len(df)*100:.1f}%) dan <b>{len(vent_cases)} kasus ventilator</b> dengan akumulasi {df['VENT_HOUR'].sum()} jam penggunaan."
        })

    return alerts

def generate_efficiency_recommendations(df: pd.DataFrame) -> list:
    """
    Generate actionable efficiency and cost-control recommendations.
    Corresponds to Requirement #11 (Rekomendasi Peningkatan Efisiensi).
    """
    recs = []
    if df.empty:
        return recs

    # 1. Evaluasi Diagnosis Defisit Tertinggi
    top_selisih = get_top_diagnosis(df, sort_by="selisih_terbesar", top_n=3)
    if not top_selisih.empty:
        names = ", ".join([f"<b>{row['KODE_ICD']}</b> ({row['NAMA_DIAGNOSIS']})" for _, row in top_selisih.iterrows()])
        recs.append({
            "title": "Standardisasi Clinical Pathway pada Top Diagnosis Defisit",
            "category": "Kendali Mutu & Biaya",
            "text": f"Diagnosis dengan selisih tarif terbesar mencakup {names}. Disarankan audit kelengkapan resume medis, evaluasi kesesuaian tindakan operasi/prosedur, dan review kesesuaian kode INA-CBG."
        })

    # 2. Komponen Biaya Tertinggi
    cost_comp = get_cost_components(df)
    if not cost_comp.empty:
        top_comp = cost_comp.iloc[0]
        recs.append({
            "title": f"Efisiensi Komponen Biaya: {top_comp['Komponen']}",
            "category": "Farmasi & Logistik Medis",
            "text": f"Komponen <b>{top_comp['Komponen']}</b> menyumbang proporsi biaya riil terbesar yaitu <b>{top_comp['Persentase']:.1f}%</b> (Rp {top_comp['Nominal']:,.0f}). Pertimbangkan evaluasi formularium RS, formularium nasional, atau negosiasi pengadaan instrumen."
        })

    # 3. Kendali Lama Rawat Inap (LOS Control)
    long_los = df[df["LOS"] > 10]
    if len(long_los) > 0:
        pct_long = len(long_los) / len(df) * 100
        recs.append({
            "title": "Monitoring dan Akselerasi Discharge Planning",
            "category": "Manajemen Tempat Tidur",
            "text": f"Terdapat <b>{len(long_los)} kasus ({pct_long:.1f}%)</b> dengan masa rawat melebihi 10 hari. Penerapan *Discharge Planning* sejak hari pertama masuk rawat inap dapat menekan akumulasi biaya harian kamar dan risiko HAIs."
        })

    # 4. Kelengkapan Koding Komorbiditas (Severity Level)
    recs.append({
        "title": "Optimalisasi Dokumentasi Diagnosis Sekunder & Komorbiditas",
        "category": "Koding Medis & Casemix",
        "text": "Banyak kasus dengan selisih tarif positif tinggi terjadi karena tingkat keparahan (Severity Level I/II/III) pada kode INA-CBG belum menangkap komorbiditas pasien. Pastikan DPJP mencatat seluruh diagnosis sekunder pada rekam medis."
    })

    return recs
