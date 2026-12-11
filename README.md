# PLN UP2B West Java — Interactive GI & GITET Location Map

This project builds an interactive **Folium & Leaflet** map that visualises the locations of **Gardu Induk (GI) / GITET** (substations and 500 kV transmission substations) together with the administrative boundaries of regencies/cities on the **island of Java** (Banten, DKI Jakarta, West Java, and Central Java). The map ships with an interactive transmission-topology editor and high-resolution **SVG** and **PNG** export optimised for **Microsoft Visio**.

---

## Map Preview (Notebook Output)

This is the interactive map produced by `mapsubsistem.ipynb` (`output/GI_Map_Interactive.html`):

![PLN GI/GITET Interactive Map Preview](assets/preview_map.png)

---

## Key Features

- **Multi-province administrative map**: regency/city polygons from GADM 4.1 (`Banten`, `Jakarta Raya`, `Jawa Barat`, `Jawa Tengah`) with a layer control to show/hide the polygons and the region-name labels.
- **Interactive GI / GITET nodes**: coordinates read from an Excel file, with popups/tooltips and clean name labels.
- **CRUD & transmission topology tools** (every button is clickable in the browser):
  - Connect nodes with transmission lines (*Double solid 2-circuit*, *Single solid*, *Double dashed*, *Single dashed*) and pick a colour (*Red, Yel, Blu, Grey, Green*).
  - Add new GI nodes, GITET nodes, and connectors by clicking on the map.
  - Edit status/transformer, block/highlight regions, and delete elements (nodes/lines) with a single click.
  - Automatic *Save State* to the browser (localStorage), plus *Export JSON* / *Import JSON* for topology backups.
- **Map navigation & controls**: zoom, pan (drag or vertical/horizontal pan sliders), and a scale bar.
- **Visio-ready export**: **Download SVG** and **Download PNG** buttons directly in the map UI, with a slim preset (*Visio Pro*) and a white-halo outline option.

---

## Project Workflow

```mermaid
flowchart LR
    A["data/*.xlsx (GI coordinates)"] --> C["mapsubsistem.ipynb"]
    B["data/gadm41_IDN.gpkg (GADM)"] --> C
    C -->|import| D["src/create_map.py"]
    D --> E["output/GI_Map_Interactive.html"]
    E --> F["SVG / PNG export (Visio & reports)"]
```

> The notebook **no longer stores a copy of the map code**. All map logic lives in `src/create_map.py`
> and the notebook calls it, so the notebook output and `python src/create_map.py` are always identical
> and there is no duplicated code that can drift out of sync.

---

## Directory Structure

```text
.
├── .gitignore                  # Ignores .xlsx, .gpkg, Python caches, and temporary files
├── README.md                   # Project documentation (English)
├── requirements.txt            # Required Python packages
├── mapsubsistem.ipynb          # Main notebook (thin, calls src/create_map.py)
├── assets/
│   └── preview_map.png         # Map preview used in this documentation
├── data/                       # All input data (not pushed to Git)
│   ├── Gabungan_Seluruh_SubSistem_Koordinat.xlsx   # GI/GITET coordinate data
│   └── gadm41_IDN.gpkg         # Indonesian administrative boundaries (GADM v4.1, ~447 MB)
├── output/
│   └── GI_Map_Interactive.html # Rendered interactive map
└── src/
    └── create_map.py           # Core module: data loaders + Folium map + editor UI/JS
```

> [!NOTE]
> All **`.xlsx`** and **`.gpkg`** files are excluded from Git through `.gitignore` so that internal data
> is not uploaded and the repository stays below GitHub's file-size limit
> (`gadm41_IDN.gpkg` is ~447 MB).

---

## Getting Started

### 1. Install dependencies

Python 3.10+ (tested on Python 3.12). Using a virtual environment is recommended:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (PowerShell: .venv\Scripts\Activate.ps1)
pip install -r requirements.txt
```

With [`uv`](https://docs.astral.sh/uv/): `uv venv .venv` then `uv pip install -r requirements.txt`.

### 2. Prepare the data in `data/`

All input files go in the **`data/`** folder (not in the project root):

1. **GI/GITET coordinate data** — default: `data/Gabungan_Seluruh_SubSistem_Koordinat.xlsx`.
   Accepted columns (detected automatically, case-insensitive):

   | Required value | Accepted column names |
   |----------------|-----------------------|
   | GI name        | `GI`, `Nama`, `Nama GI`, `Gardu Induk`, `Substation` |
   | Latitude       | `Latitude`, `Lat`, `Lintang`, `Y` |
   | Longitude      | `Longitude`, `Lon`, `Lng`, `Long`, `Bujur`, `X` |

   Rows with empty or non-numeric coordinates, or duplicates, are skipped automatically.

2. **GADM 4.1 boundary GeoPackage** — `data/gadm41_IDN.gpkg`.
   Download it from `https://geodata.ucdavis.edu/gadm/gadm4.1/gpkg/gadm41_IDN.gpkg`
   and save it into the `data/` folder.

