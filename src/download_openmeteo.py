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

import csv
import os
import requests

OPENMETEO_API_URL = "https://api.open-meteo.com/v1/forecast"
OPENMETEO_MARINE_API_URL = "https://marine-api.open-meteo.com/v1/marine"

# Mappatura Etichetta GUI -> parametro variabile oraria Open-Meteo
OPENMETEO_VARS = {
    # --- Superficie ---
    "2m Temperature (°C)": "temperature_2m",
    "Relative Humidity 2m (%)": "relative_humidity_2m",
    "Dew Point 2m (°C)": "dew_point_2m",
    "Apparent Temp (°C)": "apparent_temperature",
    "Precipitation (mm)": "precipitation",
    "Rain (mm)": "rain",
    "Snowfall (cm)": "snowfall",
    "Snow Depth (m)": "snow_depth",
    "Surface Pressure (hPa)": "surface_pressure",
    "MSL Pressure (hPa)": "pressure_msl",
    "Cloud Cover (%)": "cloud_cover",
    "Wind Speed 10m (km/h)": "wind_speed_10m",
    "Wind Direction 10m (°)": "wind_direction_10m",
    "Wind Gusts 10m (km/h)": "wind_gusts_10m",
    # --- Convezione & Instabilità ---
    "CAPE (J/kg)": "cape",
    "CIN (J/kg)": "convective_inhibition",
    "Lifted Index (°C)": "lifted_index",
    "Freezing Level (m)": "freezing_level_height",
    # --- Quota 850 hPa ---
    "Temp 850 hPa (°C)": "temperature_850hPa",
    "Geopotential 850 hPa (m)": "geopotential_height_850hPa",
    "RH 850 hPa (%)": "relative_humidity_850hPa",
    "Wind Speed 850 hPa (km/h)": "wind_speed_850hPa",
    "Wind Dir 850 hPa (°)": "wind_direction_850hPa",
    # --- Quota 500 hPa ---
    "Geopotential 500 hPa (m)": "geopotential_height_500hPa",
    "Temp 500 hPa (°C)": "temperature_500hPa",
    "RH 500 hPa (%)": "relative_humidity_500hPa",
    "Wind Speed 500 hPa (km/h)": "wind_speed_500hPa",
    "Wind Dir 500 hPa (°)": "wind_direction_500hPa",
    }


# Mappatura Etichetta GUI -> parametro variabile oraria Open-Meteo (Marine / Onde)
OPENMETEO_MARINE_VARS = {
    "Significant Height of Combined Waves (HTSGW)": "wave_height",
    "Primary Wave Direction (DIRPW)": "wave_direction",
    "Primary Wave Mean Period (PERPW)": "wave_period",
    "Primary Swell Wave Height (SWELL)": "swell_wave_height",
    "Primary Swell Wave Direction (SWDIR)": "swell_wave_direction",
    "Primary Swell Wave Period (SWPER)": "swell_wave_period",
    "Wind Wave Height (WVHGT)": "wind_wave_height",
    "Wind Wave Direction (WVDIR)": "wind_wave_direction",
    "Wind Wave Period (WVPER)": "wind_wave_period",
}

