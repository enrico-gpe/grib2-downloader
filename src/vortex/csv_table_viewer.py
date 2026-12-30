# csv_table_viewer.py
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer

import csv
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import matplotlib.dates as mdates
from matplotlib.figure import Figure

VAR_LABELS = {
    "time": "time",
    # Onde
    "wave_height": "Wave Height (HTSGW) [m]",
    "wave_direction": "Wave Dir (DIRPW) [°]",
    "wave_period": "Wave Period (PERPW) [s]",
    "swell_wave_height": "Swell Height (SWELL) [m]",
    "swell_wave_direction": "Swell Dir (SWDIR) [°]",
    "swell_wave_period": "Swell Period (SWPER) [s]",
    "wind_wave_height": "Wind Wave Height (WVHGT) [m]",
    "wind_wave_direction": "Wind Wave Dir (WVDIR) [°]",
    "wind_wave_period": "Wind Wave Period (WVPER) [s]",
    # Atmosfera (stesse unità del meteogramma)
    "temperature_2m": "Temperature (2 m) [°C]",
    "dew_point_2m": "Dew Point (2 m) [°C]",
    "relative_humidity_2m": "Relative Humidity (2 m) [%]",
    "pressure_msl": "Pressure (MSL) [hPa]",
    "freezing_level_height": "Isotherm 0°C [m]",
    "wind_speed_10m": "Wind Speed (10 m) [km/h]",
    "wind_direction_10m": "Wind Dir (10 m) [°]",
    "wind_gusts_10m": "Wind Gusts (10 m) [km/h]",
    "cape": "CAPE (surface) [J/kg]",
    "convective_inhibition": "CIN (surface) [J/kg]",
    "precipitation": "Precipitation [mm]",
    "rain": "Rain [mm]",
    "showers": "Showers [mm]",
    "snowfall": "Snowfall [cm]",
    "cloud_cover": "Cloud Cover [%]",
}

