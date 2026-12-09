# AI Hardware Architecture & PCB Synthesis Platform (v3.1)

**CUHK MAEG5735 — Applied Computational Intelligence Course Project**

An end-to-end, pure-Python computational intelligence platform that transforms plain-text hardware specifications into multi-objective BOM candidates, thermal/reliability predictions, IEC 81346 schematics with externalized standards-backed ERC checks, and overlap-free 2D PCB floorplans in ~0.15 s on a standard CPU.

## Key Features
- **Pure-NumPy MLP Surrogate (`core/nn_surrogate.py`)**: `8 → 32 → 16 → 2` topology trained on 1,800 physics-grounded samples (`Val MSE = 0.00045` in `127.6 ms`, microsecond inference).
- **Multi-Objective GA (`core/ga_selector.py`)**: Searches a 3,000-part industrial catalog (`24 categories × 63 vendors × 5 grades`) with 6 engineering penalties and 35% Jaccard diversity filtering.
- **Simulated Annealing 2D PCB Floorplanner (`core/sa_layout.py`)**: Adaptive IPC-7351B board sizing and multi-term energy optimization (`0.0 mm²` overlap across all 6 industry presets).
- **Externalized Standards & Enterprise Knowledge Base (`data/standards_kb.json`, `core/knowledge_base.py`, `data/knowledge/`)**:
  - Decouples all international ERC rules, IPC/vendor PCB layout rules, and enterprise DFM/BOM policies from Python code into an editable, version-controlled JSON rulebook (`data/standards_kb.json`).
  - Bundles **21 official engineering standard & application-note PDFs** (BS EN IEC 60664-1:2020+A1:2025, BS EN IEC 61000-4-2:2025, BS EN 61082-1:2015, IPC Assembly Checklist, TI SLVA773/SLYT614/SPRAAR7J/SLVA680A/SLLA270/SLLA479/SLLA272D/SNLA387, ADI MT-031/MT-101/AN-1142, ST AN1709/AN2586/AN4879, Espressif ESP32 HW v1.9, KiCad Guide) directly inside `data/knowledge/`.
  - Supports **100% local, zero-API execution** and live JSON upload in the UI for custom enterprise rules.
- **Automated Schematics & ERC (`core/schematic_gen.py`)**: IEC 81346 RefDes, externalized ERC engine, 3 lossless SVGs (Block Schematic, Power Tree, Clock/Reset Tree), and IPC-2152 layout guidelines.
- **Zero Paid APIs & Zero GPU Dependency**: Runs natively on Python 3.11 + `streamlit`, `numpy`, `pandas`, `plotly` (`seed=5735`).

## Quick Start (Local)

```bash
# macOS / Linux
chmod +x run.sh
bash run.sh
```

Or manually on any platform:

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py --server.port 8501
```

## Project Structure
- `app.py` — Streamlit UI, 45° chamfered PCB renderer, live `bom_overrides`, `inspect.getsource()` parameter lab, and interactive External Standards Knowledge Base viewer
- `core/knowledge_base.py` — Local zero-API knowledge base loader, ERC & PCB layout rule engine, and custom enterprise JSON merger
- `core/llm_parser.py` — Deterministic offline regex requirement parser
- `core/i18n.py` — Trilingual UI (`English`, `简体中文`, `繁體中文`), 4×6 shelf matrix, and 5 `PRESET_PROFILES`
- `core/nn_surrogate.py` — Pure-NumPy MLP thermal & FIT failure surrogate
- `core/ga_selector.py` — Multi-objective Genetic Algorithm BOM optimizer
- `core/sa_layout.py` — Simulated Annealing 2D PCB floorplanner & externalized IPC-2152 guidelines
- `core/schematic_gen.py` — IEC 81346 RefDes, externalized ERC engine, and 3 lossless SVG generators
- `data/standards_kb.json` — Externalized international standards & enterprise custom rulebook
- `data/knowledge/` — 21 official IEC, IPC, TI, ADI, ST, Espressif, and KiCad reference PDFs
- `data/components_3000.csv` — 3,000-part industrial component catalog (`seed=5735`)
