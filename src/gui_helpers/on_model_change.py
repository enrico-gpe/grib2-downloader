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


def on_model_change(self, event=None):
    model_name = self.cmb_model.get()
    # Ripristina l'etichetta standard del bottone mappa per i modelli grigliati
    self.btn_select_map.config(text="📍 Seleziona su Mappa (2 Click)")
    if hasattr(self, "btn_download"):
        self.btn_download.config(text="Avvia Download GRIB2")

    if hasattr(self, "lbl_end_h"):
        self.lbl_end_h.config(text="Ore future:")

    # Aggiorna automaticamente l'estensione mostrata nel campo nome file
    current_name = self.ent_out_name.get().strip()
    if current_name:
        base, _ = os.path.splitext(current_name)
        new_ext = ".csv" if "Open-Meteo" in model_name else ".grb2"
        self.ent_out_name.delete(0, tk.END)
        self.ent_out_name.insert(0, base + new_ext)

    print(f"[DEBUG] Modello selezionato: {model_name}")

    # Open-Meteo puntiforme (CSV): orizzonte 1-16 giorni, passo 1h, usa North=Lat e West=Lon
    if "Open-Meteo" in model_name:
        self.set_widgets_state("normal")

        if hasattr(self, "lbl_end_h"):
            self.lbl_end_h.config(text="Giorni (1-16):")

        self.ent_start_h.delete(0, tk.END)
        self.ent_start_h.insert(0, "0")
        self.ent_end_h.delete(0, tk.END)
        self.ent_end_h.insert(0, "7")    # giorni di previsione (1-16)
        self.ent_step_h.delete(0, tk.END)
        self.ent_step_h.insert(0, "1")   # dati orari

        self.set_area_widgets_state("normal")
        self.ent_south.config(state="disabled")
        self.ent_east.config(state="disabled")
        self.btn_select_map.config(text="💧 Seleziona Punto (1 Click)")
        if hasattr(self, "btn_download"):
            self.btn_download.config(text="Avvia Download CSV")
        self.draw_bbox_on_map()

    elif "ICON-EU" in model_name:
        self.set_widgets_state("normal")

        self.ent_start_h.delete(0, tk.END)
        self.ent_start_h.insert(0, "0")
        self.ent_end_h.delete(0, tk.END)
        self.ent_end_h.insert(0, "48")
        self.ent_step_h.delete(0, tk.END)
        self.ent_step_h.insert(0, "3")

        self.ent_north.delete(0, tk.END)
        self.ent_north.insert(0, "70.0")
        self.ent_south.delete(0, tk.END)
        self.ent_south.insert(0, "29.5")
        self.ent_west.delete(0, tk.END)
        self.ent_west.insert(0, "-23.5")
        self.ent_east.delete(0, tk.END)
        self.ent_east.insert(0, "45.0")

        self.set_widgets_state("disabled")
        self.draw_bbox_on_map()



    elif "CFSv2 Monthly" in model_name:
        # CFSv2 monthly_means: medie mensili pre-calcolate (1 file per mese)
        self.set_widgets_state("normal")
        self.ent_start_h.delete(0, tk.END)
        self.ent_start_h.insert(0, "1")  # mese iniziale (es. 1)
        self.ent_end_h.delete(0, tk.END)
        self.ent_end_h.insert(0, "3")    # numero mesi (es. 3 -> mesi 1, 2, 3)
        self.ent_step_h.delete(0, tk.END)
        self.ent_step_h.insert(0, "1")   # passo in mesi

        # Come gli altri modelli Herbie: download globale prima, crop dopo
        if self.last_downloaded_file and os.path.exists(self.last_downloaded_file):
            self.set_area_widgets_state("normal")
        else:
            self.set_area_widgets_state("disabled")
        self.draw_bbox_on_map()

    elif "CFSv2" in model_name:
        # CFSv2 time_series: scarica l'intero orizzonte globale (~286 giorni, passo 6h)
        self.set_widgets_state("normal")
        self.ent_start_h.delete(0, tk.END)
        self.ent_start_h.insert(0, "0")
        self.ent_end_h.delete(0, tk.END)
        self.ent_end_h.insert(0, "6864")  # ~286 giorni * 24h
        self.ent_step_h.delete(0, tk.END)
        self.ent_step_h.insert(0, "6")

        # Come gli altri modelli Herbie: download globale prima, crop dopo
        if self.last_downloaded_file and os.path.exists(self.last_downloaded_file):
            self.set_area_widgets_state("normal")
        else:
            self.set_area_widgets_state("disabled")
        self.draw_bbox_on_map()

    elif "Herbie" in model_name:
        self.set_widgets_state("normal")
        self.ent_start_h.delete(0, tk.END)
        self.ent_start_h.insert(0, "-18")
        self.ent_end_h.delete(0, tk.END)
        self.ent_end_h.insert(0, "120")
        self.ent_step_h.delete(0, tk.END)
        self.ent_step_h.insert(0, "6" if "AIGFS" in model_name else "3")

        # Prima del download Herbie scarica il globo intero: disabilita la selezione area
        # (se esiste già un file scaricato, la lascia attiva per ritagliare subito)
        if self.last_downloaded_file and os.path.exists(self.last_downloaded_file):
            self.set_area_widgets_state("normal")
        else:
            self.set_area_widgets_state("disabled")
        self.draw_bbox_on_map()

    else:
        self.set_widgets_state("normal")
        self.ent_start_h.delete(0, tk.END)
        self.ent_start_h.insert(0, "-18")
        self.ent_end_h.delete(0, tk.END)
        self.ent_end_h.insert(0, "120")
        self.ent_step_h.delete(0, tk.END)
        self.ent_step_h.insert(0, "3")
        self.draw_bbox_on_map()

    self.update_variable_checkboxes()
