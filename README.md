# PLN UP2B Jawa Barat — Peta Interaktif Lokasi GI & GITET

Proyek ini membangun peta interaktif berbasis **Folium & Leaflet** untuk memvisualisasikan lokasi **Gardu Induk (GI) / GITET** beserta batas wilayah administratif kabupaten/kota di **Pulau Jawa** (Banten, DKI Jakarta, Jawa Barat, dan Jawa Tengah). Peta dilengkapi editor topologi transmisi interaktif serta fitur ekspor **SVG** dan **PNG** resolusi tinggi yang dioptimalkan untuk **Microsoft Visio**.

---

## Visualisasi Peta (Hasil Notebook)

Berikut adalah tampilan peta interaktif yang dihasilkan oleh `mapsubsistem.ipynb` (`output/GI_Map_Interactive.html`):

![Visualisasi Peta Interaktif GI/GITET PLN](assets/preview_map.png)

---

## Fitur Utama

- **Peta Administratif Multi-Provinsi**: batas poligon kabupaten/kota dari GADM 4.1 (`Banten`, `Jakarta Raya`, `Jawa Barat`, `Jawa Tengah`) lengkap dengan kontrol layer untuk menampilkan/menyembunyikan poligon dan label nama wilayah.
- **Node GI / GITET Interaktif**: titik koordinat dari file Excel, lengkap dengan popup/tooltip dan label nama yang bersih.
- **Tool CRUD & Topologi Transmisi** (semua tombol bisa diklik langsung di browser):
  - Menghubungkan antar node dengan garis transmisi (*Double Utuh 2 Sirkit*, *Single Utuh*, *Double Patah-patah*, *Single Patah-patah*) serta pilihan warna (*Red, Yel, Blu, Abu, Ijo*).
  - Menambah node GI baru, GITET baru, dan *Connector* dengan klik pada peta.
  - Mengedit status/trafo, memblokir/menandai daerah, dan menghapus elemen (node/garis) dengan sekali klik.
  - *Save State* otomatis ke browser (localStorage), serta *Export JSON* / *Import JSON* untuk backup rancangan topologi.
- **Navigasi & Kontrol Peta**: zoom, pan (drag maupun *pan slider* vertikal/horizontal), dan skala peta.
- **Ekspor Siap Visio**: tombol **Download SVG** dan **Download PNG** langsung dari antarmuka peta, dengan preset tampilan ramping (*Visio Pro*) dan *white halo outline*.

---

## Alur Kerja Proyek

```mermaid
flowchart LR
    A["data/*.xlsx (koordinat GI)"] --> C["mapsubsistem.ipynb"]
    B["data/gadm41_IDN.gpkg (GADM)"] --> C
    C -->|import| D["src/create_map.py"]
    D --> E["output/GI_Map_Interactive.html"]
    E --> F["Ekspor SVG / PNG (Visio & Laporan)"]
```

> Notebook **tidak lagi menyimpan salinan kode peta**. Seluruh logika peta ada di `src/create_map.py`,
> dan notebook memanggilnya. Jadi hasil notebook dan `python src/create_map.py` selalu identik,
> tidak ada kode ganda yang bisa tidak sinkron.

---

## Struktur Direktori

```text
.
├── .gitignore                  # Mengabaikan file .xlsx, .gpkg, cache Python, dan file sementara
├── README.md                   # Dokumentasi proyek (Bahasa Indonesia)
├── requirements.txt            # Daftar pustaka Python yang dibutuhkan
├── mapsubsistem.ipynb          # Notebook utama (tipis, memanggil src/create_map.py)
├── assets/
│   └── preview_map.png         # Pratinjau visualisasi peta untuk dokumentasi
├── data/                       # Semua data input (tidak di-push ke Git)
│   ├── Gabungan_Seluruh_SubSistem_Koordinat.xlsx   # Data koordinat GI/GITET
│   └── gadm41_IDN.gpkg         # Batas wilayah Indonesia (GADM v4.1, ~447 MB)
├── output/
│   └── GI_Map_Interactive.html # Output peta interaktif hasil render
└── src/
    └── create_map.py           # Modul utama: loader data + peta Folium + UI/JS editor
```

> [!NOTE]
> Semua file **`.xlsx`** dan **`.gpkg`** dikecualikan dari Git melalui `.gitignore` agar data internal
> tidak ikut terunggah dan repositori tidak melebihi batas ukuran file GitHub
> (file `gadm41_IDN.gpkg` berukuran ~447 MB).

---

## Cara Menggunakan

### 1. Instalasi Dependensi

