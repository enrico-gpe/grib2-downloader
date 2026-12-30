# src/vortex/grib_loader.py
# ----------------------------------------------------------------------
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer
# ----------------------------------------------------------------------

import warnings
import xarray as xr


def load_grib_datasets(filepath):
    """
    Apre un file GRIB2 usando filtri mirati (molto più veloce di open_datasets)
    evitando i conflitti di merging tra:
      - heightAboveGround 2m (t2m, r2) vs 10m (u10, v10)
      - step 0..120 (campi istantanei) vs step 3..120 (tp accumulata)
    """
    warnings.filterwarnings("ignore", category=FutureWarning, module="cfgrib")
    print(f"[VORTEX] Scansione mirata GRIB2: {filepath}")

    filters = [
        {'typeOfLevel': 'surface', 'stepType': 'instant'},      # gust, orog, t, cape, cin
        {'typeOfLevel': 'surface', 'shortName': 'tp'},          # tp (step 3..120)
        {'typeOfLevel': 'heightAboveGround', 'level': 2},       # t2m, r2
        {'typeOfLevel': 'heightAboveGround', 'level': 10},      # u10, v10
        {'typeOfLevel': 'isobaricInhPa'},                       # gh, t, r, tcc, u, v
        {'typeOfLevel': 'meanSea'},                             # prmsl
        {'typeOfLevel': 'isothermZero'},                        # gh, r
    ]

    datasets = []

    for i, f_keys in enumerate(filters):
        try:
            ds = xr.open_dataset(
                filepath,
                engine='cfgrib',
                backend_kwargs={
                    'filter_by_keys': f_keys,
                    'indexpath': '',
                }
            )
            if ds and len(ds.data_vars) > 0:
                datasets.append(ds)
                print(f"[DEBUG GRIB #{i}] {f_keys} | variabili: {list(ds.data_vars)}")
        except Exception:
            # Salta i filtri non presenti in questo specifico file GRIB
            pass

    if not datasets:
        raise ValueError("Nessun dataset valido trovato nel file GRIB2.")

    print(f"[DEBUG] Totale dataset validi caricati: {len(datasets)}")
    return datasets


def find_dataset_for_var(datasets, var_name):
    """Restituisce il primo Dataset che contiene var_name, oppure None."""
    for ds in datasets:
        if var_name in ds.data_vars:
            return ds
    return None
