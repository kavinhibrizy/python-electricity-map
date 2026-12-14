# PLN UP2B Jawa Barat — Peta Interaktif Lokasi GI & Web Studio

Proyek ini membangun peta interaktif berbasis **Folium & Leaflet** untuk memvisualisasikan lokasi **Gardu Induk (GI) / GITET** beserta batas wilayah administratif kabupaten/kota di **Pulau Jawa** (Banten, DKI Jakarta, Jawa Barat, dan Jawa Tengah). Proyek ini mencakup **Jupyter Notebook** (`mapsubsistem.ipynb`) untuk pembuatan peta dari data GADM & Excel, serta **Aplikasi Web interaktif bergaya iOS/iPhone** di folder `web/` yang mendukung unggah file **Excel / CSV** secara langsung di browser.

---

## Visualisasi Peta

### 1. Aplikasi Web Interaktif (`web/index.html` — Gaya UI iPhone / iOS)
![Visualisasi Web App PLN Map Studio](assets/preview_web.png)

### 2. Output Notebook (`output/GI_Map_Interactive.html`)
![Visualisasi Peta Interaktif GI/GITET PLN](assets/preview_map.png)

---

## Fitur Utama

### Aplikasi Web (`web/`)
- **Antarmuka Bergaya iPhone (iOS Glassmorphism)**: Menggunakan *Dynamic Island* status bar di bagian atas, panel kaca mengambang (*frosted glass sheet*) dengan navigasi *segmented control*, tombol switch iOS, modal dialog modern (tanpa popup `prompt()` bawaan browser), serta pencarian cepat lokasi/node.
- **Import Excel & CSV Langsung di Browser**:
  - Mendukung drag-and-drop atau pilih file **`.xlsx`**, **`.xls`**, dan **`.csv`**.
  - Mendukung format **3 kolom** (`Nama Tempat`, `Latitude`, `Longitude`) maupun **2 kolom** (`Nama Tempat`, `Koordinat` seperti `"-6.37, 107.16"`), lengkap dengan modal pencocokan kolom otomatis jika header berbeda.
  - Opsi **Ganti Data Peta** atau **Tambahkan ke Peta**, plus unduh **Template CSV**.
- **Gaya Latar Peta Ganda**: Pilih latar **Putih (Visio)** untuk kerapian diagram atau **Peta Jalan** untuk konteks geografis lengkap.
- **Editor Topologi Lengkap**: Hubungkan garis transmisi (*Double Utuh 2 Sirkit*, *Single Utuh*, *Double Putus-putus*, *Single Putus-putus*), pilih warna, tambah *Connector*, *Node GI*, *GITET*, edit status *GITET & GI Nyatu* serta *Logo Trafo*, blok wilayah kabupaten/kota, hapus langsung, *Save State*, *Export/Import JSON*, serta **Download SVG (Visio Pro)** dan **Download PNG HD**.

### Notebook & Skrip Python (`mapsubsistem.ipynb` & `src/create_map.py`)
- Memproses data koordinat Excel (`Nama`, `GI`, `Nama GI`, `Nama Tempat`, `Latitude`, `Longitude`) dan batas administratif **GADM v4.1** (`.gpkg`).
- Menghasilkan file HTML mandiri `output/GI_Map_Interactive.html` dengan seluruh fitur editor topologi dan ekspor Visio.

---

## Alur Kerja Proyek

```mermaid
flowchart LR
    A["Data Excel / CSV"] --> B["mapsubsistem.ipynb"]
    C["Batas Wilayah GADM (.gpkg)"] --> B
    B --> D["src/create_map.py"]
    D --> E["output/GI_Map_Interactive.html"]
    A --> F["Aplikasi Web (web/index.html)"]
    E -. Referensi Fitur & Poligon .-> F
    F --> G["Ekspor SVG / PNG (Visio & Laporan)"]
```

---

## Struktur Direktori

```text
.
├── .gitignore                  # Mengabaikan file .xlsx, .gpkg, .venv, cache Python
├── README.md                   # Dokumentasi proyek (Bahasa Indonesia)
├── requirements.txt            # Daftar pustaka Python
├── mapsubsistem.ipynb          # Notebook utama untuk memproses data & merender peta
├── assets/
│   ├── preview_map.png         # Pratinjau output HTML dari notebook
│   └── preview_web.png         # Pratinjau aplikasi web bergaya iOS
├── data/                       # Folder data input (tidak di-push ke Git)
│   ├── *.xlsx                  # Data koordinat GI/GITET
│   └── gadm41_IDN.gpkg         # Data batas wilayah Indonesia (GADM v4.1)
├── output/
│   └── GI_Map_Interactive.html # Output peta interaktif hasil notebook
├── src/
│   └── create_map.py           # Modul utama pembangun peta Folium + Leaflet UI
└── web/                        # Aplikasi web interaktif bergaya UI iPhone
    ├── index.html              # Halaman utama aplikasi web
    ├── styles.css              # Desain iOS Glassmorphism & responsif mobile/desktop
    ├── app.js                  # Logika peta, upload Excel/CSV, CRUD topologi & ekspor
    └── data/
        ├── kabupaten_jawa.js   # Referensi poligon kabupaten/kota Pulau Jawa
        └── default_gi.js       # Data referensi awal titik GI/GITET
```

> [!NOTE]
> Semua file **`.xlsx`**, **`.gpkg`**, dan **`.venv/`** dikecualikan dari Git melalui `.gitignore` agar data internal tidak ikut terunggah dan repositori tidak melebihi batas ukuran file GitHub (file `gadm41_IDN.gpkg` berukuran ~447 MB).

---

## Cara Menggunakan

### A. Menjalankan Aplikasi Web (`web/`)
1. Buka file `web/index.html` langsung di browser (Chrome, Edge, atau Safari), atau jalankan lewat server lokal:
   ```bash
   python -m http.server 8000
   ```
   lalu buka `http://localhost:8000/web/`.
2. Buka tab **Import Data** untuk mengunggah file Excel (`.xlsx`/`.xls`) atau `.csv` berisi kolom **Nama Tempat**, **Latitude**, dan **Longitude**.
3. Gunakan tab **Topologi** untuk menggambar jalur transmisi, menambah/mengedit node, atau memblok kabupaten/kota, lalu ekspor ke **SVG** / **PNG** di tab **Layer & Ekspor**.

### B. Menjalankan Notebook (`mapsubsistem.ipynb`)
1. Instal dependensi Python:
   ```bash
   pip install -r requirements.txt
   ```
2. Letakkan file Excel di folder `data/` dan unduh `gadm41_IDN.gpkg` ke `data/gadm41_IDN.gpkg` dari:
   `https://geodata.ucdavis.edu/gadm/gadm4.1/gpkg/gadm41_IDN.gpkg`
3. Buka dan jalankan seluruh *cell* di `mapsubsistem.ipynb` (atau jalankan `python src/create_map.py`) untuk menghasilkan `output/GI_Map_Interactive.html`.
