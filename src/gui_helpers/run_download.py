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
import re
import tkinter as tk
from tkinter import messagebox

from src.download_cfs_herbie import CFS_DEFAULT_VARS, download_cfs_time_series
from ..download_cfs_monthly_herbie import download_cfs_monthly_means

# import adeguati al percorso del progetto:

from ..download_cfs_herbie import CFS_DEFAULT_VARS, download_cfs_time_series
from ..download_gfs import GfsDownloader
from ..download_gfs_herbie import GfsHerbieDownloader
from ..download_aigfs_herbie import AigfsHerbieDownloader
from ..download_gfs_ww3 import GfsWw3Downloader
from ..download_WW3 import Ww3Downloader
from ..download_icon import IconEuDownloader

# Import downloader Open-Meteo puntiforme (CSV)
from ..download_openmeteo import OpenMeteoDownloader

def _extract_cfs_codes(selected_vars):
    """Estrae i codici variabile CFSv2 (es. 'z500') dalle etichette della GUI."""
    codes = []
    for label in selected_vars:
        if label in CFS_DEFAULT_VARS:
            codes.append(label)
            continue
        match = re.search(r"\(([^)]+)\)\s*$", label)
        if match and match.group(1) in CFS_DEFAULT_VARS:
            codes.append(match.group(1))
    return codes

def _extract_cfs_monthly_kinds(selected_vars):
    """Estrae i codici prodotto CFSv2 monthly_means ('pgbf', 'flxf') dalle etichette della GUI."""
    kinds = []
    for label in selected_vars:
        match = re.search(r"\((pgbf|flxf)\)\s*$", label)
        if match:
            kinds.append(match.group(1))
    return kinds or ["pgbf"]

