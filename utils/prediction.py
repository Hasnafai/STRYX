import io
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression

def forecast_claim_volume(df: pd.DataFrame, forecast_periods: int = 3) -> dict:
    """
    Forecast hospital claim volume for future months based on historical data.
    
    Parameters:
        df: Processed DataFrame containing 'BULAN' and claim records.
        forecast_periods: Number of future months to forecast (default 3).
        
    Returns:
        dict containing historical monthly series, forecasted series, and model metrics.
    """
    if df.empty or "BULAN" not in df.columns:
        return {}

    # Monthly aggregation
    monthly = df.groupby(["BULAN", "BULAN_NAMA"]).size().reset_index(name="VOLUME")
    monthly = monthly.sort_values("BULAN").reset_index(drop=True)

    n_hist = len(monthly)
    if n_hist < 2:
        # Fallback if too few data points
        avg_vol = monthly["VOLUME"].mean() if n_hist == 1 else 100
        future_months = [f"Bulan +{i+1}" for i in range(forecast_periods)]
        forecast_df = pd.DataFrame({
            "BULAN_LABEL": future_months,
            "VOLUME_PREDIKSI": [int(avg_vol)] * forecast_periods,
            "TIPE": ["Prediksi"] * forecast_periods
        })
        return {
            "historical_df": monthly,
            "forecast_df": forecast_df,
            "combined_df": pd.DataFrame(),
            "trend_direction": "Stabil",
            "avg_growth": 0.0
        }

    # Linear Trend Model
    X = np.arange(n_hist).reshape(-1, 1)
    y = monthly["VOLUME"].values

    model = LinearRegression()
    model.fit(X, y)

    # Forecast future points
    X_future = np.arange(n_hist, n_hist + forecast_periods).reshape(-1, 1)
    y_pred = model.predict(X_future)
    y_pred = np.maximum(y_pred, 10).astype(int)  # Floor at 10 cases

    # Generate future month labels
    last_period = pd.to_datetime(monthly["BULAN"].iloc[-1] + "-01")
    future_dates = [last_period + pd.DateOffset(months=i+1) for i in range(forecast_periods)]
    future_labels = [d.strftime("%Y-%m") for d in future_dates]

    forecast_df = pd.DataFrame({
        "BULAN": future_labels,
        "BULAN_NAMA": [d.strftime("%B %Y") for d in future_dates],
        "VOLUME": y_pred,
        "TIPE": "Prediksi"
    })

    hist_copy = monthly.copy()
    hist_copy["TIPE"] = "Historis"

    combined = pd.concat([hist_copy, forecast_df], ignore_index=True)

    slope = model.coef_[0]
    trend_direction = "Meningkat" if slope > 2 else ("Menurun" if slope < -2 else "Stabil")

    return {
        "historical_df": monthly,
        "forecast_df": forecast_df,
        "combined_df": combined,
        "slope": slope,
        "trend_direction": trend_direction
    }

def calculate_workload_fte(
    claim_volume: int, 
    avg_minutes_per_claim: float = 20.0, 
    working_hours_per_month: float = 140.0,
    current_staff_count: int = 4
) -> dict:
    """
    Calculate claim coding workload and Full-Time Equivalent (FTE) staffing requirements
    using the standard Workload Indicators of Staffing Need (WISN) approach.
    
    Parameters:
        claim_volume: Total number of claims to process in a month.
        avg_minutes_per_claim: Average standard minutes required per claim dossier.
        working_hours_per_month: Effective productive working hours per coder per month (std: 140h).
        current_staff_count: Actual number of claim verification / coding staff currently employed.
        
    Returns:
        dict with workload hours, FTE needed, gap, and staffing status.
    """
    # Total required working hours = (Volume * minutes) / 60
    total_hours_needed = (claim_volume * avg_minutes_per_claim) / 60.0

    # Ideal FTE = Total hours needed / productive hours per person
    fte_needed = total_hours_needed / working_hours_per_month if working_hours_per_month > 0 else 1.0
    fte_rounded = int(np.ceil(fte_needed))

    staff_gap = current_staff_count - fte_rounded

    if staff_gap < 0:
        status = "Understaffed (Overload Risk)"
        status_color = "danger"
        recommendation = f"Kekurangan {abs(staff_gap)} petugas koder. Beban kerja melebihi kapasitas standar!"
    elif staff_gap == 0:
        status = "Optimal (Balanced)"
        status_color = "success"
        recommendation = "Kapasitas tim koder seimbang dengan volume klaim bulanan."
    else:
        status = "Overstaffed (Surplus Kapasitas)"
        status_color = "info"
        recommendation = f"Kapasitas berlebih {staff_gap} petugas. Dapat dialokasikan untuk verifikasi mutu klaim."

    # Workload per current staff member
    workload_per_staff_hours = total_hours_needed / current_staff_count if current_staff_count > 0 else total_hours_needed
    utilization_rate = (workload_per_staff_hours / working_hours_per_month) * 100 if working_hours_per_month > 0 else 100.0

    return {
        "claim_volume": claim_volume,
        "total_hours_needed": total_hours_needed,
        "fte_needed": fte_needed,
        "fte_recommended": fte_rounded,
        "current_staff": current_staff_count,
        "staff_gap": staff_gap,
        "status": status,
        "status_color": status_color,
        "recommendation": recommendation,
        "utilization_rate": utilization_rate
    }


