# viewer_launcher.py

# ----------------------------------------------------------------------
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer
# ----------------------------------------------------------------------

import os
import subprocess
import tkinter as tk
from tkinter import messagebox

from .download_gfs_herbie import GfsHerbieDownloader
from .grads_handler import GradsHandler
from .xygrib_handler import XyGribHandler


class ViewerLauncher:
    """Gestisce il ritaglio su richiesta (per Herbie) e il lancio dei visualizzatori
    (Vortex Analyzer, GrADS, XyGrib) alleggerendo gui.py."""

    @staticmethod
    def _prepare_target_file(gui):
        """Restituisce il file da aprire. Se il modello attivo è GFS (Herbie Cloud),
        ritaglia al volo il file globale sulla Bounding Box attualmente impostata nella GUI."""
        grib_path = gui.last_downloaded_file
        if not grib_path or not os.path.exists(grib_path):
            return None

        if "Herbie" not in gui.cmb_model.get():
            return grib_path

        north = float(gui.ent_north.get())
        south = float(gui.ent_south.get())
        west = float(gui.ent_west.get())
        east = float(gui.ent_east.get())

        base, ext = os.path.splitext(grib_path)
        subset_path = f"{base}_subset{ext}"

        gui.lbl_status.config(
            text=f"Ritaglio subset ({south}°N..{north}°N, {west}°E..{east}°E)...",
            foreground="blue",
        )
        gui.root.update_idletasks()

        GfsHerbieDownloader.crop_grib_file(
            grib_path, subset_path, north, south, west, east
        )
        print(f"[DEBUG] Subset Herbie generato in: {subset_path}")
        return subset_path

    @classmethod
    def open_vortex(cls, gui):
        """Apre il visualizzatore scientifico Vortex in una finestra indipendente (Toplevel)."""
        if not gui.last_downloaded_file or not os.path.exists(gui.last_downloaded_file):
            messagebox.showerror(
                "Errore File", "Nessun file GRIB2 disponibile da visualizzare in Vortex."
            )
            return

        try:
            target_file = cls._prepare_target_file(gui)
            # Se il file è un CSV puntiforme (Open-Meteo), apre la tabella meteo invece di Cartopy/GRIB2
            if target_file.lower().endswith(".csv"):
                from .vortex.csv_table_viewer import CsvTableFrame

                model_name = gui.cmb_model.get().strip()
                vortex_win = tk.Toplevel(gui.root)
                vortex_win.title(f"Vortex Analyzer - Tabella Meteo ({os.path.basename(target_file)})")
                vortex_win.geometry("1050x600")

                table_view = CsvTableFrame(vortex_win, target_file, model_name=model_name)
                table_view.pack(fill=tk.BOTH, expand=True)

                gui.lbl_status.config(text="Tabella meteo Open-Meteo aperta.", foreground="green")
                return
            print(f"[DEBUG] Avvio Vortex Analyzer per: {target_file}")
            gui.lbl_status.config(text="Apertura Vortex Analyzer in corso...", foreground="blue")
            gui.root.update_idletasks()

            # Lazy Loading: Cartopy e moduli Vortex vengono caricati solo al click
            from .vortex.forecast_player import ForecastPlayerFrame

            vortex_win = tk.Toplevel(gui.root)
            vortex_win.title(f"Vortex Analyzer - {os.path.basename(target_file)}")
            vortex_win.geometry("1100x750")

            player = ForecastPlayerFrame(vortex_win, [target_file])
            player.pack(fill=tk.BOTH, expand=True)

            gui.lbl_status.config(text="Vortex Analyzer attivo in finestra separata.", foreground="green")
        except Exception as e:
            print(f"[DEBUG] Errore avvio Vortex: {e}")
            messagebox.showerror("Errore Avvio Vortex", f"Impossibile avviare Vortex Analyzer:\n{e}")
            gui.lbl_status.config(text="Errore avvio Vortex.", foreground="red")

    @classmethod
    def open_grads(cls, gui):
        """Prepara il file (eventualmente ritagliato per Herbie o convertito in NetCDF per CSV) e lo apre in GrADS."""
        if not gui.last_downloaded_file or not os.path.exists(gui.last_downloaded_file):
            messagebox.showerror(
                "Errore File", "Nessun file scaricato da visualizzare."
            )
            return

        try:
            target_file = cls._prepare_target_file(gui)
            print(f"[DEBUG] Invocazione GrADS per {target_file}")
            gui.lbl_status.config(text="Apertura GrADS in corso...", foreground="blue")
            gui.root.update_idletasks()

            if target_file.lower().endswith(".csv"):
                lat = float(gui.ent_north.get().strip() or 0.0)
                lon = float(gui.ent_west.get().strip() or 0.0)
                GradsHandler.visualizza_in_grads(target_file, lat=lat, lon=lon)
            else:
                GradsHandler.visualizza_in_grads(target_file)

            gui.lbl_status.config(text="Display GrADS attivato.", foreground="green")
        except subprocess.CalledProcessError as err:
            err_msg = (
                err.stderr.decode("utf-8", errors="ignore")
                if err.stderr
                else str(err)
            )
            print(f"[DEBUG] Errore g2ctl/gribmap: {err_msg}")
            messagebox.showerror(
                "Errore GrADS Processing",
                f"Errore durante l'esecuzione di g2ctl o gribmap.\n\nDettaglio:\n{err_msg}",
            )
            gui.lbl_status.config(text="Errore preparazione GrADS.", foreground="red")
        except Exception as e:
            print(f"[DEBUG] Errore avvio GrADS: {e}")
            messagebox.showerror("Errore Avvio", f"Impossibile avviare GrADS:\n{e}")
            gui.lbl_status.config(text="Errore GrADS.", foreground="red")

    @classmethod
    def open_xygrib(cls, gui):
        """Apre in XyGrib l'ultimo file GRIB2 disponibile (anche se nella GUI è attivo un CSV)."""
        grib_path = getattr(gui, "last_grib_file", None)

        # Fallback: se non è impostato, cerca l'ultimo GRIB2 nella cartella di output
        if not grib_path or not os.path.exists(grib_path):
            try:
                out_dir = gui.ent_dir_path.get().strip()
                grib_path = GradsHandler.ottieni_ultimo_grib2(out_dir)
                gui.last_grib_file = grib_path
            except Exception:
                grib_path = None

        if not grib_path or not os.path.exists(grib_path):
            messagebox.showerror(
                "Errore File", "Nessun file GRIB2 scaricato da visualizzare."
            )
            return

        try:
            # Se nella GUI è attivo un modello diverso da Herbie (es. Open-Meteo),
            # preferiamo l'eventuale file _subset già generato accanto al GRIB2 globale.
            if "Herbie" in gui.cmb_model.get():
                prev_file = gui.last_downloaded_file
                gui.last_downloaded_file = grib_path
                try:
                    target_file = cls._prepare_target_file(gui)
                finally:
                    gui.last_downloaded_file = prev_file
            else:
                base, ext = os.path.splitext(grib_path)
                subset_path = f"{base}_subset{ext}"
                if (
                    os.path.exists(subset_path)
                    and os.path.getmtime(subset_path) >= os.path.getmtime(grib_path)
                ):
                    target_file = subset_path
                else:
                    target_file = grib_path

            print(f"[DEBUG] Invocazione XyGrib per {target_file}")
            gui.lbl_status.config(text="Apertura in XyGrib...", foreground="blue")
            gui.root.update_idletasks()

            XyGribHandler.apri_in_xygrib(target_file)

            gui.lbl_status.config(text="XyGrib avviato.", foreground="green")
        except Exception as e:
            print(f"[DEBUG] Errore avvio XyGrib: {e}")
            messagebox.showerror("Errore XyGrib", f"Impossibile avviare XyGrib:\n{e}")
            gui.lbl_status.config(text="Errore XyGrib.", foreground="red")

