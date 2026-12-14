import json
import os
import sqlite3
from pathlib import Path

# pyrefly: ignore [missing-import]
import folium
import geopandas as gpd
import pandas as pd

# ── Lokasi Project (selalu mengacu ke root project, aman di script maupun notebook) ──
PROJECT_ROOT = (
    Path(__file__).resolve().parent.parent
    if "__file__" in globals()
    else (Path.cwd() if (Path.cwd() / "data").exists() else Path.cwd().parent)
)
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"

DEFAULT_EXCEL_NAME = "Gabungan_Seluruh_SubSistem_Koordinat.xlsx"
DEFAULT_GPKG_NAME = "gadm41_IDN.gpkg"
DEFAULT_OUTPUT_NAME = "GI_Map_Interactive.html"

# ── Konfigurasi Tampilan Peta (Cakupan Seluruh Pulau Jawa / Jateng) ───
MAP_CENTER = [-7.2, 109.5]  # Koordinat pusat di antara Jawa Barat & Jawa Tengah
ZOOM_START = 7  # Zoom level 7 agar tampilan luas menjangkau seluruh Pulau Jawa

# Provinsi yang ditampilkan pada peta
PROVINCES = ["Jawa Barat", "Jakarta Raya", "Banten", "Jawa Tengah"]

# Nama kolom yang diterima pada file Excel koordinat GI/GITET
NAME_COLUMNS = ("GI", "Nama", "Nama GI", "Nama Gardu Induk", "Gardu Induk", "Substation")
LAT_COLUMNS = ("Latitude", "Lat", "Lintang", "Y")
LON_COLUMNS = ("Longitude", "Lon", "Lng", "Long", "Bujur", "X")


