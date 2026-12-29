# vortex_settings.py

# ----------------------------------------------------------------------
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer
# ----------------------------------------------------------------------

import json
import os

SETTINGS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vortex_settings.json")

DEFAULT_SETTINGS = {
    "show_cities": True,
    "show_grid": True,
    "show_orog": False,
    "last_variable": None,
}


def load_vortex_settings():
    """Carica le impostazioni salvate di Vortex, integrando eventuali chiavi mancanti."""
    settings = DEFAULT_SETTINGS.copy()
    if not os.path.exists(SETTINGS_PATH):
        return settings

    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            settings.update(data)
    except Exception as e:
        print(f"[VORTEX SETTINGS] Impossibile leggere {SETTINGS_PATH}: {e}")

    return settings


def save_vortex_settings(settings):
    """Salva su disco le impostazioni di Vortex in formato JSON leggibile."""
    merged = DEFAULT_SETTINGS.copy()
    merged.update(settings)

    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(merged, f, indent=4, ensure_ascii=False)
        print(f"[VORTEX SETTINGS] Configurazione salvata in: {SETTINGS_PATH}")
        return True
    except Exception as e:
        print(f"[VORTEX SETTINGS] Errore durante il salvataggio: {e}")
        return False
