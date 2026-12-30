# layer_manager.py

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
import numpy as np

#aggiunta delle variabili presenti nel dizionario vortex_config
from .vortex_config import VARIABLE_CONFIGS, get_variable_config
from .vortex_settings import load_vortex_settings, save_vortex_settings


class LayerManagerPanel(ttk.LabelFrame):
    """
    Pannello stile GIS per attivare e selezionare le variabili/layer da visualizzare.
    """
    def __init__(self, parent, on_var_change=None):
        super().__init__(parent, text=" Layer & Parametri GIS ", padding=8)
        self.settings = load_vortex_settings()
        self.on_var_change = on_var_change
        self.var_mapping = {}

        ttk.Label(self, text="Seleziona Variabile/Raster:").pack(anchor="w", pady=(2, 4))

        self.cmb_vars = ttk.Combobox(self, state="readonly")
        self.cmb_vars.pack(fill=tk.X, pady=4)
        self.cmb_vars.bind("<<ComboboxSelected>>", self._on_select)

        # Sezione opzioni layer sovrapposti
        ttk.Separator(self, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)
        ttk.Label(self, text="Overlays Attivi:").pack(anchor="w")

        self.var_cities = tk.BooleanVar(value=self.settings.get("show_cities", True))
        chk_cities = ttk.Checkbutton(self, text="Città di Riferimento", variable=self.var_cities, command=self._on_select)
        chk_cities.pack(anchor="w", pady=2)

        self.var_grid = tk.BooleanVar(value=self.settings.get("show_grid", True))
        chk_grid = ttk.Checkbutton(self, text="Griglia Lat/Lon", variable=self.var_grid, command=self._on_select)
        chk_grid.pack(anchor="w", pady=2)

        self.var_orog = tk.BooleanVar(value=self.settings.get("show_orog", False))
        chk_orog = ttk.Checkbutton(
            self,
            text="Orografia / Topografia (sfondo)",
            variable=self.var_orog,
            command=self._on_select
        )
        chk_orog.pack(anchor="w", pady=2)

        ttk.Separator(self, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)
        self.btn_save_cfg = ttk.Button(self, text="Salva Config", command=self.save_current_config)
        self.btn_save_cfg.pack(fill=tk.X, pady=2)

        # Riferimento all'oggetto grafico corrente sul canvas per il redraw pulito
        self.current_artist = None

    def on_variable_selected(self, event=None):
        selected_label = self.cmb_vars.get()

        if hasattr(self, 'var_mapping') and selected_label in self.var_mapping:
            variable_name = self.var_mapping[selected_label]
        else:
            variable_name = selected_label

        print(f"[DEBUG] Utente ha selezionato '{selected_label}' -> Chiave GRIB: '{variable_name}'")

        # Avvisa la finestra principale/player di ridisegnare
        if self.on_var_change:
            self.on_var_change()

    def update_variables(self, datasets):
        available_vars = set()
        for ds in datasets:
            for v in ds.data_vars:
                if v != 'orog':   # <-- esclude l'orografia dalla tendina
                    available_vars.add(v)

        print(f"[DEBUG] Variabili grezze trovate nel GRIB: {list(available_vars)}")

        priorities = list(VARIABLE_CONFIGS.keys())
        sorted_keys = []
        for p in priorities:
            if p in available_vars:
                sorted_keys.append(p)
                available_vars.remove(p)
        sorted_keys.extend(sorted(list(available_vars)))

        self.var_mapping = {}
        display_values = []

        for key in sorted_keys:
            cfg = get_variable_config(key)
            label = cfg['label']
            self.var_mapping[label] = key
            display_values.append(label)

        print(f"[DEBUG] Voci mappate nella tendina: {display_values}")
        self._layer_limits_cache = {}
        self.cmb_vars['values'] = display_values
        if display_values:
            last_var = self.settings.get("last_variable")
            selected_idx = 0
            if last_var:
                for idx, label in enumerate(display_values):
                    if self.var_mapping.get(label) == last_var:
                        selected_idx = idx
                        break
            self.cmb_vars.current(selected_idx)

    def render_layer(self, ax, dataset, time_index):
        """
        Disegna il layer raster selezionato per lo step temporale corrente usando la configurazione.
        """
        var_name = self.get_selected_variable_key()
        if not var_name or not dataset:
            return None

        cfg = get_variable_config(var_name)

        try:
            if var_name not in dataset.data_vars:
                print(f"[LAYER MANAGER ERRORE] Variabile '{var_name}' non presente nel dataset.")
                return None

            da = dataset[var_name]

            # Selezione dinamica della dimensione temporale
            time_dim = None
            for d in ['time', 'step', 'valid_time']:
                if d in da.dims:
                    time_dim = d
                    break

            if time_dim and len(da[time_dim]) > time_index:
                da_slice = da.isel({time_dim: time_index})
            else:
                da_slice = da

            # Selezione esplicita del livello isobarico (priorità a 500 hPa per GH e campi in quota)
            if 'isobaricInhPa' in da_slice.dims:
                livelli = da_slice['isobaricInhPa'].values
                print(f"[DEBUG LIV] {var_name} livelli disponibili: {livelli}")
                if 500 in livelli:
                    da_slice = da_slice.sel(isobaricInhPa=500)
                else:
                    da_slice = da_slice.isel(isobaricInhPa=0)

            # Taglio eventuali altre dimensioni non spaziali in eccesso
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
                raw_values = da_slice.values

                # Applicazione della funzione di conversione dal config
                values = cfg['convert'](raw_values)

                # Inizializza la cache se non esiste
                if not hasattr(self, '_layer_limits_cache'):
                    self._layer_limits_cache = {}

                # Chiave cache che include il livello isobarico (così 500 e 850 non si mescolano!)
                level_tag = "500" if ('isobaricInhPa' in da.dims and 500 in da['isobaricInhPa'].values) else "0"
                cache_key = f"{var_name}_{level_tag}"

                if cache_key not in self._layer_limits_cache:
                    try:
                        da_for_limits = da
                        if 'isobaricInhPa' in da_for_limits.dims:
                            if 500 in da_for_limits['isobaricInhPa'].values:
                                da_for_limits = da_for_limits.sel(isobaricInhPa=500)
                            else:
                                da_for_limits = da_for_limits.isel(isobaricInhPa=0)

                        full_vals = da_for_limits.values
                        full_converted = cfg['convert'](full_vals)
                        valid_full = full_converted[~np.isnan(full_converted)]

                        if valid_full.size > 0:
                            calc_vmin, calc_vmax = float(valid_full.min()), float(valid_full.max())
                            if calc_vmin == calc_vmax:
                                calc_vmin -= 5.0
                                calc_vmax += 5.0
                        else:
                            calc_vmin, calc_vmax = -20.0, 40.0
                    except Exception:
                        calc_vmin, calc_vmax = -20.0, 40.0

                    self._layer_limits_cache[cache_key] = (calc_vmin, calc_vmax)

                cached_vmin, cached_vmax = self._layer_limits_cache[cache_key]

                vmin = cfg['vmin'] if cfg['vmin'] is not None else cached_vmin
                vmax = cfg['vmax'] if cfg['vmax'] is not None else cached_vmax

                print(f"[DEBUG RENDER] Variabile: {var_name} | Tipo: {cfg['render_type']} | vmin: {vmin:.2f}, vmax: {vmax:.2f}")

                if cfg['render_type'] == 'raster':
                    self.current_artist = ax.pcolormesh(
                        lons, lats, values,
                        transform=ccrs.PlateCarree(),
                        cmap=cfg['cmap'],
                        shading='auto',
                        vmin=vmin, vmax=vmax,
                        alpha=0.7
                    )
                elif cfg['render_type'] == 'overlay':
                    levels = np.linspace(vmin, vmax, 20)
                    self.current_artist = ax.contourf(
                        lons, lats, values,
                        transform=ccrs.PlateCarree(),
                        cmap=cfg['cmap'],
                        levels=levels,
                        vmin=vmin,
                        vmax=vmax,
                        extend='max',
                        alpha=0.65
                    )
                elif cfg['render_type'] == 'contour':
                    levels = np.linspace(vmin, vmax, 12)
                    cs = ax.contour(
                        lons, lats, values,
                        transform=ccrs.PlateCarree(),
                        cmap=cfg['cmap'],
                        levels=levels,
                        vmin=vmin,
                        vmax=vmax,
                        linewidths=1.2
                    )
                    ax.clabel(cs, inline=True, fontsize=8, fmt='%.0f')
                    self.current_artist = cs

                return self.current_artist

        except Exception as e:
            print(f"[LAYER MANAGER ERRORE] Impossibile renderizzare {var_name}: {e}")

        return None

    def get_selected_variable_key(self):
        """Restituisce la chiave tecnica GRIB corrispondente all'etichetta selezionata."""
        selected_label = self.cmb_vars.get()
        return self.var_mapping.get(selected_label, selected_label)

    def _on_select(self, event=None):
        selected_label = self.cmb_vars.get()
        var_key = self.get_selected_variable_key()
        print(f"[DEBUG] Utente ha selezionato '{selected_label}' -> Chiave GRIB: '{var_key}'")

        if self.on_var_change:
            self.on_var_change()

    def save_current_config(self):
        """Salva stato degli overlay e variabile selezionata su vortex_settings.json."""
        self.settings.update({
            "show_cities": bool(self.var_cities.get()),
            "show_grid": bool(self.var_grid.get()),
            "show_orog": bool(self.var_orog.get()),
            "last_variable": self.get_selected_variable_key() or None,
        })
        save_vortex_settings(self.settings)