def create_interactive_map(
    gdf_kab: gpd.GeoDataFrame,
    gdf_gi: gpd.GeoDataFrame,
    center: list = MAP_CENTER,
    zoom: int = ZOOM_START,
) -> folium.Map:
    """Buat peta interaktif PLN dengan Node Borderless, Direct Leaflet Map Injection,

    Logo Trafo Presisi, Node Interaktif, Tipe Garis Transmisi, Pan Sliders, & Standalone Engine.
    Dioptimalkan khusus untuk ekspor Microsoft Visio (Ramping, Anti-Bertumpukan, dan Presisi).
    """

    # ── Filter Data agar Aman dari Nilai NaN / Geometry Kosong ─────────
    if gdf_gi is not None and not gdf_gi.empty:
        gdf_gi = gdf_gi.dropna(subset=["Latitude", "Longitude"]).copy()
        gdf_gi = gdf_gi[~gdf_gi.geometry.is_empty & gdf_gi.geometry.notnull()]

    if gdf_kab is not None and not gdf_kab.empty:
        gdf_kab_clean = gdf_kab[
            gdf_kab.geometry.notnull() & ~gdf_kab.geometry.is_empty
        ].copy()
    else:
        gdf_kab_clean = gdf_kab

    # ── Base map tanpa tiles bawaan (Background Putih Bersih) ──────────
    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles=None,
        control_scale=True,
    )

    # ── Dapatkan Nama Variabel Leaflet Map bawaan Folium (e.g., map_a1b2c3) ──
    MAP_VAR = m.get_name()

    # ── Custom CSS untuk Font Ramping & Label Tembus Klik ──────────────
    m.get_root().header.add_child(
        folium.Element("""
    <style>
    .leaflet-container {
        background-color: white !important;
    }
    
    /* FONT RAMPING HITAM PEKAT & TEMBUS KLIK (POINTER EVENTS NONE) */
    .clean-label-icon, .clean-label-text {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: #000000 !important;
        font-size: 5.5pt !important;
        font-family: 'Segoe UI', Arial, sans-serif !important;
        font-weight: bold !important;
        line-height: 1.1 !important;
        white-space: nowrap !important;
        text-shadow: 1px 1px 2px #FFFFFF, -1px -1px 2px #FFFFFF !important;
        pointer-events: none !important; /* Tembus klik agar tidak menutupi node GI di bawahnya */
    }
    
    /* STYLE UNTUK NODE GI YANG BISA DIKLIK */
    .interactive-node-icon {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        pointer-events: auto !important;
        cursor: pointer !important;
    }
    
    /* Custom Slider Scrollbar Style */
    input[type=range]::-webkit-slider-thumb {
        -webkit-appearance: none;
        appearance: none;
        background: #616161;
        border: 1px solid #757575;
        border-radius: 4px;
        cursor: pointer;
        box-shadow: 0 2px 5px rgba(0,0,0,0.5);
    }
    input[type=range]::-webkit-slider-thumb:hover {
        background: #78909C;
    }
    #slider-pan-y::-webkit-slider-thumb {
        width: 18px;
        height: 36px;
    }
    #slider-pan-x::-webkit-slider-thumb {
        width: 36px;
        height: 18px;
    }
    
    .tool-btn {
        padding: 5px 6px; border-radius: 4px; border: 1px solid #B0BEC5; 
        background: #FFFFFF; cursor: pointer; font-size: 10px; font-weight: bold;
        transition: all 0.2s;
    }
    .tool-btn.active {
        background: #1976D2; color: white; border-color: #0D47A1;
    }
    .tool-btn.btn-danger.active {
        background: #D32F2F; color: white; border-color: #B71C1C;
    }
    
    /* Setting Box Style */
    .export-setting-row {
        display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px; font-size: 10px; color: #37474F;
    }
    </style>
    """)
    )

    # ── Batas Poligon Kabupaten/Kota (WARNA BLOK #ADADAD & BORDER #6C6C6C) ──
    if gdf_kab_clean is not None and not gdf_kab_clean.empty:
        folium.GeoJson(
            gdf_kab_clean,
            name="Batas Poligon Kabupaten/Kota",
            style_function=lambda x: {
                "fillColor": "#F5F5F5",  # Default abu-abu sangat terang
                "color": "#BDBDBD",  # Border abu-abu halus
                "weight": 1.0,
                "fillOpacity": 0.9,
            },
            highlight_function=lambda x: {
                "fillColor": "#E0E0E0",
                "color": "#9E9E9E",
                "weight": 1.5,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=["NAME_2", "TYPE_2"],
                aliases=["Nama:", "Tipe:"],
                style="font-size:11px; font-weight:bold;",
            ),
        ).add_to(m)
        # Catatan: handler klik poligon dipasang dari script panel (bindMapInteractions).
        # Parameter `on_each_feature` folium TIDAK dipakai karena template folium
        # menyisipkan kode tanpa titik koma sehingga muncul error
        # "TypeError: ... is not a function" saat peta dimuat.

        # ── Label Nama Kabupaten/Kota (Hidden by default, FONT 6pt HITAM) ───
        label_kab_group = folium.FeatureGroup(
            name="Tampilkan Nama Kabupaten", show=False
        )
        label_kota_group = folium.FeatureGroup(
            name="Tampilkan Nama Kota", show=False
        )

        for _, row in gdf_kab_clean.iterrows():
            if row.geometry is None or row.geometry.is_empty:
                continue
            centroid = row.geometry.centroid
            if pd.isna(centroid.x) or pd.isna(centroid.y):
                continue

            label_html = (
                f'<div style="'
                f"font-size:5.5pt; font-weight:bold; color:#000000; "
                f"text-shadow: 1px 1px 2px white, -1px -1px 2px white; "
                f'white-space:nowrap; text-align:center;">{row["NAME_2"]}</div>'
            )
            marker = folium.Marker(
                location=[centroid.y, centroid.x],
                icon=folium.DivIcon(
                    class_name="clean-label-icon",
                    html=label_html,
                    icon_size=(100, 16),
                    icon_anchor=(50, 8),
                ),
            )
            if row.get("TYPE_2") == "Kabupaten":
                marker.add_to(label_kab_group)
            else:
                marker.add_to(label_kota_group)

        label_kab_group.add_to(m)
        label_kota_group.add_to(m)

    # ── Layer control ────────────────────────────────────────────────
    folium.LayerControl(collapsed=False).add_to(m)

    # ── Judul Peta ───────────────────────────────────────────────────
    title_html = """
    <div style="
        position: fixed; top: 10px; left: 50%; transform: translateX(-50%);
        z-index: 9999;
        background: white; padding: 8px 20px;
        border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.15);
        font-size: 15px; font-weight: bold; color: #212121;
        font-family: 'Segoe UI', sans-serif;
    ">⚡ PLN Interaktif Map & Visio Pro Engine</div>
    """
    m.get_root().html.add_child(folium.Element(title_html))

    # ── Slider Bar Controller (Geser Atas-Bawah & Kiri-Kanan) ─────────
    sliders_html = """
    <!-- Slider Vertikal (Atas - Bawah) -->
    <div id="vertical-slider-container" style="
        position: fixed; right: 15px; top: 110px; bottom: 110px;
        z-index: 9999;
        background: rgba(33, 33, 33, 0.85);
        padding: 14px 6px;
        border-radius: 20px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        display: flex; flex-direction: column; align-items: center; justify-content: space-between;
    ">
        <span style="color: #ECEFF1; font-size: 11px; font-weight: bold;">⬆️</span>
        <input type="range" id="slider-pan-y" min="-600" max="600" value="0" 
               style="-webkit-appearance: slider-vertical; width: 10px; height: 80%; cursor: pointer; background: #424242; border-radius: 4px;"
               oninput="onPanSliderChange()">
        <span style="color: #ECEFF1; font-size: 11px; font-weight: bold;">⬇️</span>
    </div>

    <!-- Slider Horizontal (Kiri - Kanan) -->
    <div id="horizontal-slider-container" style="
        position: fixed; bottom: 15px; left: 360px; right: 65px;
        z-index: 9999;
        background: rgba(33, 33, 33, 0.85);
        padding: 6px 16px;
        border-radius: 20px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        display: flex; align-items: center; gap: 12px;
    ">
        <span style="color: #ECEFF1; font-size: 11px; font-weight: bold;">⬅️</span>
        <input type="range" id="slider-pan-x" min="-600" max="600" value="0" 
               style="width: 100%; height: 8px; cursor: pointer; background: #424242; border-radius: 4px;"
               oninput="onPanSliderChange()">
        <span style="color: #ECEFF1; font-size: 11px; font-weight: bold;">➡️</span>
    </div>
    """
    m.get_root().html.add_child(folium.Element(sliders_html))

    # ── Ekstrak Data GI ───────────────────────────────────────────────
    gi_list = []
    if gdf_gi is not None and not gdf_gi.empty:
        name_col = next(
            (c for c in ["GI", "Nama", "Nama GI", "Nama Tempat", "Name"] if c in gdf_gi.columns),
            None,
        )
        for idx_row, row in gdf_gi.iterrows():
            try:
                lat = float(row["Latitude"])
                lon = float(row["Longitude"])
                if pd.isna(lat) or pd.isna(lon):
                    continue
                gi_name = str(row[name_col]) if name_col and pd.notna(row[name_col]) else f"GI {idx_row + 1}"
                is_gitet = "GITET" in gi_name.upper()
                gi_list.append({
                    "name": gi_name,
                    "lat": lat,
                    "lon": lon,
                    "is_gitet": is_gitet,
                    "has_gi_nyatu": False,
                    "has_trafo": False,
                })
            except Exception:
                continue

    gi_json_data = json.dumps(gi_list)

    # ── Panel Utama & Script Native Engine DENGAN DIRECT MAP INJECTION ──
    download_control_html = f"""
    <div id="selection-panel" style="
        position: fixed; bottom: 30px; left: 10px;
        z-index: 9999;
        background: white; padding: 14px;
        border-radius: 8px; box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        font-family: 'Segoe UI', sans-serif;
        width: 335px;
    ">
        <h4 style="margin: 0 0 6px 0; font-size: 13px; font-weight: bold; color: #2E7D32;">⚡ Tool CRUD & Topologi Transmisi</h4>
        
        <!-- Tab Mode Pilihan Tool CRUD -->
        <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 4px; margin-bottom: 8px;">
            <button id="btn-mode-connect" class="tool-btn active" onclick="setDrawMode('connect')">🔗 Hubungkan Line</button>
            <button id="btn-mode-connector" class="tool-btn" onclick="setDrawMode('add_connector')">🔘 Tambah Connector</button>
            <button id="btn-mode-node" class="tool-btn" onclick="setDrawMode('add_node')">🟢 Tambah Node GI</button>
            <button id="btn-mode-gitet" class="tool-btn" onclick="setDrawMode('add_gitet')">🟦 Tambah GITET</button>
            <button id="btn-mode-edit" class="tool-btn" onclick="setDrawMode('edit')">✏️ Edit Status / Trafo</button>
            <button id="btn-mode-block" class="tool-btn" onclick="setDrawMode('block')">🗺️ Blok Daerah</button>
            <button id="btn-mode-delete" class="tool-btn btn-danger" onclick="setDrawMode('delete')">🗑️ Hapus (Klik Langsung)</button>
        </div>

        <!-- ⚡ KOTAK TIPE GARIS TRANSMISI (OPSI UTUH & PATAH-PATAH) -->
        <div id="line-type-select-container" style="background: #F5F5F5; padding: 5px 8px; border-radius: 6px 6px 0 0; font-size: 11px; margin-bottom: 2px; display: block;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-weight: bold; color: #37474F;">Tipe Garis:</span>
                <select id="line-type-select" onchange="window.currentLineType=this.value" style="padding: 2px 4px; font-size: 10px; font-weight: bold; border-radius: 4px; border: 1px solid #B0BEC5;">
                    <option value="double">════ Garis Double Utuh (2 Sirkit)</option>
                    <option value="single">➖ Garis Single Utuh (1 Sirkit)</option>
                    <option value="double_dashed">== == Garis Double Patah-patah</option>
                    <option value="single_dashed">- - - Garis Single Patah-patah</option>
                </select>
            </div>
        </div>

        <!-- ⚡ KOTAK PILIHAN WARNA (MERAH, KUNING, BIRU, ABU, IJO) -->
        <div id="color-picker-container" style="background: #F5F5F5; padding: 5px 8px; border-radius: 6px; font-size: 11px; margin-bottom: 6px;">
            <div style="font-weight: bold; color: #37474F; margin-bottom: 3px;">Pilihan Warna:</div>
            <div style="display: flex; gap: 6px; flex-wrap: wrap;">
                <label style="cursor: pointer; color: #D32F2F; font-weight: bold; font-size: 10px;">
                    <input type="radio" name="color_select" value="red" checked onclick="setLineColor('red')"> 🔴 Red
                </label>
                <label style="cursor: pointer; color: #F57F17; font-weight: bold; font-size: 10px;">
                    <input type="radio" name="color_select" value="yellow" onclick="setLineColor('yellow')"> 🟡 Yel
                </label>
                <label style="cursor: pointer; color: #1565C0; font-weight: bold; font-size: 10px;">
                    <input type="radio" name="color_select" value="blue" onclick="setLineColor('blue')"> 🔵 Blu
                </label>
                <label style="cursor: pointer; color: #616161; font-weight: bold; font-size: 10px;">
                    <input type="radio" name="color_select" value="grey" onclick="setLineColor('grey')"> 🔘 Abu
                </label>
                <label style="cursor: pointer; color: #2E7D32; font-weight: bold; font-size: 10px;">
                    <input type="radio" name="color_select" value="green" onclick="setLineColor('green')"> 🟢 Ijo
                </label>
            </div>
        </div>

        <!-- Status Bar Keterangan Mode -->
        <div id="draw-status-text" style="font-size: 10.5px; color: #0D47A1; font-weight: bold; margin-bottom: 6px; background: #E3F2FD; padding: 5px 8px; border-radius: 4px; border-left: 4px solid #1976D2;">
            💡 Mode Connect: Klik Node Pertama ➡️ Klik Node Kedua.
        </div>

        <!-- Panel Simpan Data & Restore & RESET EXCEL BARU -->
        <div style="background: #FAFAFA; border: 1px solid #E0E0E0; padding: 5px; border-radius: 6px; margin-bottom: 6px;">
            <div style="font-size: 9.5px; font-weight: bold; color: #424242; margin-bottom: 3px; display: flex; justify-content: space-between; align-items: center;">
                <span>💾 Proteksi Simpan Topologi:</span>
                <button onclick="resetToNewExcelData()" style="background: #FFEBEE; color: #C62828; border: 1px solid #FFCDD2; padding: 1px 4px; border-radius: 3px; cursor: pointer; font-size: 8.5px; font-weight: bold;">🔄 Reset Excel</button>
            </div>
            <div style="display: flex; gap: 3px;">
                <button onclick="saveStateToLocalStorage()" style="background: #E8F5E9; color: #2E7D32; border: 1px solid #A5D6A7; padding: 3px 5px; border-radius: 3px; cursor: pointer; font-size: 9.5px; font-weight: bold; flex: 1;">💾 Save State</button>
                <button onclick="exportTopologyJSON()" style="background: #E3F2FD; color: #1565C0; border: 1px solid #90CAF9; padding: 3px 5px; border-radius: 3px; cursor: pointer; font-size: 9.5px; font-weight: bold; flex: 1;">📥 Export JSON</button>
                <button onclick="triggerJSONUpload()" style="background: #FFF3E0; color: #E65100; border: 1px solid #FFCC80; padding: 3px 5px; border-radius: 3px; cursor: pointer; font-size: 9.5px; font-weight: bold; flex: 1;">📂 Import JSON</button>
            </div>
            <input type="file" id="json-file-input" accept=".json" style="display:none" onchange="importTopologyJSON(event)">
        </div>

        <!-- Wilayah Terpilih -->
        <div style="font-size: 10px; font-weight: bold; color: #37474F; margin-bottom: 2px;">Wilayah Terpilih:</div>
        <div id="selected-list" style="max-height: 40px; overflow-y: auto; margin-bottom: 6px; border: 1px solid #ECEFF1; padding: 3px; border-radius: 4px;">
            <span style="color: #9E9E9E; font-size: 9.5px;">Belum ada daerah terpilih</span>
        </div>

        <!-- Tombol Aksi Line -->
        <div style="display: flex; gap: 4px; margin-bottom: 8px;">
            <button onclick="undoLastLine()" style="background: #ECEFF1; color: #37474F; border: 1px solid #CFD8DC; padding: 4px 6px; border-radius: 3px; cursor: pointer; font-size: 9.5px; font-weight: bold; flex: 1;">↩️ Undo Line</button>
            <button onclick="clearAllLines()" style="background: #FFEBEE; color: #C62828; border: 1px solid #FFCDD2; padding: 4px 6px; border-radius: 3px; cursor: pointer; font-size: 9.5px; font-weight: bold; flex: 1;">🗑️ Hapus Semua</button>
        </div>

        <!-- ⚙️ PENGATURAN EXPORT VISIO / SVG (ANTI BERTUMPUKAN) -->
        <div style="background: #E8F5E9; border: 1px solid #C8E6C9; padding: 6px 8px; border-radius: 6px; margin-bottom: 8px;">
            <div style="font-size: 10.5px; font-weight: bold; color: #1B5E20; margin-bottom: 4px; display: flex; align-items: center; gap: 4px;">
                <span>📐 Opsi Ekspor Visio (Ramping & Rapi):</span>
            </div>
            <div class="export-setting-row">
                <span>Ukuran Simbol & Garis:</span>
                <select id="export-size-preset" style="padding: 1px 3px; font-size: 9.5px; font-weight: bold; border-radius: 3px; border: 1px solid #81C784;">
                    <option value="slim" selected>🎯 Ramping & Rapi (Visio Pro)</option>
                    <option value="ultra">🔍 Ultra-Compact (Super Padat)</option>
                    <option value="standard">📐 Standar (Sedang)</option>
                </select>
            </div>
            <div style="display: flex; justify-content: space-between; gap: 4px; font-size: 9.5px; color: #2E7D32;">
                <label style="cursor: pointer;"><input type="checkbox" id="export-include-labels" checked> Nama GI</label>
                <label style="cursor: pointer;"><input type="checkbox" id="export-white-halo" checked> White Halo Outline</label>
            </div>
        </div>

        <!-- Download Buttons -->
        <div id="download-buttons" style="display: flex; gap: 6px;">
            <button onclick="downloadBlockedSVG()" style="
                background-color: #2E7D32; color: white; border: none; 
                padding: 7px 8px; border-radius: 4px; cursor: pointer; 
                font-size: 11px; font-weight: bold; flex: 1;
            ">📥 Download SVG</button>
            <button onclick="downloadBlockedPNG()" style="
                background-color: #1565C0; color: white; border: none; 
                padding: 7px 8px; border-radius: 4px; cursor: pointer; 
                font-size: 11px; font-weight: bold; flex: 1;
            ">📸 Download PNG</button>
        </div>
    </div>

    <script>
    window.selectedFeatureNames = [];
    window.selectedFeatures = [];
    
    // Dataset State
    window.allNodes = [];
    window.drawnLines = [];
    window.selectedStartNode = null;
    
    window.currentDrawMode = 'connect';
    window.currentLineType = 'double';
    window.currentLineColor = 'red';

    // ⚡ DIRECT FOLIUM MAP VARIABLE INJECTION ENGINE
    var MAP_NAME = "{MAP_VAR}";
    window.__PLN_MAP_NAME__ = MAP_NAME;

    function getLeafletMap() {{
        if (window.__PLN_MAP__ && typeof window.__PLN_MAP__.addLayer === 'function') {{
            return window.__PLN_MAP__;
        }}
        if (window[MAP_NAME] && typeof window[MAP_NAME].addLayer === 'function') {{
            window.__PLN_MAP__ = window[MAP_NAME];
            return window[MAP_NAME];
        }}
        for (var key in window) {{
            try {{
                if (window[key] && window[key] instanceof L.Map) {{
                    window.__PLN_MAP__ = window[key];
                    return window[key];
                }}
            }} catch(e) {{}}
        }}
        var container = document.querySelector('.leaflet-container');
        if (container && container._leaflet_map) {{
            window.__PLN_MAP__ = container._leaflet_map;
            return container._leaflet_map;
        }}
        return null;
    }}

    // HELPER HEX COLOR
    function getColorHex(colorName) {{
        if (colorName === 'yellow') return '#FBC02D';
        if (colorName === 'blue') return '#1565C0';
        if (colorName === 'grey' || colorName === 'abu') return '#757575';
        if (colorName === 'green' || colorName === 'ijo') return '#2E7D32';
        return '#D32F2F'; // default red
    }}

    // FUNGSI MEMBERSIHKAN AWALAN "GI " DAN "GITET "
    function getCleanName(name) {{
        if (!name) return "";
        return name.replace(/^(GITET|GI)\\s+/i, '').trim();
    }}

    // SVG LOGO TRAFO (PRESISI MUAT 100% DALAM NODE TANPA OVERFLOW)
    function getTrafoSVG(customWidth, customHeight) {{
        var w = customWidth || 4.5;
        var h = customHeight || 6;
        return '<svg width="' + w + '" height="' + h + '" viewBox="0 0 12 16" style="display:block; margin:auto; pointer-events:none;"><circle cx="6" cy="4.5" r="3.8" fill="none" stroke="#000000" stroke-width="1.6"/><circle cx="6" cy="11.5" r="3.8" fill="none" stroke="#000000" stroke-width="1.6"/></svg>';
    }}

    // FUNGSI RESET CACHE UNTUK MEMUAT FILE EXCEL BARU
    window.resetToNewExcelData = function() {{
        if (confirm("Apakah Anda ingin menghapus cache lama dan memuat Data Excel Baru?")) {{
            localStorage.removeItem('pln_map_topology_state');
            location.reload();
        }}
    }};

    // Switch Mode CRUD dengan Visibilitas Dinamis
    window.setDrawMode = function(mode) {{
        window.currentDrawMode = mode;
        if (window.selectedStartNode) {{
            unhighlightNode(window.selectedStartNode);
            window.selectedStartNode = null;
        }}
        
        document.querySelectorAll('.tool-btn').forEach(function(b) {{ b.classList.remove('active'); }});
        
        var lineTypeSelectBox = document.getElementById('line-type-select-container');
        if (lineTypeSelectBox) {{
            lineTypeSelectBox.style.display = (mode === 'connect') ? 'block' : 'none';
        }}

        var colorPickerBox = document.getElementById('color-picker-container');
        if (colorPickerBox) {{
            colorPickerBox.style.display = (mode === 'connect' || mode === 'add_connector' || mode === 'add_node' || mode === 'add_gitet' || mode === 'edit') ? 'block' : 'none';
        }}

        var status = document.getElementById('draw-status-text');
        if (mode === 'connect') {{
            document.getElementById('btn-mode-connect').classList.add('active');
            status.style.background = '#E3F2FD'; status.style.color = '#0D47A1'; status.style.borderLeftColor = '#1976D2';
            status.innerHTML = '💡 <b>MODE CONNECT</b>: Klik Node Pertama ➡️ Klik Node Kedua.';
        }} else if (mode === 'add_connector') {{
            document.getElementById('btn-mode-connector').classList.add('active');
            status.style.background = '#E3F2FD'; status.style.color = '#0D47A1'; status.style.borderLeftColor = '#1976D2';
            status.innerHTML = '💡 <b>MODE CONNECTOR</b>: Pilih warna di atas ➡️ Klik peta untuk buat bulatan percabangan.';
        }} else if (mode === 'block') {{
            document.getElementById('btn-mode-block').classList.add('active');
            status.style.background = '#E8F5E9'; status.style.color = '#1B5E20'; status.style.borderLeftColor = '#2E7D32';
            status.innerHTML = '💡 <b>MODE BLOK DAERAH</b>: Klik poligon kabupaten untuk memilih/memblok wilayah (#ADADAD).';
        }} else if (mode === 'add_node') {{
            document.getElementById('btn-mode-node').classList.add('active');
            status.style.background = '#E8F5E9'; status.style.color = '#1B5E20'; status.style.borderLeftColor = '#2E7D32';
            status.innerHTML = '💡 <b>MODE TAMBAH NODE GI</b>: Pilih warna di atas ➡️ Klik peta untuk menambah GI baru (Lingkaran 150kV).';
        }} else if (mode === 'add_gitet') {{
            document.getElementById('btn-mode-gitet').classList.add('active');
            status.style.background = '#E3F2FD'; status.style.color = '#0D47A1'; status.style.borderLeftColor = '#1565C0';
            status.innerHTML = '💡 <b>MODE TAMBAH GITET</b>: Pilih warna di atas ➡️ Klik peta untuk membuat GITET baru (Kotak Biru 500kV).';
        }} else if (mode === 'edit') {{
            document.getElementById('btn-mode-edit').classList.add('active');
            status.style.background = '#FFF8E1'; status.style.color = '#F57F17'; status.style.borderLeftColor = '#FFB300';
            status.innerHTML = '✏️ <b>MODE EDIT STATUS/TRAFO</b>: Klik GI/GITET untuk Atur Status GITET&GI Nyatu, Trafo 8, atau Ubah Warna.';
        }} else if (mode === 'delete') {{
            document.getElementById('btn-mode-delete').classList.add('active');
            status.style.background = '#FFEBEE'; status.style.color = '#C62828'; status.style.borderLeftColor = '#D32F2F';
            status.innerHTML = '🚨 <b>MODE INSTANT DELETE AKTIF</b>: Klik pada Node, Connector, atau Line mana saja untuk <u>LANGSUNG MENGHAPUS</u>.';
        }}
    }};

    window.setLineColor = function(color) {{
        window.currentLineColor = color;
    }};

    window.updateDownloadPanel = function() {{
        var list = document.getElementById('selected-list');
        if (window.selectedFeatureNames.length === 0) {{
            list.innerHTML = '<span style="color: #9E9E9E; font-size: 9.5px;">Belum ada daerah terpilih</span>';
        }} else {{
            list.innerHTML = window.selectedFeatureNames.map(function(name) {{
                return '<span style="display: inline-block; background: #E0E0E0; color: #212121; padding: 1px 5px; border-radius: 3px; margin: 1px; font-size: 9px; font-weight: bold; border: 1px solid #757575;">' + name + '</span>';
            }}).join(" ");
        }}
    }};

    // ── AUTO-SAVE STATE & BACKUP JSON SYSTEM ─────────────────────────
    function serializeState() {{
        return {{
            timestamp: Date.now(),
            selectedFeatureNames: window.selectedFeatureNames,
            nodes: window.allNodes.map(function(n) {{
                return {{
                    id: n.id,
                    name: n.name,
                    lat: n.lat,
                    lon: n.lon,
                    is_gitet: n.is_gitet,
                    is_connector: n.is_connector,
                    has_gi_nyatu: n.has_gi_nyatu,
                    has_trafo: n.has_trafo,
                    color: n.color
                }};
            }}),
            lines: window.drawnLines.map(function(l) {{
                return {{
                    id: l.id,
                    p1_id: l.p1.id,
                    p2_id: l.p2.id,
                    type: l.type,
                    color: l.color
                }};
            }})
        }};
    }}

    window.autoSaveState = function() {{
        try {{
            var state = serializeState();
            localStorage.setItem('pln_map_topology_state', JSON.stringify(state));
        }} catch(e) {{
            console.error("PLN Map Error auto-saving state:", e);
        }}
    }};

    window.saveStateToLocalStorage = function() {{
        window.autoSaveState();
        document.getElementById('draw-status-text').innerHTML = '💾 State Topologi Berhasil DISIMPAN ke Browser Storage!';
    }};

    window.exportTopologyJSON = function() {{
        var state = serializeState();
        var blob = new Blob([JSON.stringify(state, null, 2)], {{type: "application/json"}});
        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.href = url; a.download = "Topologi_PLN_Backup.json"; a.click();
        document.getElementById('draw-status-text').innerHTML = '📥 Backup JSON Berhasil Didesain & Didownload!';
    }};

    window.triggerJSONUpload = function() {{
        document.getElementById('json-file-input').click();
    }};

    window.importTopologyJSON = function(event) {{
        var file = event.target.files[0];
        if (!file) return;

        var reader = new FileReader();
        reader.onload = function(e) {{
            try {{
                var stateObj = JSON.parse(e.target.result);
                window.loadState(stateObj);
            }} catch(err) {{
                console.error("PLN Map Error parsing JSON:", err);
                alert("File JSON tidak valid!");
            }}
        }};
        reader.readAsText(file);
    }};

    window.loadState = function(stateObj) {{
        var map = getLeafletMap();
        if (!map || !stateObj) return;

        // Clear Current Render
        window.allNodes.forEach(function(n) {{
            if (n.marker) map.removeLayer(n.marker);
            if (n.labelMarker) map.removeLayer(n.labelMarker);
        }});
        window.drawnLines.forEach(function(l) {{
            if (l.group) map.removeLayer(l.group);
        }});
        window.allNodes = [];
        window.drawnLines = [];

        var idMap = {{}};
        if (stateObj.nodes) {{
            stateObj.nodes.forEach(function(nData) {{
                var nodeObj = createLeafletNode(nData.lat, nData.lon, nData.name, nData.is_gitet, nData.color, nData.is_connector, nData.has_trafo, nData.has_gi_nyatu);
                if (nodeObj) {{
                    nodeObj.id = nData.id;
                    idMap[nData.id] = nodeObj;
                }}
            }});
        }}

        if (stateObj.lines) {{
            stateObj.lines.forEach(function(lData) {{
                var p1 = idMap[lData.p1_id];
                var p2 = idMap[lData.p2_id];
                if (p1 && p2) {{
                    createLineBetweenPoints(p1, p2, lData.type, lData.color);
                }}
            }});
        }}

        if (stateObj.selectedFeatureNames) {{
            window.selectedFeatureNames = stateObj.selectedFeatureNames;
            window.updateDownloadPanel();
        }}

        window.autoSaveState();
        console.log("📍 Nodes:", window.allNodes.length);
        console.log("🔗 Lines:", window.drawnLines.length);
        document.getElementById('draw-status-text').innerHTML = '✅ Data Topologi Berhasil DIPULIHKAN: ' + window.allNodes.length + ' GI Nodes!';
    }};

    // ── LEAFLET NATIVE MARKER ENGINE (NODE RAMPING & RAPI) ────────
    function createLeafletNode(lat, lon, name, isGitet, colorName, isConnector, hasTrafo, hasGiNyatu) {{
        var map = getLeafletMap();
        if (!map) return null;

        var fLat = parseFloat(lat);
        var fLon = parseFloat(lon);
        if (isNaN(fLat) || isNaN(fLon)) return null;

        var colorHex = getColorHex(colorName);
        var marker;

        if (isConnector) {{
            // 🔘 CONNECTOR (BULATAN KECIL RAMPING)
            var iconHtml = '<div style="width:3.5px; height:3.5px; background:' + colorHex + '; border-radius:50%; box-shadow:0 1px 2px rgba(0,0,0,0.3); cursor:move;"></div>';
            marker = L.marker([fLat, fLon], {{
                draggable: true,
                icon: L.divIcon({{ className: 'interactive-node-icon', html: iconHtml, iconSize: [3.5, 3.5], iconAnchor: [1.75, 1.75] }})
            }});
        }} else if (isGitet) {{
            // 🟦 GITET KOTAK (SOLID RAMPING, TRAFO PRESISI)
            var innerContent = '';
            if (hasGiNyatu && hasTrafo) {{
                innerContent = '<div style="width:5px; height:5px; background:#D32F2F; border-radius:50%; display:flex; align-items:center; justify-content:center;">' + getTrafoSVG(3.5, 4.5) + '</div>';
            }} else if (hasGiNyatu) {{
                innerContent = '<div style="width:5px; height:5px; background:#D32F2F; border-radius:50%;"></div>';
            }} else if (hasTrafo) {{
                innerContent = getTrafoSVG(4.5, 6);
            }}

            var boxWidth = (hasGiNyatu || hasTrafo) ? '12px' : '9.5px';
            var boxHeight = (hasGiNyatu || hasTrafo) ? '9.5px' : '7.5px';
            var anchorX = (hasGiNyatu || hasTrafo) ? 6 : 4.75;
            var anchorY = (hasGiNyatu || hasTrafo) ? 4.75 : 3.75;
            
            var iconHtml = '<div style="width:' + boxWidth + '; height:' + boxHeight + '; background:#0D47A1; border-radius:1.5px; box-shadow:0 1px 2px rgba(0,0,0,0.3); display:flex; align-items:center; justify-content:center; cursor:move;">' + innerContent + '</div>';
            marker = L.marker([fLat, fLon], {{
                draggable: true,
                icon: L.divIcon({{ className: 'interactive-node-icon', html: iconHtml, iconSize: [anchorX*2, anchorY*2], iconAnchor: [anchorX, anchorY] }})
            }});
        }} else {{
            // 🔴/🟡 GI LINGKARAN (SOLID RAMPING, TRAFO PRESISI)
            var innerContent = hasTrafo ? getTrafoSVG(4.5, 5.5) : '';
            var giSize = hasTrafo ? '8.5px' : '5.5px';
            var anchorOffset = hasTrafo ? 4.25 : 2.75;

            var iconHtml = '<div style="width:' + giSize + '; height:' + giSize + '; background:' + colorHex + '; border-radius:50%; box-shadow:0 1px 2px rgba(0,0,0,0.3); display:flex; align-items:center; justify-content:center; cursor:move;">' + innerContent + '</div>';
            marker = L.marker([fLat, fLon], {{
                draggable: true,
                icon: L.divIcon({{ className: 'interactive-node-icon', html: iconHtml, iconSize: [anchorOffset*2, anchorOffset*2], iconAnchor: [anchorOffset, anchorOffset] }})
            }});
        }}

        // Label Nama Node (TEMBUS KLIK - POINTER EVENTS NONE)
        var labelMarker = null;
        var cleanDisplayName = getCleanName(name);
        if (!isConnector && cleanDisplayName !== "") {{
            var labelHtml = '<div class="clean-label-text">' + cleanDisplayName + '</div>';
            labelMarker = L.marker([fLat, fLon], {{
                icon: L.divIcon({{ className: 'clean-label-icon', html: labelHtml, iconSize: [120, 14], iconAnchor: [-6, 7] }})
            }});
            labelMarker.addTo(map);
        }}

        if (!isConnector) {{
            marker.bindTooltip('<b>⚡ ' + cleanDisplayName + '</b>');
        }} else {{
            marker.bindTooltip('🔘 Connector (Bulatan Cabang)');
        }}

        var nodeObj = {{
            id: 'node_' + Date.now() + '_' + Math.floor(Math.random()*1000),
            name: name,
            lat: fLat,
            lon: fLon,
            is_gitet: isGitet,
            is_connector: isConnector,
            has_gi_nyatu: !!hasGiNyatu,
            has_trafo: !!hasTrafo,
            color: colorName,
            marker: marker,
            labelMarker: labelMarker
        }};

        // 🎯 DRAG EVENT
        marker.on('drag', function(e) {{
            var pos = marker.getLatLng();
            nodeObj.lat = pos.lat;
            nodeObj.lon = pos.lng;
            if (nodeObj.labelMarker) nodeObj.labelMarker.setLatLng(pos);
            
            window.drawnLines.forEach(function(l) {{
                if (l.p1.id === nodeObj.id || l.p2.id === nodeObj.id) {{
                    window.redrawLine(l);
                }}
            }});
            window.autoSaveState();
        }});

        // 🎯 NATIVE LEAFLET CLICK EVENT
        marker.on('click', function(e) {{
            L.DomEvent.stopPropagation(e);
            handleNodeInteraction(nodeObj);
        }});

        marker.setZIndexOffset(1000); // Selalu tampil paling depan agar mulus diklik

        marker.addTo(map);
        window.allNodes.push(nodeObj);

        return nodeObj;
    }}

    // RE-BUILD NODE APPEARANCE ON EDIT (SOLID RAMPING)
    window.refreshNodeVisual = function(node) {{
        var map = getLeafletMap();
        if (!map) return;

        var lat = node.lat, lon = node.lon;
        var colorHex = getColorHex(node.color);

        if (node.is_gitet) {{
            var innerContent = '';
            if (node.has_gi_nyatu && node.has_trafo) {{
                innerContent = '<div style="width:5px; height:5px; background:#D32F2F; border-radius:50%; display:flex; align-items:center; justify-content:center;">' + getTrafoSVG(3.5, 4.5) + '</div>';
            }} else if (node.has_gi_nyatu) {{
                innerContent = '<div style="width:5px; height:5px; background:#D32F2F; border-radius:50%;"></div>';
            }} else if (node.has_trafo) {{
                innerContent = getTrafoSVG(4.5, 6);
            }}

            var boxWidth = (node.has_gi_nyatu || node.has_trafo) ? '12px' : '9.5px';
            var boxHeight = (node.has_gi_nyatu || node.has_trafo) ? '9.5px' : '7.5px';
            var anchorX = (node.has_gi_nyatu || node.has_trafo) ? 6 : 4.75;
            var anchorY = (node.has_gi_nyatu || node.has_trafo) ? 4.75 : 3.75;
            var iconHtml = '<div style="width:' + boxWidth + '; height:' + boxHeight + '; background:#0D47A1; border-radius:1.5px; box-shadow:0 1px 2px rgba(0,0,0,0.3); display:flex; align-items:center; justify-content:center; cursor:move;">' + innerContent + '</div>';
            node.marker.setIcon(L.divIcon({{ className: 'interactive-node-icon', html: iconHtml, iconSize: [anchorX*2, anchorY*2], iconAnchor: [anchorX, anchorY] }}));
        }} else if (!node.is_connector) {{
            var innerContent = node.has_trafo ? getTrafoSVG(4.5, 5.5) : '';
            var giSize = node.has_trafo ? '8.5px' : '5.5px';
            var anchorOffset = node.has_trafo ? 4.25 : 2.75;
            var iconHtml = '<div style="width:' + giSize + '; height:' + giSize + '; background:' + colorHex + '; border-radius:50%; box-shadow:0 1px 2px rgba(0,0,0,0.3); display:flex; align-items:center; justify-content:center; cursor:move;">' + innerContent + '</div>';
            node.marker.setIcon(L.divIcon({{ className: 'interactive-node-icon', html: iconHtml, iconSize: [anchorOffset*2, anchorOffset*2], iconAnchor: [anchorOffset, anchorOffset] }}));
        }} else {{
            var iconHtml = '<div style="width:3.5px; height:3.5px; background:' + colorHex + '; border-radius:50%; box-shadow:0 1px 2px rgba(0,0,0,0.3); cursor:move;"></div>';
            node.marker.setIcon(L.divIcon({{ className: 'interactive-node-icon', html: iconHtml, iconSize: [3.5, 3.5], iconAnchor: [1.75, 1.75] }}));
        }}

        if (node.labelMarker) map.removeLayer(node.labelMarker);
        var cleanDisplayName = getCleanName(node.name);
        if (!node.is_connector && cleanDisplayName !== "") {{
            var labelHtml = '<div class="clean-label-text">' + cleanDisplayName + '</div>';
            node.labelMarker = L.marker([lat, lon], {{
                icon: L.divIcon({{ className: 'clean-label-icon', html: labelHtml, iconSize: [120, 14], iconAnchor: [-6, 7] }})
            }}).addTo(map);
        }}
        node.marker.setZIndexOffset(1000);
        window.autoSaveState();
    }};

    // ── INTERAKSI NODE (CONNECT, EDIT, INSTANT DELETE) ────────────────
    function handleNodeInteraction(node) {{
        var cleanDisplayName = getCleanName(node.name);
        if (window.currentDrawMode === 'connect') {{
            if (!window.selectedStartNode) {{
                window.selectedStartNode = node;
                highlightNode(node);
                document.getElementById('draw-status-text').innerHTML = '📍 Start: <b>' + (cleanDisplayName || 'Connector') + '</b>. Klik GI / Node tujuan...';
            }} else {{
                var start = window.selectedStartNode;
                var end = node;
                
                if (start.id === end.id) {{
                    unhighlightNode(start);
                    window.selectedStartNode = null;
                    document.getElementById('draw-status-text').innerHTML = '💡 Klik Node Pertama ➡️ Klik Node Kedua.';
                    return;
                }}

                createLineBetweenPoints(start, end, window.currentLineType, window.currentLineColor);
                unhighlightNode(start);
                window.selectedStartNode = null;
                var typeDesc = window.currentLineType.includes('double') ? 'Double' : 'Single';
                if (window.currentLineType.includes('dashed')) typeDesc += ' Patah-patah';
                document.getElementById('draw-status-text').innerHTML = '✅ Terhubung [' + typeDesc + ']: <b>' + (getCleanName(start.name) || 'Connector') + ' ↔️ ' + (getCleanName(end.name) || 'Connector') + '</b>';
            }}
        }} else if (window.currentDrawMode === 'edit') {{
            if (node.is_connector) {{
                node.color = window.currentLineColor;
                refreshNodeVisual(node);
                document.getElementById('draw-status-text').innerHTML = '✏️ Connector diubah ke warna ' + window.currentLineColor.toUpperCase();
                return;
            }}
            
            if (node.is_gitet) {{
                var msg = "✏️ EDIT STATUS GITET: " + cleanDisplayName + "\\n" +
                          "----------------------------------------\\n" +
                          "1: Toggle GITET & GI Nyatu (Ganti Status Lingkaran Merah di Dalam Kotak)\\n" +
                          "2: Toggle Logo Trafo (8 Lingkaran Bertumpuk)\\n" +
                          "3: Ubah Nama GITET\\n" +
                          "4: Ubah Jenis Node ke GI Biasa (Lingkaran 150kV)\\n" +
                          "----------------------------------------\\n" +
                          "Ketik pilihan angka (1, 2, 3, atau 4):";
                var opt = prompt(msg, "1");
                if (opt === "1") {{ node.has_gi_nyatu = !node.has_gi_nyatu; }}
                else if (opt === "2") {{ node.has_trafo = !node.has_trafo; }}
                else if (opt === "3") {{
                    var nName = prompt("Nama GITET Baru:", cleanDisplayName);
                    if (nName && nName.trim() !== "") node.name = nName.trim();
                }}
                else if (opt === "4") {{
                    node.is_gitet = false;
                }}
            }} else {{
                var msg = "✏️ EDIT STATUS GI: " + cleanDisplayName + "\\n" +
                          "----------------------------------------\\n" +
                          "1: Toggle Logo Trafo (8 Lingkaran Bertumpuk)\\n" +
                          "2: Ubah Warna GI ke " + window.currentLineColor.toUpperCase() + "\\n" +
                          "3: Ubah Nama GI\\n" +
                          "4: Ubah Jenis Node ke GITET (Kotak Biru 500kV)\\n" +
                          "----------------------------------------\\n" +
                          "Ketik pilihan angka (1, 2, 3, atau 4):";
                var opt = prompt(msg, "1");
                if (opt === "1") {{ node.has_trafo = !node.has_trafo; }}
                else if (opt === "2") {{ node.color = window.currentLineColor; }}
                else if (opt === "3") {{
                    var nName = prompt("Nama GI Baru:", cleanDisplayName);
                    if (nName && nName.trim() !== "") node.name = nName.trim();
                }}
                else if (opt === "4") {{
                    node.is_gitet = true;
                    if (!node.name.toUpperCase().includes("GITET")) node.name = "GITET " + node.name;
                }}
            }}

            refreshNodeVisual(node);
            document.getElementById('draw-status-text').innerHTML = '✏️ Status <b>' + getCleanName(node.name) + '</b> berhasil diperbarui!';
        }} else if (window.currentDrawMode === 'delete') {{
            deleteNode(node);
        }}
    }}

    function highlightNode(node) {{
        node.marker.setOpacity(0.5);
    }}

    function unhighlightNode(node) {{
        node.marker.setOpacity(1.0);
    }}

    window.addNewNodeFromMap = function(lat, lon) {{
        if (window.currentDrawMode === 'add_connector') {{
            createLeafletNode(lat, lon, "", false, window.currentLineColor, true, false, false);
            document.getElementById('draw-status-text').innerHTML = '🔘 Connector Baru Ditambahkan (Warna: ' + window.currentLineColor.toUpperCase() + ').';
        }} else if (window.currentDrawMode === 'add_gitet') {{
            var nodeName = prompt("Masukkan Nama GITET Baru:", "GITET NEW " + (window.allNodes.length + 1));
            if (!nodeName || nodeName.trim() === "") return;
            var fullName = nodeName.toUpperCase().includes("GITET") ? nodeName : ("GITET " + nodeName);
            createLeafletNode(lat, lon, fullName, true, window.currentLineColor, false, false, false);
            document.getElementById('draw-status-text').innerHTML = '🟦 GITET Baru Ditambahkan: <b>' + getCleanName(fullName) + '</b>';
        }} else {{
            var nodeName = prompt("Masukkan Nama GI Baru:", "GI NEW " + (window.allNodes.length + 1));
            if (!nodeName || nodeName.trim() === "") return;
            var isGitet = nodeName.toUpperCase().includes("GITET");
            createLeafletNode(lat, lon, nodeName, isGitet, window.currentLineColor, false, false, false);
            document.getElementById('draw-status-text').innerHTML = '🟢 Node Baru Ditambahkan: <b>' + getCleanName(nodeName) + '</b>';
        }}
        window.autoSaveState();
    }};

    // ⚡ INSTANT DELETE FUNCTION
    function deleteNode(node) {{
        var index = window.allNodes.findIndex(function(n) {{ return n.id === node.id; }});
        if (index === -1) return;

        var nodeTitle = node.is_connector ? 'Connector' : ('Node ' + getCleanName(node.name));
        var map = getLeafletMap();
        if (map) {{
            if (node.marker) map.removeLayer(node.marker);
            if (node.labelMarker) map.removeLayer(node.labelMarker);
        }}

        window.drawnLines = window.drawnLines.filter(function(l) {{
            var connected = (l.p1.id === node.id || l.p2.id === node.id);
            if (connected && map && l.group) map.removeLayer(l.group);
            return !connected;
        }});

        window.allNodes.splice(index, 1);
        window.autoSaveState();
        document.getElementById('draw-status-text').innerHTML = '🗑️ TERHAPUS: <b>' + nodeTitle + '</b> telah berhasil dihapus dari peta.';
    }}

    // ── RE-RENDER GARIS SECARA DINAMIS (RAMPING & PRESISI) ──
    window.redrawLine = function(lineObj) {{
        var map = getLeafletMap();
        if (!map || !lineObj || !lineObj.group) return;

        var p1 = lineObj.p1;
        var p2 = lineObj.p2;
        var colorHex = getColorHex(lineObj.color);
        var isDashed = lineObj.type.includes('dashed');
        var isDouble = lineObj.type.includes('double');

        lineObj.group.clearLayers();

        var lineOpts = {{
            color: colorHex,
            opacity: 0.95
        }};
        if (isDashed) lineOpts.dashArray = '5, 5';

        if (!isDouble) {{
            lineOpts.weight = 2.0;
            var line = L.polyline([[p1.lat, p1.lon], [p2.lat, p2.lon]], lineOpts);
            lineObj.group.addLayer(line);
        }} else {{
            lineOpts.weight = 1.4;
            var px1 = map.latLngToContainerPoint([p1.lat, p1.lon]);
            var px2 = map.latLngToContainerPoint([p2.lat, p2.lon]);

            var dx = px2.x - px1.x;
            var dy = px2.y - px1.y;
            var len = Math.sqrt(dx*dx + dy*dy) || 1;

            var offset = 2.0;
            var nx = -dy / len * offset;
            var ny = dx / len * offset;

            var p1_a = map.containerPointToLatLng([px1.x + nx, px1.y + ny]);
            var p2_a = map.containerPointToLatLng([px2.x + nx, px2.y + ny]);
            var p1_b = map.containerPointToLatLng([px1.x - nx, px1.y - ny]);
            var p2_b = map.containerPointToLatLng([px2.x - nx, px2.y - ny]);

            var line1 = L.polyline([[p1_a.lat, p1_a.lng], [p2_a.lat, p2_a.lng]], lineOpts);
            var line2 = L.polyline([[p1_b.lat, p1_b.lng], [p2_b.lat, p2_b.lng]], lineOpts);

            lineObj.group.addLayer(line1);
            lineObj.group.addLayer(line2);
        }}
    }};

    function createLineBetweenPoints(p1, p2, type, colorName) {{
        var map = getLeafletMap();
        if (!map) return;

        var lineId = "line_" + Date.now();
        var lineGroup = L.featureGroup().addTo(map);
        var lineObj = {{ id: lineId, p1: p1, p2: p2, type: type, color: colorName, group: lineGroup }};

        window.redrawLine(lineObj);

        // ⚡ INSTANT DELETE LINE ON CLICK (SAAT MODE HAPUS AKTIF)
        lineGroup.on('click', function(e) {{
            L.DomEvent.stopPropagation(e);
            if (window.currentDrawMode === 'delete') {{
                map.removeLayer(lineGroup);
                window.drawnLines = window.drawnLines.filter(function(l) {{ return l.id !== lineId; }});
                window.autoSaveState();
                document.getElementById('draw-status-text').innerHTML = '🗑️ TERHAPUS: Garis transmisi berhasil dihapus.';
            }}
        }});

        window.drawnLines.push(lineObj);
        window.autoSaveState();
    }}

    // ── BINDING KLIK PETA & POLIGON KABUPATEN/KOTA ────────────────────
    // (dipasang dari sini, bukan lewat on_each_feature folium)
    function bindMapInteractions(map) {{
        if (!map) return;

        // Klik di area peta: tambah node / connector sesuai mode aktif
        if (!window._plnMapClickBound) {{
            window._plnMapClickBound = true;
            map.on('click', function(e) {{
                if (
                    window.currentDrawMode === 'add_node' ||
                    window.currentDrawMode === 'add_gitet' ||
                    window.currentDrawMode === 'add_connector'
                ) {{
                    window.addNewNodeFromMap(e.latlng.lat, e.latlng.lng);
                }}
            }});
        }}

        // Klik pada poligon kabupaten/kota: blok wilayah atau tambah node
        map.eachLayer(function(layer) {{
            if (!layer.feature || !layer.feature.properties) return;
            if (layer._plnClickBound) return;
            if (typeof layer.on !== 'function' || typeof layer.setStyle !== 'function') return;
            layer._plnClickBound = true;

            layer.on('click', function(e) {{
                L.DomEvent.stopPropagation(e);
                var mode = window.currentDrawMode;

                if (mode === 'add_node' || mode === 'add_gitet' || mode === 'add_connector') {{
                    window.addNewNodeFromMap(e.latlng.lat, e.latlng.lng);
                    return;
                }}
                if (mode !== 'block') return;

                var name = layer.feature.properties.NAME_2;
                var index = window.selectedFeatureNames.indexOf(name);
                if (index > -1) {{
                    window.selectedFeatureNames.splice(index, 1);
                    window.selectedFeatures = window.selectedFeatures.filter(function(f) {{
                        return !(f && f.properties && f.properties.NAME_2 === name);
                    }});
                    layer.setStyle({{
                        fillColor: '#F5F5F5',
                        color: '#BDBDBD',
                        fillOpacity: 0.9,
                        weight: 1.0
                    }});
                }} else {{
                    window.selectedFeatureNames.push(name);
                    var exists = window.selectedFeatures.some(function(f) {{
                        return f && f.properties && f.properties.NAME_2 === name;
                    }});
                    if (!exists) window.selectedFeatures.push(layer.feature);
                    layer.setStyle({{
                        fillColor: '#ADADAD',
                        color: '#757575',
                        fillOpacity: 0.95,
                        weight: 1.8
                    }});
                }}
                window.updateDownloadPanel();
                window.autoSaveState();
            }});
        }});
    }}

    // ⚡ MAP READY WAITER & INITIALIZER DENGAN AUTO-BYPASS CACHE KOSONG
    function initTopologyDataWhenMapReady() {{
        var map = getLeafletMap();
        if (!map) return;

        if (!window._topology_events_bound) {{
            window._topology_events_bound = true;
            map.on('zoomend', function() {{
                window.drawnLines.forEach(function(l) {{
                    window.redrawLine(l);
                }});
            }});
        }}

        // Pasang handler klik peta + poligon (aman dipanggil berulang)
        bindMapInteractions(map);
        setTimeout(function() {{ bindMapInteractions(map); }}, 1200);

        var loadedFromStorage = false;
        var savedStateStr = localStorage.getItem('pln_map_topology_state');
        if (savedStateStr) {{
            try {{
                var savedState = JSON.parse(savedStateStr);
                if (savedState && savedState.nodes && savedState.nodes.length > 0) {{
                    window.loadState(savedState);
                    if (window.allNodes.length > 0) {{
                        loadedFromStorage = true;
                    }}
                }}
            }} catch(e) {{
                console.error("PLN Map Error loading LocalStorage state:", e);
            }}
        }}

        // Jika tidak ada data tersimpan di LocalStorage (atau cache 0 nodes), muat data Excel
        if (!loadedFromStorage) {{
            var initialGIs = {gi_json_data};
            initialGIs.forEach(function(gi) {{
                createLeafletNode(gi.lat, gi.lon, gi.name, gi.is_gitet, 'red', false, false, false);
            }});

            if (initialGIs.length > 0 && map) {{
                var lats = initialGIs.map(function(g){{ return g.lat; }});
                var lons = initialGIs.map(function(g){{ return g.lon; }});
                var minLat = Math.min.apply(null, lats), maxLat = Math.max.apply(null, lats);
                var minLon = Math.min.apply(null, lons), maxLon = Math.max.apply(null, lons);
                map.fitBounds([[minLat, minLon], [maxLat, maxLon]], {{ padding: [30, 30] }});
            }}
        }}

        console.log("📍 Nodes:", window.allNodes.length);
        console.log("🔗 Lines:", window.drawnLines.length);
        document.getElementById('draw-status-text').innerHTML = '✅ Data Berhasil Dimuat: <b>' + window.allNodes.length + ' GI Nodes</b>.';
    }}

    // ⚡ PROPER STANDALONE WAIT FOR LEAFLET MAP READY ENGINE
    function waitForPLNMap() {{
        var map = getLeafletMap();
        if (
            map &&
            typeof map.addLayer === "function" &&
            typeof map.getCenter === "function"
        ) {{
            console.log("🗺️ PLN Map:", window.__PLN_MAP__ || map);
            console.log("⚡ Leaflet:", typeof L);
            console.log("✅ PLN Leaflet Map Ready (" + MAP_NAME + ")");
            initTopologyDataWhenMapReady();
        }} else {{
            setTimeout(waitForPLNMap, 100);
        }}
    }}

    waitForPLNMap();

    window.undoLastLine = function() {{
        var map = getLeafletMap();
        if (window.drawnLines.length > 0 && map) {{
            var last = window.drawnLines.pop();
            map.removeLayer(last.group);
            window.autoSaveState();
        }}
    }};

    window.clearAllLines = function() {{
        var map = getLeafletMap();
        if (!map) return;
        window.drawnLines.forEach(function(l) {{ map.removeLayer(l.group); }});
        window.drawnLines = [];
        window.autoSaveState();
    }};

    // Slider Pan Navigation
    var lastPanX = 0, lastPanY = 0;
    window.onPanSliderChange = function() {{
        var valX = parseFloat(document.getElementById('slider-pan-x').value);
        var valY = parseFloat(document.getElementById('slider-pan-y').value);
        var map = getLeafletMap();
        if (map) map.panBy([valX - lastPanX, -(valY - lastPanY)], {{animate: false}});
        lastPanX = valX; lastPanY = valY;
    }};

    // ============================================================
    // SYNC POLYGON TERPILIH DARI LAYER GEOJSON
    // Dipakai hanya saat diperlukan, BUKAN setiap kali download.
    // ============================================================
    function syncSelectedFeaturesFromMap(forceSync) {{
        var map = getLeafletMap();
        if (!map) return false;

        if (
            !forceSync &&
            window.selectedFeatures &&
            window.selectedFeatureNames &&
            window.selectedFeatures.length === window.selectedFeatureNames.length
        ) {{
            return true;
        }}

        var selectedMap = {{}};
        window.selectedFeatureNames.forEach(function(name) {{
            selectedMap[String(name).trim()] = true;
        }});

        var features = [];
        map.eachLayer(function(layer) {{
            try {{
                if (
                    layer.feature &&
                    layer.feature.properties &&
                    layer.feature.geometry
                ) {{
                    var name = layer.feature.properties.NAME_2;
                    if (name && selectedMap[String(name).trim()]) {{
                        features.push(layer.feature);
                    }}
                }}
            }} catch (e) {{}}
        }});

        window.selectedFeatures = features;
        return true;
    }}

    // ── SCALER EXPORT SVG & PNG DENGAN KOREKSI ASPEK RASIO GEOGRAFIS ──
    function getBoundsAndScaler(width, height, padding) {{
        var lons = [], lats = [];
        
        window.selectedFeatures.forEach(function(feature) {{
            var coords = (feature.geometry.type === 'Polygon') ? feature.geometry.coordinates[0] : feature.geometry.coordinates.flatMap(function(p) {{ return p[0]; }});
            coords.forEach(function(p) {{ lons.push(p[0]); lats.push(p[1]); }});
        }});
        
        window.allNodes.forEach(function(n) {{ lons.push(n.lon); lats.push(n.lat); }});
        window.drawnLines.forEach(function(l) {{ lons.push(l.p1.lon, l.p2.lon); lats.push(l.p1.lat, l.p2.lat); }});
        
        var minLon = Math.min.apply(null, lons) || 105;
        var maxLon = Math.max.apply(null, lons) || 114;
        var minLat = Math.min.apply(null, lats) || -8.5;
        var maxLat = Math.max.apply(null, lats) || -6.0;
        
        var midLat = (minLat + maxLat) / 2;
        var cosLat = Math.cos(midLat * Math.PI / 180.0);
        
        // Jarak koordinat yang dikoreksi aspek rasio equirectangular
        var spanX = (maxLon - minLon) * cosLat;
        var spanY = (maxLat - minLat);
        
        if (spanX <= 0) spanX = 1;
        if (spanY <= 0) spanY = 1;
        
        var availW = width - 2 * padding;
        var availH = height - 2 * padding;
        
        // Uniform scaling factor agar tidak terdistorsi/tertarik vertikal
        var scale = Math.min(availW / spanX, availH / spanY);
        
        var offsetX = padding + (availW - spanX * scale) / 2;
        var offsetY = padding + (availH - spanY * scale) / 2;
        
        return {{
            scaleX: function(lon) {{ return offsetX + (lon - minLon) * cosLat * scale; }},
            scaleY: function(lat) {{ return offsetY + (maxLat - lat) * scale; }},
            selectedGIs: window.allNodes
        }};
    }}

    // ── EXPORT SVG OPTIMAL UNTUK VISIO (RAMPING, ANTI-BERTUMPUKAN) ──
    window.downloadBlockedSVG = function() {{
        if (
            window.selectedFeatureNames.length > 0 &&
            window.selectedFeatures.length !== window.selectedFeatureNames.length
        ) {{
            syncSelectedFeaturesFromMap(true);
        }}

        // Baca preferensi export dari UI
        var sizePresetElem = document.getElementById('export-size-preset');
        var sizePreset = sizePresetElem ? sizePresetElem.value : 'slim';
        var includeLabelsElem = document.getElementById('export-include-labels');
        var includeLabels = includeLabelsElem ? includeLabelsElem.checked : true;
        var whiteHaloElem = document.getElementById('export-white-halo');
        var whiteHalo = whiteHaloElem ? whiteHaloElem.checked : true;

        // Dimensi canvas besar dengan resolusi tajam
        var width = 2400, height = 1500, padding = 70;
        var scaler = getBoundsAndScaler(width, height, padding);
        var scaleX = scaler.scaleX, scaleY = scaler.scaleY, selectedGIs = scaler.selectedGIs;

        // Parameter ukuran berbasis preset
        var p = {{
            lineSingle: 0.95,
            lineDouble: 0.75,
            doubleOffset: 1.2,
            gitetW: 6.5,
            gitetH: 5.2,
            gitetNyatuR: 1.5,
            giR: 1.75,
            connR: 1.0,
            trafoR: 0.75,
            trafoStroke: 0.35,
            polyBorder: 0.5,
            fontSize: "3.5pt",
            textOffsetX: 3.8,
            textOffsetY: 1.2
        }};

        if (sizePreset === 'ultra') {{
            p = {{
                lineSingle: 0.75,
                lineDouble: 0.6,
                doubleOffset: 0.9,
                gitetW: 5.0,
                gitetH: 4.0,
                gitetNyatuR: 1.2,
                giR: 1.35,
                connR: 0.8,
                trafoR: 0.6,
                trafoStroke: 0.3,
                polyBorder: 0.4,
                fontSize: "2.8pt",
                textOffsetX: 3.0,
                textOffsetY: 1.0
            }};
        }} else if (sizePreset === 'standard') {{
            p = {{
                lineSingle: 1.4,
                lineDouble: 1.1,
                doubleOffset: 1.8,
                gitetW: 9.0,
                gitetH: 7.2,
                gitetNyatuR: 2.2,
                giR: 2.4,
                connR: 1.5,
                trafoR: 1.0,
                trafoStroke: 0.45,
                polyBorder: 0.8,
                fontSize: "4.5pt",
                textOffsetX: 5.0,
                textOffsetY: 1.5
            }};
        }}
        
        var svgContent = '<?xml version="1.0" encoding="utf-8" standalone="no"?>\\n';
        svgContent += '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="' + width + '" height="' + height + '" viewBox="0 0 ' + width + ' ' + height + '">';
        svgContent += '<defs><style type="text/css">.visio-label {{ font-family: "Segoe UI", Arial, sans-serif; font-weight: bold; }}</style></defs>';
        
        // Background putih bersih
        svgContent += '<g id="visio-background-layer"><rect width="' + width + '" height="' + height + '" fill="white"/></g>';
        
        // ── 1. LAYER WILAYAH POLIGON KABUPATEN/KOTA (HALUS & RAPI) ──
        svgContent += '<g id="visio-polygon-group" title="Batas Wilayah">';
        window.selectedFeatures.forEach(function(feature, fIdx) {{
            var drawPoly = function(ring) {{
                var pts = ring.map(function(pt) {{ return scaleX(pt[0]).toFixed(2) + ',' + scaleY(pt[1]).toFixed(2); }}).join(" ");
                svgContent += '<polygon points="' + pts + '" fill="#ADADAD" stroke="#8D8D8D" stroke-width="' + p.polyBorder + '" fill-opacity="0.95"/>';
            }};
            if (feature.geometry.type === 'Polygon') drawPoly(feature.geometry.coordinates[0]);
            else feature.geometry.coordinates.forEach(function(part) {{ drawPoly(part[0]); }});
        }});
        svgContent += '</g>';

        // ── 2. LAYER GARIS TRANSMISI (CONNECTORS VISIO) ───────────
        svgContent += '<g id="visio-connectors-group" title="Jalur Transmisi" stroke-linecap="round" stroke-linejoin="round">';
        window.drawnLines.forEach(function(l, idx) {{
            var x1 = scaleX(l.p1.lon), y1 = scaleY(l.p1.lat);
            var x2 = scaleX(l.p2.lon), y2 = scaleY(l.p2.lat);
            var cHex = getColorHex(l.color);
            var dashAttr = l.type.includes('dashed') ? ' stroke-dasharray="4,4"' : '';
            var isDouble = l.type.includes('double');

            if (!isDouble) {{
                svgContent += '<line id="line_' + (l.id || idx) + '" x1="' + x1.toFixed(2) + '" y1="' + y1.toFixed(2) + '" x2="' + x2.toFixed(2) + '" y2="' + y2.toFixed(2) + '" stroke="' + cHex + '" stroke-width="' + p.lineSingle + '"' + dashAttr + '/>';
            }} else {{
                var dx = x2 - x1, dy = y2 - y1;
                var len = Math.sqrt(dx*dx + dy*dy) || 1;
                var nx = -dy / len * p.doubleOffset, ny = dx / len * p.doubleOffset;
                svgContent += '<line id="line_' + (l.id || idx) + '_a" x1="' + (x1+nx).toFixed(2) + '" y1="' + (y1+ny).toFixed(2) + '" x2="' + (x2+nx).toFixed(2) + '" y2="' + (y2+ny).toFixed(2) + '" stroke="' + cHex + '" stroke-width="' + p.lineDouble + '"' + dashAttr + '/>';
                svgContent += '<line id="line_' + (l.id || idx) + '_b" x1="' + (x1-nx).toFixed(2) + '" y1="' + (y1-ny).toFixed(2) + '" x2="' + (x2-nx).toFixed(2) + '" y2="' + (y2-ny).toFixed(2) + '" stroke="' + cHex + '" stroke-width="' + p.lineDouble + '"' + dashAttr + '/>';
            }}
        }});
        svgContent += '</g>';
        
        // ── 3. LAYER NODE GI & GITET (SHAPES VISIO PRESISI) ────────
        svgContent += '<g id="visio-nodes-group" title="Gardu Induk">';
        
        // Pre-compute node screen positions
        var renderedNodePositions = [];

        selectedGIs.forEach(function(gi, idx) {{
            var cx = scaleX(gi.lon), cy = scaleY(gi.lat);
            var cHex = getColorHex(gi.color);
            var cleanName = getCleanName(gi.name);
            var nodeId = 'node_' + (gi.id || idx);

            renderedNodePositions.push({{ cx: cx, cy: cy, name: cleanName, is_connector: gi.is_connector }});

            svgContent += '<g id="' + nodeId + '" class="visio-shape-node">';
            if (gi.is_gitet) {{
                // GITET KOTAK RAMPING
                var halfW = p.gitetW / 2;
                var halfH = p.gitetH / 2;
                svgContent += '<rect x="' + (cx - halfW).toFixed(2) + '" y="' + (cy - halfH).toFixed(2) + '" width="' + p.gitetW + '" height="' + p.gitetH + '" rx="0.6" fill="#0D47A1"/>';
                if (gi.has_gi_nyatu) {{
                    svgContent += '<circle cx="' + cx.toFixed(2) + '" cy="' + cy.toFixed(2) + '" r="' + p.gitetNyatuR + '" fill="#D32F2F"/>';
                }}
                if (gi.has_trafo) {{
                    var trOffset = p.trafoR * 0.9;
                    svgContent += '<circle cx="' + cx.toFixed(2) + '" cy="' + (cy - trOffset).toFixed(2) + '" r="' + p.trafoR + '" fill="none" stroke="#000000" stroke-width="' + p.trafoStroke + '"/>';
                    svgContent += '<circle cx="' + cx.toFixed(2) + '" cy="' + (cy + trOffset).toFixed(2) + '" r="' + p.trafoR + '" fill="none" stroke="#000000" stroke-width="' + p.trafoStroke + '"/>';
                }}
            }} else if (gi.is_connector) {{
                // CONNECTOR TITIK CABANG HALUS
                svgContent += '<circle cx="' + cx.toFixed(2) + '" cy="' + cy.toFixed(2) + '" r="' + p.connR + '" fill="' + cHex + '"/>';
            }} else {{
                // GI LINGKARAN RAMPING
                svgContent += '<circle cx="' + cx.toFixed(2) + '" cy="' + cy.toFixed(2) + '" r="' + p.giR + '" fill="' + cHex + '"/>';
                if (gi.has_trafo) {{
                    var trOffset = p.trafoR * 0.85;
                    svgContent += '<circle cx="' + cx.toFixed(2) + '" cy="' + (cy - trOffset).toFixed(2) + '" r="' + p.trafoR + '" fill="none" stroke="#000000" stroke-width="' + p.trafoStroke + '"/>';
                    svgContent += '<circle cx="' + cx.toFixed(2) + '" cy="' + (cy + trOffset).toFixed(2) + '" r="' + p.trafoR + '" fill="none" stroke="#000000" stroke-width="' + p.trafoStroke + '"/>';
                }}
            }}
            svgContent += '</g>';
        }});
        svgContent += '</g>';
        
        // ── 4. LAYER LABEL NAMA GI (DENGAN SMART PLACEMENT & WHITE HALO) ──
        if (includeLabels) {{
            svgContent += '<g id="visio-labels-group" title="Label Nama GI">';
            renderedNodePositions.forEach(function(np, nIdx) {{
                if (np.is_connector || !np.name) return;

                var cx = np.cx, cy = np.cy;
                
                // Cek tabrakan cerdas dengan node di sebelah kanan
                var hasNodeOnRight = false;
                for (var j = 0; j < renderedNodePositions.length; j++) {{
                    if (j === nIdx) continue;
                    var other = renderedNodePositions[j];
                    var dX = other.cx - cx;
                    var dY = Math.abs(other.cy - cy);
                    if (dX > 0 && dX < 35 && dY < 8) {{
                        hasNodeOnRight = true;
                        break;
                    }}
                }}

                var tx, ty, anchor = 'start';
                if (hasNodeOnRight) {{
                    // Posisikan label di atas atau di bawah agar tidak menabrak node tetangga
                    tx = cx;
                    ty = cy - 3.2;
                    anchor = 'middle';
                }} else {{
                    tx = cx + p.textOffsetX;
                    ty = cy + p.textOffsetY;
                    anchor = 'start';
                }}

                var haloStyle = whiteHalo ? ' stroke="white" stroke-width="1.4" stroke-linejoin="round" paint-order="stroke fill"' : '';

                svgContent += '<text class="visio-label" x="' + tx.toFixed(2) + '" y="' + ty.toFixed(2) + '" text-anchor="' + anchor + '" font-size="' + p.fontSize + '" fill="#000000"' + haloStyle + '>' + np.name + '</text>';
            }});
            svgContent += '</g>';
        }}
        
        svgContent += '</svg>';

        var blob = new Blob(
            [svgContent],
            {{type: "image/svg+xml;charset=utf-8"}}
        );

        var url = URL.createObjectURL(blob);
        var a = document.createElement("a");
        a.style.display = "none";
        a.href = url;
        a.download = "Peta_Topologi_PLN_Visio.svg";

        document.body.appendChild(a);
        a.click();

        setTimeout(function() {{
            document.body.removeChild(a);
            URL.revokeObjectURL(url);
        }}, 1000);
        
        document.getElementById('draw-status-text').innerHTML = '✅ SVG Rapi untuk Visio Berhasil Didownload! (' + selectedGIs.length + ' Nodes)';
    }};

    // ── EXPORT PNG RESOLUSI TINGGI YANG SERAGAM DENGAN SVG ───────────
    window.downloadBlockedPNG = function() {{
        if (
            window.selectedFeatureNames.length > 0 &&
            window.selectedFeatures.length !== window.selectedFeatureNames.length
        ) {{
            syncSelectedFeaturesFromMap(true);
        }}

        var width = 3600, height = 2250, padding = 100;
        var scaler = getBoundsAndScaler(width, height, padding);
        var scaleX = scaler.scaleX, scaleY = scaler.scaleY, selectedGIs = scaler.selectedGIs;
        
        var canvas = document.createElement("canvas");
        canvas.width = width; canvas.height = height;
        var ctx = canvas.getContext("2d");
        
        ctx.fillStyle = "white"; ctx.fillRect(0, 0, width, height);
        
        // Poligon Wilayah
        window.selectedFeatures.forEach(function(feature) {{
            var drawPoly = function(ring) {{
                ctx.beginPath();
                ctx.moveTo(scaleX(ring[0][0]), scaleY(ring[0][1]));
                for (var i = 1; i < ring.length; i++) ctx.lineTo(scaleX(ring[i][0]), scaleY(ring[i][1]));
                ctx.closePath(); ctx.fillStyle = "#ADADAD"; ctx.fill();
                ctx.strokeStyle = "#8D8D8D"; ctx.lineWidth = 1.2; ctx.stroke();
            }};
            if (feature.geometry.type === 'Polygon') drawPoly(feature.geometry.coordinates[0]);
            else feature.geometry.coordinates.forEach(function(p) {{ drawPoly(p[0]); }});
        }});

        // Garis Transmisi
        window.drawnLines.forEach(function(l) {{
            var x1 = scaleX(l.p1.lon), y1 = scaleY(l.p1.lat);
            var x2 = scaleX(l.p2.lon), y2 = scaleY(l.p2.lat);
            var cHex = getColorHex(l.color);
            var isDashed = l.type.includes('dashed');
            var isDouble = l.type.includes('double');

            if (isDashed) ctx.setLineDash([8, 8]);
            else ctx.setLineDash([]);

            if (!isDouble) {{
                ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2);
                ctx.strokeStyle = cHex; ctx.lineWidth = 2.2; ctx.stroke();
            }} else {{
                var dx = x2 - x1, dy = y2 - y1;
                var len = Math.sqrt(dx*dx + dy*dy) || 1;
                var nx = -dy / len * 2.8, ny = dx / len * 2.8;
                ctx.beginPath(); ctx.moveTo(x1+nx, y1+ny); ctx.lineTo(x2+nx, y2+ny);
                ctx.strokeStyle = cHex; ctx.lineWidth = 1.8; ctx.stroke();
                ctx.beginPath(); ctx.moveTo(x1-nx, y1-ny); ctx.lineTo(x2-nx, y2-ny);
                ctx.strokeStyle = cHex; ctx.lineWidth = 1.8; ctx.stroke();
            }}
            ctx.setLineDash([]);
        }});
        
        // Node GI & GITET
        selectedGIs.forEach(function(gi) {{
            var cx = scaleX(gi.lon), cy = scaleY(gi.lat);
            var cHex = getColorHex(gi.color);

            if (gi.is_gitet) {{
                ctx.fillStyle = "#0D47A1"; ctx.fillRect(cx - 5.5, cy - 4.5, 11, 9);
                if (gi.has_gi_nyatu) {{
                    ctx.beginPath(); ctx.arc(cx, cy, 2.8, 0, 2*Math.PI); ctx.fillStyle = "#D32F2F"; ctx.fill();
                }}
                if (gi.has_trafo) {{
                    ctx.beginPath(); ctx.arc(cx, cy-1.4, 1.4, 0, 2*Math.PI); ctx.strokeStyle = "#000000"; ctx.lineWidth = 0.8; ctx.stroke();
                    ctx.beginPath(); ctx.arc(cx, cy+1.4, 1.4, 0, 2*Math.PI); ctx.strokeStyle = "#000000"; ctx.lineWidth = 0.8; ctx.stroke();
                }}
            }} else if (gi.is_connector) {{
                ctx.beginPath(); ctx.arc(cx, cy, 2.0, 0, 2 * Math.PI);
                ctx.fillStyle = cHex; ctx.fill();
            }} else {{
                ctx.beginPath(); ctx.arc(cx, cy, 2.8, 0, 2 * Math.PI);
                ctx.fillStyle = cHex; ctx.fill();
                if (gi.has_trafo) {{
                    ctx.beginPath(); ctx.arc(cx, cy-1.3, 1.3, 0, 2*Math.PI); ctx.strokeStyle = "#000000"; ctx.lineWidth = 0.7; ctx.stroke();
                    ctx.beginPath(); ctx.arc(cx, cy+1.3, 1.3, 0, 2*Math.PI); ctx.strokeStyle = "#000000"; ctx.lineWidth = 0.7; ctx.stroke();
                }}
            }}
            
            var cleanName = getCleanName(gi.name);
            if (!gi.is_connector && cleanName) {{
                ctx.font = "bold 9px 'Segoe UI', Arial, sans-serif";
                ctx.strokeStyle = "white";
                ctx.lineWidth = 3;
                ctx.strokeText(cleanName, cx + 8, cy + 3);
                ctx.fillStyle = "#000000";
                ctx.fillText(cleanName, cx + 8, cy + 3);
            }}
        }});
        
        canvas.toBlob(function(blob) {{
            if (!blob) {{
                alert("❌ Gagal membuat file PNG.");
                return;
            }}

            var url = URL.createObjectURL(blob);
            var a = document.createElement("a");
            a.style.display = "none";
            a.href = url;
            a.download = "Peta_Topologi_PLN_HD.png";

            document.body.appendChild(a);
            a.click();

            setTimeout(function() {{
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
            }}, 1000);
        }}, "image/png");
    }}
    </script>
    """
    m.get_root().html.add_child(folium.Element(download_control_html))

    return m


