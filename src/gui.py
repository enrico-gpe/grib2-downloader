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

#aggiornamento gui
from .gui_helpers.build_controls import build_controls
from .gui_helpers.on_model_change import on_model_change
from .gui_helpers.update_variable_checkboxes import update_variable_checkboxes
from .gui_helpers.run_download import run_download
from .gui_helpers.save_current_settings import save_current_settings

#######################
#nuove librerie necessarie per visualizzatore
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
# Toolbar nativa Matplotlib per zoom, pan e reset vista sulla mappa
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import cartopy.crs as ccrs
import cartopy.feature as cfeature
# Lettura offline shapefile Natural Earth per le città (con filtro abitanti POP_MAX)
import cartopy.io.shapereader as shpreader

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
        self.root.title("Weather GRIB2 Downloader v4.4.1 (GFS / AIGFS / CFSv2 / WW3 / ICON-EU) + Vortex Analyzer [Beta]")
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

        # Allinea subito l'etichetta del bottone mappa se all'avvio è già selezionato Open-Meteo
        if "Open-Meteo" in self.cmb_model.get():
            self.btn_select_map.config(text="💧 Seleziona Punto (1 Click)")
            self.btn_download.config(text="Avvia Download CSV")  # <-- usa il nome esatto del tuo bottone/testo
            self.ent_south.config(state="disabled")
            self.ent_south.config(state="disabled")
            self.ent_east.config(state="disabled")
            current_name = self.ent_out_name.get().strip()
            if current_name.endswith(".grb2"):
                self.ent_out_name.delete(0, tk.END)
                self.ent_out_name.insert(0, current_name[:-5] + ".csv")

        # Salva automaticamente la configurazione alla chiusura
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Controlla se esiste un file GRIB2 (per XyGrib) e allinea Vortex e GrADS al file indicato nella GUI
        out_dir = self.ent_dir_path.get().strip()
        out_name = self.ent_out_name.get().strip()
        gui_path = os.path.join(out_dir, out_name) if out_dir and out_name else ""

        ultimo_grib = None
        try:
            ultimo_grib = GradsHandler.ottieni_ultimo_grib2(out_dir)
            self.last_grib_file = ultimo_grib
            self.btn_xygrib.config(state=tk.NORMAL)
            self.btn_grads.config(state=tk.NORMAL)
        except Exception:
            self.last_grib_file = None

        if gui_path and os.path.isfile(gui_path):
            self.last_downloaded_file = gui_path
            self.btn_vortex.config(state=tk.NORMAL)
            self.btn_grads.config(state=tk.NORMAL)
            print(f"[DEBUG] Vortex/GrADS allineati al file in GUI: {gui_path}")
        elif ultimo_grib:
            self.last_downloaded_file = ultimo_grib
            self.btn_vortex.config(state=tk.NORMAL)
            print(f"[DEBUG] Trovato file GRIB2 esistente all'avvio: {ultimo_grib}")

        print("[DEBUG] Interfaccia v4.3 inizializzata correttamente.")

    def _build_controls(self):
        build_controls(self)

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
        on_model_change(self, event)

    def update_variable_checkboxes(self):
        """Ricostruisce dinamicamente le tab e le checkbox in base al modello selezionato."""
        update_variable_checkboxes(self)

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

        # Toolbar zoom/pan/reset sopra l'attribution
        self.map_toolbar = NavigationToolbar2Tk(self.canvas_map, self.right_frame)
        self.map_toolbar.update()

        # Intercetta il tasto Home per evitare di disegnare migliaia di città sul globo intero
        orig_home = self.map_toolbar.home

        def safe_home(*args, **kwargs):
            if self.var_city_pop.get() in ("1k+", "10k+", "50k+", "100k+"):
                self.var_show_cities.set(False)
                self.var_city_pop.set("1M+")
            orig_home(*args, **kwargs)
            self.ax.set_global()
            self.redraw_map()

        self.map_toolbar.home = safe_home

        # Barra livelli mappa (checkbox offline + filtro città per abitanti)
        layers_bar = ttk.Frame(self.right_frame, padding=(4, 2))
        layers_bar.pack(side=tk.TOP, fill=tk.X)

        self.var_show_borders = tk.BooleanVar(value=self.config.get("show_borders", False))
        self.var_show_lakes = tk.BooleanVar(value=self.config.get("show_lakes", False))
        self.var_show_rivers = tk.BooleanVar(value=self.config.get("show_rivers", False))
        self.var_show_cities = tk.BooleanVar(value=self.config.get("show_cities", False))
        self.var_city_pop = tk.StringVar(value=self.config.get("city_pop", "5M+"))

        ttk.Checkbutton(layers_bar, text="Confini", variable=self.var_show_borders, command=self.redraw_map).pack(side=tk.LEFT, padx=4)
        ttk.Checkbutton(layers_bar, text="Laghi", variable=self.var_show_lakes, command=self.redraw_map).pack(side=tk.LEFT, padx=4)
        ttk.Checkbutton(layers_bar, text="Fiumi", variable=self.var_show_rivers, command=self.redraw_map).pack(side=tk.LEFT, padx=4)
        ttk.Checkbutton(layers_bar, text="Città", variable=self.var_show_cities, command=self.redraw_map).pack(side=tk.LEFT, padx=4)

        ttk.Label(layers_bar, text="Min abitanti:").pack(side=tk.LEFT, padx=(8, 2))
        cmb_pop = ttk.Combobox(
            layers_bar,
            textvariable=self.var_city_pop,
            values=["1k+", "10k+","50k+", "100k+", "500k+", "1M+", "3M+", "5M+"],
            width=7,
            state="readonly",
        )
        cmb_pop.pack(side=tk.LEFT)
        cmb_pop.bind("<<ComboboxSelected>>", lambda e: self.redraw_map())

        self._cities_cache = None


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

    # Helper per caricare una sola volta le città Natural Earth offline in memoria
    # Carica lo shapefile città (in cartopy_cache) con avviso in barra di stato

    def _get_cities_data(self):
        if self._cities_cache is None:
            if hasattr(self, "lbl_status"):
                self.lbl_status.config(
                    text="Caricamento/download dataset città (Natural Earth)...",
                    foreground="blue",
                )
                self.root.update_idletasks()
            shp_path = shpreader.natural_earth(
                resolution="10m", category="cultural", name="populated_places"
            )
            reader = shpreader.Reader(shp_path)
            self._cities_cache = [
                (
                    rec.geometry.x,
                    rec.geometry.y,
                    rec.attributes.get("NAME", ""),
                    rec.attributes.get("POP_MAX", 0) or 0,
                )
                for rec in reader.records()
            ]
            if hasattr(self, "lbl_status"):
                self.lbl_status.config(text="Mappa pronta.", foreground="green")
        return self._cities_cache

    # Ridisegna mappa mantenendo lo zoom, con livelli configurabili e città offline
    def redraw_map(self):
        """Disegna la mappa offline con livelli attivabili, confini nitidi e città filtrate."""
        # Salva lo zoom corrente se la mappa è già stata disegnata
        had_axes = hasattr(self, "ax") and self.ax.has_data()
        prev_xlim = self.ax.get_xlim() if had_axes else None
        prev_ylim = self.ax.get_ylim() if had_axes else None

        self.ax.clear()

        # Sfondo base pulito
        self.ax.add_feature(cfeature.LAND, facecolor="#f4f3ef")
        self.ax.add_feature(cfeature.OCEAN, facecolor="#cde0f5")

        if self.var_show_lakes.get():
            self.ax.add_feature(
                cfeature.LAKES, facecolor="#9cc2eb", edgecolor="#4f86c6", linewidth=0.35
            )
        if self.var_show_rivers.get():
            self.ax.add_feature(
                cfeature.RIVERS, edgecolor="#3b82c4", linewidth=0.55, zorder=2
            )

        self.ax.add_feature(cfeature.COASTLINE, edgecolor="#222222", linewidth=0.5, zorder=3)

        if self.var_show_borders.get():
            # Confini ben distinti dai fiumi: scuri, tratteggiati e più spessi
            self.ax.add_feature(
                cfeature.BORDERS, linestyle="-", edgecolor="#333333", linewidth=0.9, zorder=3
            )

        # Ripristina zoom oppure mostra il globo intero al primo avvio
        if prev_xlim and prev_ylim and (prev_xlim != (0.0, 1.0)):
            self.ax.set_xlim(prev_xlim)
            self.ax.set_ylim(prev_ylim)
        else:
            self.ax.set_global()

        # Città filtrate per numero minimo di abitanti e visibili nell'inquadratura
        if self.var_show_cities.get():
            pop_thresholds = {
                "1k+": 1_000,
                "10k+": 10_000,
                "50k+": 50_000,
                "100k+": 100_000,
                "500k+": 500_000,
                "1M+": 1_000_000,
                "3M+": 3_000_000,
                "5M+": 5_000_000,
            }
            min_pop = pop_thresholds.get(self.var_city_pop.get(), 3_000_000)
            xmin, xmax = self.ax.get_xlim()
            ymin, ymax = self.ax.get_ylim()

            for lon, lat, name, pop in self._get_cities_data():
                if pop >= min_pop and xmin <= lon <= xmax and ymin <= lat <= ymax:
                    self.ax.plot(
                        lon, lat, marker="o", markersize=2.8,
                        color="#222222", transform=ccrs.PlateCarree(),
                        zorder=4, clip_on=True,
                    )
                    self.ax.text(
                        lon + 0.08, lat + 0.06, name,
                        fontsize=7, color="#1a1a1a",
                        transform=ccrs.PlateCarree(),
                        zorder=4, clip_on=True,
                    )

        model_name = self.cmb_model.get()
        try:
            north = float(self.ent_north.get())
            west = float(self.ent_west.get())

            if "Open-Meteo" in model_name:
                self.ax.plot(
                    west, north, marker="o", markersize=8,
                    color="#0066cc", markeredgecolor="white", markeredgewidth=1.2,
                    transform=ccrs.PlateCarree(), zorder=5,
                )
            else:
                south = float(self.ent_south.get())
                east = float(self.ent_east.get())
                # SOLO bordo rosso senza fill rosa, così non sporca la mappa quando si zooma
                self.ax.plot(
                    [west, east, east, west, west],
                    [north, north, south, south, north],
                    color="#d62828", linewidth=1.6, transform=ccrs.PlateCarree(), zorder=5,
                )
        except ValueError:
            pass

        self.ax.gridlines(draw_labels=True, linestyle=":", alpha=0.35, dms=True)
        self.canvas_map.draw()

    # Disattiva automaticamente zoom/pan sulla toolbar quando si avvia la selezione su mappa
    def enable_map_selection(self):
        if hasattr(self, "map_toolbar"):
            if self.map_toolbar.mode == "zoom rect":
                self.map_toolbar.zoom()
            elif self.map_toolbar.mode == "pan/zoom":
                self.map_toolbar.pan()
            self.map_toolbar.mode = ""

        model_name = self.cmb_model.get()
        if "ICON-EU" in model_name:
            return
        self.click_coords.clear()
        if "Open-Meteo" in model_name:
            self.click_step = 1
            self.btn_select_map.config(text="💧 Click 1/1: Seleziona Punto")
            self.lbl_status.config(text="Fai click sulla mappa per il punto Open-Meteo...", foreground="blue")
            print("[DEBUG] Modalità pipetta Open-Meteo attivata.")
        else:
            self.click_step = 1
            self.btn_select_map.config(text="Click 1/2: Seleziona Nord-Ovest")
            self.lbl_status.config(text="Fai click sulla mappa per l'angolo Nord-Ovest...", foreground="blue")
            print("[DEBUG] Modalità selezione mappa attivata: Attesa Click 1.")

    def on_map_click(self, event):
        """Gestisce il click singolo (Open-Meteo) o doppio (bounding box) sulla mappa."""
        # Ignora i click quando è attivo zoom/pan nella toolbar
        if hasattr(self, "map_toolbar") and self.map_toolbar.mode != "":
            return
        if event.xdata is None or event.ydata is None:
            return
        model_name = self.cmb_model.get()
        if "ICON-EU" in model_name:
            return

        lon, lat = event.xdata, event.ydata
        print(f"[DEBUG] Click rilevato su mappa: Lat={lat:.2f}, Lon={lon:.2f}")

        # Mantiene l'etichetta 1 Click anche dopo aver selezionato il punto Open-Meteo
        if "Open-Meteo" in model_name and self.click_step == 1:
            self.ent_north.delete(0, tk.END); self.ent_north.insert(0, f"{lat:.4f}")
            self.ent_west.delete(0, tk.END); self.ent_west.insert(0, f"{lon:.4f}")
            self.click_step = 0
            self.btn_select_map.config(text="💧 Seleziona Punto (1 Click)")
            self.lbl_status.config(text=f"Punto Open-Meteo impostato: {lat:.4f}°N, {lon:.4f}°E", foreground="green")
            self.redraw_map()
            return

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
        run_download(self)

    def save_current_settings(self, show_feedback=False):
        save_current_settings(self, show_feedback=show_feedback)

    def apri_in_vortex(self):
        ViewerLauncher.open_vortex(self)

    def apri_in_grads(self):
        ViewerLauncher.open_grads(self)

    def apri_in_xygrib(self):
        ViewerLauncher.open_xygrib(self)

    def on_closing(self):
        self.save_current_settings(show_feedback=False)
        self.root.destroy()
