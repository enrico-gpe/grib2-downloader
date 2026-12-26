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

import json
import os

CONFIG_FILE = "settings.json"

DEFAULT_SETTINGS = {
    "model": "GFS (NOAA NOMADS)",
    "north": "48.0",
    "south": "43.5",
    "west": "5.0",
    "east": "16.0",
    "start_h": "-18",
    "end_h": "120",
    "step_h": "3",
    "output_dir": os.getcwd(),
    "output_file": "custom_weather.grb2",
    "selected_vars_gfs": [],
    "selected_vars_icon": [],
    "show_borders": False,
    "show_lakes": False,
    "show_rivers": False,
    "show_cities": False,
    "city_pop": "5M+",
}


class ConfigManager:

    @staticmethod
    def load_config() -> dict:
        """Carica le impostazioni da settings.json. Se non esiste, crea quelle predefinite."""
        if not os.path.exists(CONFIG_FILE):
            return DEFAULT_SETTINGS.copy()

        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                # Unisce i valori caricati con quelli predefiniti per gestire eventuali nuove chiavi
                merged_config = DEFAULT_SETTINGS.copy()
                merged_config.update(config)
                return merged_config
        except Exception as e:
            print(f"[DEBUG] Errore durante il caricamento di {CONFIG_FILE}: {e}")
            return DEFAULT_SETTINGS.copy()

    @staticmethod
    def save_config(data: dict) -> bool:
        """Salva il dizionario delle impostazioni su settings.json."""
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            print("[DEBUG] Impostazioni salvate correttamente su settings.json.")
            return True
        except Exception as e:
            print(f"[DEBUG] Errore durante il salvataggio delle impostazioni: {e}")
            return False
