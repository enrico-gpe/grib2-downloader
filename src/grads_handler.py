# src/grads_handler.py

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


import glob
import os
import subprocess
import xarray as xr


class GradsHandler:

    @staticmethod
    def ottieni_ultimo_grib2(cartella: str) -> str:
        """Cerca il file GRIB2 principale più recente (escludendo i file *_subset.grb2)."""
        files = [
            f
            for f in glob.glob(os.path.join(cartella, "*.grb2"))
            if not f.endswith("_subset.grb2")
        ]
        if not files:
            raise FileNotFoundError(
                f"Nessun file .grb2 trovato nella cartella {cartella}"
            )
        files.sort(key=os.path.getmtime, reverse=True)
        return files[0]

    @staticmethod
    def _converti_in_netcdf(grib_path: str, nc_path: str) -> bool:
        """Converte un GRIB2 in NetCDF usando valid_time come asse temporale."""
        print(f"[GRADS HANDLER] Generazione NetCDF di supporto via Python (cfgrib): {grib_path}")

        datasets = []
        ds = None

        try:
            import cfgrib
            import xarray as xr

            # indexpath vuoto evita di riutilizzare file .idx eventualmente obsoleti.
            datasets = cfgrib.open_datasets(
                grib_path,
                backend_kwargs={"errors": "ignore", "indexpath": ""},
            )

            if not datasets:
                print("[GRADS HANDLER] Nessun dataset estratto dal file GRIB.")
                return False

            ds = xr.merge(datasets, compat="override")

            # Il nome "time" è spesso già usato per l'ora di emissione
            # (forecast reference time). Lo conserviamo con un nome distinto.
            if "time" in ds.variables:
                nome_riferimento = "forecast_reference_time"
                suffisso = 1
                while nome_riferimento in ds.variables:
                    nome_riferimento = f"forecast_reference_time_{suffisso}"
                    suffisso += 1
                ds = ds.rename({"time": nome_riferimento})

            if "valid_time" in ds.coords:
                valid_time = ds["valid_time"]

                if valid_time.ndim == 1:
                    # Nel caso tipico valid_time dipende da step.
                    dim_origine = valid_time.dims[0]
                    if dim_origine != "valid_time":
                        ds = ds.swap_dims({dim_origine: "valid_time"})
                    ds = ds.rename({"valid_time": "time"})

                elif valid_time.ndim == 0:
                    # Un solo istante: crea comunque una dimensione time.
                    valore = valid_time.values
                    ds = ds.drop_vars("valid_time")
                    ds = ds.expand_dims(time=[valore])

                else:
                    raise ValueError(
                        f"valid_time ha dimensioni non gestite: {valid_time.dims}"
                    )

            ds.to_netcdf(nc_path)

            print(f"[GRADS HANDLER] File NetCDF di supporto generato con successo: {nc_path}")
            return True

        except Exception as e:
            print(f"[GRADS HANDLER] Errore dettagliato durante la generazione del NetCDF: {e}")
            import traceback
            traceback.print_exc()
            return False

        finally:
            if ds is not None:
                ds.close()
            for dataset in datasets:
                dataset.close()

    @staticmethod
    def visualizza_in_grads(grib_path: str):
        """Gestisce l'apertura in GrADS: standard (.ctl/.idx) per GFS, fallback NetCDF per ICON-EU se gribmap fallisce.
        Il file GRIB2 originale non viene mai modificato o cancellato."""
        if not os.path.exists(grib_path):
            raise FileNotFoundError(f"File GRIB2 non trovato: {grib_path}")

        working_dir = os.path.dirname(os.path.abspath(grib_path))
        base_path = os.path.splitext(grib_path)[0]
        ctl_path = f"{base_path}.ctl"
        idx_path = f"{base_path}.idx"
        nc_path = f"{base_path}.nc"

        # 1. Pulizia preventiva dei soli file di controllo/supporto (mantenendo intatto il .grb2)
        for f in [ctl_path, idx_path, nc_path]:
            if os.path.exists(f):
                try:
                    os.remove(f)
                except OSError:
                    pass

        # 2. Genera il file .ctl con g2ctl
        print(f"[GRADS HANDLER] Generazione CTL per: {grib_path}")
        cmd_g2ctl = f"g2ctl {grib_path} > {ctl_path}"
        res_g2ctl = subprocess.run(
            cmd_g2ctl, shell=True, capture_output=True, text=True, cwd=working_dir
        )
        if res_g2ctl.stdout:
            print(f"[G2CTL STDOUT]: {res_g2ctl.stdout.strip()}")
        if res_g2ctl.stderr:
            print(f"[G2CTL STDERR]: {res_g2ctl.stderr.strip()}")

        if res_g2ctl.returncode != 0:
            raise RuntimeError(
                f"Errore durante l'esecuzione di g2ctl:\n{res_g2ctl.stderr}"
            )

        # Individuazione dell'eseguibile di GrADS
        grads_exec = "grads"
        if subprocess.call(["which", "opengrads"], stdout=subprocess.DEVNULL) == 0:
            grads_exec = "grads"

        # 3. Tentativo di indicizzazione standard con gribmap (Funziona perfettamente per GFS)
        print("[GRADS HANDLER] Indicizzazione GRIB2 tramite gribmap...")
        cmd_gribmap = f"gribmap -v -i {ctl_path}"
        res_gribmap = subprocess.run(
            cmd_gribmap, shell=True, capture_output=True, text=True, cwd=working_dir
        )

        gribmap_output = (res_gribmap.stdout or "") + (res_gribmap.stderr or "")
        gribmap_failed = (res_gribmap.returncode != 0) or ("ERROR!" in gribmap_output) or ("ierr=" in gribmap_output)

        if not gribmap_failed:
            # FLUSSO STANDARD (es. GFS): gribmap ha successo, apriamo con .ctl
            print(f"[GRADS HANDLER] gribmap completato con successo. Avvio di {grads_exec} con {os.path.basename(ctl_path)}...")
            subprocess.Popen(
                [grads_exec, "-l", "-c", f"open {os.path.basename(ctl_path)}"],
                cwd=working_dir
            )
        else:
            # FLUSSO DI FALLBACK (es. ICON-EU): gribmap fallisce per template non supportati
            print("[GRADS HANDLER] gribmap fallito (template non supportato). Creazione NetCDF di supporto...")
            success = GradsHandler._converti_in_netcdf(grib_path, nc_path)

            if not success:
                raise RuntimeError(
                    f"gribmap è fallito e la creazione del NetCDF di supporto non è riuscita:\n{gribmap_output}"
                )

            print(f"[GRADS HANDLER] Avvio di {grads_exec} con NetCDF di supporto ({os.path.basename(nc_path)})...")
            subprocess.Popen(
                [grads_exec, "-l", "-c", f"sdfopen {os.path.basename(nc_path)}"],
                cwd=working_dir
            )
