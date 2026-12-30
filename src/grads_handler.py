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
    def _converti_csv_in_netcdf(csv_path: str, nc_path: str, lat: float = 0.0, lon: float = 0.0) -> bool:
        """Converte un CSV puntiforme Open-Meteo in NetCDF CF-compliant per GrADS (sdfopen)."""
        print(f"[GRADS HANDLER] Conversione CSV -> NetCDF via Python (xarray): {csv_path}")
        ds = None
        try:
            import pandas as pd

            df = pd.read_csv(csv_path)
            time_col = "time" if "time" in df.columns else df.columns[0]
            df[time_col] = pd.to_datetime(df[time_col])
            df = df.set_index(time_col)
            df.index.name = "time"

            # Mantiene solo le colonne numeriche per evitare errori in NetCDF
            df = df.select_dtypes(include="number")
            rename_map = {
                "temperature_2m": "t2m",
                "relative_humidity_2m": "rh2m",
                "dew_point_2m": "td2m",
                "apparent_temperature": "tapp",
                "precipitation": "prcp",
                "rain": "rain",
                "snowfall": "snow",
                "snow_depth": "snd",
                "surface_pressure": "sp",
                "pressure_msl": "msl",
                "cloud_cover": "cldc",
                "wind_speed_10m": "ws10",
                "wind_direction_10m": "wd10",
                "wind_gusts_10m": "wg10",
                "cape": "cape",
                "convective_inhibition": "cin",
                "lifted_index": "li",
                "freezing_level_height": "z0c",
                "temperature_850hPa": "t850",
                "geopotential_height_850hPa": "z850",
                "relative_humidity_850hPa": "rh850",
                "wind_speed_850hPa": "ws850",
                "wind_direction_850hPa": "wd850",
                "geopotential_height_500hPa": "z500",
                "temperature_500hPa": "t500",
                "relative_humidity_500hPa": "rh500",
                "wind_speed_500hPa": "ws500",
                "wind_direction_500hPa": "wd500",
                "wave_height": "htsgw",
                "wave_direction": "dirpw",
                "wave_period": "perpw",
                "swell_wave_height": "swell",
                "swell_wave_direction": "swdir",
                "swell_wave_period": "swper",
                "wind_wave_height": "wvhgt",
                "wind_wave_direction": "wvdir",
                "wind_wave_period": "wvper",
            }
            df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
            ds = xr.Dataset.from_dataframe(df)
            ds = ds.expand_dims({"lat": [float(lat)], "lon": [float(lon)]})
            var_meta = {
                "t2m": ("Temperature 2m", "C"),
                "rh2m": ("Relative Humidity 2m", "%"),
                "td2m": ("Dew Point 2m", "C"),
                "tapp": ("Apparent Temperature", "C"),
                "prcp": ("Precipitation", "mm"),
                "rain": ("Rain", "mm"),
                "snow": ("Snowfall", "cm"),
                "snd": ("Snow Depth", "m"),
                "sp": ("Surface Pressure", "hPa"),
                "msl": ("Pressure MSL", "hPa"),
                "cldc": ("Cloud Cover", "%"),
                "ws10": ("Wind Speed 10m", "km/h"),
                "wd10": ("Wind Direction 10m", "deg"),
                "wg10": ("Wind Gusts 10m", "km/h"),
                "cape": ("CAPE", "J/kg"),
                "cin": ("Convective Inhibition", "J/kg"),
                "li": ("Lifted Index", "C"),
                "z0c": ("Freezing Level Height", "m"),
                "t850": ("Temperature 850hPa", "C"),
                "z850": ("Geopotential Height 850hPa", "m"),
                "rh850": ("Relative Humidity 850hPa", "%"),
                "ws850": ("Wind Speed 850hPa", "km/h"),
                "wd850": ("Wind Direction 850hPa", "deg"),
                "z500": ("Geopotential Height 500hPa", "m"),
                "t500": ("Temperature 500hPa", "C"),
                "rh500": ("Relative Humidity 500hPa", "%"),
                "ws500": ("Wind Speed 500hPa", "km/h"),
                "wd500": ("Wind Direction 500hPa", "deg"),
                "htsgw": ("Significant Wave Height", "m"),
                "dirpw": ("Primary Wave Direction", "deg"),
                "perpw": ("Primary Wave Period", "s"),
                "swell": ("Swell Wave Height", "m"),
                "swdir": ("Swell Wave Direction", "deg"),
                "swper": ("Swell Wave Period", "s"),
                "wvhgt": ("Wind Wave Height", "m"),
                "wvdir": ("Wind Wave Direction", "deg"),
                "wvper": ("Wind Wave Period", "s"),
            }
            for var, (desc, unit) in var_meta.items():
                if var in ds.data_vars:
                    ds[var].attrs["long_name"] = f"{desc} [{unit}]"
                    ds[var].attrs["units"] = unit
            ds["lat"].attrs = {"units": "degrees_north", "standard_name": "latitude"}
            ds["lon"].attrs = {"units": "degrees_east", "standard_name": "longitude"}
            ds.attrs["title"] = "Open-Meteo Point Forecast"

            ds.to_netcdf(nc_path, format="NETCDF4_CLASSIC")
            print(f"[GRADS HANDLER] NetCDF da CSV generato con successo: {nc_path}")
            return True

        except Exception as e:
            print(f"[GRADS HANDLER] Errore durante la conversione CSV -> NetCDF: {e}")
            import traceback
            traceback.print_exc()
            return False

        finally:
            if ds is not None:
                ds.close()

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
    def visualizza_in_grads(grib_path: str, lat: float = 0.0, lon: float = 0.0, model_name: str = ""):
        """Apre in GrADS:
        - CSV (Open-Meteo): converte in NetCDF e apre con sdfopen.
        - NOMADS / GFS standard: apre il GRIB2 originale con .ctl / gribmap.
        - Altri modelli (Herbie, ecc.): apre il file *_subset.grb2 se presente.
        """
        if not os.path.exists(grib_path):
            raise FileNotFoundError(f"File non trovato: {grib_path}")

        working_dir = os.path.dirname(os.path.abspath(grib_path))
        base_path, ext = os.path.splitext(grib_path)

        # Individuazione dell'eseguibile di GrADS
        grads_exec = "grads"
        if subprocess.call(["which", "opengrads"], stdout=subprocess.DEVNULL) == 0:
            grads_exec = "grads"

        # 1. Flusso diretto per CSV puntiformi (es. Open-Meteo) -> NetCDF
        if ext.lower() == ".csv":
            nc_path = f"{base_path}.nc"
            if os.path.exists(nc_path):
                try:
                    os.remove(nc_path)
                except OSError:
                    pass

            success = GradsHandler._converti_csv_in_netcdf(grib_path, nc_path, lat=lat, lon=lon)
            if not success:
                raise RuntimeError("La creazione del NetCDF di supporto dal CSV non è riuscita.")

            print(f"[GRADS HANDLER] Avvio di {grads_exec} con {os.path.basename(nc_path)}...")
            subprocess.Popen(
                [grads_exec, "-l", "-c", f"sdfopen {os.path.basename(nc_path)}"],
                cwd=working_dir
            )
            return

        # 2. Scelta del file GRIB2: originale per NOMADS, *_subset.grb2 per gli altri
        model_upper = (model_name or "").upper()
        prefer_original = (not model_upper) or ("NOMADS" in model_upper) or ("GFS" in model_upper)

        if prefer_original:
            # Se per sbaglio è stato passato un *_subset.grb2, risale all'originale
            if grib_path.endswith("_subset.grb2"):
                orig_path = grib_path[:-len("_subset.grb2")] + ".grb2"
                if os.path.exists(orig_path):
                    grib_path = orig_path
            print(f"[GRADS HANDLER] Uso il GRIB2 originale -> {os.path.basename(grib_path)}")
        else:
            # Per gli altri modelli usa *_subset.grb2 solo se esiste ed è almeno recente quanto l'originale
            if not grib_path.endswith("_subset.grb2"):
                subset_path = f"{base_path}_subset.grb2"
                if os.path.exists(subset_path) and os.path.getmtime(subset_path) >= os.path.getmtime(grib_path):
                    grib_path = subset_path
                    print(f"[GRADS HANDLER] Uso il ritaglio subset -> {os.path.basename(grib_path)}")

        base_path = os.path.splitext(grib_path)[0]
        ctl_path = f"{base_path}.ctl"
        idx_path = f"{base_path}.idx"
        nc_path = f"{base_path}.nc"

        # 3. Se il .ctl manca o è più vecchio del .grb2, rimuove .idx e rigenera con g2ctl (se presente)
        ctl_needs_update = (
            not os.path.exists(ctl_path)
            or os.path.getmtime(grib_path) > os.path.getmtime(ctl_path)
        )
        if ctl_needs_update:
            if os.path.exists(idx_path):
                try:
                    os.remove(idx_path)
                except OSError:
                    pass
            if subprocess.call(["which", "g2ctl"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
                print(f"[GRADS HANDLER] Rigenerazione {os.path.basename(ctl_path)} con g2ctl...")
                with open(ctl_path, "w") as f_ctl:
                    subprocess.run(
                        ["g2ctl", grib_path],
                        stdout=f_ctl,
                        stderr=subprocess.PIPE,
                        text=True,
                        cwd=working_dir,
                    )

        # 4. Indicizzazione con gribmap e apertura in GrADS
        gribmap_failed = True
        gribmap_output = ""
        if os.path.exists(ctl_path):
            print(f"[GRADS HANDLER] Indicizzazione GRIB2 tramite gribmap su {os.path.basename(ctl_path)}...")
            cmd_gribmap = f"gribmap -v -i {os.path.basename(ctl_path)}"
            res_gribmap = subprocess.run(
                cmd_gribmap, shell=True, capture_output=True, text=True, cwd=working_dir
            )
            gribmap_output = (res_gribmap.stdout or "") + (res_gribmap.stderr or "")
            gribmap_failed = (
                (res_gribmap.returncode != 0)
                or ("ERROR!" in gribmap_output)
                or ("ierr=" in gribmap_output)
            )

        if not gribmap_failed:
            print(f"[GRADS HANDLER] gribmap riuscito. Avvio di {grads_exec} con {os.path.basename(ctl_path)}...")
            subprocess.Popen(
                [grads_exec, "-l", "-c", f"open {os.path.basename(ctl_path)}"],
                cwd=working_dir
            )
        else:
            print("[GRADS HANDLER] gribmap fallito o .ctl non disponibile. Creazione NetCDF di supporto...")
            if os.path.exists(nc_path):
                try:
                    os.remove(nc_path)
                except OSError:
                    pass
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
