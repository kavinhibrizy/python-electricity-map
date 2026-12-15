# PLN UP2B West Java — Interactive Substation (GI/GITET) Map & Web Studio

This project builds an interactive **Folium & Leaflet** map to visualize **Substation (GI / GITET)** locations along with regency/city administrative boundaries across **Java Island** (Banten, DKI Jakarta, West Java, and Central Java). It includes a **Jupyter Notebook** (`mapsubsistem.ipynb`) for generating maps from GADM & Excel datasets, as well as an **iOS/iPhone-style Interactive Web App** in `web/` that supports direct **Excel / CSV** file uploads in the browser.

---

## Map Visualizations

### 1. Interactive Web App (`web/index.html` — iPhone / iOS UI)
![PLN Map Studio Web App Preview](assets/preview_web.png)

### 2. Notebook Output (`output/GI_Map_Interactive.html`)
![Interactive GI/GITET Map Preview](assets/preview_map.png)

---

## Key Features

### Web Application (`web/`)
- **iPhone-Style Interface (iOS Glassmorphism)**: Features a top *Dynamic Island* status bar, floating frosted-glass control sheet with *segmented control* tabs, iOS toggle switches, modern modal dialogs (no native browser `prompt()` popups), and quick node/location search.
- **Direct In-Browser Excel & CSV Import**:
  - Supports drag-and-drop or file selection for **`.xlsx`**, **`.xls`**, and **`.csv`** files.
  - Supports **3/4-column** formats (`Nama Tempat`, `Kategori`, `Latitude`, `Longitude`) as well as **2-column** format (`Nama Tempat` + combined `Koordinat` such as `"-6.37, 107.16"`), with an automatic/interactive column-mapping modal if headers differ.
  - **Automatic Category Icon Rendering**: Automatically detects `GITET 150kV` / `GITET 500kV` (blue square), `GI 150kV` (red circle), and `GI 70kV` (yellow circle) from the `Kategori` / voltage / name column upon upload.
  - Choose between **Replace Map Data** or **Append to Map**, plus a one-click **Template CSV** download.
- **Dual Basemap Style**: Switch between **Clean White (Visio)** for diagram clarity and **Street Map** for full geographic context.
- **Full Topology Editor**: Connect transmission lines (*Double Solid 2-Circuit*, *Single Solid*, *Double Dashed*, *Single Dashed*), pick colors, add *Connectors*, *GI Nodes*, and *GITET* nodes, edit *Combined GITET & GI* and *Transformer (Trafo)* status, block/select regencies & cities, instant delete, *Save State*, *Export/Import JSON*, and **Download SVG (Visio Pro)** & **Download HD PNG**.

### Notebook & Python Script (`mapsubsistem.ipynb` & `src/create_map.py`)
- Processes coordinate spreadsheets (`Nama`, `GI`, `Nama GI`, `Nama Tempat`, `Latitude`, `Longitude`) and **GADM v4.1** administrative boundaries (`.gpkg`).
- Generates the standalone interactive HTML map `output/GI_Map_Interactive.html` with full topology editing and Visio export capabilities.

---

## Project Workflow

```mermaid
flowchart LR
    A["Excel / CSV Data"] --> B["mapsubsistem.ipynb"]
    C["GADM Boundaries (.gpkg)"] --> B
    B --> D["src/create_map.py"]
    D --> E["output/GI_Map_Interactive.html"]
    A --> F["Web App (web/index.html)"]
    E -. Feature & Polygon Reference .-> F
    F --> G["SVG / PNG Export (Visio & Reports)"]
```

---

## Directory Structure

```text
.
├── .gitignore                  # Ignores .xlsx, .gpkg, .venv, and Python cache files
├── README.md                   # Project documentation
├── requirements.txt            # Python dependencies
├── mapsubsistem.ipynb          # Main notebook for data processing & map rendering
├── assets/
│   ├── preview_map.png         # Preview of the notebook HTML output
│   └── preview_web.png         # Preview of the iOS-style web application
├── data/                       # Input data directory (excluded from Git)
│   ├── *.xlsx                  # GI/GITET coordinate spreadsheets
│   └── gadm41_IDN.gpkg         # Indonesia administrative boundaries (GADM v4.1)
├── output/
│   └── GI_Map_Interactive.html # Generated interactive HTML map
├── src/
│   └── create_map.py           # Core Folium + Leaflet UI map builder module
└── web/                        # Interactive iPhone-style web application
    ├── index.html              # Web app entry point
    ├── styles.css              # iOS glassmorphism & responsive mobile/desktop styling
    ├── app.js                  # Map logic, Excel/CSV import, topology CRUD & export
    └── data/
        ├── kabupaten_jawa.js   # Java regency/city polygon reference data
        └── default_gi.js       # Initial GI/GITET reference coordinates
```

> [!NOTE]
> All **`.xlsx`**, **`.gpkg`**, and **`.venv/`** files are excluded from Git via `.gitignore` to keep internal spreadsheets private and stay under GitHub's file size limits (`gadm41_IDN.gpkg` is ~447 MB).

---

## Getting Started

### A. Running the Web App (`web/`)
1. Open `web/index.html` directly in a modern browser (Chrome, Edge, or Safari), or serve it locally:
   ```bash
   python -m http.server 8000
   ```
   then open `http://localhost:8000/web/`.
2. Go to the **Import Data** tab to upload an Excel (`.xlsx`/`.xls`) or `.csv` file containing **Place Name**, **Latitude**, and **Longitude** columns.
3. Use the **Topologi** tab to draw transmission lines, add/edit nodes, or block regencies/cities, then export to **SVG** or **PNG** from the **Layer & Ekspor** tab.

### B. Running the Notebook (`mapsubsistem.ipynb`)
1. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Place your Excel file in `data/` and download `gadm41_IDN.gpkg` into `data/gadm41_IDN.gpkg` from:
   `https://geodata.ucdavis.edu/gadm/gadm4.1/gpkg/gadm41_IDN.gpkg`
3. Open and run the cells in `mapsubsistem.ipynb` (or run `python src/create_map.py`) to generate `output/GI_Map_Interactive.html`.