class CsvTableFrame(ttk.Frame):
    """Visualizzatore tabellare e grafico per serie orarie CSV di Open-Meteo."""

    def __init__(self, master, csv_path, model_name=None):
        super().__init__(master, padding=8)
        self.csv_path = csv_path
        self.model_name = (model_name or "").strip()
        self.times = []
        self.series = {}
        self.numeric_cols = []
        self._build_ui()
        self._load_csv()

    def _format_meta(self, lat=None, lon=None, elev=None):
        parts = []
        if lat is not None:
            try:
                lat_f = float(lat)
                ns = "N" if lat_f >= 0 else "S"
                parts.append(f"Lat: {abs(lat_f):.4f}° {ns}")
            except (ValueError, TypeError):
                parts.append(f"Lat: {lat}")
        if lon is not None:
            try:
                lon_f = float(lon)
                ew = "E" if lon_f >= 0 else "W"
                parts.append(f"Lon: {abs(lon_f):.4f}° {ew}")
            except (ValueError, TypeError):
                parts.append(f"Lon: {lon}")
        if elev is not None and str(elev).strip() != "":
            try:
                parts.append(f"Quota: {float(elev):.0f} m")
            except (ValueError, TypeError):
                parts.append(f"Quota: {elev}")
        return "   |   ".join(parts)

    def _build_ui(self):
        header = ttk.Frame(self)
        header.pack(fill=tk.X, pady=(0, 6))

        left_hdr = ttk.Frame(header)
        left_hdr.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Label(
            left_hdr,
            text=f"File: {os.path.basename(self.csv_path)}",
            font=("TkDefaultFont", 10, "bold"),
        ).pack(anchor="w")

        self.lbl_meta = ttk.Label(
            left_hdr,
            text="",
            foreground="#0b5ed7",
            font=("TkDefaultFont", 9),
        )
        self.lbl_meta.pack(anchor="w")

        self.lbl_count = ttk.Label(header, text="", foreground="gray")
        self.lbl_count.pack(side=tk.RIGHT, anchor="n")

        # Notebook con due schede: Tabella Dati e Grafici
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # --- Scheda 1: Tabella Dati ---
        tab_table = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(tab_table, text="Tabella Dati")

        self.tree = ttk.Treeview(tab_table, show="headings")
        vsb = ttk.Scrollbar(tab_table, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tab_table, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        tab_table.rowconfigure(0, weight=1)
        tab_table.columnconfigure(0, weight=1)

        # --- Scheda 2: Grafici ---
        tab_plot = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(tab_plot, text="Grafici")

        controls = ttk.Frame(tab_plot)
        controls.pack(fill=tk.X, pady=(0, 4))

        ttk.Label(controls, text="Asse Y1:").pack(side=tk.LEFT, padx=(0, 4))
        self.var_y1 = tk.StringVar()
        self.cmb_y1 = ttk.Combobox(controls, textvariable=self.var_y1, state="readonly", width=26)
        self.cmb_y1.pack(side=tk.LEFT, padx=(0, 12))
        self.cmb_y1.bind("<<ComboboxSelected>>", lambda e: self._update_plot())

        ttk.Label(controls, text="Asse Y2 (opz.):").pack(side=tk.LEFT, padx=(0, 4))
        self.var_y2 = tk.StringVar(value="Nessuno")
        self.cmb_y2 = ttk.Combobox(controls, textvariable=self.var_y2, state="readonly", width=26)
        self.cmb_y2.pack(side=tk.LEFT, padx=(0, 12))
        self.cmb_y2.bind("<<ComboboxSelected>>", lambda e: self._update_plot())

        self.fig = Figure(figsize=(8, 4.5), dpi=100)
        self.ax1 = self.fig.add_subplot(111)
        self.ax2 = None

        self.canvas = FigureCanvasTkAgg(self.fig, master=tab_plot)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.toolbar = NavigationToolbar2Tk(self.canvas, tab_plot)
        self.toolbar.update()

    # --- Scheda 3: Meteogramma ---
        tab_meteo = ttk.Frame(self.notebook, padding=4)
        self.notebook.add(tab_meteo, text="Meteogramma")

        self.meteo_canvas = tk.Canvas(tab_meteo, bg="white", highlightthickness=0)
        m_vsb = ttk.Scrollbar(tab_meteo, orient="vertical", command=self.meteo_canvas.yview)
        m_hsb = ttk.Scrollbar(tab_meteo, orient="horizontal", command=self.meteo_canvas.xview)
        self.meteo_canvas.configure(yscrollcommand=m_vsb.set, xscrollcommand=m_hsb.set)

        self.meteo_canvas.grid(row=0, column=0, sticky="nsew")
        m_vsb.grid(row=0, column=1, sticky="ns")
        m_hsb.grid(row=1, column=0, sticky="ew")

        tab_meteo.rowconfigure(0, weight=1)
        tab_meteo.columnconfigure(0, weight=1)

    def _parse_time(self, raw):
        for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(raw.strip(), fmt)
            except ValueError:
                continue
        return None

    def _is_bar_var(self, col_name):
        low = col_name.lower()
        return any(k in low for k in ("precip", "rain", "snow", "showers"))

    def _is_wave_height(self, col_name):
        low = col_name.lower()
        return "wave_height" in low or low in ("htsgw", "swell", "wvhgt")

    def _is_dir_var(self, col_name):
        low = col_name.lower()
        return "direction" in low or low in ("dirpw", "swdir", "wvdir")

    def _pretty_label(self, col_name):
        return VAR_LABELS.get(col_name, col_name)

    def _load_csv(self):
        with open(self.csv_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            self.lbl_count.config(text="File CSV vuoto")
            return

        columns = rows[0]
        data_rows = rows[1:]

        # Estrae metadati (Lat, Lon, Elevation) se presenti nel CSV
        meta_lat = meta_lon = meta_elev = None

        # Caso A: Open-Meteo raw con blocco metadati in testa (prima della riga "time,...")
        if "latitude" in [c.strip().lower() for c in rows[0]] and "time" not in [c.strip().lower() for c in rows[0]]:
            meta_cols = [c.strip().lower() for c in rows[0]]
            meta_vals = rows[1] if len(rows) > 1 else []
            for key, target in (("latitude", "lat"), ("longitude", "lon"), ("elevation", "elev")):
                if key in meta_cols:
                    idx = meta_cols.index(key)
                    if idx < len(meta_vals):
                        if target == "lat": meta_lat = meta_vals[idx]
                        elif target == "lon": meta_lon = meta_vals[idx]
                        elif target == "elev": meta_elev = meta_vals[idx]
            # Salta le righe metadati + eventuale riga vuota per arrivare all'header dati
            start_idx = 2
            while start_idx < len(rows) and not any(cell.strip() for cell in rows[start_idx]):
                start_idx += 1
            columns = rows[start_idx] if start_idx < len(rows) else []
            data_rows = rows[start_idx + 1:] if start_idx + 1 < len(rows) else []
        else:
            # Caso B: latitude, longitude, elevation sono colonne della tabella dati
            columns = rows[0]
            data_rows = rows[1:]
            lower_cols = [c.strip().lower() for c in columns]
            if data_rows:
                first_row = data_rows[0]
                if "latitude" in lower_cols:
                    idx = lower_cols.index("latitude")
                    if idx < len(first_row): meta_lat = first_row[idx]
                if "longitude" in lower_cols:
                    idx = lower_cols.index("longitude")
                    if idx < len(first_row): meta_lon = first_row[idx]
                if "elevation" in lower_cols:
                    idx = lower_cols.index("elevation")
                    if idx < len(first_row): meta_elev = first_row[idx]

        meta_text = self._format_meta(meta_lat, meta_lon, meta_elev)
        self.lbl_meta.config(text=meta_text if meta_text else "Coordinate/quota non presenti nel CSV")
        # Popola la tabella
        self.tree["columns"] = columns
        for col in columns:
            lbl = self._pretty_label(col)
            self.tree.heading(col, text=lbl)
            width = 140 if col == "time" else max(115, len(lbl) * 7 + 16)
            self.tree.column(col, width=width, anchor="center", stretch=False)

        for r in data_rows:
            self.tree.insert("", tk.END, values=r)

        self.lbl_count.config(text=f"{len(data_rows)} righe | {len(columns)} colonne")

        # Estrae dati per i grafici
        time_idx = columns.index("time") if "time" in columns else 0
        self.times = []
        raw_series = {col: [] for idx, col in enumerate(columns) if idx != time_idx}

        for r in data_rows:
            if len(r) < len(columns):
                continue
            dt = self._parse_time(r[time_idx])
            self.times.append(dt if dt is not None else len(self.times))
            for idx, col in enumerate(columns):
                if idx == time_idx:
                    continue
                try:
                    raw_series[col].append(float(r[idx]))
                except (ValueError, TypeError):
                    raw_series[col].append(float("nan"))

        # Mantiene solo le colonne che contengono almeno un numero valido
        self.numeric_cols = []

        empty_cols = [col for col, vals in raw_series.items() if not any(v == v for v in vals)]
        if empty_cols:
            has_empty_wave = any("wave" in c.lower() for c in empty_cols)
            suffix = " | onde non disponibili (terraferma)" if has_empty_wave else f" | {len(empty_cols)} col. vuote"
            self.lbl_count.config(text=f"{len(data_rows)} righe | {len(columns)} colonne{suffix}")

        self.series = {}
        for col, vals in raw_series.items():
            if any(v == v for v in vals):  # esclude liste di soli NaN
                self.numeric_cols.append(col)
                self.series[col] = vals

        if self.numeric_cols:
            self._label_to_col = {self._pretty_label(c): c for c in self.numeric_cols}
            pretty_vals = list(self._label_to_col.keys())
            self.cmb_y1["values"] = pretty_vals
            self.cmb_y2["values"] = ["Nessuno"] + pretty_vals
            self.var_y1.set(pretty_vals[0])
            self.var_y2.set("Nessuno")
            self._update_plot()

        self._build_meteogram()

    def _update_plot(self):
        col1 = getattr(self, "_label_to_col", {}).get(self.var_y1.get(), self.var_y1.get())
        raw_y2 = self.var_y2.get()
        col2 = "Nessuno" if raw_y2 == "Nessuno" else getattr(self, "_label_to_col", {}).get(raw_y2, raw_y2)
        if not col1 or col1 not in self.series:
            return
        if not col1 or col1 not in self.series:
            return

        if self.ax2 is not None:
            self.ax2.remove()
            self.ax2 = None
        self.ax1.clear()

        x = self.times
        y1 = self.series[col1]
        is_datetime = bool(x) and isinstance(x[0], datetime)

        label1 = self._pretty_label(col1)
        if self._is_bar_var(col1):
            c1 = "#2a7de1"
            bar_width = 0.035 if is_datetime else 0.7
            self.ax1.bar(x, y1, width=bar_width, color=c1, alpha=0.65, label=label1)
        elif self._is_wave_height(col1):
            c1 = "#0077b6"
            self.ax1.plot(x, y1, color=c1, linewidth=1.8, label=label1)
            self.ax1.fill_between(x, y1, 0, color="#00b4d8", alpha=0.22)
        else:
            c1 = "#d62828"
            self.ax1.plot(x, y1, color=c1, linewidth=1.8, label=label1)

        if self._is_dir_var(col1):
            self.ax1.set_ylim(0, 360)
            self.ax1.set_yticks([0, 90, 180, 270, 360])
            self.ax1.set_yticklabels(["0° N", "90° E", "180° S", "270° W", "360° N"])

        self.ax1.set_ylabel(label1, color=c1)
        self.ax1.tick_params(axis="y", labelcolor=c1)
        self.ax1.grid(True, linestyle=":", alpha=0.5)

        lines, labels = self.ax1.get_legend_handles_labels()

        if col2 and col2 != "Nessuno" and col2 in self.series:
            y2 = self.series[col2]
            self.ax2 = self.ax1.twinx()
            label2 = self._pretty_label(col2)
            c2 = "#1d6fb8" if not self._is_bar_var(col1) else "#2b9348"

            if self._is_bar_var(col2):
                bar_width = 0.035 if is_datetime else 0.7
                self.ax2.bar(x, y2, width=bar_width, color=c2, alpha=0.45, label=label2)
            elif self._is_wave_height(col2):
                c2 = "#0096c7"
                self.ax2.plot(x, y2, color=c2, linewidth=1.6, linestyle="--", label=label2)
                self.ax2.fill_between(x, y2, 0, color="#00b4d8", alpha=0.14)
            else:
                self.ax2.plot(x, y2, color=c2, linewidth=1.6, linestyle="--", label=label2)

            if self._is_dir_var(col2):
                self.ax2.set_ylim(0, 360)
                self.ax2.set_yticks([0, 90, 180, 270, 360])
                self.ax2.set_yticklabels(["0° N", "90° E", "180° S", "270° W", "360° N"])

            self.ax2.set_ylabel(label2, color=c2)
            self.ax2.tick_params(axis="y", labelcolor=c2)

            l2, lab2 = self.ax2.get_legend_handles_labels()
            lines += l2
            labels += lab2

        if is_datetime:
            self.ax1.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %H:%M"))
            self.fig.autofmt_xdate(rotation=25, ha="right")

        self.ax1.legend(lines, labels, loc="upper left", fontsize=8)
        plot_title = (
            f"{self.model_name} - {os.path.basename(self.csv_path)}"
            if self.model_name
            else os.path.basename(self.csv_path)
        )
        self.ax1.set_title(plot_title, fontsize=10)
        self.fig.tight_layout()
        self.canvas.draw()

    def _dir_arrow(self, deg):
        """Converte i gradi (provenienza meteo) in una freccia Unicode direzionale."""
        if deg is None or deg != deg:
            return ""
        # La freccia punta dove VA il moto (oppure +180° rispetto alla provenienza)
        arrows = ["↓", "↙", "←", "↖", "↑", "↗", "→", "↘"]
        idx = int(((deg % 360) + 22.5) // 45) % 8
        return arrows[idx]

    def _color_for_value(self, kind, val):
        """Restituisce colore sfondo cella (esadecimale) e colore testo per tipo parametro."""
        if val is None or val != val:
            return "#ffffff", "#666666"
        if kind == "temp":
            if val < 0: return "#6ea8fe", "#000000"
            if val < 8: return "#a8d8ff", "#000000"
            if val < 15: return "#b5f07d", "#000000"
            if val < 22: return "#ffe066", "#000000"
            if val < 28: return "#ffa94d", "#000000"
            return "#ff6b6b", "#000000"
        if kind == "gap":
            if val < 1.5: return "#8c8c64", "#ffffff"
            if val < 3.0: return "#a9a980", "#000000"
            return "#d8f5a2", "#000000"
        if kind == "rh":
            if val >= 90: return "#1d6fb8", "#ffffff"
            if val >= 75: return "#4dabf7", "#000000"
            return "#d0ebff", "#000000"
        if kind == "msl":
            if val < 995: return "#69db7c", "#000000"
            if val < 1010: return "#a9e34b", "#000000"
            if val < 1022: return "#ffe066", "#000000"
            return "#ffa94d", "#000000"
        if kind == "wave":
            if val < 0.5: return "#d0ebff", "#000000"
            if val < 1.5: return "#b5f07d", "#000000"
            if val < 2.5: return "#ffe066", "#000000"
            if val < 4.0: return "#ffc000", "#000000"
            return "#ff6b6b", "#ffffff"
        if kind == "cape":
            if val < 10: return "#e9ecef", "#000000"
            if val < 300: return "#ffe066", "#000000"
            if val < 1000: return "#ffa94d", "#000000"
            return "#ff6b6b", "#ffffff"
        if kind == "cin":
            if val < -50: return "#0b5ed7", "#ffffff"
            if val < 0: return "#1d6fb8", "#ffffff"
            return "#2b6cb0", "#ffffff"
        if kind == "iso0":
            if val < 1500: return "#a8d8ff", "#000000"
            if val < 2500: return "#fff34d", "#000000"
            return "#ffd43b", "#000000"
        if kind == "precip":
            if val <= 0: return "#ffffff", "#888888"
            if val < 1.0: return "#d0ebff", "#000000"
            if val < 5.0: return "#74c0fc", "#000000"
            if val < 15.0: return "#228be6", "#ffffff"
            return "#1864ab", "#ffffff"
        if kind == "snow":
            if val <= 0: return "#ffffff", "#888888"
            if val < 1.0: return "#e7f5ff", "#000000"
            if val < 5.0: return "#a5d8ff", "#000000"
            return "#4dabf7", "#000000"
        if kind == "cloud":
            if val < 20: return "#fff9db", "#000000"
            if val < 50: return "#e9ecef", "#000000"
            if val < 80: return "#ced4da", "#000000"
            return "#868e96", "#ffffff"
        if kind == "gust":
            if val < 25: return "#f8f9fa", "#000000"
            if val < 45: return "#ffe066", "#000000"
            if val < 70: return "#ffa94d", "#000000"
            return "#ff6b6b", "#ffffff"
        return "#f8f9fa", "#000000"

    def _build_meteogram(self):
        """Disegna una matrice oraria colorata in stile XyGrib sul Canvas."""
        c = self.meteo_canvas
        c.delete("all")
        n = len(self.times)
        if n == 0:
            return

        label_w = 175
        cell_w = 64
        row_h_std = 26
        row_h_wave = 56
        label_w = 175
        cell_w = 64
        row_h_std = 26
        row_h_wave = 56
        day_h = 22
        hour_h = 22
        header_h = day_h + hour_h

        def get_val(col, i):
            vals = self.series.get(col)
            if vals is None or i >= len(vals):
                return float("nan")
            return vals[i]

        # Definizione righe da mostrare (solo quelle presenti nel CSV)
        rows_spec = []
        if "temperature_2m" in self.series:
            rows_spec.append(("Temperature (2 m)", "temp", row_h_std, lambda i: (get_val("temperature_2m", i), f"{get_val('temperature_2m', i):.1f}°C")))
        if "temperature_2m" in self.series and "dew_point_2m" in self.series:
            rows_spec.append(("Gap temp-dew (2 m)", "gap", row_h_std, lambda i: (
                get_val("temperature_2m", i) - get_val("dew_point_2m", i),
                f"{get_val('temperature_2m', i) - get_val('dew_point_2m', i):.1f}°C"
            )))
        if "freezing_level_height" in self.series:
            rows_spec.append(("Isotherm 0°C", "iso0", row_h_std, lambda i: (get_val("freezing_level_height", i), f"{get_val('freezing_level_height', i):.0f} m")))
        if "pressure_msl" in self.series:
            rows_spec.append(("Pressure (MSL)", "msl", row_h_std, lambda i: (get_val("pressure_msl", i), f"{get_val('pressure_msl', i):.1f} hPa")))

        # Riga vento 10m con freccia direzionale (utile anche sulla terraferma!)
        if "wind_direction_10m" in self.series or "wind_speed_10m" in self.series:
            rows_spec.append(("Wind (10 m)", "plain", row_h_wave, lambda i: (
                get_val("wind_speed_10m", i),
                f"{self._dir_arrow(get_val('wind_direction_10m', i))}\n"
                f"{get_val('wind_speed_10m', i):.1f} km/h\n"
                f"{get_val('wind_direction_10m', i):.0f}°"
            )))
        if "wind_gusts_10m" in self.series:
            rows_spec.append(("Wind gusts (10 m)", "gust", row_h_std, lambda i: (
                get_val("wind_gusts_10m", i),
                f"{get_val('wind_gusts_10m', i):.1f} km/h"
            )))

        if "precipitation" in self.series:
            rows_spec.append(("Precipitation", "precip", row_h_std, lambda i: (get_val("precipitation", i), f"{get_val('precipitation', i):.1f} mm")))
        if "rain" in self.series:
            rows_spec.append(("Rain", "precip", row_h_std, lambda i: (get_val("rain", i), f"{get_val('rain', i):.1f} mm")))
        if "showers" in self.series:
            rows_spec.append(("Showers", "precip", row_h_std, lambda i: (get_val("showers", i), f"{get_val('showers', i):.1f} mm")))
        if "snowfall" in self.series:
            rows_spec.append(("Snowfall", "snow", row_h_std, lambda i: (get_val("snowfall", i), f"{get_val('snowfall', i):.1f} cm")))
        if "cloud_cover" in self.series:
            rows_spec.append(("Cloud cover", "cloud", row_h_std, lambda i: (get_val("cloud_cover", i), f"{get_val('cloud_cover', i):.0f} %")))

        # Righe onde composite
        if "swell_wave_height" in self.series:
            rows_spec.append(("Swell", "wave", row_h_wave, lambda i: (
                get_val("swell_wave_height", i),
                f"{self._dir_arrow(get_val('swell_wave_direction', i))}\n{get_val('swell_wave_height', i):.1f} m\n{get_val('swell_wave_direction', i):.0f}° | {get_val('swell_wave_period', i):.0f} s"
            )))
        if "wave_direction" in self.series or "wave_period" in self.series:
            rows_spec.append(("Primary wave", "plain", row_h_wave, lambda i: (
                get_val("wave_height", i),
                f"{self._dir_arrow(get_val('wave_direction', i))}\n{get_val('wave_direction', i):.0f}°\n{get_val('wave_period', i):.0f} s"
            )))
        if "wind_wave_height" in self.series:
            rows_spec.append(("Wind wave", "wave", row_h_wave, lambda i: (
                get_val("wind_wave_height", i),
                f"{self._dir_arrow(get_val('wind_wave_direction', i))}\n{get_val('wind_wave_height', i):.1f} m\n{get_val('wind_wave_direction', i):.0f}° | {get_val('wind_wave_period', i):.0f} s"
            )))
        if "wave_height" in self.series:
            rows_spec.append(("Significant wave", "wave", row_h_std, lambda i: (get_val("wave_height", i), f"{get_val('wave_height', i):.1f} m")))

        if "cape" in self.series:
            rows_spec.append(("CAPE (surface)", "cape", row_h_std, lambda i: (get_val("cape", i), f"{get_val('cape', i):.0f} J/kg")))
        if "convective_inhibition" in self.series:
            rows_spec.append(("CIN (surface)", "cin", row_h_std, lambda i: (get_val("convective_inhibition", i), f"{get_val('convective_inhibition', i):.0f} J/kg")))
        if "relative_humidity_2m" in self.series:
            rows_spec.append(("Relative humidity", "rh", row_h_std, lambda i: (get_val("relative_humidity_2m", i), f"{get_val('relative_humidity_2m', i):.0f} %")))
        if "dew_point_2m" in self.series:
            rows_spec.append(("Dew point (2 m)", "temp", row_h_std, lambda i: (get_val("dew_point_2m", i), f"{get_val('dew_point_2m', i):.1f}°C")))

        # Intestazione oraria
        # --- Intestazione a 2 righe: Giorni raggruppati + Ore ---
        c.create_rectangle(0, 0, label_w, header_h, fill="#d0d4f7", outline="#666666")
        c.create_text(
            label_w // 2, header_h // 2,
            text="Parametro / Data - Ora",
            font=("TkDefaultFont", 8, "bold"),
            justify="center",
        )

        # Raggruppa gli indici consecutivi che appartengono allo stesso giorno
        day_groups = []
        for i, dt in enumerate(self.times):
            day_key = dt.strftime("%a %d/%m") if isinstance(dt, datetime) else ""
            if day_groups and day_groups[-1][0] == day_key:
                day_groups[-1][2] = i  # aggiorna indice di fine
            else:
                day_groups.append([day_key, i, i])

        day_start_indices = {start for _, start, _ in day_groups if start > 0}

        # Riga 1: Giorni
        for g_idx, (day_lbl, start_i, end_i) in enumerate(day_groups):
            x0 = label_w + start_i * cell_w
            x1 = label_w + (end_i + 1) * cell_w
            bg_day = "#c7cdf6" if g_idx % 2 == 0 else "#dde1fa"
            c.create_rectangle(x0, 0, x1, day_h, fill=bg_day, outline="#555555", width=1.2)
            c.create_text(
                (x0 + x1) // 2, day_h // 2,
                text=day_lbl if day_lbl else "—",
                font=("TkDefaultFont", 8, "bold"),
            )

        # Riga 2: Ore
        for i, dt in enumerate(self.times):
            x0 = label_w + i * cell_w
            h_lbl = dt.strftime("%H:%M") if isinstance(dt, datetime) else str(dt)
            c.create_rectangle(x0, day_h, x0 + cell_w, header_h, fill="#e5e7fb", outline="#666666")
            c.create_text(
                x0 + cell_w // 2, day_h + hour_h // 2,
                text=h_lbl,
                font=("TkDefaultFont", 7, "bold"),
            )

        # --- Corpo matrice ---
        y = header_h
        for title, kind, rh, fn in rows_spec:
            c.create_rectangle(0, y, label_w, y + rh, fill="#d0d4f7", outline="#666666")
            c.create_text(
                label_w - 8, y + rh // 2,
                text=title, anchor="e",
                font=("TkDefaultFont", 8, "bold"),
            )

            for i in range(n):
                x0 = label_w + i * cell_w
                val, txt = fn(i)
                if val != val:
                    bg, fg, txt = "#ffffff", "#888888", ""
                elif kind == "plain":
                    bg, fg = "#f8f9fa", "#000000"
                else:
                    bg, fg = self._color_for_value(kind, val)

                c.create_rectangle(x0, y, x0 + cell_w, y + rh, fill=bg, outline="#888888")
                if txt:
                    c.create_text(
                        x0 + cell_w // 2, y + rh // 2,
                        text=txt, fill=fg,
                        font=("TkDefaultFont", 8),
                        justify="center",
                    )
            y += rh

        # Linee verticali marcate tra un giorno e l'altro
        for start_i in day_start_indices:
            x_sep = label_w + start_i * cell_w
            c.create_line(x_sep, 0, x_sep, y, fill="#222222", width=1.8)

        c.configure(scrollregion=(0, 0, label_w + n * cell_w, y))
