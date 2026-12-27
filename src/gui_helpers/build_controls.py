# Weather GRIB2 Downloader
# Copyright (C) 2026 Enrico
#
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

import os
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox, simpledialog
from .saved_points_manager import SavedPointsManager

def build_controls(self):
    # 1. Modello Meteorologico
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
            "CFSv2 (Herbie Cloud)",
            "CFSv2 Monthly (Herbie Cloud)",  # intergrazione dati monthly
            "WW3 (NOAA WaveWatch III)",
            "ICON-EU (DWD OpenData)",
            "GFS + WW3 (Atmosfera & Onde)",
            "Open-Meteo (Best Match)",
            "Open-Meteo (ICON-EU)",
            "Open-Meteo (GFS+WW3)",
            "Open-Meteo (ECMWF)",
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

    # Separatore e riga Punti Salvati (CSV locale)
    ttk.Separator(lbl_area, orient="horizontal").grid(
        row=6, column=0, columnspan=2, sticky="ew", pady=(6, 4)
    )

    self.points_manager = SavedPointsManager()

    saved_row = ttk.Frame(lbl_area)
    saved_row.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 2))

    ttk.Label(saved_row, text="Punti:").pack(side=tk.LEFT, padx=(0, 4))

    self.var_saved_point = tk.StringVar()
    self.cmb_saved_points = ttk.Combobox(
        saved_row,
        textvariable=self.var_saved_point,
        state="readonly",
        width=14,
    )
    self.cmb_saved_points.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

    def _refresh_saved_points(select_name=None):
        pts = self.points_manager.load_all()
        self.cmb_saved_points["values"] = list(pts.keys())
        if select_name and select_name in pts:
            self.var_saved_point.set(select_name)
        elif not pts:
            self.var_saved_point.set("")

    def _on_select_saved_point(event=None):
        name = self.var_saved_point.get()
        pts = self.points_manager.load_all()
        if name not in pts:
            return
        lat, lon = pts[name]
        self.ent_north.delete(0, tk.END)
        self.ent_north.insert(0, f"{lat:.4f}")
        self.ent_west.delete(0, tk.END)
        self.ent_west.insert(0, f"{lon:.4f}")
        self.lbl_status.config(
            text=f"Punto caricato: {name} ({lat:.4f}°N, {lon:.4f}°E)",
            foreground="green",
        )
        self.redraw_map()

    def _on_save_current_point():
        try:
            lat = float(self.ent_north.get().strip())
            lon = float(self.ent_west.get().strip())
        except ValueError:
            messagebox.showwarning(
                "Coordinate non valide",
                "Inserisci valori numerici validi in North (Lat) e West (Lon).",
            )
            return

        name = simpledialog.askstring(
            "Salva punto",
            f"Nome per ({lat:.4f}, {lon:.4f}):",
            parent=self.root,
        )
        if not name or not name.strip():
            return
        name = name.strip()
        self.points_manager.save_point(name, lat, lon)
        _refresh_saved_points(select_name=name)
        self.lbl_status.config(
            text=f"Punto salvato: {name}", foreground="green"
        )
        self.redraw_map()

    def _on_delete_saved_point():
        name = self.var_saved_point.get()
        if not name:
            return
        if messagebox.askyesno(
            "Elimina punto", f"Eliminare '{name}' dai punti salvati?"
        ):
            self.points_manager.delete_point(name)
            _refresh_saved_points()
            self.lbl_status.config(
                text=f"Punto eliminato: {name}", foreground="blue"
            )
            self.redraw_map()

    self.cmb_saved_points.bind("<<ComboboxSelected>>", _on_select_saved_point)

    ttk.Button(
        saved_row, text="💾", width=3, command=_on_save_current_point
    ).pack(side=tk.LEFT, padx=(0, 2))
    ttk.Button(
        saved_row, text="🗑", width=3, command=_on_delete_saved_point
    ).pack(side=tk.LEFT)

    _refresh_saved_points()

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

    self.lbl_start_h = ttk.Label(lbl_time, text="Ore Passate:")
    self.lbl_start_h.grid(row=0, column=0, sticky="e")
    self.ent_start_h = ttk.Entry(lbl_time, width=6)
    self.ent_start_h.insert(0, self.config.get("start_h", "-18"))
    self.ent_start_h.grid(row=0, column=1, padx=5, pady=2)

    self.lbl_end_h = ttk.Label(lbl_time, text="Ore Future:")
    self.lbl_end_h.grid(row=1, column=0, sticky="e")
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

    # Pulsante download grib2 data
    self.btn_download = ttk.Button(
        lbl_action,
        text="⚡ AVVIA DOWNLOAD GRIB2",
        command=self.start_download_thread,
    )
    self.btn_download.pack(fill=tk.X, pady=3)

    # Pulsante apri in GRADS
    self.btn_grads = ttk.Button(
        lbl_action,
        text="📊 VISUALIZZA IN GRADS",
        command=self.apri_in_grads,
        state=tk.DISABLED,
    )
    self.btn_grads.pack(fill=tk.X, pady=3)

    # Pulsante apri in VORTEX ANALYZER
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