### 3. Run the notebook or the script

- **Jupyter Notebook**: open `mapsubsistem.ipynb` and run all cells in order
  (Restart & Run All). The map is written to `output/GI_Map_Interactive.html` and
  (by default) also displayed inline in the notebook.
- **Standalone Python script**:

  ```bash
  python src/create_map.py
  ```

  The script can be run from any directory; data paths always resolve against the project folder.

### 4. Open the interactive map

Open `output/GI_Map_Interactive.html` in a modern browser (Chrome, Edge, or Firefox).
The map needs an internet connection when first opened because the Leaflet library is loaded from a CDN.

---

## Map Buttons

> The map UI is labelled in Indonesian; the names below match the buttons you will see.

| Button | Function |
|--------|----------|
| 🔗 **Hubungkan Line** (Connect Line) | Click the first node, then the second → a transmission line is drawn using the selected line type and colour |
| 🔘 **Tambah Connector** (Add Connector) | Click the map to create a branching/junction point |
| 🟢 **Tambah Node GI** / 🟦 **Tambah GITET** (Add GI / Add GITET) | Click the map (or a polygon) to add a new node, then enter its name |
| ✏️ **Edit Status / Trafo** (Edit Status / Transformer) | Click a node to toggle *GI Nyatu*, the transformer symbol, colour, or rename the node |
| 🗺️ **Blok Daerah** (Block Region) | Click a regency/city polygon to block/select it (used by the export) |
| 🗑️ **Hapus (Klik Langsung)** (Delete, instant) | Click a node or line to delete it immediately |
| ↺ **Undo Line** / **Hapus Semua** (Remove All) | Remove the last line / remove every transmission line |
| 💾 **Save State** | Save the topology to the browser (also auto-saved on every change) |
| 📥 **Export JSON** / 📂 **Import JSON** | Back up / restore the topology design |
| 🔄 **Reset Excel** | Clear the browser cache and reload the data from Excel |
| 📥 **Download SVG** / 📸 **Download PNG** | Download the map (clean SVG for Visio, high-resolution PNG) |
| ⬆️/⬇️⬅️/➡️ **Sliders** | Pan the map vertically (right) and horizontally (bottom) |

---

## Troubleshooting

> Runtime error messages are in Indonesian; the strings below are the exact text you will see.

| Symptom | Cause & fix |
|---------|-------------|
| `FileNotFoundError: File '...xlsx' tidak ditemukan` | The data file is not in `data/`. The notebook prints every folder it checked; put the file there using the name set in the configuration cell (`EXCEL_FILE`). |
| `ValueError: Kolom nama GI tidak ditemukan` | The Excel header differs. Add your column names to `NAME_COLUMNS` / `LAT_COLUMNS` / `LON_COLUMNS` in `src/create_map.py`, or rename the headers to `GI`, `Latitude`, `Longitude`. |
| `RuntimeError: File ... CORRUPT` | The GeoPackage is corrupt. Delete `data/gadm41_IDN.gpkg` and download it again from the GADM link above. |
| Buttons in the HTML do nothing | Make sure the file is opened directly in a browser (not in an editor preview that blocks JavaScript). The latest rendered file has been verified — every button works. If the map itself is blank, check your internet connection: Leaflet is loaded from a CDN. |
| Map loads but old buttons do not work | Use a freshly rendered `output/GI_Map_Interactive.html` (from the notebook or the CLI), not an older copy. |

---

## Technical Notes

- The notebook uses `find_project_root()`: it searches for `src/create_map.py` from the current folder
  upwards, so it keeps working even if the kernel is started from another directory.
- `src/create_map.py` exposes reusable helpers:
  `resolve_data_path`, `load_gi_dataframe`, `load_gi_geodataframe`, `load_regencies`,
  `create_interactive_map`, and `render_map` (full pipeline: load data → render → save HTML).
- The output HTML is ~17 MB because it embeds the full-resolution GADM boundary GeoJSON.
