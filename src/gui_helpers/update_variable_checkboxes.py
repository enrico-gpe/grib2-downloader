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

import tkinter as tk
from tkinter import ttk
from ..download_cfs_herbie import CFS_DEFAULT_VARS
from ..download_gfs import GFS_VARS
from ..download_WW3 import WW3_VARS
from ..download_icon import ICON_VARS
from ..download_aigfs_herbie import AIGFS_VARS
from ..download_openmeteo import OPENMETEO_VARS, OPENMETEO_MARINE_VARS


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
        "10m Wind Vector (UGRD/VGRD)", "Surface Wind Gust (GUST)",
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
                is_quota = any(
                    lvl in name.lower() or lvl in val.lower()
                    for lvl in ["mb", "hpa", ":500:", ":700:", ":850:"]
                )
                is_surface = not is_quota

            parent = self.tabs["surface"] if is_surface else self.tabs["quota"]
            chk = ttk.Checkbutton(parent, text=name, variable=var)
            chk.pack(anchor="w", pady=1)

    # 2a. CFSv2 Monthly (Herbie Cloud - Medie mensili pre-calcolate: pgbf / flxf)
    elif "CFSv2 Monthly" in model_name:
        saved_key = "selected_vars_cfs_monthly"
        saved_vars = self.config.get(saved_key, None)

        tab_frame = ttk.Frame(self.vars_notebook, padding=5)
        self.vars_notebook.add(tab_frame, text=" 📅 Prodotti Mensili ")
        self.tabs["monthly"] = tab_frame

        monthly_products = {
            "pgbf": "Pressione / Quota (37 livelli, 97 var: z, t, u, v, rh, gpa500)",
            "flxf": "Superficie / Flussi (tmpsfc, tmp2m, prate, soilm, ecc.)",
        }

        for code, desc in monthly_products.items():
            label = f"{desc} ({code})"
            # Default: solo pgbf selezionato
            if saved_vars is None or len(saved_vars) == 0:
                initial_val = (code == "pgbf")
            else:
                initial_val = (label in saved_vars or code in saved_vars)
            var = tk.BooleanVar(value=initial_val)
            self.var_checks[label] = var
            chk = ttk.Checkbutton(self.tabs["monthly"], text=label, variable=var)
            chk.pack(anchor="w", pady=1)

    # 2. CFSv2 (Herbie Cloud - Climatologico / Agro-meteo / ENSO)
    elif "CFSv2" in model_name:
        saved_key = "selected_vars_cfs"
        saved_vars = self.config.get(saved_key, None)

        for tab_key, tab_title in [("surface", "🌐 Superficie / Suolo"), ("quota", "☁️ Quota")]:
            tab_frame = ttk.Frame(self.vars_notebook, padding=5)
            self.vars_notebook.add(tab_frame, text=f" {tab_title} ")
            self.tabs[tab_key] = tab_frame

        cfs_quota_keys = {"z500", "t850"}

        for code, desc in CFS_DEFAULT_VARS.items():
            label = f"{desc} ({code})"
            initial_val = (
                True if saved_vars is None or len(saved_vars) == 0 else (label in saved_vars or code in saved_vars)
            )
            var = tk.BooleanVar(value=initial_val)
            self.var_checks[label] = var

            parent = self.tabs["quota"] if code in cfs_quota_keys else self.tabs["surface"]
            chk = ttk.Checkbutton(parent, text=label, variable=var)
            chk.pack(anchor="w", pady=1)

    # 2.5 Open-Meteo (Point CSV) -> VA PRIMA di "GFS", "WW3" e "ICON-EU" per evitare match errati
    elif "Open-Meteo" in model_name:
        saved_key = "selected_vars_openmeteo"
        saved_vars = self.config.get(saved_key, None)

        has_waves = ("GFS" in model_name) or ("WW3" in model_name)

        tabs_def = [
            ("surface", "🌐 Superficie"),
            ("conv", "⚡ Convezione"),
            ("quota", "☁️ Quota"),
        ]
        if has_waves:
            tabs_def.append(("wave", "🌊 Onde"))

        for tab_key, tab_title in tabs_def:
            tab_frame = ttk.Frame(self.vars_notebook, padding=5)
            self.vars_notebook.add(tab_frame, text=f" {tab_title} ")
            self.tabs[tab_key] = tab_frame

        conv_codes = {"cape", "convective_inhibition", "lifted_index", "freezing_level_height"}

        for label, code in OPENMETEO_VARS.items():
            initial_val = (
                True if saved_vars is None or len(saved_vars) == 0 else (label in saved_vars or code in saved_vars)
            )
            var = tk.BooleanVar(value=initial_val)
            self.var_checks[label] = var

            if code in conv_codes:
                parent = self.tabs["conv"]
            elif "hPa" in code:
                parent = self.tabs["quota"]
            else:
                parent = self.tabs["surface"]

            chk = ttk.Checkbutton(parent, text=label, variable=var)
            chk.pack(anchor="w", pady=1)

        if has_waves:
            for label, code in OPENMETEO_MARINE_VARS.items():
                # Default: deselezionate (così chi è in montagna non scarica dati mare inutili)
                initial_val = (
                    False if saved_vars is None or len(saved_vars) == 0 else (label in saved_vars or code in saved_vars)
                )
                var = tk.BooleanVar(value=initial_val)
                self.var_checks[label] = var
                chk = ttk.Checkbutton(self.tabs["wave"], text=label, variable=var)
                chk.pack(anchor="w", pady=1)

    # 3. GFS singolo (esclude GFS + WW3)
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

    # 4. WW3 singolo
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

    # 5. ICON-EU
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

    # 6. GFS + WW3 (Modello combinato Atmosfera & Onde)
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
