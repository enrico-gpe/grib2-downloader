# download_gfs.py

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

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import numpy as np
import eccodes
from herbie import Herbie

GFS_HERBIE_VARS = {
    # --- Geopotenziale ---
    "Zero Isotherm Height (HGT 0C)": r":HGT:0C isotherm:",
    "500 hPa Height (HGT 500mb)": r":HGT:500 mb:",
    "850 hPa Height (HGT 850mb)": r":HGT:850 mb:",

    # --- Temperature ---
    "Surface Temp (TMP sfc)": r":TMP:surface:",
    "2m Temperature (TMP 2m)": r":TMP:2 m above ground:",
    "850 hPa Temp (TMP 850mb)": r":TMP:850 mb:",
    "500 hPa Temp (TMP 500mb)": r":TMP:500 mb:",

    # --- Pressione e Precipitazioni ---
    "Pressione MSL": r":PRMSL:mean sea level:",
    "Total Precip (APCP sfc)": r":APCP:surface:",

    # --- Umidità Relativa ---
    "Relative Humidity 2m (RH 2m)": r":RH:2 m above ground:",
    "Relative Humidity 850hPa (RH 850mb)": r":RH:850 mb:",
    "Relative Humidity 500hPa (RH 500mb)": r":RH:500 mb:",
    "Relative Humidity 0C (RH 0C)": r":RH:0C isotherm:",

    # --- Nuvolosità e Instabilità ---
    "Total Cloud Cover (TCDC)": r":TCDC:entire atmosphere:",
    "CAPE (Surface)": r":CAPE:surface:",
    "CIN (Surface)": r":CIN:surface:",

    # --- Vento e Raffiche ---
    "10m Wind Vector (UGRD/VGRD)": r":(?:UGRD|VGRD):10 m above ground:",
    "850hPa Wind Vector (UGRD/VGRD)": r":(?:UGRD|VGRD):850 mb:",
    "500hPa Wind Vector (UGRD/VGRD)": r":(?:UGRD|VGRD):500 mb:",
    "Surface Wind Gust (GUST)": r":GUST:surface:",
}


