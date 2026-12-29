# Weather GRIB2 Downloader v4.4.3

## Multi-model meteorological downloader with an offline viewer and analyzer (Vortex) for weather forecasts.
### GFS · AIGFS · CFSv2 · WW3 · ICON-EU · Open-Meteo (GFS + WW3) · GrADS / NetCDF · Offline Cartopy 🌍📊

[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Format](https://img.shields.io/badge/Data-GRIB2%20%7C%20CSV%20%7C%20NetCDF-orange.svg)](https://www.wmo.int/)
[![Cartopy](https://img.shields.io/badge/Mapping-Cartopy-success.svg)](https://scitools.org.uk/cartopy/)
[![GrADS](https://img.shields.io/badge/GrADS-Compatible-green.svg)](http://cola.gmu.edu/grads/)
[![XyGrib](https://img.shields.io/badge/XyGrib-Supported-brightgreen.svg)](https://opengribs.org/)

Weather GRIB2 Downloader v4.4 is a Python GUI application designed to extract **GFS** (0.25°), **AIGFS**, **CFSv2** (`time_series` & `monthly_means`), **WW3**, and **ICON-EU** weather data in **GRIB2** format, as well as ultra-lightweight **Open-Meteo** point forecasts in **CSV** format combining atmospheric and marine wave data (with automatic **NetCDF4_CLASSIC** conversion for GrADS). Featuring an intuitive tabbed interface, persistent configuration management, and a dedicated **Vortex Analyzer** module with an interactive XyGrib-style **Meteogram**, it operates on a fully offline-capable mapping architecture powered by **Cartopy** and **Natural Earth**.

## 🌟 Key Features

- **Fully Offline Cartopy Mapping:** Global map rendering backed by local Natural Earth data caches (`cartopy_cache/`), guaranteeing zero runtime external dependencies or map tiles network fetching.
- **Interactive Map Selector:** Define your geographic region visually using a 2-click bounding box for gridded models, or a fast 1-click point selector for Open-Meteo CSV forecasts directly on the Cartopy canvas.
- **Vortex Analyzer & Interactive Meteogram:** Integrated analytical workspace with a split-pane layout for layer management, time-step exploration, and high-performance weather visualization. Includes a built-in **CSV Table Viewer** with:
  - **Meteogram Tab (`tk.Canvas`, zero extra dependencies):** Transposed XyGrib-style hourly matrix with color-coded intensity/temperature scales, Unicode directional arrows for wave components (`Swell`, `Primary wave`, `Wind wave`), significant wave height, and automatic `Gap temp-dew (2 m)` calculation.
  - **Enhanced Charts Tab (Matplotlib):** Readable labels with units, sea-blue filled styling for wave heights, `0–360°` cardinal directional axes (`N/E/S/W`), and automatic header notices for land points without wave data.
- **Modular Multi-Model Support:**
  - **Open-Meteo (Low-Bandwidth Point CSV):** Ultra-lightweight point forecasts downloading only a few kilobytes of data — ideal for slow, limited, or unstable connections (e.g., **sailing/offshore**, **mountain/alpine** environments, or mobile/satellite links). Supports direct model selection from the main dropdown: **Best Match**, **ICON-EU**, **GFS + WW3** (hybrid atmospheric & marine stream), and **ECMWF** (`forecast_days` 1–16, hourly step).
  - **GFS (NOAA NOMADS & Herbie Cloud):** Multi-step atmospheric data (Surface & Isobaric pressure levels).
  - **AIGFS (Herbie Cloud):** AI-driven global atmospheric forecasts via AWS/Herbie.
  - **CFSv2 (Herbie Cloud — `time_series`):** Sub-seasonal global 6-hourly forecasts for extended-range analysis.
  - **CFSv2 Monthly (Herbie Cloud — `monthly_means`):** Pre-computed monthly climatological means (`pgbf` with 37 pressure levels / 97 variables and `flxf` surface/flux fields).
  - **WW3 (NOAA WaveWatch III):** Dedicated oceanographic and marine wave model (Significant height, wind waves, and full swell partition).
  - **ICON-EU (DWD OpenData):** Automated download and `.bz2` decompression of high-resolution European model data.
  - **GFS + WW3:** Combined atmospheric and wave extraction in a single workflow.
- **Dynamic GUI Tab Navigation:** Interface automatically adapts its notebook layout, controls, and output file extension (`.grb2` / `.csv`) based on the active model.
- **Automated GrADS Integration:** Dynamic generation of descriptor (`.ctl`) and index (`.idx`) files for GRIB2 data, plus automatic **CSV → `NETCDF4_CLASSIC`** conversion for Open-Meteo point forecasts with full metadata (`long_name`, `units`, and CF-compliant mapping for all 9 marine variables: `htsgw`, `dirpw`, `perpw`, `swell`, `swdir`, `swper`, `wvhgt`, `wvdir`, `wvper`).
- **Persistent Settings Management:** Automatically saves and restores user preferences, bounding boxes, and variable selections across restarts via JSON.
- **Multi-threaded Architecture:** Keeps the graphical interface smooth and responsive during active downloads.

---

## 📸 Application Screenshots

<p align="center">
  <b>1. Main Tabbed Interface & Interactive Map Selection</b><br>
  <img src="docs/gui_preview.jpg" alt="Interactive Map Selection" width="850"/>
</p>

<br>

<p align="center">
  <b>2. Real-Time Multi-threaded Download Progress</b><br>
  <img src="docs/download.jpg" alt="Download Progress" width="500"/>
</p>

<br>

<p align="center">
  <b>3. Direct One-Click Visualization in XyGrib and GrADS</b><br>
  <img src="docs/preview.jpg" alt="XyGrib and GrADS Visualization" width="900"/>
</p>

<p align="center">
  <b>4. Open-Meteo Meteogram & Data Table (CSV Viewer)</b><br>
  <img src="docs/tabella_meteo.jpg" alt="Open-Meteo Meteogram and CSV Data Table with grouped days and standardized units" width="900"/>
</p>

---

## 🚀 What's New in Version 4.4

### 🌊 Hybrid Open-Meteo (GFS + WW3) Integration
- Renamed the model selector entry to **`Open-Meteo (GFS + WW3)`** (`gfs_seamless`), delivering both atmospheric and marine wave parameters in a single lightweight CSV point-forecast stream.
- Refactored `src/gui_helpers/run_download.py` to prioritize Open-Meteo logic before legacy GRIB2 checks (`GFS + WW3`, `GFS`, `WW3`), preventing routing collisions.
- Updated `src/download_openmeteo.py` and `src/gui_helpers/update_variable_checkboxes.py` for full concurrent handling of atmospheric and marine variables.

### 📊 GrADS Wave Variable Mapping (CF-compliant NetCDF)
- Extended `src/grads_handler.py` (`_converti_csv_in_netcdf`) to map all 9 marine variables to standard short names with complete metadata and units (`[m]`, `[deg]`, `[s]`), avoiding GrADS 15-character name truncation:
  - `wave_height` → `htsgw`, `wave_direction` → `dirpw`, `wave_period` → `perpw`
  - `swell_wave_height` → `swell`, `swell_wave_direction` → `swdir`, `swell_wave_period` → `swper`
  - `wind_wave_height` → `wvhgt`, `wind_wave_direction` → `wvdir`, `wind_wave_period` → `wvper`

### 🧭 New Interactive Meteogram & Enhanced Charts (`csv_table_viewer.py`)
- **Meteogram Tab (`tk.Canvas`, zero external dependencies):** Added a third tab featuring a transposed XyGrib-style hourly matrix with color-coded intensity/temperature scales, Unicode directional arrows (`↑ ↗ → ↘ ↓ ↙ ← ↖`) for wave components (`Swell`, `Primary wave`, `Wind wave`), significant wave height, and automatic calculation of `Gap temp-dew (2 m)`.
- **Enhanced Matplotlib Charts:** Added readable variable labels with units, sea-blue filled styling for wave heights, `0–360°` cardinal directional axes (`N/E/S/W`), and an automatic header notice when a CSV corresponds to a land point without wave data.


## 🚀 What's New in Version 4.3

### 📡 Open-Meteo Low-Bandwidth Point Forecasts (CSV)
Added point-based weather forecast extraction powered by the **Open-Meteo API**, downloading only a few kilobytes of data instead of heavy GRIB2 grids. Ideal for limited, slow, or unstable connections (e.g., **sailing/offshore**, **mountain/alpine** environments, or mobile/satellite links).

### 🎛️ Multi-Model Support (Single Dropdown)
Select the Open-Meteo model directly from the main model selector without extra UI clutter:
- **Open-Meteo (Best Match)** → `best_match`
- **Open-Meteo (ICON-EU)** → `icon_eu`
- **Open-Meteo (GFS)** → `gfs_seamless`
- **Open-Meteo (ECMWF)** → `ecmwf_ifs025`

### 🌐 New Climatological & Sub-Seasonal Models (Herbie Cloud)
- **CFSv2 `time_series` (`src/download_cfs_herbie.py`):** Added support for global 6-hourly sub-seasonal forecasts via Herbie Cloud.
- **CFSv2 `monthly_means` (`src/download_cfs_monthly_herbie.py`):** Added dedicated downloader for pre-computed monthly means (`pgbf` and `flxf`), verified directly in GrADS (`360x181`, 37 pressure levels, 97 variables).
- **Full GUI Integration:** Added `CFSv2 (Herbie Cloud)` and `CFSv2 Monthly (Herbie Cloud)` options with dynamic product/month controls and persistent JSON settings.

### 📊 Automated GrADS Integration (CSV → NetCDF)
- Automatic conversion from Open-Meteo CSV output to `NETCDF4_CLASSIC` for direct loading in **GrADS**.
- Includes full metadata (`long_name`, `units`, and the selected model name visible via `q file`).

### 🖥️ GUI & Workflow Improvements
- Updated `on_model_change` logic to properly prioritize Open-Meteo over legacy ICON-EU GRIB2 handling.
- Dynamic UI adaptation for Open-Meteo: 1–16 day forecast horizon, 1-click point selection on the offline Cartopy map, and automatic `.csv` output extension.
- Aligned version strings and debug logs to `v4.3`.
- Updated `README.md` with documentation for the new low-bandwidth workflow.

### 🛠️ Architecture & Maintenance
- **Modular GUI Helpers (`src/gui_helpers/`):** Refactored `gui.py` into focused helper modules (`build_controls.py`, `on_model_change.py`, `update_variable_checkboxes.py`, `run_download.py`, `save_current_settings.py`) for better maintainability.
- **macOS Compatibility:** Enforced Homebrew `python3` path and auto-rebuild of broken `venv`.
- **Repository Cleanup:** Updated `.gitignore` to exclude temporary test datasets (`test_cfs_data/`).

---

## 🛠️ System Requirements & Dependencies

### Linux (Ubuntu / Debian / Fedora)
Ensure Python 3, Tkinter, and external visualizers are installed on your system:

```bash
# Ubuntu / Debian
sudo apt update
sudo apt install python3 python3-pip python3-venv python3-tk grads g2ctl xygrib

# Fedora / RHEL
sudo dnf install python3 python3-pip python3-tkinter grads xygrib

```
## 🚀 Quick Start
1. Clone the Repository
```bash
git clone [https://github.com/enrico-gpe/grib2-downloader.git](https://github.com/enrico-gpe/grib2-downloader.git)
cd grib2-downloader
```

### 2. Set Up Python Virtual Environment (venv)
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

```

### 3. Run the Application
```bash
python3 main.py
```
---
## 📊 Data Visualization Workflow

Once your download completes (e.g., custom_weather.grb2), you can explore the data directly from the application's GUI:

   * 📊 VISUALIZZA IN GRADS: Automatically runs g2ctl and gribmap, creates descriptor/index files, and opens the session.

    * 🌀 APRI IN VORTEX ANALYZER: Opens the downloaded dataset inside the integrated Vortex Analyzer workspace.

    * 🌍 APRI IN XYGRIB: Launches XyGrib and opens the .grb2 file immediately.

>    **Note:** GrADS functionality is guaranteed when downloaded from OpenGrADS or compiled with native GRIB2 support; in some Linux distribution packages, gribmap may fail to index GRIB2 files properly.


---

## 💡 Quick Launch Alias

To launch the downloader quickly from any terminal session, add the function to your shell configuration file:

   * **Linux (Bash):** ~/.bashrc

   * **macOS (Zsh):** ~/.zshrc

```bash
function xygrib-downloader() {
    cd ~/Programmi/gfs-icon-grads/gfs_downloader || return
    source venv/bin/activate
    python3 main.py
    deactivate
}

```

After editing, apply the changes with source ~/.bashrc (Linux) or source ~/.zshrc (macOS).
---

### 📄 License

Distributed under the GNU General Public License v3.0 (GNU GPLv3). See the LICENSE file for details.

