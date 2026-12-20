import os
from datetime import datetime, timedelta, timezone
import eccodes
import numpy as np
from herbie import Herbie

# Set minimale climatologico / agro-meteo (9 variabili, zero ridondanza)
CFS_DEFAULT_VARS = {
    # Dinamica, Anomalie & Teleconnessioni (ENSO / SST)
    "z500":   "Geopotential Height at 500 hPa",
    "prmsl":  "Pressure Reduced to MSL",
    "t850":   "Temperature at 850 hPa",
    "tmpsfc": "Temperature at the Surface (Soil / Ocean SST)",
    # Agro-meteo & Coltivazioni
    "tmp2m":  "Temperature at 2 m",
    "tmin":   "Minimum Temperature at 2 m",
    "prate":  "Total Precipitation Rate",
    "soilm1": "Vol. Soil Moisture Content, 0-10 cm",
    "soilm2": "Vol. Soil Moisture Content, 10-40 cm",
}


def download_cfs_time_series(
    variables=None,
    run_date=None,
    save_dir="./data/cfs",
    member=1,
    verbose=True,
):
    """
    Fase 1: Scarica i file GRIB2 globali completi di CFSv2 (product='time_series').
    Il ritaglio geografico avviene solo in un secondo momento tramite crop_grib_file().
    """
    if variables is None:
        variables = list(CFS_DEFAULT_VARS.keys())

    if run_date is None:
        # 1 giorno indietro alle 00Z per evitare 404 su pubblicazioni ritardate
        target_dt = datetime.now(timezone.utc) - timedelta(days=1)
        run_date = target_dt.strftime("%Y-%m-%d 00:00")

    os.makedirs(save_dir, exist_ok=True)
    downloaded_files = {}

    if verbose:
        print(f"=== Download CFSv2 time_series | Run: {run_date} | Member: {member} ===")

    for var in variables:
        if var not in CFS_DEFAULT_VARS:
            if verbose:
                print(f"[!] Variabile sconosciuta '{var}', salto.")
            continue

        desc = CFS_DEFAULT_VARS[var]
        if verbose:
            print(f"\n[*] Scarico {var} ({desc})...")

        try:
            H = Herbie(
                run_date,
                model="cfs",
                product="time_series",
                variable=var,
                member=member,
                save_dir=save_dir,
            )

            if H.grib is None:
                if verbose:
                    print(f"[!] File remoto non trovato per {var} (run {run_date}).")
                continue

            local_path = H.download()
            downloaded_files[var] = str(local_path)

            if verbose:
                size_mb = os.path.getsize(local_path) / (1024 * 1024)
                print(f"[+] Salvato (globale): {local_path} ({size_mb:.2f} MB)")

        except Exception as e:
            if verbose:
                print(f"[ERR] Errore durante il download di {var}: {e}")

    return downloaded_files


def crop_grib_file(input_path, output_path, north, south, west, east):
    """
    Fase 2: Ritaglia su richiesta un file GRIB2 globale sulla bounding box
    selezionata dalla mappa e scrive in streaming per GrADS, Vortex e XyGrib.
    """
    west_360 = west % 360.0
    east_360 = east % 360.0

    with open(input_path, "rb") as f, open(output_path, "wb") as out_f:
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
                    out_f.write(eccodes.codes_get_message(gid))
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

                out_f.write(eccodes.codes_get_message(gid))
            finally:
                eccodes.codes_release(gid)

    return output_path


def export_cfs_subset(global_grib_path, north, south, west, east, suffix="subset"):
    """
    Helper per la GUI: dato un file GRIB2 globale scaricato in precedenza e la
    bounding box selezionata sulla mappa, genera il file *_subset.grb2 pronto
    per essere passato a GrADS, XyGrib o Vortex.
    """
    base, ext = os.path.splitext(global_grib_path)
    output_path = f"{base}_{suffix}{ext}"
    return crop_grib_file(global_grib_path, output_path, north, south, west, east)


if __name__ == "__main__":
    # Test: scarica i 2 file globali (oppure riutilizza quelli già in cache)
    files = download_cfs_time_series(
        variables=["z500", "tmpsfc"],
        save_dir="./test_cfs_data",
        member=1,
        verbose=True,
    )

    if files:
        print("\n=== File globali pronti per la selezione sulla mappa ===")
        for v, path in files.items():
            print(f"  {v}: {path}")
