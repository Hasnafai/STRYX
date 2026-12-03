import io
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


@st.cache_data(show_spinner=False)
def load_workload_data(file_source=None):
    """
    Load and preprocess staff workload data from Excel file or uploaded buffer.

    Returns None when file_source is None and data/data_beban_kerja.xlsx does not exist,
    allowing the prediction module to fall back gracefully to default WISN mode.
    """
    if file_source is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        default_path = os.path.join(base_dir, "data", "data_beban_kerja.xlsx")
        if not os.path.exists(default_path):
            return None
        file_source = default_path

    try:
        xl = pd.ExcelFile(file_source)
        sheet_target = "Data Beban Kerja" if "Data Beban Kerja" in xl.sheet_names else xl.sheet_names[0]
        df = pd.read_excel(file_source, sheet_name=sheet_target)
    except Exception as e:
        raise ValueError(f"Gagal membaca file Excel beban kerja: {str(e)}")

    if df.empty:
        raise ValueError("File Excel beban kerja kosong (tidak memiliki baris data).")

    # Normalize column headers
    df.columns = [str(c).strip().upper().replace(" ", "_") for c in df.columns]

    # Support BULAN as alias for PERIODE
    if "PERIODE" not in df.columns and "BULAN" in df.columns:
        df["PERIODE"] = df["BULAN"]

    # Validate minimum required columns
    required_cols = ["PERIODE", "BERKAS_SELESAI"]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan pada file beban kerja: {', '.join(missing)}")

    if "NAMA_PETUGAS" not in df.columns and "ID_PETUGAS" not in df.columns:
        raise ValueError("File beban kerja harus memiliki minimal kolom NAMA_PETUGAS atau ID_PETUGAS.")

    if "ID_PETUGAS" not in df.columns:
        df["ID_PETUGAS"] = df["NAMA_PETUGAS"]
    if "NAMA_PETUGAS" not in df.columns:
        df["NAMA_PETUGAS"] = df["ID_PETUGAS"]
    if "PERAN" not in df.columns:
        df["PERAN"] = "Koder / Verifikator"

    # Normalize PERIODE to YYYY-MM string (handles Excel auto-converting '2026-08' to date)
    if pd.api.types.is_datetime64_any_dtype(df["PERIODE"]):
        df["PERIODE"] = df["PERIODE"].dt.strftime("%Y-%m")
    else:
        df["PERIODE"] = df["PERIODE"].astype(str).str.strip()
        df["PERIODE"] = df["PERIODE"].apply(
            lambda x: x[:7] if len(x) >= 10 and x[4] == "-" and x[7] == "-" else x
        )

    for col in ["ID_PETUGAS", "NAMA_PETUGAS", "PERAN"]:
        df[col] = df[col].astype(str).str.strip()

    numeric_cols = [
        "MINGGU_KE", "HARI_KERJA_AKTIF", "JAM_KERJA_EFEKTIF", "JAM_LEMBUR",
        "BERKAS_SELESAI", "KASUS_BEDAH", "KASUS_NON_BEDAH", "KASUS_ICU",
        "KASUS_DISPUTE_PENDING", "TOTAL_MENIT_KODING", "RATA_MENIT_PER_BERKAS",
        "BERKAS_BACKLOG"
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        else:
            df[col] = 0

    # Derive missing time metrics when possible
    if (df["JAM_KERJA_EFEKTIF"] == 0).all() and (df["HARI_KERJA_AKTIF"] > 0).any():
        df["JAM_KERJA_EFEKTIF"] = df["HARI_KERJA_AKTIF"] * 7.0

    if (df["TOTAL_MENIT_KODING"] == 0).all() and (df["RATA_MENIT_PER_BERKAS"] > 0).any():
        df["TOTAL_MENIT_KODING"] = df["RATA_MENIT_PER_BERKAS"] * df["BERKAS_SELESAI"]
    elif (df["RATA_MENIT_PER_BERKAS"] == 0).all() and (df["TOTAL_MENIT_KODING"] > 0).any():
        df["RATA_MENIT_PER_BERKAS"] = np.where(
            df["BERKAS_SELESAI"] > 0,
            df["TOTAL_MENIT_KODING"] / df["BERKAS_SELESAI"],
            0.0
        )

    df["TOTAL_JAM_KODING"] = df["TOTAL_MENIT_KODING"] / 60.0
    df["UTILISASI_PERSEN"] = np.where(
        df["JAM_KERJA_EFEKTIF"] > 0,
        (df["TOTAL_JAM_KODING"] / df["JAM_KERJA_EFEKTIF"]) * 100.0,
        0.0
    )

    return df


def build_claim_template_bytes() -> bytes:
    """
    Generate an Excel (.xlsx) template for data_klaim.xlsx aligned with STRYX schema.
    """
    sample_data = pd.DataFrame([
        {
            "KODE_RS": 9025217, "KELAS_RS": "B", "KELAS_RAWAT": "Kelas 2",
            "SEP": "9200R4750826V840887", "ADMISSION_DATE": "2026-08-15", "DISCHARGE_DATE": "2026-08-18",
            "DIAGLIST": "J18.9 - Pneumonia, tidak spesifik", "PROCLIST": "Terapi oksigen dan nebulisasi",
            "INACBG": "J-4-08-I", "DISCHARGE_STATUS": "Pulang",
            "TARIF_RS": 6600000, "TARIF_INACBG": 6800000, "TOTAL_TARIF": 5450000,
            "LOS": 3, "ICU_INDIKATOR": 0, "ICU_LOS": 0, "VENT_HOUR": 0,
            "PROSEDUR_BEDAH": 0, "PROSEDUR_NON_BEDAH": 910000, "OBAT": 1440000,
            "LABORATORIUM": 400000, "RADIOLOGI": 320000, "PELAYANAN_DARAH": 0, "REHABILITASI": 0,
            "DPJP": "dr. Dimas Saputra"
        },
        {
            "KODE_RS": 9025217, "KELAS_RS": "B", "KELAS_RAWAT": "Kelas 3",
            "SEP": "6777R0700826V235110", "ADMISSION_DATE": "2026-08-16", "DISCHARGE_DATE": "2026-08-29",
            "DIAGLIST": "S72.0 - Fraktur leher femur", "PROCLIST": "Fiksasi/operasi fraktur panggul atau femur",
            "INACBG": "M-1-08-I", "DISCHARGE_STATUS": "Pulang",
            "TARIF_RS": 40900000, "TARIF_INACBG": 44900000, "TOTAL_TARIF": 29990000,
            "LOS": 13, "ICU_INDIKATOR": 0, "ICU_LOS": 0, "VENT_HOUR": 0,
            "PROSEDUR_BEDAH": 12600000, "PROSEDUR_NON_BEDAH": 0, "OBAT": 4190000,
            "LABORATORIUM": 2910000, "RADIOLOGI": 1710000, "PELAYANAN_DARAH": 0, "REHABILITASI": 460000,
            "DPJP": "dr. Fajar Nugroho"
        },
        {
            "KODE_RS": 9025217, "KELAS_RS": "B", "KELAS_RAWAT": "Kelas 3",
            "SEP": "3163R1080826V421840", "ADMISSION_DATE": "2026-08-11", "DISCHARGE_DATE": "2026-08-22",
            "DIAGLIST": "I21.4 - Infark miokard akut, tidak spesifik", "PROCLIST": "Angiografi/penanganan kardiak",
            "INACBG": "I-1-03-III", "DISCHARGE_STATUS": "Pulang",
            "TARIF_RS": 32600000, "TARIF_INACBG": 33900000, "TOTAL_TARIF": 33710000,
            "LOS": 11, "ICU_INDIKATOR": 1, "ICU_LOS": 7, "VENT_HOUR": 110,
            "PROSEDUR_BEDAH": 0, "PROSEDUR_NON_BEDAH": 4470000, "OBAT": 4480000,
            "LABORATORIUM": 3340000, "RADIOLOGI": 3570000, "PELAYANAN_DARAH": 0, "REHABILITASI": 760000,
            "DPJP": "dr. Ratna Dewi"
        }
    ])

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        sample_data.to_excel(writer, sheet_name="Data Rawat Inap", index=False)
    return output.getvalue()


