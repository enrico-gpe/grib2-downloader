#forecast_player.py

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



import os
import tkinter as tk
from tkinter import ttk, messagebox
import cfgrib

import xarray as xr

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import cartopy.crs as ccrs
import cartopy.feature as cfeature

from .mappa_utils import aggiungi_citta_riferimento
from .layer_manager import LayerManagerPanel
from .time_controls import TimeControlPanel
from .legend_panel import LegendPanel

class ForecastPlayerFrame(ttk.Frame):
    """
    Modulo principale di Vortex Analyzer con interfaccia a layer stile GIS
    e canvas Cartopy integrato.
    """
    def __init__(self, parent, grib_files=None):
        super().__init__(parent)
        self.parent = parent
        self.grib_files = grib_files or []
        self.datasets = []
        self.current_time_idx = 0

        self._setup_menu()
        self._build_layout()

        if self.grib_files:
            self.load_grib_file(self.grib_files[0])

    def _setup_menu(self):
        """Crea il menu orizzontale superiore della finestra Vortex."""
        menubar = tk.Menu(self.parent)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Apri GRIB2...", command=self._menu_apri_file)
        file_menu.add_command(
            label="Salva Configurazione",
            command=lambda: self.layer_panel.save_current_config()
        )

        file_menu.add_separator()
        file_menu.add_command(label="Chiudi", command=self.parent.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        layer_menu = tk.Menu(menubar, tearoff=0)
        layer_menu.add_command(label="Ricarica Layer", command=self._refresh_layers)
        layer_menu.add_command(label="Pulisci Mappa", command=self._clear_map)
        menubar.add_cascade(label="Layer", menu=layer_menu)

        climate_menu = tk.Menu(menubar, tearoff=0)
        climate_menu.add_command(label="📊 Climatologie Medie", command=self._open_climatology_tool)
        climate_menu.add_command(label="📈 Serie Storiche / Anomalie", command=self._open_anomaly_tool)
        menubar.add_cascade(label="Analisi Climatica", menu=climate_menu)

        self.parent.config(menu=menubar)

    def _build_layout(self):
        """Ripartisce lo spazio tra Pannello Layer, Mappa Cartopy, Legenda e Barra Temporale."""
        self.paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        self.paned.pack(fill=tk.BOTH, expand=True)

        # Pannello Sinistro: Gestore Layer GIS
        self.layer_panel = LayerManagerPanel(self.paned, on_var_change=self.on_layer_selected)
        self.paned.add(self.layer_panel, weight=1)

        # Container Destro: Pannello Orizzontale (Mappa + Legenda) + Barra Temporale in basso
        right_container = ttk.Frame(self.paned)
        self.paned.add(right_container, weight=5)

        # Sotto-paned per affiancare Mappa e Legenda Raster
        map_legend_pane = ttk.PanedWindow(right_container, orient=tk.HORIZONTAL)
        map_legend_pane.pack(fill=tk.BOTH, expand=True)

        # Area Mappa (Cartopy Matplotlib Canvas)
        self.map_frame = ttk.Frame(map_legend_pane)
        map_legend_pane.add(self.map_frame, weight=4)

        self.fig, self.ax = plt.subplots(subplot_kw={'projection': ccrs.PlateCarree()})
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.map_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        # Attribution obbligatoria Natural Earth / Cartopy
        self.lbl_attribution = ttk.Label(
            self.map_frame,
            text="Map data © Natural Earth | Rendered with Cartopy (Offline)",
            font=("Arial", 8),
            foreground="gray"
        )
        self.lbl_attribution.pack(side=tk.BOTTOM, anchor="e", pady=2, padx=5)

        # Pannello Legenda Verticale Dedicato (sulla destra della mappa)
        self.legend_panel = LegendPanel(map_legend_pane)
        map_legend_pane.add(self.legend_panel, weight=1)

        # Barra di controllo temporale in basso
        self.time_panel = TimeControlPanel(right_container, on_step_change=self.on_time_step_change)
        self.time_panel.pack(fill=tk.X, side=tk.BOTTOM, padx=5, pady=5)

    def load_grib_file(self, filepath):
        """Carica tutti i possibili livelli del GRIB2 iterando sui typeOfLevel noti."""
        try:
            print(f"[VORTEX] Scansione multi-livello GRIB2: {filepath}")

            # Lista dei livelli standard presenti nei file GFS/ICON
            level_types = [
                'surface',
                'heightAboveGround',
                'isobaricInhPa',
                'meanSea',
                'atmosphere',
                'isothermZero'
            ]

            self.datasets = []
            self._var_limits_cache = {}

            for l_type in level_types:
                try:
                    ds = xr.open_dataset(
                        filepath,
                        engine='cfgrib',
                        backend_kwargs={
                            'filter_by_keys': {'typeOfLevel': l_type},
                            'indexpath': '',
                        }
                    )
                    if ds and len(ds.data_vars) > 0:
                        self.datasets.append(ds)
                        print(f"[DEBUG GRIB] Caricato typeOfLevel='{l_type}' con variabili: {list(ds.data_vars)}")
                except Exception:
                    # Salta i livelli non presenti in questo specifico file GRIB
                    pass

            if not self.datasets:
                raise ValueError("Nessun dataset compatibile trovato con i filtri standard.")

            print(f"[DEBUG] Totale dataset validi caricati: {len(self.datasets)}")

            self.layer_panel.update_variables(self.datasets)
            self.time_panel.set_max_steps(self._get_time_steps_count())
            # self.plot_current_data()

        except Exception as ex:
            print(f"[VORTEX ERRORE CRITICO] Impossibile aprire il file GRIB2: {ex}")
            messagebox.showerror("Errore GRIB", f"Impossibile leggere il file GRIB:\n{ex}")
            if not self.datasets:
                raise ValueError("Nessun dataset compatibile trovato con i filtri standard.")

            print(f"[DEBUG] Totale dataset validi caricati: {len(self.datasets)}")

            self.layer_panel.update_variables(self.datasets)
            self.time_panel.set_max_steps(self._get_time_steps_count())
            self.plot_current_data()

        except Exception as ex:
            print(f"[VORTEX ERRORE CRITICO] Impossibile aprire il file GRIB2: {ex}")
            messagebox.showerror("Errore GRIB", f"Impossibile leggere il file GRIB:\n{ex}")

    def _get_time_steps_count(self):
        for ds in self.datasets:
            for dim in ['time', 'step', 'valid_time']:
                if dim in ds.dims:
                    count = ds.sizes[dim]
                    print(f"[DEBUG GRIB] Trovata dimensione temporale '{dim}': {count} step.")
                    return count
        print("[DEBUG GRIB] ATTENZIONE: Nessuna dimensione temporale trovata! Restituito 1.")
        return 1

    def on_layer_selected(self):
        """Ridisegna la mappa al cambio di layer o opzioni."""
        self.plot_current_data()

    def on_time_step_change(self, step_idx):
        """Aggiorna lo step temporale corrente e ridisegna."""
        self.current_time_idx = step_idx
        self.plot_current_data()

    def plot_current_data(self):
        """Esegue il rendering Cartopy coordinandosi con il LayerManagerPanel e gestendo colorbar e titolo temporale."""
        if not self.datasets:
            return

        var_name = self.layer_panel.get_selected_variable_key()
        if not var_name:
            return

        target_ds = None
        for ds in self.datasets:
            if var_name in ds.data_vars:
                target_ds = ds
                break

        if target_ds is None:
            return

        # Pulisce gli assi ma MANTIENE la proiezione geografica attiva
        self.ax.clear()

        # Rimuove la colorbar precedente se esiste per evitare accumuli grafici
        if hasattr(self, 'current_colorbar') and self.current_colorbar is not None:
            try:
                self.current_colorbar.remove()
            except Exception:
                pass
            self.current_colorbar = None

        try:
            da = target_ds[var_name]

            # Ricerca dinamica della dimensione temporale
            time_dim = None
            for d in ['time', 'step', 'valid_time']:
                if d in da.dims:
                    time_dim = d
                    break

            if time_dim and len(da[time_dim]) > self.current_time_idx:
                sample_slice = da.isel({time_dim: self.current_time_idx})
            else:
                sample_slice = da

            # Estrazione robusta della data e ora effettiva dai GRIB
            time_label_str = f"Step: {self.current_time_idx}"
            time_coord = None
            for d in ['valid_time', 'time', 'forecast_reference_time']:
                if d in target_ds.coords or d in target_ds.data_vars:
                    time_coord = d
                    break

            if time_coord:
                try:
                    t_coord_data = target_ds[time_coord]
                    # Se la coordinata ha una dimensione temporale o è un array indicizzabile
                    if self.current_time_idx < t_coord_data.size:
                        if t_coord_data.ndim > 0:
                            t_val = t_coord_data.values.flatten()[self.current_time_idx]
                        else:
                            t_val = t_coord_data.values

                        import pandas as pd
                        parsed_time = pd.to_datetime(t_val)
                        if not pd.isna(parsed_time):
                            time_label_str = str(parsed_time)
                except Exception as e:
                    print(f"[TIME DEBUG EXCEPTION] {e}")

            for dim in list(sample_slice.dims):
                if dim not in ['latitude', 'lat', 'longitude', 'lon']:
                    try:
                        sample_slice = sample_slice.isel({dim: 0})
                    except Exception:
                        pass
            sample_slice = sample_slice.squeeze()

            if sample_slice.ndim == 2:
                lons = sample_slice.longitude if 'longitude' in sample_slice.coords else sample_slice.lon
                lats = sample_slice.latitude if 'latitude' in sample_slice.coords else sample_slice.lat

                lon_min, lon_max = float(lons.min()), float(lons.max())
                lat_min, lat_max = float(lats.min()), float(lats.max())
                self.ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())

            # Layer di fondo opzionale: Orografia statica (non dipende dal time_idx)
            if self.layer_panel.var_orog.get():
                for ds in self.datasets:
                    if 'orog' in ds.data_vars:
                        da_orog = ds['orog']
                        for d in ['time', 'step', 'valid_time']:
                            if d in da_orog.dims:
                                da_orog = da_orog.isel({d: 0})
                        da_orog = da_orog.squeeze()
                        if da_orog.ndim == 2:
                            lons_o = da_orog.longitude if 'longitude' in da_orog.coords else da_orog.lon
                            lats_o = da_orog.latitude if 'latitude' in da_orog.coords else da_orog.lat
                            self.ax.pcolormesh(
                                lons_o, lats_o, da_orog.values,
                                transform=ccrs.PlateCarree(),
                                cmap='terrain',
                                shading='auto',
                                vmin=0, vmax=4000,
                                alpha=0.45,
                                zorder=1
                            )
                        break

            # Delega il rendering del raster al LayerManagerPanel (ottenendo l'artista pcolormesh)
            artist = self.layer_panel.render_layer(self.ax, target_ds, self.current_time_idx)

            # Aggiunge la Colorbar legata all'artista raster
            if artist is not None:
                self.legend_panel.update_legend(artist, var_name)
            else:
                self.legend_panel.clear_legend()

            # Overlay cartografici
            self.ax.coastlines(resolution='50m', color='black', linewidth=0.8)
            self.ax.add_feature(cfeature.BORDERS, linestyle='--', alpha=0.5)

            if self.layer_panel.var_grid.get():
                self.ax.gridlines(draw_labels=True, linestyle=':', alpha=0.6)

            if self.layer_panel.var_cities.get():
                aggiungi_citta_riferimento(self.ax)

            # Imposta il titolo con la variabile e la data/ora dello step
            self.ax.set_title(f"[{var_name.upper()}] — {time_label_str}", fontsize=10, fontweight='bold')

            # BLOCCO I MARGINI
            self.fig.subplots_adjust(left=0.05, right=0.95, top=0.92, bottom=0.1)

        except Exception as e:
            print(f"[VORTEX PLOT ERRORE] {e}")

        self.canvas.draw_idle()
        print(f"[VORTEX] Mappa renderizzata per '{var_name}' (Step {self.current_time_idx}).")


    def _menu_apri_file(self):
        """Gestisce l'apertura manuale di un file GRIB2."""
        pass # O la logica di file dialog

    def _refresh_layers(self):
       #aggiorna layer correnti
        self.plot_current_data()

    def _clear_map(self):
       #pulisce la mappa
        self.ax.clear()
        self.canvas.draw()

    def _open_climatology_tool(self):
        messagebox.showinfo("Tool Climatico", "Modulo Climatologie in fase di sviluppo.")

    def _open_anomaly_tool(self):
        messagebox.showinfo("Tool Climatico", "Modulo Analisi Anomalie in fase di sviluppo.")
