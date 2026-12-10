import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CREATE_MAP_PATH = Path(__file__).resolve().parent / "create_map.py"
NOTEBOOK_PATH = ROOT_DIR / "mapsubsistem.ipynb"

# Read src/create_map.py content
with open(CREATE_MAP_PATH, "r", encoding="utf-8") as f:
    py_content = f.read()

# Read mapsubsistem.ipynb
with open(NOTEBOOK_PATH, "r", encoding="utf-8") as f:
    nb = json.load(f)

# Find cell containing def create_interactive_map
target_cell_idx = None
for idx, cell in enumerate(nb["cells"]):
    if cell["cell_type"] == "code" and "def create_interactive_map" in "".join(cell["source"]):
        target_cell_idx = idx
        break

if target_cell_idx is not None:
    map_code = py_content.split('if __name__ == "__main__":')[0].strip()
    map_code += '\n\n# -- Render & Simpan Peta Interaktif --\nos.makedirs("output", exist_ok=True)\nm = create_interactive_map(gdf_kab, gdf_gi)\nm.save("output/GI_Map_Interactive.html")\nprint("Peta interaktif berhasil disimpan -> output/GI_Map_Interactive.html")\nm\n'
    
    # Split into lines ending with \n
    lines = [l + "\n" for l in map_code.split("\n")]
    if lines and lines[-1] == "\n":
        lines.pop()
    nb["cells"][target_cell_idx]["source"] = lines
    
    with open(NOTEBOOK_PATH, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1)
    print(f"Successfully updated mapsubsistem.ipynb cell {target_cell_idx}")
else:
    print("Could not find target cell in notebook!")
