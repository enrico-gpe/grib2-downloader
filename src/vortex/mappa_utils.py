# src/vortex/mappa_utils.py
# ----------------------------------------------------------------------
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer
# ----------------------------------------------------------------------

import cartopy.crs as ccrs
import cartopy.io.shapereader as shpreader

# Cache in memoria: evita di rileggere lo shapefile ad ogni step dello slider
_CITIES_CACHE = {}

# Eventuali offset personalizzati (dlon, dlat) per evitare sovrapposizioni (es. Balcani)
_LABEL_OFFSETS = {
    'Zagreb': (-0.6, 0.25),
    'Ljubljana': (-0.8, 0.2),
    'Sarajevo': (0.2, -0.35),
    'Belgrade': (0.2, 0.2),
    'Podgorica': (0.2, -0.25),
    'Tirana': (0.2, -0.25),
    'Skopje': (0.2, 0.15),
    'Sofia': (0.2, 0.15),
}


def _get_filtered_cities(lat_min, lat_max, lon_min, lon_max, min_pop=300000):
    key = (lat_min, lat_max, lon_min, lon_max, min_pop)
    if key in _CITIES_CACHE:
        return _CITIES_CACHE[key]

    cities = []
    shpfilename = shpreader.natural_earth(
        resolution='110m', category='cultural', name='populated_places'
    )
    reader = shpreader.Reader(shpfilename)

    for record in reader.records():
        lon = float(record.attributes['LONGITUDE'])
        lat = float(record.attributes['LATITUDE'])
        pop = record.attributes.get('POP_MAX', 0)

        if lon_min <= lon <= lon_max and lat_min <= lat <= lat_max and pop > min_pop:
            cities.append((lon, lat, record.attributes['NAME']))

    _CITIES_CACHE[key] = cities
    return cities


def aggiungi_citta_riferimento(ax, lat_min=35, lat_max=48, lon_min=5, lon_max=25):
    """
    Aggiunge i punti e i nomi delle città principali comprese nella bounding box
    usando una cache in memoria per non rallentare lo slider temporale.
    """
    try:
        cities = _get_filtered_cities(lat_min, lat_max, lon_min, lon_max)
        if not cities:
            return

        lons = [c[0] for c in cities]
        lats = [c[1] for c in cities]

        # Un'unica chiamata plot per tutti i pallini
        ax.plot(
            lons, lats,
            marker='o', linestyle='None', color='black',
            markersize=3, transform=ccrs.PlateCarree(),
            zorder=5
        )

        for lon, lat, name in cities:
            dlon, dlat = _LABEL_OFFSETS.get(name, (0.15, 0.15))
            ax.text(
                lon + dlon, lat + dlat, name,
                fontsize=8, fontweight='bold', color='#222222',
                transform=ccrs.PlateCarree(),
                bbox=dict(boxstyle='square,pad=0.1', facecolor='white', alpha=0.65, edgecolor='none'),
                zorder=6
            )
    except Exception as e:
        print(f"[AVVISO] Impossibile caricare le città di riferimento: {e}")