# ══════════════════════════════════════════════════════════════════════
#  HELPER MEMUAT DATA (dipakai oleh script CLI maupun notebook)
# ══════════════════════════════════════════════════════════════════════
def resolve_data_path(filename, explicit=None, search_dirs=None) -> Path:
    """Cari file data di beberapa lokasi umum dan kembalikan path absolutnya.

    Urutan pencarian: path eksplisit -> search_dirs -> data/ -> root project
    -> folder kerja (cwd) -> cwd/data. Ini membuat notebook & script tetap
    jalan walau dijalankan dari folder yang berbeda.
    """
    filename = Path(filename)
    candidates = []
    if explicit is not None:
        candidates.append(Path(explicit))
    if filename.is_absolute():
        candidates.append(filename)
    else:
        for directory in search_dirs or []:
            candidates.append(Path(directory) / filename)
        candidates.extend(
            [
                DATA_DIR / filename,
                PROJECT_ROOT / filename,
                Path.cwd() / filename,
                Path.cwd() / "data" / filename,
            ]
        )

    checked = []
    for candidate in candidates:
        key = str(candidate).lower()
        if key in checked:
            continue
        checked.append(key)
        try:
            if candidate.is_file() and candidate.stat().st_size > 0:
                return candidate.resolve()
        except OSError:
            continue

    raise FileNotFoundError(
        f"File '{filename}' tidak ditemukan.\n"
        f"Folder yang dicek:\n"
        + "\n".join(f"  - {c}" for c in candidates)
        + f"\n\nLetakkan file tersebut di folder: {DATA_DIR}"
    )


