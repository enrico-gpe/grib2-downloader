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

import cartopy.crs as ccrs
import cartopy.io.shapereader as shpreader

def aggiungi_citta_riferimento(ax, lat_min=35, lat_max=48, lon_min=5, lon_max=25):
    """
    Aggiunge i punti e i nomi delle città principali comprese nella bounding box.
    """
    try:
        shpfilename = shpreader.natural_earth(
            resolution='110m', category='cultural', name='populated_places'
        )
        reader = shpreader.Reader(shpfilename)

        for record in reader.records():
            lon = float(record.attributes['LONGITUDE'])
            lat = float(record.attributes['LATITUDE'])
            name = record.attributes['NAME']
            pop = record.attributes.get('POP_MAX', 0)

            if lon_min <= lon <= lon_max and lat_min <= lat <= lat_max and pop > 300000:
                ax.plot(
                    lon, lat, marker='o', color='black',
                    markersize=3, transform=ccrs.PlateCarree()
                )
                ax.text(
                    lon + 0.15, lat + 0.15, name,
                    fontsize=8, fontweight='bold', color='#222222',
                    transform=ccrs.PlateCarree(),
                    bbox=dict(boxstyle='round,pad=0.15', facecolor='white', alpha=0.6, edgecolor='none')
                )
    except Exception as e:
        print(f"[AVVISO] Impossibile caricare le città di riferimento: {e}")
