# gui.py

# ----------------------------------------------------------------------
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer
# ----------------------------------------------------------------------

# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import cartopy
import os

LOCAL_CARTOPY_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "cartopy_cache"))
os.makedirs(LOCAL_CARTOPY_DIR, exist_ok=True)
cartopy.config['data_dir'] = LOCAL_CARTOPY_DIR

import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

#rimozione vecchia map view
#import tkintermapview


#######################
#nuove librerie necessarie per visualizzatore
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import cartopy.crs as ccrs
import cartopy.feature as cfeature
#######################


from .download_gfs import GFS_VARS, GfsDownloader
from .download_WW3 import WW3_VARS, Ww3Downloader
from .download_icon import ICON_VARS, IconEuDownloader
from .grads_handler import GradsHandler
from .xygrib_handler import XyGribHandler
from .config_manager import ConfigManager
from .download_gfs_ww3 import GfsWw3Downloader

#integrazione librerie esterne
from .download_gfs_herbie import GfsHerbieDownloader
from .viewer_launcher import ViewerLauncher
from .download_aigfs_herbie import AIGFS_VARS, AigfsHerbieDownloader

class GRIB2DownloaderGUI:

    def __init__(self, root):
        self.root = root
        self.root.title("Weather GRIB2 Downloader v4.0 (GFS / WW3 / ICON-EU) + Vortex Analyzer [Beta]")
        self.root.geometry("1280x850")

        # 1. Carica le impostazioni dal file JSON
        self.config = ConfigManager.load_config()

        self.last_downloaded_file = None

        self.paned_window = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True)

        # Contenitore Sinistro con Scrollbar Globale
        self.left_container = ttk.Frame(self.paned_window)
        self.right_frame = ttk.Frame(self.paned_window, padding=5)

        self.paned_window.add(self.left_container, weight=1)
        self.paned_window.add(self.right_frame, weight=3)

        # Canvas e Scrollbar per tutta la colonna sinistra
        self.left_canvas = tk.Canvas(self.left_container, highlightthickness=0)
        self.left_scrollbar = ttk.Scrollbar(
            self.left_container, orient="vertical", command=self.left_canvas.yview
        )
        self.left_frame = ttk.Frame(self.left_canvas, padding=10)

        self.left_window_id = self.left_canvas.create_window(
            (0, 0), window=self.left_frame, anchor="nw"
        )

        self.left_frame.bind(
            "<Configure>",
            lambda e: self.left_canvas.configure(
                scrollregion=self.left_canvas.bbox("all")
            ),
        )
        self.left_canvas.bind(
            "<Configure>",
            lambda e: self.left_canvas.itemconfig(
                self.left_window_id, width=e.width
            ),
        )

        self.left_canvas.configure(yscrollcommand=self.left_scrollbar.set)

        self.left_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.left_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Supporto per lo scroll tramite rotellina del mouse
        def _on_mousewheel(event):
            self.left_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _on_mousewheel_linux(event):
            if event.num == 4:
                self.left_canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                self.left_canvas.yview_scroll(1, "units")

        self.left_canvas.bind_all("<MouseWheel>", _on_mousewheel)
        self.left_canvas.bind_all("<Button-4>", _on_mousewheel_linux)
        self.left_canvas.bind_all("<Button-5>", _on_mousewheel_linux)

        self.click_step = 0
        self.click_coords = []
        self.temp_marker = None
        self.rect_map = None
        self.var_checks = {}

        self._build_controls()
        self._build_map()

        # Popola subito le variabili all'avvio in base al modello salvato
        self.update_variable_checkboxes()

        # Salva automaticamente la configurazione alla chiusura
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Controlla se esiste già un file GRIB2 per abilitare i tasti
        try:
            ultimo = GradsHandler.ottieni_ultimo_grib2(self.ent_dir_path.get())
            self.last_downloaded_file = ultimo
            self.btn_grads.config(state=tk.NORMAL)
            self.btn_xygrib.config(state=tk.NORMAL)
            # aggiunta controllo file esistente pernuovo modulo VORTEX
            self.btn_vortex.config(state=tk.NORMAL)
            print(f"[DEBUG] Trovato file esistente all'avvio: {ultimo}")
        except Exception:
            pass

        print("[DEBUG] Interfaccia v3.2.1 inizializzata correttamente.")

    def _build_controls(self):
        # 1. Modello Meteorologico (3 Modelli distinti)
        lbl_model = ttk.LabelFrame(
            self.left_frame, text=" Modello Meteorologico ", padding=8
        )
        lbl_model.pack(fill=tk.X, pady=4)

        self.cmb_model = ttk.Combobox(
            lbl_model,
            values=[
                "GFS (NOAA NOMADS)",
                "GFS (Herbie Cloud)",
                "AIGFS (Herbie Cloud)",
                "WW3 (NOAA WaveWatch III)",
                "ICON-EU (DWD OpenData)",
                "GFS + WW3 (Atmosfera & Onde)"  # <-- NUOVO MODELLO AGGIUNTO
            ],
            state="readonly",
        )

        saved_model = self.config.get("model", "GFS (NOAA NOMADS)")
        if saved_model not in self.cmb_model["values"]:
            saved_model = "GFS (NOAA NOMADS)"

        self.cmb_model.set(saved_model)
        self.cmb_model.pack(fill=tk.X, pady=2)
        self.cmb_model.bind("<<ComboboxSelected>>", self.on_model_change)

        # 2. Area Bounding Box
        lbl_area = ttk.LabelFrame(
            self.left_frame, text=" Bounding Box Area (°N / °E) ", padding=8
        )
        lbl_area.pack(fill=tk.X, pady=4)

        ttk.Label(lbl_area, text="North (Lat Max):").grid(row=0, column=0, sticky="e")
        self.ent_north = ttk.Entry(lbl_area, width=8)
        self.ent_north.insert(0, self.config.get("north", "48.0"))
        self.ent_north.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(lbl_area, text="South (Lat Min):").grid(row=1, column=0, sticky="e")
        self.ent_south = ttk.Entry(lbl_area, width=8)
        self.ent_south.insert(0, self.config.get("south", "43.5"))
        self.ent_south.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(lbl_area, text="West (Lon Min):").grid(row=2, column=0, sticky="e")
        self.ent_west = ttk.Entry(lbl_area, width=8)
        self.ent_west.insert(0, self.config.get("west", "5.0"))
        self.ent_west.grid(row=2, column=1, padx=5, pady=2)

        ttk.Label(lbl_area, text="East (Lon Max):").grid(row=3, column=0, sticky="e")
        self.ent_east = ttk.Entry(lbl_area, width=8)
        self.ent_east.insert(0, self.config.get("east", "16.0"))
        self.ent_east.grid(row=3, column=1, padx=5, pady=2)

        self.btn_select_map = ttk.Button(
            lbl_area,
            text="📍 Seleziona su Mappa (2 Click)",
            command=self.enable_map_selection,
        )
        self.btn_select_map.grid(
            row=4, column=0, columnspan=2, pady=3, sticky="ew"
        )

        self.btn_update_map = ttk.Button(
            lbl_area,
            text="🔄 Aggiorna Rettangolo",
            command=self.draw_bbox_on_map,
        )
        self.btn_update_map.grid(
            row=5, column=0, columnspan=2, pady=2, sticky="ew"
        )

        # 3. Variabili (Notebook Dinamico)
        self.lbl_vars = ttk.LabelFrame(
            self.left_frame, text=" Variabili Selezionate ", padding=6
        )
        self.lbl_vars.pack(fill=tk.X, pady=4)

        btn_frame = ttk.Frame(self.lbl_vars)
        btn_frame.pack(fill=tk.X, pady=2)

        ttk.Button(
            btn_frame,
            text="Tutte (scheda)",
            command=self.select_all_in_current_tab,
        ).pack(side=tk.LEFT, padx=2)

        ttk.Button(
            btn_frame,
            text="Nessuna (scheda)",
            command=self.deselect_all_in_current_tab,
        ).pack(side=tk.LEFT, padx=2)

        # Notebook contenitore delle Tab
        self.vars_notebook = ttk.Notebook(self.lbl_vars)
        self.vars_notebook.pack(fill=tk.X, pady=4)

        # Salva Configurazione
        self.btn_save_config = ttk.Button(
            self.left_frame,
            text="💾 Salva Configurazione",
            command=lambda: self.save_current_settings(show_feedback=True),
        )
        self.btn_save_config.pack(fill=tk.X, pady=(6, 2))

        # 4. Range Temporale
        lbl_time = ttk.LabelFrame(
            self.left_frame, text=" Range Temporale ", padding=8
        )
        lbl_time.pack(fill=tk.X, pady=4)

        ttk.Label(lbl_time, text="Ore Passate:").grid(row=0, column=0, sticky="e")
        self.ent_start_h = ttk.Entry(lbl_time, width=6)
        self.ent_start_h.insert(0, self.config.get("start_h", "-18"))
        self.ent_start_h.grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(lbl_time, text="Ore Future:").grid(row=1, column=0, sticky="e")
        self.ent_end_h = ttk.Entry(lbl_time, width=6)
        self.ent_end_h.insert(0, self.config.get("end_h", "120"))
        self.ent_end_h.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(lbl_time, text="Passo Orario (h):").grid(row=2, column=0, sticky="e")
        self.ent_step_h = ttk.Entry(lbl_time, width=6)
        self.ent_step_h.insert(0, self.config.get("step_h", "3"))
        self.ent_step_h.grid(row=2, column=1, padx=5, pady=2)

        # 5. Output
        lbl_out = ttk.LabelFrame(self.left_frame, text=" Output ", padding=8)
        lbl_out.pack(fill=tk.X, pady=4)

        ttk.Label(lbl_out, text="Cartella di Destinazione:").pack(anchor="w")
        dir_frame = ttk.Frame(lbl_out)
        dir_frame.pack(fill=tk.X, pady=2)

        self.ent_dir_path = ttk.Entry(dir_frame)
        self.ent_dir_path.insert(0, self.config.get("output_dir", os.getcwd()))
        self.ent_dir_path.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))

        btn_browse = ttk.Button(
            dir_frame, text="Sfoglia...", command=self.browse_directory
        )
        btn_browse.pack(side=tk.RIGHT)

        ttk.Label(lbl_out, text="Nome File Output:").pack(anchor="w", pady=(5, 0))
        self.ent_out_name = ttk.Entry(lbl_out)
        self.ent_out_name.insert(0, self.config.get("output_file", "custom_weather.grb2"))
        self.ent_out_name.pack(fill=tk.X, pady=2)

        # 6. Esecuzione & Visualizzazione
        lbl_action = ttk.LabelFrame(
            self.left_frame, text=" Esecuzione & Visualizzazione ", padding=8
        )
        lbl_action.pack(fill=tk.X, pady=4)

        #Pulsante download grib2 data
        self.btn_download = ttk.Button(
            lbl_action,
            text="⚡ AVVIA DOWNLOAD GRIB2",
            command=self.start_download_thread,
        )
        self.btn_download.pack(fill=tk.X, pady=3)

        #pulsante apri in GRADS
        self.btn_grads = ttk.Button(
            lbl_action,
            text="📊 VISUALIZZA IN GRADS",
            command=self.apri_in_grads,
            state=tk.DISABLED,
        )
        self.btn_grads.pack(fill=tk.X, pady=3)

        # --- IL NUOVO PULSANTE VORTEX ANALYZER ---
        self.btn_vortex = ttk.Button(
            lbl_action,
            text="🌀 APRI IN VORTEX ANALYZER",
            command=self.apri_in_vortex,
            state=tk.DISABLED,
        )
        self.btn_vortex.pack(fill=tk.X, pady=3)

        # Pulsante apri in XYGRIB
        self.btn_xygrib = ttk.Button(
            lbl_action,
            text="🌍 APRI IN XYGRIB",
            command=self.apri_in_xygrib,
            state=tk.DISABLED,
        )
        self.btn_xygrib.pack(fill=tk.X, pady=3)

        # Area di Stato e Progressbar
        self.progress = ttk.Progressbar(
            lbl_action, orient="horizontal", mode="determinate"
        )
        self.progress.pack(fill=tk.X, pady=4)
        self.lbl_status = ttk.Label(
            lbl_action, text="Stato: In attesa...", foreground="gray"
        )
        self.lbl_status.pack(anchor="w", pady=2)

    def browse_directory(self):
        selected_dir = filedialog.askdirectory(
            initialdir=self.ent_dir_path.get()
        )
        if selected_dir:
            self.ent_dir_path.delete(0, tk.END)
            self.ent_dir_path.insert(0, selected_dir)
            print(f"[DEBUG] Cartella output impostata: {selected_dir}")

    def set_widgets_state(self, state):
        entries = [
            self.ent_north,
            self.ent_south,
            self.ent_west,
            self.ent_east,
            self.ent_start_h,
            self.ent_end_h,
            self.ent_step_h,
        ]
        for e in entries:
            e.config(state=state)

        btn_state = tk.NORMAL if state == "normal" else tk.DISABLED
        self.btn_select_map.config(state=btn_state)
        self.btn_update_map.config(state=btn_state)

    #blocca/sblocca solo i campi della Bounding Box senza toccare gli orari
    def set_area_widgets_state(self, state):
        for e in [self.ent_north, self.ent_south, self.ent_west, self.ent_east]:
            e.config(state=state)
        btn_state = tk.NORMAL if state == "normal" else tk.DISABLED
        self.btn_select_map.config(state=btn_state)
        self.btn_update_map.config(state=btn_state)

    def on_model_change(self, event=None):
        model_name = self.cmb_model.get()
        print(f"[DEBUG] Modello selezionato: {model_name}")

        if "ICON-EU" in model_name:
            self.set_widgets_state("normal")

            self.ent_start_h.delete(0, tk.END)
            self.ent_start_h.insert(0, "0")
            self.ent_end_h.delete(0, tk.END)
            self.ent_end_h.insert(0, "48")
            self.ent_step_h.delete(0, tk.END)
            self.ent_step_h.insert(0, "3")

            self.ent_north.delete(0, tk.END)
            self.ent_north.insert(0, "70.0")
            self.ent_south.delete(0, tk.END)
            self.ent_south.insert(0, "29.5")
            self.ent_west.delete(0, tk.END)
            self.ent_west.insert(0, "-23.5")
            self.ent_east.delete(0, tk.END)
            self.ent_east.insert(0, "45.0")

            self.set_widgets_state("disabled")
            self.draw_bbox_on_map()
        #modifica GFS herbie
        elif "Herbie" in model_name:
            self.set_widgets_state("normal")
            self.ent_start_h.delete(0, tk.END)
            self.ent_start_h.insert(0, "-18")
            self.ent_end_h.delete(0, tk.END)
            self.ent_end_h.insert(0, "120")
            self.ent_step_h.delete(0, tk.END)
            self.ent_step_h.insert(0, "6" if "AIGFS" in model_name else "3")
            # Prima del download Herbie scarica il globo intero: disabilita la selezione area
            # (se esiste già un file scaricato, la lascia attiva per ritagliare subito)
            if self.last_downloaded_file and os.path.exists(self.last_downloaded_file):
                self.set_area_widgets_state("normal")
            else:
                self.set_area_widgets_state("disabled")
            self.draw_bbox_on_map()

        else:
            self.set_widgets_state("normal")
            self.ent_start_h.delete(0, tk.END)
            self.ent_start_h.insert(0, "-18")
            self.ent_end_h.delete(0, tk.END)
            self.ent_end_h.insert(0, "120")
            self.ent_step_h.delete(0, tk.END)
            self.ent_step_h.insert(0, "3")
            self.draw_bbox_on_map()

        self.update_variable_checkboxes()

    def update_variable_checkboxes(self):
        """Ricostruisce dinamicamente le tab e le checkbox in base al modello selezionato."""
        for tab_id in self.vars_notebook.tabs():
            self.vars_notebook.forget(tab_id)

        self.var_checks.clear()
        self.tabs = {}

        model_name = self.cmb_model.get()

        surface_keys = [
            "Surface Temp (TMP sfc)", "2m Temperature (TMP 2m)",
            "Relative Humidity 2m (RH 2m)", "Pressione MSL",
            "Total Precip (APCP sfc)", "CAPE (Surface)", "CIN (Surface)",
            "10m Wind Vector (UGRD/VGRD)", "Surface Wind Gust (GUST)"
        ]
        # 1. AIGFS (Herbie Cloud) -> va PRIMA del controllo "GFS" perché "GFS" è sottostringa di "AIGFS"
        if "AIGFS" in model_name:
            saved_key = "selected_vars_aigfs"
            saved_vars = self.config.get(saved_key, None)

            for tab_key, tab_title in [("surface", "🌐 Superficie"), ("quota", "☁️ Quota")]:
                tab_frame = ttk.Frame(self.vars_notebook, padding=5)
                self.vars_notebook.add(tab_frame, text=f" {tab_title} ")
                self.tabs[tab_key] = tab_frame

            for name, val in AIGFS_VARS.items():
                initial_val = (
                    True if saved_vars is None or len(saved_vars) == 0 else (name in saved_vars)
                )
                var = tk.BooleanVar(value=initial_val)
                self.var_checks[name] = var

                if isinstance(val, tuple):
                    is_surface = (val[0] == "sfc")
                else:
                    # Tutto ciò che non ha un livello isobarico (mb o hPa) va in Superficie
                    is_quota = any(lvl in name.lower() or lvl in val.lower() for lvl in ["mb", "hpa", ":500:", ":700:", ":850:"])
                    is_surface = not is_quota

                parent = self.tabs["surface"] if is_surface else self.tabs["quota"]
                chk = ttk.Checkbutton(parent, text=name, variable=var)
                chk.pack(anchor="w", pady=1)
        # 2. GFS singolo (esclude GFS + WW3)
        elif "GFS" in model_name and "WW3" not in model_name:
            saved_key = "selected_vars_gfs"
            saved_vars = self.config.get(saved_key, None)

            for tab_key, tab_title in [("surface", "🌐 Superficie"), ("quota", "☁️ Quota")]:
                tab_frame = ttk.Frame(self.vars_notebook, padding=5)
                self.vars_notebook.add(tab_frame, text=f" {tab_title} ")
                self.tabs[tab_key] = tab_frame

            for name in GFS_VARS.keys():
                initial_val = (
                    True if saved_vars is None or len(saved_vars) == 0 else (name in saved_vars)
                )
                var = tk.BooleanVar(value=initial_val)
                self.var_checks[name] = var
                parent = self.tabs["surface"] if name in surface_keys else self.tabs["quota"]
                chk = ttk.Checkbutton(parent, text=name, variable=var)
                chk.pack(anchor="w", pady=1)

        # 3. WW3 singolo
        elif "WW3" in model_name and "GFS" not in model_name:
            saved_key = "selected_vars_ww3"
            saved_vars = self.config.get(saved_key, None)

            tab_frame = ttk.Frame(self.vars_notebook, padding=5)
            self.vars_notebook.add(tab_frame, text=" 🌊 Onde ")
            self.tabs["wave"] = tab_frame

            for name in WW3_VARS.keys():
                initial_val = (
                    True if saved_vars is None or len(saved_vars) == 0 else (name in saved_vars)
                )
                var = tk.BooleanVar(value=initial_val)
                self.var_checks[name] = var
                chk = ttk.Checkbutton(self.tabs["wave"], text=name, variable=var)
                chk.pack(anchor="w", pady=1)

        # 4. ICON-EU
        elif "ICON-EU" in model_name:
            saved_key = "selected_vars_icon"
            saved_vars = self.config.get(saved_key, None)

            tab_frame = ttk.Frame(self.vars_notebook, padding=5)
            self.vars_notebook.add(tab_frame, text=" 🌐 Superficie ")
            self.tabs["surface"] = tab_frame

            for name in ICON_VARS.keys():
                initial_val = (
                    True if saved_vars is None or len(saved_vars) == 0 else (name in saved_vars)
                )
                var = tk.BooleanVar(value=initial_val)
                self.var_checks[name] = var
                chk = ttk.Checkbutton(self.tabs["surface"], text=name, variable=var)
                chk.pack(anchor="w", pady=1)

        # 5. GFS + WW3 (Modello combinato Atmosfera & Onde)
        elif "GFS + WW3" in model_name:
            saved_key = "selected_vars_gfs_ww3"
            saved_vars = self.config.get(saved_key, None)

            # Crea le tre tab: Superficie, Quota e Onde
            for tab_key, tab_title in [("surface", "🌐 Superficie"), ("quota", "☁️ Quota"), ("wave", "🌊 Onde")]:
                tab_frame = ttk.Frame(self.vars_notebook, padding=5)
                self.vars_notebook.add(tab_frame, text=f" {tab_title} ")
                self.tabs[tab_key] = tab_frame

            # Popola le variabili GFS
            for name in GFS_VARS.keys():
                initial_val = (
                    True if saved_vars is None or len(saved_vars) == 0 else (name in saved_vars)
                )
                var = tk.BooleanVar(value=initial_val)
                self.var_checks[name] = var
                parent = self.tabs["surface"] if name in surface_keys else self.tabs["quota"]
                chk = ttk.Checkbutton(parent, text=name, variable=var)
                chk.pack(anchor="w", pady=1)

            # Popola le variabili WW3
            for name in WW3_VARS.keys():
                initial_val = (
                    True if saved_vars is None or len(saved_vars) == 0 else (name in saved_vars)
                )
                var = tk.BooleanVar(value=initial_val)
                self.var_checks[name] = var
                chk = ttk.Checkbutton(self.tabs["wave"], text=name, variable=var)
                chk.pack(anchor="w", pady=1)

    def select_all_in_current_tab(self):
        self._toggle_vars_in_current_tab(True)

    def deselect_all_in_current_tab(self):
        self._toggle_vars_in_current_tab(False)

    def _toggle_vars_in_current_tab(self, state: bool):
        try:
            current_tab_id = self.vars_notebook.select()
            if not current_tab_id:
                return

            current_tab_frame = self.root.nametowidget(current_tab_id)

            for widget in current_tab_frame.winfo_children():
                if isinstance(widget, ttk.Checkbutton):
                    var_name = widget.cget("text")
                    if var_name in self.var_checks:
                        self.var_checks[var_name].set(state)

            print(f"[DEBUG] Impostato stato={state} per le variabili della scheda attiva.")
        except Exception as e:
            print(f"[DEBUG] Errore nella modifica delle variabili della scheda attiva: {e}")

    def _build_map(self):
        """Crea una mappa vettoriale offline con visualizzazione globale iniziale."""
        self.fig = plt.Figure(figsize=(6, 5))
        self.ax = self.fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
        self.canvas_map = FigureCanvasTkAgg(self.fig, master=self.right_frame)
        self.canvas_map.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Attribution obbligatoria Natural Earth / Cartopy
        self.lbl_attribution = ttk.Label(
            self.right_frame,
            text="Map data © Natural Earth | Rendered with Cartopy (Offline)",
            font=("Arial", 8),
            foreground="gray"
        )
        self.lbl_attribution.pack(side=tk.BOTTOM, anchor="e", pady=2)

        self.canvas_map.mpl_connect('button_press_event', self.on_map_click)
        self.redraw_map()

    def redraw_map(self):
        """Disegna il globo intero e sovrappone il rettangolo del Bounding Box."""
        self.ax.clear()

        # Sfondo globale Natural Earth
        self.ax.add_feature(cfeature.LAND, facecolor='#f2f2f0')
        self.ax.add_feature(cfeature.OCEAN, facecolor='#d0e1f9')
        self.ax.add_feature(cfeature.COASTLINE, edgecolor='black', linewidth=0.4)
        self.ax.add_feature(cfeature.BORDERS, linestyle='--', edgecolor='gray', linewidth=0.3)

        # Mappa di partenza: Intero Globo
        self.ax.set_global()

        try:
            north = float(self.ent_north.get())
            south = float(self.ent_south.get())
            west = float(self.ent_west.get())
            east = float(self.ent_east.get())

            # Disegna il rettangolo dell'area di interesse selezionata sul globo
            self.ax.plot([west, east, east, west, west], [north, north, south, south, north],
                         color='red', linewidth=1.5, transform=ccrs.PlateCarree())
            self.ax.fill([west, east, east, west, west], [north, north, south, south, north],
                         color='red', alpha=0.2, transform=ccrs.PlateCarree())
        except ValueError:
            pass

        self.ax.gridlines(draw_labels=True, linestyle=':', alpha=0.3, dms=True)
        self.canvas_map.draw()
        print("[DEBUG] Mappa globale offline ridisegnata.")

    def enable_map_selection(self):
        if "ICON-EU" in self.cmb_model.get():
            return
        self.click_step = 1
        self.click_coords.clear()
        self.btn_select_map.config(text="Click 1/2: Seleziona Nord-Ovest")
        self.lbl_status.config(text="Fai click sulla mappa per l'angolo Nord-Ovest...", foreground="blue")
        print("[DEBUG] Modalità selezione mappa attivata: Attesa Click 1.")

    def on_map_click(self, event):
        """Gestisce i click del mouse sul globo per selezionare il bounding box (Risolto errore event)."""
        if event.xdata is None or event.ydata is None:
            return
        if "ICON-EU" in self.cmb_model.get():
            return

        lon, lat = event.xdata, event.ydata
        print(f"[DEBUG] Click rilevato su mappa: Lat={lat:.2f}, Lon={lon:.2f}")

        if self.click_step == 1:
            self.click_coords.append((lat, lon))
            self.click_step = 2
            self.btn_select_map.config(text="Click 2/2: Seleziona Sud-Est")
            self.lbl_status.config(text="Fai click sulla mappa per l'angolo Sud-Est...", foreground="blue")
        elif self.click_step == 2:
            self.click_coords.append((lat, lon))
            p1, p2 = self.click_coords[0], self.click_coords[1]
            north, south = max(p1[0], p2[0]), min(p1[0], p2[0])
            west, east = min(p1[1], p2[1]), max(p1[1], p2[1])

            self.ent_north.delete(0, tk.END); self.ent_north.insert(0, f"{north:.2f}")
            self.ent_south.delete(0, tk.END); self.ent_south.insert(0, f"{south:.2f}")
            self.ent_west.delete(0, tk.END); self.ent_west.insert(0, f"{west:.2f}")
            self.ent_east.delete(0, tk.END); self.ent_east.insert(0, f"{east:.2f}")

            self.click_step = 0
            self.btn_select_map.config(text="📍 Seleziona su Mappa (2 Click)")
            self.lbl_status.config(text="Area aggiornata con successo!", foreground="green")
            self.redraw_map()

    def draw_bbox_on_map(self):
        """Metodo di compatibilità per aggiornare il disegno quando si impostano valori a mano"""
        self.redraw_log = True
        self.redraw_map()

    def start_download_thread(self):
        threading.Thread(target=self.run_download, daemon=True).start()

    def run_download(self):
        try:
            self.root.after(0, lambda: self.btn_download.config(state=tk.DISABLED))
            self.root.after(0, lambda: self.lbl_status.config(
                text="Dati in preparazione sul server (verifica run e coordinate)...",
                foreground="blue"
            ))
            print("[DOWNLOAD STATUS] Dati in preparazione sul server...")

            selected_model = self.cmb_model.get()

            target_dir = self.ent_dir_path.get().strip()
            if not os.path.exists(target_dir):
                os.makedirs(target_dir, exist_ok=True)

            output_filename = self.ent_out_name.get().strip()
            if not output_filename.endswith(".grb2"):
                output_filename += ".grb2"

            out_path = os.path.join(target_dir, output_filename)

            selected_vars = [
                name
                for name, is_sel in self.var_checks.items()
                if is_sel.get()
            ]

            if not selected_vars:
                self.root.after(0, lambda: messagebox.showwarning(
                    "Attenzione", "Seleziona almeno una variabile!"
                ))
                self.root.after(0, lambda: self.lbl_status.config(
                    text="Nessuna variabile selezionata.", foreground="red"
                ))
                return

            def update_progress(val, max_val):
                self.root.after(0, lambda: self.progress.configure(maximum=max_val, value=val))

            def update_status(text):
                self.root.after(0, lambda: self.lbl_status.config(text=text, foreground="black"))
                print(f"[DOWNLOAD STATUS] {text}")

            downloaded_buffers = []
            missing_steps = []
            north = float(self.ent_north.get())
            south = float(self.ent_south.get())
            west = float(self.ent_west.get())
            east = float(self.ent_east.get())
            start_h = int(self.ent_start_h.get())
            end_h = int(self.ent_end_h.get())
            step_h = int(self.ent_step_h.get())

            # ESECUZIONE DOWNLOAD PER MODELLO
            if "GFS + WW3" in selected_model:
                downloaded_buffers, missing_steps = GfsWw3Downloader.download_gfs_ww3(
                    north=north,
                    south=south,
                    west=west,
                    east=east,
                    start_h=start_h,
                    end_h=end_h,
                    step_h=step_h,
                    selected_vars=selected_vars,
                    progress_callback=update_progress,
                    status_callback=update_status,
                )
            elif "AIGFS" in selected_model:
                downloaded_buffers, missing_steps = AigfsHerbieDownloader.download_aigfs_herbie(
                    start_h=start_h,
                    end_h=end_h,
                    step_h=step_h,
                    selected_vars=selected_vars,
                    progress_callback=update_progress,
                    status_callback=update_status,
                )
            elif "Herbie" in selected_model:
                downloaded_buffers, missing_steps = GfsHerbieDownloader.download_gfs_herbie(
                    start_h=start_h,
                    end_h=end_h,
                    step_h=step_h,
                    selected_vars=selected_vars,
                    progress_callback=update_progress,
                    status_callback=update_status,
                )
            elif "GFS" in selected_model:
                downloaded_buffers, missing_steps = GfsDownloader.download_gfs(
                    north=north,
                    south=south,
                    west=west,
                    east=east,
                    start_h=start_h,
                    end_h=end_h,
                    step_h=step_h,
                    selected_vars=selected_vars,
                    progress_callback=update_progress,
                    status_callback=update_status,
                )
            elif "WW3" in selected_model:
                downloaded_buffers, missing_steps = Ww3Downloader.download_ww3(
                    north=north,
                    south=south,
                    west=west,
                    east=east,
                    start_h=start_h,
                    end_h=end_h,
                    step_h=step_h,
                    selected_vars=selected_vars,
                    progress_callback=update_progress,
                    status_callback=update_status,
                )
            else:  # ICON-EU
                downloaded_buffers, missing_steps = IconEuDownloader.download_icon_eu(
                    selected_vars=selected_vars,
                    progress_callback=update_progress,
                    status_callback=update_status,
                )

            # Salva i buffer scaricati in un unico file GRIB2
            if downloaded_buffers:
                with open(out_path, "wb") as outfile:
                    for buf in downloaded_buffers:
                        outfile.write(buf)

            if downloaded_buffers and os.path.exists(out_path):
                size_mb = os.path.getsize(out_path) / (1024 * 1024)

                self.last_downloaded_file = out_path
                self.root.after(0, lambda: self.btn_grads.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.btn_xygrib.config(state=tk.NORMAL))
                #abilitazione bottone a fine download per VORTEX
                self.root.after(0, lambda: self.btn_vortex.config(state=tk.NORMAL))

                print(f"[DEBUG] Download completato e salvato in {out_path} ({size_mb:.2f} MB)")

                if "Herbie" in selected_model:
                    self.root.after(0, lambda: self.set_area_widgets_state("normal"))

                if missing_steps:
                    n_missing = len(missing_steps)
                    h_min, h_max = min(missing_steps), max(missing_steps)
                    missing_msg = (
                        f"{n_missing} step di previsione non sono stati scaricati\n"
                        f"(probabile run non ancora pubblicata dal server).\n\n"
                        f"Step mancanti: da {h_min:+d}h a {h_max:+d}h.\n\n"
                        f"Il file è incompleto:\n{out_path}"
                    )
                    self.root.after(0, lambda: self.lbl_status.config(
                        text=f"Completato con {n_missing} step mancanti (da {h_min:+d}h a {h_max:+d}h)",
                        foreground="orange",
                    ))
                    self.root.after(0, lambda: messagebox.showwarning(
                        "Download incompleto", missing_msg
                    ))
                    print(f"[DEBUG] {missing_msg}")
                else:
                    self.root.after(0, lambda: self.lbl_status.config(
                        text=f"Completato! ({size_mb:.2f} MB)", foreground="green"
                    ))
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Successo",
                        f"File salvato con successo:\n{out_path}\n\nDimensione: {size_mb:.2f} MB",
                    ))
            else:
                self.root.after(0, lambda: self.lbl_status.config(
                    text="Download fallito.", foreground="red"
                ))
                self.root.after(0, lambda: messagebox.showerror(
                    "Errore", "Impossibile scaricare i dati GRIB2."
                ))
        except Exception as ex:
            print(f"[DEBUG] Errore durante il download: {ex}")
            err_msg = str(ex)
            self.root.after(0, lambda: messagebox.showerror("Errore", err_msg))
            self.root.after(0, lambda: self.lbl_status.config(
                text="Errore durante il download.", foreground="red"
            ))
        finally:
            self.root.after(0, lambda: self.btn_download.config(state=tk.NORMAL))

    def save_current_settings(self, show_feedback=False):
        model_name = self.cmb_model.get()
        selected_vars = [
            name for name, is_sel in self.var_checks.items() if is_sel.get()
        ]
        if "AIGFS" in model_name:
            self.config["selected_vars_aigfs"] = selected_vars
        elif "GFS" in model_name:
            self.config["selected_vars_gfs"] = selected_vars
        elif "WW3" in model_name:
            self.config["selected_vars_ww3"] = selected_vars
        else:
            self.config["selected_vars_icon"] = selected_vars

        self.config["model"] = model_name
        self.config["north"] = self.ent_north.get().strip()
        self.config["south"] = self.ent_south.get().strip()
        self.config["west"] = self.ent_west.get().strip()
        self.config["east"] = self.ent_east.get().strip()
        self.config["start_h"] = self.ent_start_h.get().strip()
        self.config["end_h"] = self.ent_end_h.get().strip()
        self.config["step_h"] = self.ent_step_h.get().strip()
        self.config["output_dir"] = self.ent_dir_path.get().strip()
        self.config["output_file"] = self.ent_out_name.get().strip()

        ConfigManager.save_config(self.config)

        if show_feedback:
            self.lbl_status.config(
                text="Impostazioni salvate con successo!", foreground="green"
            )
            print("[DEBUG] Configurazione salvata manualmente dall'utente.")
    def apri_in_vortex(self):
        ViewerLauncher.open_vortex(self)

    def apri_in_grads(self):
        ViewerLauncher.open_grads(self)

    def apri_in_xygrib(self):
        ViewerLauncher.open_xygrib(self)

    def on_closing(self):
        self.save_current_settings(show_feedback=False)
        self.root.destroy()