def run_download(self):
    try:
        self.root.after(0, lambda: self.btn_download.config(state=tk.DISABLED))
        self.root.after(0, lambda: self.lbl_status.config(
            text="Dati in preparazione sul server (verifica run e coordinate)...",
            foreground="blue",
        ))
        print("[DOWNLOAD STATUS] Dati in preparazione sul server...")

        selected_model = self.cmb_model.get()

        target_dir = self.ent_dir_path.get().strip()
        if not os.path.exists(target_dir):
            os.makedirs(target_dir, exist_ok=True)

        # Estensione .csv per Open-Meteo, .grb2 per tutti gli altri modelli
        output_filename = self.ent_out_name.get().strip()
        if "Open-Meteo" in selected_model:
            if output_filename.endswith(".grb2"):
                output_filename = output_filename[:-5]
            if not output_filename.endswith(".csv"):
                output_filename += ".csv"
        else:
            if not output_filename.endswith(".grb2"):
                output_filename += ".grb2"

        out_path = os.path.join(target_dir, output_filename)

        selected_vars = [
            name
            for name, is_sel in self.var_checks.items()
            if is_sel.get()
        ]

        if not selected_vars:
            self.root.after(0, lambda: messagebox.showwarning(
                "Attenzione", "Seleziona almeno una variabile!"
            ))
            self.root.after(0, lambda: self.lbl_status.config(
                text="Nessuna variabile selezionata.", foreground="red"
            ))
            return

        def update_progress(val, max_val):
            self.root.after(0, lambda: self.progress.configure(maximum=max_val, value=val))

        def update_status(text):
            self.root.after(0, lambda: self.lbl_status.config(text=text, foreground="black"))
            print(f"[DOWNLOAD STATUS] {text}")

        downloaded_buffers = []
        missing_steps = []
        file_ready = False

        north = float(self.ent_north.get())
        south = float(self.ent_south.get())
        west = float(self.ent_west.get())
        east = float(self.ent_east.get())
        start_h = int(self.ent_start_h.get())
        end_h = int(self.ent_end_h.get())
        step_h = int(self.ent_step_h.get())

        # ESECUZIONE DOWNLOAD PER MODELLO
                # Download puntiforme Open-Meteo -> usa North=Lat, West=Lon, end_h=giorni (1-16)
        if "Open-Meteo" in selected_model:
            om_model_map = {
                "Open-Meteo (Best Match)": "best_match",
                "Open-Meteo (ICON-EU)": "icon_eu",
                "Open-Meteo (GFS + WW3)": "gfs_seamless",
                "Open-Meteo (ECMWF)": "ecmwf_ifs025",
            }
            om_model = om_model_map.get(selected_model, "best_match")
            forecast_days = max(1, min(16, end_h))
            info = OpenMeteoDownloader.download_point_csv(
                lat=north,
                lon=west,
                selected_vars=selected_vars,
                out_path=out_path,
                forecast_days=forecast_days,
                model=om_model,
                progress_callback=update_progress,
                status_callback=update_status,
            )
            file_ready = os.path.exists(out_path)
            if file_ready:
                update_status(f"CSV pronto: {info['rows']} righe (quota {info['elevation']} m)")


        elif "GFS + WW3" in selected_model:
            downloaded_buffers, missing_steps = GfsWw3Downloader.download_gfs_ww3(
                north=north,
                south=south,
                west=west,
                east=east,
                start_h=start_h,
                end_h=end_h,
                step_h=step_h,
                selected_vars=selected_vars,
                progress_callback=update_progress,
                status_callback=update_status,
            )
        elif "AIGFS" in selected_model:
            downloaded_buffers, missing_steps = AigfsHerbieDownloader.download_aigfs_herbie(
                start_h=start_h,
                end_h=end_h,
                step_h=step_h,
                selected_vars=selected_vars,
                progress_callback=update_progress,
                status_callback=update_status,
            )

        elif "CFSv2 Monthly" in selected_model:
            kinds = _extract_cfs_monthly_kinds(selected_vars)
            # Riusiamo start_h / end_h / step_h come mese iniziale / finale / passo
            step_m = max(1, step_h)
            months = list(range(start_h, end_h + 1, step_m))

            cfs_files, missing_steps = download_cfs_monthly_means(
                months=months,
                kinds=kinds,
                member=1,
                hour=None,
                save_dir=target_dir,
                progress_callback=update_progress,
                status_callback=update_status,
            )

            # Unisce i file GRIB2 mensili scaricati in out_path
            if cfs_files:
                with open(out_path, "wb") as outfile:
                    for idx, path in enumerate(cfs_files, start=1):
                        update_status(f"Integrazione mese {idx}/{len(cfs_files)} nel file GRIB2...")
                        with open(path, "rb") as infile:
                            while chunk := infile.read(1024 * 1024):
                                outfile.write(chunk)
                file_ready = os.path.exists(out_path)
        elif "CFSv2" in selected_model:
            cfs_codes = _extract_cfs_codes(selected_vars)
            total = len(cfs_codes)
            update_progress(0, total)
            update_status(f"Download CFSv2 time_series ({total} variabili globali)...")

            cfs_files = download_cfs_time_series(
                variables=cfs_codes,
                save_dir=target_dir,
                member=1,
                verbose=True,
            )

            # Unisce in streaming i file GRIB2 globali scaricati in out_path
            if cfs_files:
                with open(out_path, "wb") as outfile:
                    for idx, (var_code, path) in enumerate(cfs_files.items(), start=1):
                        update_status(f"Integrazione {var_code} nel file GRIB2 ({idx}/{len(cfs_files)})...")
                        with open(path, "rb") as infile:
                            while chunk := infile.read(1024 * 1024):
                                outfile.write(chunk)
                        update_progress(idx, total)
                file_ready = os.path.exists(out_path)
        elif "Herbie" in selected_model:
            downloaded_buffers, missing_steps = GfsHerbieDownloader.download_gfs_herbie(
                start_h=start_h,
                end_h=end_h,
                step_h=step_h,
                selected_vars=selected_vars,
                progress_callback=update_progress,
                status_callback=update_status,
            )
        elif "GFS" in selected_model:
            downloaded_buffers, missing_steps = GfsDownloader.download_gfs(
                north=north,
                south=south,
                west=west,
                east=east,
                start_h=start_h,
                end_h=end_h,
                step_h=step_h,
                selected_vars=selected_vars,
                progress_callback=update_progress,
                status_callback=update_status,
            )
        elif "WW3" in selected_model:
            downloaded_buffers, missing_steps = Ww3Downloader.download_ww3(
                north=north,
                south=south,
                west=west,
                east=east,
                start_h=start_h,
                end_h=end_h,
                step_h=step_h,
                selected_vars=selected_vars,
                progress_callback=update_progress,
                status_callback=update_status,
            )
        else:  # ICON-EU
            downloaded_buffers, missing_steps = IconEuDownloader.download_icon_eu(
                selected_vars=selected_vars,
                progress_callback=update_progress,
                status_callback=update_status,
            )

        # Salva i buffer scaricati in un unico file GRIB2 (per i downloader basati su buffer)
        if downloaded_buffers:
            with open(out_path, "wb") as outfile:
                for buf in downloaded_buffers:
                    outfile.write(buf)
            file_ready = os.path.exists(out_path)

        if file_ready:
            size_mb = os.path.getsize(out_path) / (1024 * 1024)

            self.last_downloaded_file = out_path
            self.root.after(0, lambda: self.btn_grads.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.btn_xygrib.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.btn_vortex.config(state=tk.NORMAL))

            print(f"[DEBUG] Download completato e salvato in {out_path} ({size_mb:.2f} MB)")

            if "Herbie" in selected_model:
                self.root.after(0, lambda: self.set_area_widgets_state("normal"))

            if missing_steps:
                n_missing = len(missing_steps)
                h_min, h_max = min(missing_steps), max(missing_steps)
                missing_msg = (
                    f"{n_missing} step di previsione non sono stati scaricati\n"
                    f"(probabile run non ancora pubblicata dal server).\n\n"
                    f"Step mancanti: da {h_min:+d}h a {h_max:+d}h.\n\n"
                    f"Il file è incompleto:\n{out_path}"
                )
                self.root.after(0, lambda: self.lbl_status.config(
                    text=f"Completato con {n_missing} step mancanti (da {h_min:+d}h a {h_max:+d}h)",
                    foreground="orange",
                ))
                self.root.after(0, lambda: messagebox.showwarning(
                    "Download incompleto", missing_msg
                ))
                print(f"[DEBUG] {missing_msg}")
            else:
                self.root.after(0, lambda: self.lbl_status.config(
                    text=f"Completato! ({size_mb:.2f} MB)", foreground="green"
                ))
                self.root.after(0, lambda: messagebox.showinfo(
                    "Successo",
                    f"File salvato con successo:\n{out_path}\n\nDimensione: {size_mb:.2f} MB",
                ))
        else:
            self.root.after(0, lambda: self.lbl_status.config(
                text="Download fallito.", foreground="red"
            ))
            self.root.after(0, lambda: messagebox.showerror(
                "Errore", "Impossibile scaricare i dati GRIB2."
            ))
    except Exception as ex:
        print(f"[DEBUG] Errore durante il download: {ex}")
        err_msg = str(ex)
        self.root.after(0, lambda: messagebox.showerror("Errore", err_msg))
        self.root.after(0, lambda: self.lbl_status.config(
            text="Errore durante il download.", foreground="red"
        ))
    finally:
        self.root.after(0, lambda: self.btn_download.config(state=tk.NORMAL))
