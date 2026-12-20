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
        self.root.title("Weather GRIB2 Downloader v4.2 (GFS / AIGFS / CFSv2 / WW3 / ICON-EU) + Vortex Analyzer [Beta]")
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
