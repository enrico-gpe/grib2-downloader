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

import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
import cartopy.crs as ccrs

class LayerManagerPanel(ttk.LabelFrame):
    """
    Pannello stile GIS per attivare e selezionare le variabili/layer da visualizzare.
    """
    def __init__(self, parent, on_var_change=None):
        super().__init__(parent, text=" Layer & Parametri GIS ", padding=8)
        self.on_var_change = on_var_change

        ttk.Label(self, text="Seleziona Variabile/Raster:").pack(anchor="w", pady=(2, 4))

        self.cmb_vars = ttk.Combobox(self, state="readonly")
        self.cmb_vars.pack(fill=tk.X, pady=4)
        self.cmb_vars.bind("<<ComboboxSelected>>", self._on_select)

        # Sezione opzioni layer sovrapposti
        ttk.Separator(self, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)
        ttk.Label(self, text="Overlays Attivi:").pack(anchor="w")

        self.var_cities = tk.BooleanVar(value=True)
        chk_cities = ttk.Checkbutton(self, text="Città di Riferimento", variable=self.var_cities, command=self._on_select)
        chk_cities.pack(anchor="w", pady=2)

        self.var_grid = tk.BooleanVar(value=True)
        chk_grid = ttk.Checkbutton(self, text="Griglia Lat/Lon", variable=self.var_grid, command=self._on_select)
        chk_grid.pack(anchor="w", pady=2)

        # Riferimento all'oggetto grafico corrente sul canvas per il redraw pulito
        self.current_artist = None

    def update_variables(self, datasets):
        """Popola la tendina dando priorità alle variabili 2D di superficie (es. t2m, prmsl)."""
        var_list = []
        for ds in datasets:
            for v in ds.data_vars:
                var_list.append(v)

        unique_vars = sorted(list(set(var_list)))

        # Ordina la lista mettendo prima le variabili meteo standard di superficie
        priorities = ['t2m', 'prmsl', 'msl', 't', 'u10', 'v10', 'tp']
        sorted_vars = []
        for p in priorities:
            if p in unique_vars:
                sorted_vars.append(p)
                unique_vars.remove(p)

        # Aggiunge le restanti
        sorted_vars.extend(unique_vars)

        self.cmb_vars['values'] = sorted_vars
        if sorted_vars:
            self.cmb_vars.current(0)  # Seleziona automaticamente la prima (es. t2m o prmsl)

    def get_selected_variable(self):
        return self.cmb_vars.get()

    def render_layer(self, ax, dataset, time_index):
        """
        Disegna il layer raster selezionato per lo step temporale corrente.
        """
        var_name = self.get_selected_variable()
        if not var_name or not dataset:
            return

        try:
            da = dataset[var_name]

            # Selezione dinamica della dimensione temporale (time, step o valid_time)
            time_dim = None
            for d in ['time', 'step', 'valid_time']:
                if d in da.dims:
                    time_dim = d
                    break

            if time_dim and len(da[time_dim]) > time_index:
                da_slice = da.isel({time_dim: time_index})
            else:
                da_slice = da

            # Taglio dimensioni non spaziali in eccesso
            for dim in list(da_slice.dims):
                if dim not in ['latitude', 'lat', 'longitude', 'lon']:
                    try:
                        da_slice = da_slice.isel({dim: 0})
                    except Exception:
                        pass

            da_slice = da_slice.squeeze()

            if da_slice.ndim == 2:
                lons = da_slice.longitude if 'longitude' in da_slice.coords else da_slice.lon
                lats = da_slice.latitude if 'latitude' in da_slice.coords else da_slice.lat
                values = da_slice.values

                self.current_artist = ax.pcolormesh(
                    lons, lats, values,
                    transform=ccrs.PlateCarree(),
                    cmap='jet',
                    shading='auto',
                    alpha=0.7
                )
        except Exception as e:
            print(f"[LAYER MANAGER ERRORE] Impossibile renderizzare {var_name}: {e}")

    def _on_select(self, event=None):
        if self.on_var_change:
            self.on_var_change()
