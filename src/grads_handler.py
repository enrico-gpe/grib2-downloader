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
    def visualizza_in_grads(grib_path: str, lat: float = 0.0, lon: float = 0.0):
        """Gestisce l'apertura in GrADS: standard (.ctl/.idx) per GFS, fallback NetCDF per ICON-EU se gribmap fallisce.
        Il file GRIB2 originale non viene mai modificato o cancellato."""
        if not os.path.exists(grib_path):
            raise FileNotFoundError(f"File non trovato: {grib_path}")

        working_dir = os.path.dirname(os.path.abspath(grib_path))
        base_path = os.path.splitext(grib_path)[0]
        ctl_path = f"{base_path}.ctl"
        idx_path = f"{base_path}.idx"
        nc_path = f"{base_path}.nc"

        # 0. Flusso diretto per CSV puntiformi (es. Open-Meteo)
        if grib_path.lower().endswith(".csv"):
            if os.path.exists(nc_path):
                try:
                    os.remove(nc_path)
                except OSError:
                    pass

            success = GradsHandler._converti_csv_in_netcdf(grib_path, nc_path, lat=lat, lon=lon)
            if not success:
                raise RuntimeError("La creazione del NetCDF di supporto dal CSV non è riuscita.")

            grads_exec = "grads"
            if subprocess.call(["which", "opengrads"], stdout=subprocess.DEVNULL) == 0:
                grads_exec = "grads"

            print(f"[GRADS HANDLER] Avvio di {grads_exec} con {os.path.basename(nc_path)}...")
            subprocess.Popen(
                [grads_exec, "-l", "-c", f"sdfopen {os.path.basename(nc_path)}"],
                cwd=working_dir
            )
            return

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