class GfsHerbieDownloader:

    @staticmethod
    def crop_grib_file(input_path, output_path, north, south, west, east):
        """Ritaglia su richiesta un file GRIB2 globale sulla bounding box indicata
        e salva il subset su disco per GrADS, Vortex e XyGrib."""
        out_chunks = []
        west_360 = west % 360.0
        east_360 = east % 360.0

        with open(input_path, "rb") as f:
            while True:
                gid = eccodes.codes_grib_new_from_file(f)
                if gid is None:
                    break

                try:
                    ni = eccodes.codes_get(gid, "Ni")
                    nj = eccodes.codes_get(gid, "Nj")
                    lat1 = eccodes.codes_get(gid, "latitudeOfFirstGridPointInDegrees")
                    lat2 = eccodes.codes_get(gid, "latitudeOfLastGridPointInDegrees")
                    lon1 = eccodes.codes_get(gid, "longitudeOfFirstGridPointInDegrees")
                    lon2 = eccodes.codes_get(gid, "longitudeOfLastGridPointInDegrees")

                    lats = np.linspace(lat1, lat2, nj)
                    lons = np.linspace(lon1, lon2, ni)

                    lat_idx = np.where((lats <= north) & (lats >= south))[0]

                    if west_360 <= east_360:
                        lon_idx = np.where((lons >= west_360) & (lons <= east_360))[0]
                    else:
                        idx_west = np.where(lons >= west_360)[0]
                        idx_east = np.where(lons <= east_360)[0]
                        lon_idx = np.concatenate([idx_west, idx_east])

                    if len(lat_idx) == 0 or len(lon_idx) == 0:
                        out_chunks.append(eccodes.codes_get_message(gid))
                        continue

                    vals = eccodes.codes_get_values(gid).reshape((nj, ni))
                    cropped_vals = vals[np.ix_(lat_idx, lon_idx)]

                    new_nj, new_ni = cropped_vals.shape
                    new_lat1 = float(lats[lat_idx[0]])
                    new_lat2 = float(lats[lat_idx[-1]])

                    first_lon = float(lons[lon_idx[0]])
                    last_lon = float(lons[lon_idx[-1]])
                    if west < 0 and first_lon > 180.0:
                        first_lon -= 360.0
                    if east < 0 and last_lon > 180.0:
                        last_lon -= 360.0

                    eccodes.codes_set(gid, "Ni", int(new_ni))
                    eccodes.codes_set(gid, "Nj", int(new_nj))
                    eccodes.codes_set(gid, "latitudeOfFirstGridPointInDegrees", new_lat1)
                    eccodes.codes_set(gid, "latitudeOfLastGridPointInDegrees", new_lat2)
                    eccodes.codes_set(gid, "longitudeOfFirstGridPointInDegrees", first_lon)
                    eccodes.codes_set(gid, "longitudeOfLastGridPointInDegrees", last_lon)
                    eccodes.codes_set_values(gid, cropped_vals.ravel())

                    out_chunks.append(eccodes.codes_get_message(gid))
                finally:
                    eccodes.codes_release(gid)

        with open(output_path, "wb") as out_f:
            out_f.write(b"".join(out_chunks))

        return output_path

    @staticmethod
    def _get_time_params(base_dt, h, offset_hours=0):
        if h < 0:
            target_dt = base_dt + timedelta(hours=h)
            target_run_hour = (target_dt.hour // 6) * 6
            run_base = target_dt.replace(
                hour=target_run_hour, minute=0, second=0, microsecond=0
            )
            f_hour = int((target_dt - run_base).total_seconds() // 3600)
            return run_base.replace(tzinfo=None), f_hour

        return base_dt.replace(tzinfo=None), h + offset_hours

    @classmethod
    def download_gfs_herbie(
        cls,
        start_h,
        end_h,
        step_h,
        selected_vars,
        progress_callback=None,
        status_callback=None,
    ):
        steps = list(range(start_h, end_h + 1, step_h))
        now = datetime.now(timezone.utc)

        run_dt = now.replace(minute=0, second=0, microsecond=0)
        run_dt = run_dt - timedelta(hours=run_dt.hour % 6)

        patterns = [GFS_HERBIE_VARS[v] for v in selected_vars if v in GFS_HERBIE_VARS]
        if not patterns:
            return [], []
        search_regex = "|".join(patterns)

        sources = ["aws", "google", "azure", "nomads"]

        offset_hours = 0
        try:
            test_h = Herbie(
                run_dt.replace(tzinfo=None),
                model="gfs",
                product="pgrb2.0p25",
                fxx=0,
                priority=sources,
                verbose=False,
            )
            if test_h.grib is None:
                raise FileNotFoundError("Run non ancora disponibile")
        except Exception:
            run_dt -= timedelta(hours=6)
            offset_hours = 6

        downloaded_buffers = []
        missing_steps = []

        with tempfile.TemporaryDirectory() as tmp_dir:
            for idx, h in enumerate(steps):
                c_run_dt, c_fstep = cls._get_time_params(run_dt, h, offset_hours)

                if status_callback:
                    status_callback(
                        f"GFS Herbie +{h}h (f{c_fstep:03d}) [{idx+1}/{len(steps)}]..."
                    )

                try:
                    H = Herbie(
                        c_run_dt,
                        model="gfs",
                        product="pgrb2.0p25",
                        fxx=c_fstep,
                        save_dir=tmp_dir,
                        priority=sources,
                        verbose=False,
                    )

                    subset_path = H.download(search=search_regex, verbose=False)

                    if subset_path and Path(subset_path).exists():
                        with open(subset_path, "rb") as f:
                            data = f.read()
                        if data[:4] == b"GRIB":
                            downloaded_buffers.append(data)
                        else:
                            missing_steps.append(h)
                    else:
                        missing_steps.append(h)

                except Exception as e:
                    print(f"[GFS HERBIE] Errore allo step +{h}h (f{c_fstep:03d}): {e}")
                    missing_steps.append(h)

                if progress_callback:
                    progress_callback(idx + 1, len(steps))

        return downloaded_buffers, missing_steps
