# csv_table_viewer.py
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer

import csv
import os
import tkinter as tk
from tkinter import ttk


class CsvTableFrame(ttk.Frame):
    """Visualizzatore tabellare (ttk.Treeview) per serie orarie CSV di Open-Meteo."""

    def __init__(self, master, csv_path):
        super().__init__(master, padding=8)
        self.csv_path = csv_path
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

        table_frame = ttk.Frame(self)
        table_frame.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(table_frame, show="headings")
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

    def _load_csv(self):
        with open(self.csv_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            rows = list(reader)

        if not rows:
            self.lbl_count.config(text="File CSV vuoto")
            return

        columns = rows[0]
        data_rows = rows[1:]

        self.tree["columns"] = columns
        for col in columns:
            self.tree.heading(col, text=col)
            width = 140 if col == "time" else max(105, len(col) * 8)
            self.tree.column(col, width=width, anchor="center", stretch=False)

        for r in data_rows:
            self.tree.insert("", tk.END, values=r)

        self.lbl_count.config(text=f"{len(data_rows)} righe | {len(columns)} colonne")