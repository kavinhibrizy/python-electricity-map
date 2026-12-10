# PLN UP2B Jawa Barat — Peta Interaktif Lokasi GI & Topologi Transmisi

Proyek ini membangun peta interaktif berbasis **Folium & Leaflet** untuk memvisualisasikan lokasi **Gardu Induk (GI) / GITET** beserta batas wilayah administratif kabupaten/kota di **Pulau Jawa** (Banten, DKI Jakarta, Jawa Barat, dan Jawa Tengah). Peta yang dihasilkan juga dilengkapi editor topologi transmisi interaktif serta fitur ekspor **SVG** dan **PNG** resolusi tinggi yang dioptimalkan untuk **Microsoft Visio**.

---

## Visualisasi Peta (Hasil Notebook)

Berikut adalah tampilan peta interaktif yang dihasilkan oleh `mapsubsistem.ipynb` (`output/GI_Map_Interactive.html`):

![Visualisasi Peta Interaktif GI/GITET PLN](assets/preview_map.png)

---

## Fitur Utama

- **Peta Administratif Multi-Provinsi**: Menampilkan batas poligon kabupaten/kota dari data GADM (`Banten`, `Jakarta Raya`, `Jawa Barat`, `Jawa Tengah`) lengkap dengan kontrol layer untuk menampilkan/menyembunyikan poligon dan label nama wilayah.
- **Node GI / GITET Interaktif**: Menampilkan titik koordinat Gardu Induk dan GITET dari file Excel, lengkap dengan popup informasi dan label nama yang bersih.
- **Tool CRUD & Topologi Transmisi**:
  - Menghubungkan antar node dengan garis transmisi (*Garis Double Utuh 2 Sirkit* dan variasi lainnya) serta pilihan warna (*Red, Yel, Blu, Abu, Ijo*).
  - Menambah node GI baru, GITET baru, dan *Connector*.
  - Mengedit status/trafo, memblokir/menandai daerah, dan menghapus elemen.
  - *Save State*, *Export JSON*, dan *Import JSON* untuk menyimpan rancangan topologi.
- **Navigasi & Kontrol Peta**: Mendukung *zoom*, *pan* (drag maupun *pan sliders* vertikal/horizontal), serta skala peta.
- **Ekspor Siap Visio**: Tombol **Download SVG** dan **Download PNG** langsung dari antarmuka peta dengan opsi tampilan ramping (*Visio Pro*) dan *white halo outline*.

---

## Alur Kerja Proyek

```mermaid
flowchart LR
    A["Data Excel GI (.xlsx)"] --> B["mapsubsistem.ipynb"]
    C["Batas Wilayah GADM (.gpkg)"] --> B
    B --> D["src/create_map.py"]
    D --> E["output/GI_Map_Interactive.html"]
    E --> F["Ekspor SVG / PNG (Visio & Laporan)"]
```

---

## Struktur Direktori

```text
.
├── .gitignore                  # Mengabaikan file .xlsx, .gpkg, cache Python, dan file sementara
├── README.md                   # Dokumentasi proyek (Bahasa Indonesia)
├── requirements.txt            # Daftar pustaka Python yang dibutuhkan
├── mapsubsistem.ipynb          # Notebook utama untuk memproses data & merender peta
├── assets/
│   └── preview_map.png         # Pratinjau visualisasi peta untuk dokumentasi
├── data/                       # Folder data input (tidak di-push ke Git)
│   ├── *.xlsx                  # Data koordinat GI/GITET
│   └── gadm41_IDN.gpkg         # Data batas wilayah Indonesia (GADM v4.1)
├── output/
│   └── GI_Map_Interactive.html # Output peta interaktif hasil render
└── src/
    ├── create_map.py           # Modul utama pembangun peta Folium + Leaflet UI
    └── update_notebook.py      # Skrip utilitas untuk menyinkronkan src/create_map.py ke notebook
```

> [!NOTE]
> Semua file **`.xlsx`** dan **`.gpkg`** dikecualikan dari Git melalui `.gitignore` agar data internal tidak ikut terunggah dan repositori tidak melebihi batas ukuran file GitHub (file `gadm41_IDN.gpkg` berukuran ~468 MB).

---

## Cara Menggunakan

### 1. Instalasi Dependensi

Pastikan Python 3.10+ sudah terpasang, lalu instal pustaka yang dibutuhkan:

```bash
pip install -r requirements.txt
```

### 2. Siapkan Data di Folder `data/`

1. Letakkan file Excel koordinat GI/GITET di dalam folder `data/` (default di notebook: `data/Gabungan_Seluruh_SubSistem_Koordinat.xlsx`).
   Pastikan file Excel memiliki minimal kolom berikut:
   - `Nama`
   - `Latitude`
   - `Longitude`
2. Unduh data batas wilayah Indonesia **GADM 4.1 GeoPackage** (`gadm41_IDN.gpkg`) dari:
   `https://geodata.ucdavis.edu/gadm/gadm4.1/gpkg/gadm41_IDN.gpkg`
   lalu simpan ke `data/gadm41_IDN.gpkg`.

### 3. Jalankan Notebook atau Skrip

- **Melalui Jupyter Notebook**:
  Buka `mapsubsistem.ipynb` dan jalankan seluruh *cell* secara berurutan. Hasil peta interaktif akan tersimpan di `output/GI_Map_Interactive.html`.
- **Melalui Skrip Python (Standalone)**:
  ```bash
  python src/create_map.py
  ```
- **Sinkronisasi Perubahan `src/create_map.py` ke Notebook**:
  Jika Anda mengubah logika peta di `src/create_map.py`, jalankan perintah berikut untuk memperbarui *cell* terkait di `mapsubsistem.ipynb`:
  ```bash
  python src/update_notebook.py
  ```

### 4. Buka Peta Interaktif

Buka file `output/GI_Map_Interactive.html` menggunakan browser modern (Chrome, Edge, atau Firefox) untuk mulai menggunakan peta dan mengekspor hasilnya ke **SVG** atau **PNG**.
