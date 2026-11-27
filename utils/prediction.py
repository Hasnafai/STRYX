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
