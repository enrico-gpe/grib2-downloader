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


class CsvTableFrame(ttk.Frame):
    """Visualizzatore tabellare e grafico per serie orarie CSV di Open-Meteo."""

    def __init__(self, master, csv_path):
        super().__init__(master, padding=8)
        self.csv_path = csv_path
        self.times = []
        self.series = {}
        self.numeric_cols = []
        self._build_ui()
        self._load_csv()

    def _build_ui(self):
        header = ttk.Frame(self)
        header.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(
            header,
            text=f"File: {os.path.basename(self.csv_path)}",
            font=("TkDefaultFont", 10, "bold"),
        ).pack(side=tk.LEFT)

        self.lbl_count = ttk.Label(header, text="", foreground="gray")
        self.lbl_count.pack(side=tk.RIGHT)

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

    def _load_csv(self):
        with open(self.csv_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            self.lbl_count.config(text="File CSV vuoto")
            return

        columns = rows[0]
        data_rows = rows[1:]

        # Popola la tabella
        self.tree["columns"] = columns
        for col in columns:
            self.tree.heading(col, text=col)
            width = 140 if col == "time" else max(105, len(col) * 8)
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
        self.series = {}
        for col, vals in raw_series.items():
            if any(v == v for v in vals):  # esclude liste di soli NaN
                self.numeric_cols.append(col)
                self.series[col] = vals

        if self.numeric_cols:
            self.cmb_y1["values"] = self.numeric_cols
            self.cmb_y2["values"] = ["Nessuno"] + self.numeric_cols
            self.var_y1.set(self.numeric_cols[0])
            self.var_y2.set("Nessuno")
            self._update_plot()

    def _update_plot(self):
        col1 = self.var_y1.get()
        col2 = self.var_y2.get()
        if not col1 or col1 not in self.series:
            return

        if self.ax2 is not None:
            self.ax2.remove()
            self.ax2 = None
        self.ax1.clear()

        x = self.times
        y1 = self.series[col1]
        is_datetime = bool(x) and isinstance(x[0], datetime)

        c1 = "#d62828"
        if self._is_bar_var(col1):
            c1 = "#2a7de1"
            bar_width = 0.035 if is_datetime else 0.7
            self.ax1.bar(x, y1, width=bar_width, color=c1, alpha=0.65, label=col1)
        else:
            self.ax1.plot(x, y1, color=c1, linewidth=1.8, label=col1)

        self.ax1.set_ylabel(col1, color=c1)
        self.ax1.tick_params(axis="y", labelcolor=c1)
        self.ax1.grid(True, linestyle=":", alpha=0.5)

        lines, labels = self.ax1.get_legend_handles_labels()

        if col2 and col2 != "Nessuno" and col2 in self.series:
            y2 = self.series[col2]
            self.ax2 = self.ax1.twinx()
            c2 = "#1d6fb8" if not self._is_bar_var(col1) else "#2b9348"
            if self._is_bar_var(col2):
                bar_width = 0.035 if is_datetime else 0.7
                self.ax2.bar(x, y2, width=bar_width, color=c2, alpha=0.45, label=col2)
            else:
                self.ax2.plot(x, y2, color=c2, linewidth=1.6, linestyle="--", label=col2)
            self.ax2.set_ylabel(col2, color=c2)
            self.ax2.tick_params(axis="y", labelcolor=c2)

            l2, lab2 = self.ax2.get_legend_handles_labels()
            lines += l2
            labels += lab2

        if is_datetime:
            self.ax1.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %H:%M"))
            self.fig.autofmt_xdate(rotation=25, ha="right")

        self.ax1.legend(lines, labels, loc="upper left", fontsize=8)
        self.ax1.set_title(os.path.basename(self.csv_path), fontsize=10)
        self.fig.tight_layout()
        self.canvas.draw()