def _find_column(df: pd.DataFrame, candidates, kind: str):
    """Ambil nama kolom pertama yang cocok (tidak peduli huruf besar/kecil)."""
    lookup = {}
    for column in df.columns:
        lookup.setdefault(str(column).strip().lower(), column)
    for candidate in candidates:
        key = candidate.strip().lower()
        if key in lookup:
            return lookup[key]
    raise ValueError(
        f"Kolom {kind} tidak ditemukan pada file Excel.\n"
        f"Kolom yang tersedia : {list(df.columns)}\n"
        f"Kolom yang diterima : {list(candidates)}\n"
        f"Contoh header yang benar: GI | Latitude | Longitude"
    )


def load_gi_dataframe(path) -> pd.DataFrame:
    """Baca file Excel koordinat GI/GITET dan normalisasi nama kolomnya.

    Kolom nama boleh 'GI' atau 'Nama', koordinat boleh 'Latitude'/'Longitude'
    atau varian lain (lihat NAME_COLUMNS / LAT_COLUMNS / LON_COLUMNS).
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"File Excel tidak ditemukan: {path}")

    df = pd.read_excel(path)
    if df.empty:
        raise ValueError(f"File Excel kosong: {path}")
    total_rows = len(df)

    name_col = _find_column(df, NAME_COLUMNS, "nama GI")
    lat_col = _find_column(df, LAT_COLUMNS, "latitude")
    lon_col = _find_column(df, LON_COLUMNS, "longitude")

    df = df.rename(columns={name_col: "GI", lat_col: "Latitude", lon_col: "Longitude"})
    df["Latitude"] = pd.to_numeric(df["Latitude"], errors="coerce")
    df["Longitude"] = pd.to_numeric(df["Longitude"], errors="coerce")
    df = df.dropna(subset=["GI", "Latitude", "Longitude"]).copy()
    df["GI"] = df["GI"].astype(str).str.strip()
    df = df[~df["GI"].str.lower().isin({"", "nan", "none", "nat"})]

    valid = (
        df["Latitude"].between(-90, 90)
        & df["Longitude"].between(-180, 180)
        & ~((df["Latitude"] == 0) & (df["Longitude"] == 0))
    )
    df = df[valid].drop_duplicates(subset=["GI", "Latitude", "Longitude"])
    df = df.reset_index(drop=True)
    if df.empty:
        raise ValueError(
            f"Tidak ada baris valid pada '{path.name}'. "
            "Periksa kolom Latitude/Longitude (harus angka)."
        )

    print(f"[OK] Data GI dimuat: {len(df)} titik dari '{path.name}'")
    dropped = total_rows - len(df)
    if dropped:
        print(f"     {dropped} baris dilewati (kosong/duplikat/koordinat tidak valid).")
    return df


def load_gi_geodataframe(path) -> gpd.GeoDataFrame:
    """Baca Excel lalu ubah menjadi GeoDataFrame titik (EPSG:4326)."""
    df = load_gi_dataframe(path)
    return gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df["Longitude"], df["Latitude"]),
        crs="EPSG:4326",
    )


def is_gpkg_valid(path) -> bool:
    """Cek apakah file GeoPackage (SQLite) valid dan tidak corrupt."""
    try:
        connection = sqlite3.connect(str(path))
        try:
            result = connection.execute("PRAGMA integrity_check").fetchone()[0]
        finally:
            connection.close()
        return result == "ok"
    except Exception:  # noqa: BLE001 - file rusak/bukan sqlite
        return False


def load_regencies(gpkg_path, provinces=None, layer=None) -> gpd.GeoDataFrame:
    """Baca batas kabupaten/kota (GADM level 2) untuk provinsi terpilih."""
    provinces = list(provinces or PROVINCES)
    gpkg_path = Path(gpkg_path)

    if not gpkg_path.is_file():
        raise FileNotFoundError(
            f"File '{gpkg_path}' tidak ditemukan.\n"
            f"Unduh dari: https://geodata.ucdavis.edu/gadm/gadm4.1/gpkg/gadm41_IDN.gpkg\n"
            f"lalu simpan ke folder: {DATA_DIR}"
        )

    size_mb = gpkg_path.stat().st_size / 1024 / 1024
    if not is_gpkg_valid(gpkg_path):
        raise RuntimeError(
            f"File '{gpkg_path}' CORRUPT (gagal integrity check).\n"
            "Hapus file tersebut lalu unduh ulang."
        )
    print(f"[OK] File batas wilayah: {gpkg_path.name} ({size_mb:.1f} MB)")

    available = gpd.list_layers(gpkg_path)["name"].tolist()
    if layer is None:
        level2 = [n for n in available if str(n).lower().endswith("2")]
        level2 = level2 or [n for n in available if "2" in str(n)]
        if not level2:
            raise RuntimeError(
                f"Layer level 2 (kabupaten/kota) tidak ditemukan. Layer tersedia: {available}"
            )
        layer = level2[0]

    gdf = gpd.read_file(gpkg_path, layer=layer)
    if "NAME_1" not in gdf.columns:
        raise ValueError(
            f"Layer '{layer}' tidak punya kolom NAME_1 (nama provinsi). "
            f"Kolom tersedia: {list(gdf.columns)}"
        )

    all_provinces = sorted(gdf["NAME_1"].dropna().unique())
    gdf = gdf[gdf["NAME_1"].isin(provinces)].copy()
    if gdf.empty:
        raise ValueError(
            f"Tidak ada kabupaten/kota untuk provinsi {provinces} pada layer '{layer}'.\n"
            f"Provinsi yang tersedia: {all_provinces}"
        )

    print(f"[OK] Batas wilayah dimuat: {len(gdf)} kabupaten/kota dari layer '{layer}'")
    print(f"     Provinsi: {', '.join(sorted(gdf['NAME_1'].unique()))}")
    return gdf


def render_map(
    excel_path=None,
    gpkg_path=None,
    output_html=None,
    provinces=None,
    center=None,
    zoom=None,
    save=True,
):
    """Muat data -> bangun peta -> simpan HTML. Kembalikan (map, gdf_gi, output)."""
    excel_file = resolve_data_path(excel_path or DEFAULT_EXCEL_NAME)
    gpkg_file = resolve_data_path(gpkg_path or DEFAULT_GPKG_NAME)

    gdf_gi = load_gi_geodataframe(excel_file)
    gdf_kab = load_regencies(gpkg_file, provinces=provinces)

    map_object = create_interactive_map(
        gdf_kab,
        gdf_gi,
        center=center if center is not None else MAP_CENTER,
        zoom=zoom if zoom is not None else ZOOM_START,
    )

    output_path = None
    if save:
        output_path = (
            Path(output_html) if output_html else OUTPUT_DIR / DEFAULT_OUTPUT_NAME
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        map_object.save(str(output_path))
        size_mb = output_path.stat().st_size / 1024 / 1024
        print(f"[OK] Peta interaktif disimpan: {output_path} ({size_mb:.1f} MB)")

    return map_object, gdf_gi, output_path


if __name__ == "__main__":
    render_map()