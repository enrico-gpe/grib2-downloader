# download_aigfs_herbie.py

# ----------------------------------------------------------------------
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer
# ----------------------------------------------------------------------

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
from herbie import Herbie

from .download_gfs_herbie import GfsHerbieDownloader

# Variabili NOAA AIGFS suddivise per prodotto ('sfc' vs 'pres')
AIGFS_VARS = {
    # --- Superficie (product="sfc") ---
    "Surface Temp (TMP sfc)": ("sfc", r":TMP:surface:"),
    "2m Temperature (TMP 2m)": ("sfc", r":TMP:2 m above ground:"),
    "Relative Humidity 2m (RH 2m)": ("sfc", r":RH:2 m above ground:"),
    "Pressione MSL": ("sfc", r":PRMSL:mean sea level:"),
    "Total Precip (APCP sfc)": ("sfc", r":APCP:surface:"),
    "CAPE (Surface)": ("sfc", r":CAPE:surface:"),
    "10m Wind Vector (UGRD/VGRD)": ("sfc", r":(?:UGRD|VGRD):10 m above ground:"),
    "Surface Wind Gust (GUST)": ("sfc", r":GUST:surface:"),

    # --- Livelli Isobarici (product="pres") ---
    "500 hPa Height (HGT 500mb)": ("pres", r":HGT:500 mb:"),
    "850 hPa Height (HGT 850mb)": ("pres", r":HGT:850 mb:"),
    "850 hPa Temp (TMP 850mb)": ("pres", r":TMP:850 mb:"),
    "500 hPa Temp (TMP 500mb)": ("pres", r":TMP:500 mb:"),
    "Relative Humidity 850hPa (RH 850mb)": ("pres", r":RH:850 mb:"),
    "Relative Humidity 500hPa (RH 500mb)": ("pres", r":RH:500 mb:"),
    "850hPa Wind Vector (UGRD/VGRD)": ("pres", r":(?:UGRD|VGRD):850 mb:"),
    "500hPa Wind Vector (UGRD/VGRD)": ("pres", r":(?:UGRD|VGRD):500 mb:"),
}


class AigfsHerbieDownloader:
    """Downloader per NOAA AIGFS (0.25°) tramite libreria Herbie."""

    @staticmethod
    def crop_grib_file(input_path, output_path, north, south, west, east):
        """Delega il ritaglio eccodes al motore già collaudato per griglie 0.25°."""
        return GfsHerbieDownloader.crop_grib_file(
            input_path, output_path, north, south, west, east
        )

    @staticmethod
    def _get_time_params(base_dt, h, offset_hours=0):
        """Mappa lo step richiesto sul run (naive UTC per Herbie) e sul fxx corretto."""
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
    def download_aigfs_herbie(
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

        # Determina il ciclo più recente (00, 06, 12, 18 UTC)
        run_dt = now.replace(minute=0, second=0, microsecond=0)
        run_dt = run_dt - timedelta(hours=run_dt.hour % 6)

        # Raggruppa le regex selezionate per prodotto ('sfc' e 'pres')
        patterns_by_product = {"sfc": [], "pres": []}
        for v in selected_vars:
            if v in AIGFS_VARS:
                prod, regex = AIGFS_VARS[v]
                patterns_by_product[prod].append(regex)

        active_products = {
            prod: "|".join(pats)
            for prod, pats in patterns_by_product.items()
            if pats
        }
        if not active_products:
            return [], []

        sources = ["aws", "nomads", "google", "azure"]

        # Verifica disponibilità del run corrente; fallback al ciclo precedente (-6h)
        offset_hours = 0
        test_prod = next(iter(active_products.keys()))
        try:
            test_h = Herbie(
                run_dt.replace(tzinfo=None),
                model="aigfs",
                product=test_prod,
                fxx=0,
                priority=sources,
                verbose=False,
            )
            if test_h.grib is None:
                raise FileNotFoundError("Run AIGFS non ancora disponibile")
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
                        f"AIGFS Herbie +{h}h (f{c_fstep:03d}) [{idx+1}/{len(steps)}]..."
                    )

                step_ok = False
                for prod, search_regex in active_products.items():
                    try:
                        H = Herbie(
                            c_run_dt,
                            model="aigfs",
                            product=prod,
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
                                step_ok = True
                    except Exception as e:
                        print(f"[AIGFS HERBIE] Errore {prod} +{h}h (f{c_fstep:03d}): {e}")

                if not step_ok:
                    missing_steps.append(h)

                if progress_callback:
                    progress_callback(idx + 1, len(steps))

        return downloaded_buffers, missing_steps