def analyze_empirical_workload(workload_df: pd.DataFrame) -> dict:
    """
    Aggregate empirical staff workload data across periods (supporting monthly or weekly rows)
    to derive calibrated WISN parameters and per-staff utilization metrics.
    """
    if workload_df is None or workload_df.empty:
        return {}

    # Aggregate to monthly per staff so weekly and monthly files behave identically
    monthly_staff = workload_df.groupby(
        ["PERIODE", "ID_PETUGAS", "NAMA_PETUGAS", "PERAN"], as_index=False
    ).agg(
        HARI_KERJA_AKTIF=("HARI_KERJA_AKTIF", "sum"),
        JAM_KERJA_EFEKTIF=("JAM_KERJA_EFEKTIF", "sum"),
        JAM_LEMBUR=("JAM_LEMBUR", "sum"),
        BERKAS_SELESAI=("BERKAS_SELESAI", "sum"),
        KASUS_BEDAH=("KASUS_BEDAH", "sum"),
        KASUS_NON_BEDAH=("KASUS_NON_BEDAH", "sum"),
        KASUS_ICU=("KASUS_ICU", "sum"),
        KASUS_DISPUTE_PENDING=("KASUS_DISPUTE_PENDING", "sum"),
        TOTAL_MENIT_KODING=("TOTAL_MENIT_KODING", "sum"),
        TOTAL_JAM_KODING=("TOTAL_JAM_KODING", "sum"),
        BERKAS_BACKLOG=("BERKAS_BACKLOG", "sum")
    )

    total_files = float(monthly_staff["BERKAS_SELESAI"].sum())
    total_minutes = float(monthly_staff["TOTAL_MENIT_KODING"].sum())
    avg_minutes = (total_minutes / total_files) if total_files > 0 else 20.0
    if avg_minutes <= 0:
        avg_minutes = 20.0

    valid_hours = monthly_staff[monthly_staff["JAM_KERJA_EFEKTIF"] > 0]["JAM_KERJA_EFEKTIF"]
    avg_working_hours = float(valid_hours.mean()) if not valid_hours.empty else 140.0

    latest_period = sorted(monthly_staff["PERIODE"].unique().tolist())[-1]
    latest_df = monthly_staff[monthly_staff["PERIODE"] == latest_period]
    active_staff = int(latest_df["ID_PETUGAS"].nunique())
    if active_staff <= 0:
        active_staff = int(monthly_staff["ID_PETUGAS"].nunique())

    # Overall per-staff summary (averaged across periods per month, summed totals for backlog/lembur)
    staff_summary = monthly_staff.groupby(["ID_PETUGAS", "NAMA_PETUGAS", "PERAN"], as_index=False).agg(
        RATA_BERKAS_BULAN=("BERKAS_SELESAI", "mean"),
        TOTAL_BERKAS=("BERKAS_SELESAI", "sum"),
        RATA_JAM_EFEKTIF=("JAM_KERJA_EFEKTIF", "mean"),
        RATA_JAM_KODING=("TOTAL_JAM_KODING", "mean"),
        TOTAL_JAM_LEMBUR=("JAM_LEMBUR", "sum"),
        TOTAL_MENIT=("TOTAL_MENIT_KODING", "sum"),
        TOTAL_BACKLOG=("BERKAS_BACKLOG", "sum"),
        TOTAL_ICU=("KASUS_ICU", "sum"),
        TOTAL_BEDAH=("KASUS_BEDAH", "sum"),
        TOTAL_DISPUTE=("KASUS_DISPUTE_PENDING", "sum")
    )

    staff_summary["RATA_MENIT_BERKAS"] = np.where(
        staff_summary["TOTAL_BERKAS"] > 0,
        staff_summary["TOTAL_MENIT"] / staff_summary["TOTAL_BERKAS"],
        0.0
    )
    staff_summary["UTILISASI_PERSEN"] = np.where(
        staff_summary["RATA_JAM_EFEKTIF"] > 0,
        (staff_summary["RATA_JAM_KODING"] / staff_summary["RATA_JAM_EFEKTIF"]) * 100.0,
        0.0
    )

    conditions = [
        (staff_summary["UTILISASI_PERSEN"] > 100) | (staff_summary["TOTAL_BACKLOG"] > 10),
        staff_summary["UTILISASI_PERSEN"] >= 80,
        staff_summary["UTILISASI_PERSEN"] < 80
    ]
    choices = ["Overload", "Optimal", "Underutilized"]
    staff_summary["STATUS_BEBAN"] = np.select(conditions, choices, default="Optimal")
    staff_summary = staff_summary.sort_values("UTILISASI_PERSEN", ascending=False).reset_index(drop=True)

    return {
        "monthly_staff_df": monthly_staff,
        "staff_summary_df": staff_summary,
        "latest_period": latest_period,
        "avg_minutes": avg_minutes,
        "avg_working_hours": avg_working_hours,
        "active_staff": max(1, active_staff),
        "total_files": int(total_files),
        "total_backlog": int(monthly_staff["BERKAS_BACKLOG"].sum()),
        "total_lembur": float(monthly_staff["JAM_LEMBUR"].sum()),
        "period_count": int(monthly_staff["PERIODE"].nunique())
    }


