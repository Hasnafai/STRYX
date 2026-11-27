# STRYX (Staffing Trend & Risk Intelligence eXplorer)

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Plotly](https://img.shields.io/badge/Plotly-6.0+-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)](https://plotly.com/)
[![Scikit-Learn](https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)

> **"Predict the Load, Prevent the Risk"**  
> Platform analitik cerdas rumah sakit untuk memantau performa klaim JKN, mendeteksi risiko disparitas tarif INA-CBG, dan meramalkan kebutuhan beban kerja petugas koder/verifikator klaim berbasis data pelayanan historis.

---

## 🌟 Fitur Utama

### 1. Beranda (Executive Dashboard Portal)
* **Ringkasan Eksekutif Makro:** Cuplikan performa klaim (Total Kasus, Total Tarif RS, Total Plafon INA-CBG, dan Akumulasi Selisih Tarif).
* **Navigasi Modul:** Pintu masuk cepat menuju modul operasional dan perencanaan SDM.
* **Informasi Metodologi & Kepatuhan:** Ringkasan standar casemix INA-CBG dan privasi data lokal (*in-memory processing*).

### 2. Modul 1: Monitoring Klaim (`1_Monitoring_Klaim.py`)
* **Multi-Filter & Dynamic Upload:** Pemfilteran berdasarkan periode bulan, kelas rawat, diagnosis ICD-10, status keluar, rawat ICU, pemakaian ventilator, dan DPJP, serta dukungan unggah file Excel baru.
* **Tab 1 — Ringkasan & Peringatan:** *Smart Alerts* proaktif (deteksi lonjakan MoM, anomali LOS, dan outlier tarif ekstrem) + 6 kartu KPI utama + visualisasi tren finansial bulanan *dual-axis*.
* **Tab 2 — Analisis Selisih Tarif:** Distribusi selisih (positif, negatif, nol), peringkat 10 diagnosis teratas (dengan opsi urut: selisih terbesar, total biaya riil, kasus terbanyak, atau surplus RS), dan rincian 7 komponen biaya pelayanan riil.
* **Tab 3 — Beban Pelayanan Klinis:** Sebaran lama rawat (LOS), utilisasi ruang intensif (ICU & ventilator), serta beban kasus per dokter DPJP.
* **Tab 4 — Peta Risiko & Audit Klaim:** Matriks kuadran risiko interaktif (LOS vs Selisih vs Biaya Riil) dan tabel audit kasus prioritas dilengkapi tombol ekspor data CSV.
* **Tab 5 — Rekomendasi Efisiensi:** Rekomendasi strategis bagi Tim Kendali Mutu & Kendali Biaya (KMKB) rumah sakit.

### 3. Modul 2: Prediksi Beban Kerja (`2_Prediksi_Beban_Kerja.py`)
* **Proyeksi Volume Time-Series:** Model regresi tren untuk memproyeksikan volume berkas klaim 3 bulan ke depan.
* **Kalkulator Beban Kerja (FTE - WISN):** Mengonversi proyeksi volume berkas menjadi total jam kerja koding dan kuota staf ideal (*Full-Time Equivalent*) berbasis standar WHO/Kemenkes.
* **Evaluasi Status Tim:** Indikator otomatis (*Optimal*, *Understaffed/Overload Risk*, atau *Overstaffed*).
* **What-If Scenario Simulator:** Simulasi dampak lonjakan volume pasien (-30% hingga +100%) terhadap kebutuhan kuota staf koder.

---

## 🔬 Metodologi Ilmiah

1. **INA-CBG (Indonesia Case Base Groups):** Sistem pembayaran prospektif tarif paket yang mengelompokkan episode rawat inap berdasarkan diagnosis utama dan prosedur tindakan.
2. **Rule-Based Intelligence & Statistical Anomaly Detection:** Sistem pakar berbasis aturan statistik untuk deteksi deviasi biaya dan anomali lama rawat secara deterministik tanpa halusinasi angka.
3. **WISN (Workload Indicators of Staffing Need):** Metodologi standar WHO dan Permenkes No. 33 Tahun 2015 untuk perencanaan kebutuhan tenaga kesehatan berbasis waktu kerja produktif nyata.

---

## 📁 Struktur Berkas

```text
STRYX/
├── .streamlit/
│   └── config.toml               # Konfigurasi dark futuristic theme Streamlit
├── assets/
│   └── style.css                 # Custom stylesheet glassmorphism & neon violet
├── data/
│   └── data_klaim.xlsx           # Dataset klaim rawat inap historis (900 record)
├── pages/
│   ├── 1_Monitoring_Klaim.py     # Modul 1: Monitoring Klaim & Risiko
│   └── 2_Prediksi_Beban_Kerja.py # Modul 2: Prediksi Beban Kerja & SDM
├── utils/
│   ├── __init__.py
│   ├── data_loader.py            # Preprocessing, caching, & validasi Excel
│   ├── calculations.py           # Agregasi KPI, tren, outlier, & smart alerts
│   ├── prediction.py             # Model regresi time-series & kalkulasi WISN
│   └── ui.py                     # Komponen UI kartu neon, format IDR, & plotly theme
├── app.py                        # Beranda / Entry Point aplikasi (st.navigation)
├── requirements.txt              # Daftar dependensi library Python
├── .gitignore                    # Berkas pengecualian Git
└── README.md                     # Dokumentasi proyek
```

---

## 🚀 Panduan Menjalankan Aplikasi

### 1. Klon Repositori
```bash
git clone https://github.com/USERNAME-ANDA/STRYX.git
cd STRYX
```

### 2. Pasang Dependensi
Pastikan Python 3.11+ telah terpasang, lalu jalankan:
```bash
pip install -r requirements.txt
```

### 3. Jalankan Aplikasi
```bash
streamlit run app.py
```
Aplikasi akan otomatis terbuka pada peramban web di alamat `http://localhost:8501`.

---

## 👥 Pengembang
Dikembangkan oleh Tim Mahasiswa untuk Proyek Analitik Data Pelayanan & Casemix Rumah Sakit.
