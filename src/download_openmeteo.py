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
        Scarica dati orari puntiformi da Open-Meteo API e salva un CSV liscio.

        Ritorna:
            dict con metadati minimi (path, rows, lat, lon, elevation, timezone)
        """
        # Accetta sia etichette GUI ("2m Temperature (°C)") sia codici diretti ("temperature_2m")
        api_vars = []
        for item in selected_vars:
            if item in OPENMETEO_VARS:
                api_vars.append(OPENMETEO_VARS[item])
            elif item in OPENMETEO_VARS.values():
                api_vars.append(item)

        if not api_vars:
            raise ValueError("Nessuna variabile Open-Meteo valida selezionata.")

        # Rimuove eventuali duplicati mantenendo l'ordine
        api_vars = list(dict.fromkeys(api_vars))

        if progress_callback:
            progress_callback(1, 3)
        if status_callback:
            status_callback(f"Richiesta Open-Meteo ({lat:.3f}, {lon:.3f})...")

        params = {
            "latitude": round(float(lat), 5),
            "longitude": round(float(lon), 5),
            "hourly": ",".join(api_vars),
            "forecast_days": int(max(1, min(16, forecast_days))),
            "timezone": timezone,
        }
        if model and model != "best_match":
            params["models"] = model

        resp = requests.get(OPENMETEO_API_URL, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        hourly = data.get("hourly")
        if not hourly or "time" not in hourly:
            raise RuntimeError("Risposta Open-Meteo priva di serie orarie ('hourly').")

        if progress_callback:
            progress_callback(2, 3)
        if status_callback:
            status_callback("Scrittura CSV puntiforme...")

        times = hourly["time"]
        columns = ["time"] + [v for v in api_vars if v in hourly]

        parent_dir = os.path.dirname(out_path)
        if parent_dir and not os.path.exists(parent_dir):
            os.makedirs(parent_dir, exist_ok=True)

        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(columns)
            for i in range(len(times)):
                row = [hourly[col][i] for col in columns]
                writer.writerow(row)

        if progress_callback:
            progress_callback(3, 3)
        if status_callback:
            status_callback(f"CSV salvato: {len(times)} righe ({os.path.basename(out_path)})")

        return {
            "path": out_path,
            "rows": len(times),
            "lat": data.get("latitude", lat),
            "lon": data.get("longitude", lon),
            "elevation": data.get("elevation"),
            "timezone": data.get("timezone"),
            "model": model,
            "columns": columns,
        }


if __name__ == "__main__":
    # Test rapido da terminale: venv/bin/python src/download_openmeteo.py
    test_out = os.path.join("test_openmeteo.csv")
    info = OpenMeteoDownloader.download_point_csv(
        lat=46.33,
        lon=10.33,
        selected_vars=[
            "2m Temperature (°C)",
            "Relative Humidity 2m (%)",
            "Precipitation (mm)",
            "Surface Pressure (hPa)",
            "Wind Speed 10m (km/h)",
            "CAPE (J/kg)",
            "CIN (J/kg)",
            "Geopotential 500 hPa (m)",
            "Temp 850 hPa (°C)",
        ],
        out_path=test_out,
        forecast_days=3,
    )
    print("OK:", info)