def build_workload_template_bytes() -> bytes:
    """
    Generate an Excel (.xlsx) template for data_beban_kerja.xlsx aligned with STRYX schema.
    """
    sample_data = pd.DataFrame([
        {
            "PERIODE": "2026-08", "ID_PETUGAS": "KDR-01", "NAMA_PETUGAS": "Andi Pratama",
            "PERAN": "Koder Senior", "HARI_KERJA_AKTIF": 21, "JAM_KERJA_EFEKTIF": 147,
            "JAM_LEMBUR": 10, "BERKAS_SELESAI": 82, "KASUS_BEDAH": 30,
            "KASUS_NON_BEDAH": 52, "KASUS_ICU": 18, "KASUS_DISPUTE_PENDING": 9,
            "TOTAL_MENIT_KODING": 2132, "RATA_MENIT_PER_BERKAS": 26.0, "BERKAS_BACKLOG": 5
        },
        {
            "PERIODE": "2026-08", "ID_PETUGAS": "KDR-02", "NAMA_PETUGAS": "Siti Nurhaliza",
            "PERAN": "Koder Rawat Inap", "HARI_KERJA_AKTIF": 20, "JAM_KERJA_EFEKTIF": 140,
            "JAM_LEMBUR": 6, "BERKAS_SELESAI": 76, "KASUS_BEDAH": 24,
            "KASUS_NON_BEDAH": 52, "KASUS_ICU": 14, "KASUS_DISPUTE_PENDING": 7,
            "TOTAL_MENIT_KODING": 1824, "RATA_MENIT_PER_BERKAS": 24.0, "BERKAS_BACKLOG": 4
        },
        {
            "PERIODE": "2026-08", "ID_PETUGAS": "KDR-03", "NAMA_PETUGAS": "Budi Santoso",
            "PERAN": "Koder Rawat Inap", "HARI_KERJA_AKTIF": 20, "JAM_KERJA_EFEKTIF": 140,
            "JAM_LEMBUR": 0, "BERKAS_SELESAI": 68, "KASUS_BEDAH": 12,
            "KASUS_NON_BEDAH": 56, "KASUS_ICU": 9, "KASUS_DISPUTE_PENDING": 4,
            "TOTAL_MENIT_KODING": 1360, "RATA_MENIT_PER_BERKAS": 20.0, "BERKAS_BACKLOG": 0
        },
        {
            "PERIODE": "2026-08", "ID_PETUGAS": "KDR-04", "NAMA_PETUGAS": "Rina Kartika",
            "PERAN": "Verifikator Klaim", "HARI_KERJA_AKTIF": 19, "JAM_KERJA_EFEKTIF": 133,
            "JAM_LEMBUR": 12, "BERKAS_SELESAI": 74, "KASUS_BEDAH": 18,
            "KASUS_NON_BEDAH": 56, "KASUS_ICU": 8, "KASUS_DISPUTE_PENDING": 11,
            "TOTAL_MENIT_KODING": 1776, "RATA_MENIT_PER_BERKAS": 24.0, "BERKAS_BACKLOG": 7
        }
    ])

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        sample_data.to_excel(writer, sheet_name="Data Beban Kerja", index=False)
    return output.getvalue()