class OpenMeteoDownloader:
    @staticmethod
    def download_point_csv(
        lat,
        lon,
        selected_vars,
        out_path,
        forecast_days=7,
        timezone="auto",
        model="best_match",
        progress_callback=None,
        status_callback=None,
    ):
        """
        Scarica dati orari puntiformi da Open-Meteo API (atmosfera + opzionale marine/onde)
        e salva un unico CSV liscio con tutte le colonne affiancate su 'time'.

        Ritorna:
            dict con metadati minimi (path, rows, lat, lon, elevation, timezone, model, columns)
        """
        api_vars = []
        marine_vars = []

        for item in selected_vars:
            if item in OPENMETEO_VARS:
                api_vars.append(OPENMETEO_VARS[item])
            elif item in OPENMETEO_VARS.values():
                api_vars.append(item)
            elif item in OPENMETEO_MARINE_VARS:
                marine_vars.append(OPENMETEO_MARINE_VARS[item])
            elif item in OPENMETEO_MARINE_VARS.values():
                marine_vars.append(item)

        if not api_vars and not marine_vars:
            raise ValueError("Nessuna variabile Open-Meteo valida selezionata.")

        # Rimuove eventuali duplicati mantenendo l'ordine
        api_vars = list(dict.fromkeys(api_vars))
        marine_vars = list(dict.fromkeys(marine_vars))

        total_steps = 4 if marine_vars else 3
        step = 1
        days = int(max(1, min(16, forecast_days)))

        hourly = {}
        times = []
        meta = {}

        # --- 1) Chiamata atmosferica ---
        if api_vars:
            if progress_callback:
                progress_callback(step, total_steps)
            if status_callback:
                status_callback(f"Richiesta Open-Meteo ({lat:.3f}, {lon:.3f})...")

            params = {
                "latitude": round(float(lat), 5),
                "longitude": round(float(lon), 5),
                "hourly": ",".join(api_vars),
                "forecast_days": days,
                "timezone": timezone,
            }
            if model and model != "best_match":
                params["models"] = model

            resp = requests.get(OPENMETEO_API_URL, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()

            meteo_hourly = data.get("hourly")
            if not meteo_hourly or "time" not in meteo_hourly:
                raise RuntimeError("Risposta Open-Meteo priva di serie orarie ('hourly').")

            times = meteo_hourly["time"]
            hourly = dict(meteo_hourly)
            meta = data
            step += 1

        # --- 2) Chiamata Marine / Onde (se selezionata almeno una variabile) ---
        marine_cols_added = []
        if marine_vars:
            if progress_callback:
                progress_callback(step, total_steps)
            if status_callback:
                status_callback(f"Richiesta Open-Meteo Marine/Onde ({lat:.3f}, {lon:.3f})...")

            try:
                marine_params = {
                    "latitude": round(float(lat), 5),
                    "longitude": round(float(lon), 5),
                    "hourly": ",".join(marine_vars),
                    "forecast_days": days,
                    "timezone": timezone,
                }
                resp_marine = requests.get(
                    OPENMETEO_MARINE_API_URL, params=marine_params, timeout=30
                )
                resp_marine.raise_for_status()
                marine_data = resp_marine.json()
                marine_hourly = marine_data.get("hourly")

                if marine_hourly and "time" in marine_hourly:
                    if not times:
                        # Caso solo onde (nessuna variabile atmosferica selezionata)
                        times = marine_hourly["time"]
                        hourly = dict(marine_hourly)
                        meta = marine_data
                        marine_cols_added = [v for v in marine_vars if v in marine_hourly]
                    else:
                        # Allineamento sicuro su 'time' senza dipendere da pandas
                        marine_times = marine_hourly["time"]
                        time_idx = {t: idx for idx, t in enumerate(marine_times)}
                        for v in marine_vars:
                            if v in marine_hourly:
                                vals = marine_hourly[v]
                                hourly[v] = [
                                    vals[time_idx[t]] if t in time_idx else None
                                    for t in times
                                ]
                                marine_cols_added.append(v)
                else:
                    print("[WARN] Marine API priva di serie orarie per questo punto.")
            except Exception as e:
                print(f"[WARN] Impossibile recuperare dati onde (forse punto su terraferma?): {e}")
                if status_callback:
                    status_callback("Onde non disponibili per questo punto, salvo solo meteo...")
                if not times:
                    raise RuntimeError(f"Nessun dato disponibile (Marine API fallita: {e})")
            step += 1

        # --- 3) Scrittura CSV unificato ---
        if progress_callback:
            progress_callback(step, total_steps)
        if status_callback:
            status_callback("Scrittura CSV puntiforme...")

        all_requested = [v for v in api_vars if v in hourly] + [
            v for v in marine_cols_added if v in hourly and v not in api_vars
        ]
        columns = ["time"] + all_requested

        parent_dir = os.path.dirname(out_path)
        if parent_dir and not os.path.exists(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)

        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            # Riga metadati compatibile con Open-Meteo e con CsvTableFrame (Caso A)
            writer.writerow(["latitude", "longitude", "elevation"])
            writer.writerow([
                meta.get("latitude", lat),
                meta.get("longitude", lon),
                meta.get("elevation", ""),
            ])
            writer.writerow([])  # riga vuota di separazione
            writer.writerow(columns)
            for i in range(len(times)):
                row = [hourly[col][i] for col in columns]
                writer.writerow(row)

        if progress_callback:
            progress_callback(total_steps, total_steps)
        if status_callback:
            status_callback(f"CSV salvato: {len(times)} righe ({os.path.basename(out_path)})")

        return {
            "path": out_path,
            "rows": len(times),
            "lat": meta.get("latitude", lat),
            "lon": meta.get("longitude", lon),
            "elevation": meta.get("elevation"),
            "timezone": meta.get("timezone"),
            "model": model,
            "columns": columns,
        }


if __name__ == "__main__":
    # Test rapido da terminale (Mar Ligure): venv/bin/python src/download_openmeteo.py
    test_out = os.path.join("test_openmeteo.csv")
    info = OpenMeteoDownloader.download_point_csv(
        lat=44.30,
        lon=8.90,
        selected_vars=[
            "2m Temperature (°C)",
            "Surface Pressure (hPa)",
            "Wind Speed 10m (km/h)",
            "Wind Direction 10m (°)",
            "Significant Height of Combined Waves (HTSGW)",
            "Primary Wave Mean Period (PERPW)",
        ],
        out_path=test_out,
        forecast_days=3,
    )
    print("OK:", info)
