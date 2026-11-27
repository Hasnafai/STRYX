import os
import pandas as pd
import numpy as np
import streamlit as st

# Konversi nama bulan
MONTH_MAP = {
    1: "Januari", 2: "Februari", 3: "Maret", 4: "April",
    5: "Mei", 6: "Juni", 7: "Juli", 8: "Agustus",
    9: "September", 10: "Oktober", 11: "November", 12: "Desember"
}

@st.cache_data(show_spinner=False)
def load_claim_data(file_source=None):
    """
    Load and preprocess claim data from Excel file or uploaded file buffer.
    
    Parameters:
        file_source: Path to .xlsx file, or file-like buffer from st.file_uploader.
        
    Returns:
        pd.DataFrame with cleaned types and enriched analytical columns.
    """
    if file_source is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        file_source = os.path.join(base_dir, "data", "data_klaim.xlsx")
        
        if not os.path.exists(file_source):
            raise FileNotFoundError(f"File data tidak ditemukan di path: {file_source}")

    # Baca data excel
    try:
        xl = pd.ExcelFile(file_source)
        sheet_target = "Data Rawat Inap" if "Data Rawat Inap" in xl.sheet_names else xl.sheet_names[0]
        df = pd.read_excel(file_source, sheet_name=sheet_target)
    except Exception as e:
        raise ValueError(f"Gagal membaca file Excel: {str(e)}")

    # Clean whitespace in column names
    df.columns = [str(c).strip() for c in df.columns]

    # Required column checks
    required_cols = ["TARIF_RS", "TARIF_INACBG", "ADMISSION_DATE", "DISCHARGE_DATE", "DIAGLIST"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan dalam file: {', '.join(missing)}")

    # Ensure numeric types
    numeric_cols = [
        "TARIF_RS", "TARIF_INACBG", "TOTAL_TARIF", "LOS", 
        "ICU_INDIKATOR", "ICU_LOS", "VENT_HOUR",
        "PROSEDUR_BEDAH", "PROSEDUR_NON_BEDAH", "OBAT", 
        "LABORATORIUM", "RADIOLOGI", "PELAYANAN_DARAH", "REHABILITASI"
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        else:
            df[col] = 0

    # Ensure string types for text columns
    text_cols = ["KODE_RS", "KELAS_RS", "KELAS_RAWAT", "SEP", "DIAGLIST", "PROCLIST", "INACBG", "DISCHARGE_STATUS", "DPJP"]
    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
        else:
            df[col] = "N/A"

    # Date parsing
    df["ADMISSION_DATE"] = pd.to_datetime(df["ADMISSION_DATE"], errors="coerce")
    df["DISCHARGE_DATE"] = pd.to_datetime(df["DISCHARGE_DATE"], errors="coerce")

    # Extract Year-Month
    df["BULAN"] = df["ADMISSION_DATE"].dt.strftime("%Y-%m")
    
    # Human-readable month label (e.g. "Agustus 2026")
    def get_month_name(row):
        if pd.isna(row["ADMISSION_DATE"]):
            return "Tidak Diketahui"
        m = row["ADMISSION_DATE"].month
        y = row["ADMISSION_DATE"].year
        return f"{MONTH_MAP.get(m, str(m))} {y}"

    df["BULAN_NAMA"] = df.apply(get_month_name, axis=1)

    # Calculate financial discrepancies
    # SELISIH_TARIF = Tarif RS - Tarif INA-CBG
    df["SELISIH_TARIF"] = df["TARIF_RS"] - df["TARIF_INACBG"]
    
    # Discrepancy percentage: ((Tarif RS - INA-CBG) / INA-CBG) * 100
    df["PERSEN_SELISIH"] = np.where(
        df["TARIF_INACBG"] > 0,
        (df["SELISIH_TARIF"] / df["TARIF_INACBG"]) * 100,
        0.0
    )

    # Selisih categories
    conditions = [
        df["SELISIH_TARIF"] > 0,
        df["SELISIH_TARIF"] < 0,
        df["SELISIH_TARIF"] == 0
    ]
    choices = [
        "Positif (Tarif RS > INA-CBG)",
        "Negatif (Tarif RS < INA-CBG)",
        "Nol (Tarif RS = INA-CBG)"
    ]
    df["KATEGORI_SELISIH"] = np.select(conditions, choices, default="Nol")

    # Extract clean ICD-10 code and descriptive diagnosis name
    def split_diag(diag_str):
        if not isinstance(diag_str, str):
            return "N/A", "N/A"
        if " - " in diag_str:
            parts = diag_str.split(" - ", 1)
            return parts[0].strip(), parts[1].strip()
        parts = diag_str.split(" ", 1)
        if len(parts) == 2:
            return parts[0].strip(), parts[1].strip()
        return diag_str, diag_str

    diag_split = df["DIAGLIST"].apply(split_diag)
    df["KODE_ICD"] = [p[0] for p in diag_split]
    df["NAMA_DIAGNOSIS"] = [p[1] for p in diag_split]

    # Indicators labels
    df["ICU_LABEL"] = np.where(df["ICU_INDIKATOR"] > 0, "Ya", "Tidak")
    df["VENT_LABEL"] = np.where(df["VENT_HOUR"] > 0, "Ya", "Tidak")

    return df