Python 3.10+ (diuji di Python 3.12). Disarankan memakai virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (PowerShell: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
```

Atau, jika memakai [`uv`](https://docs.astral.sh/uv/): `uv venv .venv` lalu `uv pip install -r requirements.txt`.

### 2. Siapkan Data di Folder `data/`

Semua file input diletakkan di folder **`data/`** (bukan di root project):

1. **Data koordinat GI/GITET** — default: `data/Gabungan_Seluruh_SubSistem_Koordinat.xlsx`.
   Kolom yang diterima (deteksi otomatis, tidak peduli huruf besar/kecil):

   | Kebutuhan | Nama kolom yang diterima |
   |-----------|--------------------------|
   | Nama GI   | `GI`, `Nama`, `Nama GI`, `Gardu Induk`, `Substation` |
   | Latitude  | `Latitude`, `Lat`, `Lintang`, `Y` |
   | Longitude | `Longitude`, `Lon`, `Lng`, `Long`, `Bujur`, `X` |

   Baris dengan koordinat kosong, bukan angka, atau duplikat akan dilewati otomatis.

2. **Batas wilayah GADM 4.1 GeoPackage** — `data/gadm41_IDN.gpkg`.
   Unduh dari `https://geodata.ucdavis.edu/gadm/gadm4.1/gpkg/gadm41_IDN.gpkg`,
   lalu simpan ke folder `data/`.

### 3. Jalankan Notebook atau Skrip

- **Melalui Jupyter Notebook**: buka `mapsubsistem.ipynb`, jalankan seluruh cell berurutan
  (Restart & Run All). Hasil peta tersimpan di `output/GI_Map_Interactive.html` dan
  (default) ditampilkan inline di notebook.
- **Melalui Skrip Python (standalone)**:

  ```bash
  python src/create_map.py
  ```

  Script bisa dijalankan dari folder mana pun; path data selalu mengacu ke folder project.

### 4. Buka Peta Interaktif

Buka `output/GI_Map_Interactive.html` di browser modern (Chrome, Edge, atau Firefox).
Peta membutuhkan koneksi internet saat pertama dibuka karena library Leaflet dimuat dari CDN.

---

## Tombol pada Peta HTML

| Tombol | Fungsi |
|--------|--------|
| 🔗 **Hubungkan Line** | Klik node pertama, lalu node kedua → garis transmisi dibuat (mengikuti Tipe Garis & Warna yang dipilih) |
| 🔘 **Tambah Connector** | Klik pada peta untuk membuat titik percabangan |
| 🟢 **Tambah Node GI** / 🟦 **Tambah GITET** | Klik pada peta (atau poligon) untuk menambah node baru, lalu isi namanya |
| ✏️ **Edit Status / Trafo** | Klik node untuk mengubah status GI Nyatu, logo trafo, warna, atau nama node |
| 🗺️ **Blok Daerah** | Klik poligon kabupaten/kota untuk memblok/memilih wilayah (dipakai saat ekspor) |
| 🗑️ **Hapus (Klik Langsung)** | Klik node atau garis untuk langsung menghapusnya |
| ↺ **Undo Line** / **Hapus Semua** | Hapus garis terakhir / hapus semua garis transmisi |
| 💾 **Save State** | Simpan topologi ke browser (juga tersimpan otomatis setiap perubahan) |
| 📥 **Export JSON** / 📂 **Import JSON** | Backup / pulihkan rancangan topologi |
| 🔄 **Reset Excel** | Hapus cache browser dan muat ulang data dari Excel |
| 📥 **Download SVG** / 📸 **Download PNG** | Unduh hasil peta (SVG rapi untuk Visio, PNG resolusi tinggi) |
| ⬆️/⬇️⬅️/➡️ **Slider** | Geser peta atas-bawah (kanan) dan kiri-kanan (bawah) |

---

## Troubleshooting

| Gejala | Penyebab & solusi |
|--------|-------------------|
| `FileNotFoundError: File '...xlsx' tidak ditemukan` | Data belum ada di `data/`. Notebook menampilkan daftar folder yang dicek; letakkan file sesuai nama di cell **3 · Konfigurasi**. |
| `ValueError: Kolom nama GI tidak ditemukan` | Header Excel berbeda. Tambahkan nama kolom yang dipakai ke `NAME_COLUMNS` / `LAT_COLUMNS` / `LON_COLUMNS` di `src/create_map.py`, atau ubah header Excel menjadi `GI`, `Latitude`, `Longitude`. |
| `RuntimeError: File ... CORRUPT` | GeoPackage rusak. Hapus `data/gadm41_IDN.gpkg`, lalu unduh ulang dari link GADM di atas. |
| Tombol di HTML tidak bereaksi | Pastikan file dibuka langsung di browser (bukan di preview editor yang memblokir JavaScript). File hasil render terbaru sudah diverifikasi: semua tombol berfungsi. Bila peta kosong, cek koneksi internet karena Leaflet dimuat dari CDN. |
| Peta tampil tapi tombol lama tidak jalan | Gunakan `output/GI_Map_Interactive.html` hasil render ulang (notebook/CLI), bukan file lama. |

---

## Catatan Teknis

- Notebook memakai `find_project_root()`: mencari `src/create_map.py` dari folder aktif ke atas,
  sehingga notebook tetap jalan walau kernel dijalankan dari folder lain.
- `src/create_map.py` menyediakan fungsi yang bisa dipakai ulang:
  `resolve_data_path`, `load_gi_dataframe`, `load_gi_geodataframe`, `load_regencies`,
  `create_interactive_map`, dan `render_map` (pipeline lengkap: muat data → render → simpan HTML).
- Output HTML berukuran ~17 MB karena berisi GeoJSON batas wilayah resolusi penuh GADM.
