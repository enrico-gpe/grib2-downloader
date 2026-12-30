# src/vortex/vortex_config.py
import numpy as np

VARIABLE_CONFIGS = {
    # --- RASTER CONTINUI (Sfondo termico / igrometrico) ---
    't2m': {
        'label': 'Temperatura 2m (T2M) [°C]',
        'unit': '°C',
        'render_type': 'raster',
        'convert': lambda x: x - 273.15,
        'cmap': 'turbo',
        'vmin': None,
        'vmax': None
    },
    't': {
        'label': 'Temperatura in quota (T) [°C]',
        'unit': '°C',
        'render_type': 'raster',
        'convert': lambda x: x - 273.15,
        'cmap': 'turbo',
        'vmin': None,
        'vmax': None
    },
    'r2': {
        'label': 'Umidità Relativa 2m (RH2M) [%]',
        'unit': '%',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'YlGnBu',
        'vmin': 0,
        'vmax': 100
    },
    'r': {
        'label': 'Umidità Relativa in quota (RH) [%]',
        'unit': '%',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'YlGnBu',
        'vmin': 0,
        'vmax': 100
    },

    # --- ISOLINEE / CAMPI SINOTTICI ---
    'msl': {
        'label': 'Pressione s.l.m. (MSL) [hPa]',
        'unit': 'hPa',
        'render_type': 'contour',
        'convert': lambda x: x / 100.0,
        'cmap': 'bone',
        'vmin': None,
        'vmax': None
    },
    'prmsl': {
        'label': 'Pressione al livello del mare (PRMSL) [hPa]',
        'unit': 'hPa',
        'render_type': 'contour',
        'convert': lambda x: x / 100.0,
        'cmap': 'bone',
        'vmin': None,
        'vmax': None
    },
    'z': {
        'label': 'Geopotenziale 500 hPa (Z) [dam]',
        'unit': 'dam',
        'render_type': 'contour',
        'convert': lambda x: x / 9.80665 / 10.0,
        'cmap': 'winter',
        'vmin': None,
        'vmax': None
    },
    'gh': {
        'label': 'Altezza Geopotenziale 500 hPa (GH) [dam]',
        'unit': 'dam',
        'render_type': 'contour',
        'convert': lambda x: x / 9.80665 / 10.0 if np.nanmax(x) > 20000 else x / 10.0,
        'cmap': 'winter',
        'vmin': None,
        'vmax': None
    },

    # --- NUVOLE E OROGRAFIA ---
    'tcc': {
        'label': 'Copertura Nuvolosa Totale (TCC) [%]',
        'unit': '%',
        'render_type': 'raster',
        'convert': lambda x: x * 100.0 if np.nanmax(x) <= 1.0 else x,
        'cmap': 'Blues',
        'vmin': 0,
        'vmax': 100
    },
    'orog': {
        'label': 'Orografia / Topografia [m]',
        'unit': 'm',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'terrain',
        'vmin': 0,
        'vmax': 4000
    },

    # --- OVERLAY A MACCHIA (Rischio, convezione, precipitazioni) ---
    'cape': {
        'label': 'CAPE (Energia Convettiva) [J/kg]',
        'unit': 'J/kg',
        'render_type': 'overlay',
        'convert': lambda x: x,
        'cmap': 'turbo',
        'vmin': 100,
        'vmax': 1200
    },
    'cin': {
        'label': 'CIN (Inibizione Convettiva) [J/kg]',
        'unit': 'J/kg',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'PuBu_r',
        'vmin': -200,
        'vmax': 0
    },
    'tp': {
        'label': 'Precipitazioni Totali (TP) [mm]',
        'unit': 'mm',
        'render_type': 'overlay',
        'convert': lambda x: x * 1000.0 if np.nanmax(x) < 1.0 else x,
        'cmap': 'Blues',
        'vmin': 0.1,
        'vmax': 50
    },
    'apcp': {
        'label': 'Precipitazione Totale GFS (APCP) [mm]',
        'unit': 'mm',
        'render_type': 'overlay',
        'convert': lambda x: x,
        'cmap': 'Blues',
        'vmin': 0.1,
        'vmax': 50
    },

    # --- VENTO E RAFFICHE ---
    'gust': {
        'label': 'Raffiche di Vento (GUST) [m/s]',
        'unit': 'm/s',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'magma_r',
        'vmin': 0,
        'vmax': 35
    },
    'u10': {
        'label': 'Vento 10m comp. U [m/s]',
        'unit': 'm/s',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'RdBu_r',
        'vmin': -25,
        'vmax': 25
    },
    'v10': {
        'label': 'Vento 10m comp. V [m/s]',
        'unit': 'm/s',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'RdBu_r',
        'vmin': -25,
        'vmax': 25
    },
    'u': {
        'label': 'Vento in quota comp. U [m/s]',
        'unit': 'm/s',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'RdBu_r',
        'vmin': -40,
        'vmax': 40
    },
    'v': {
        'label': 'Vento in quota comp. V [m/s]',
        'unit': 'm/s',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'RdBu_r',
        'vmin': -40,
        'vmax': 40
    },
    'wind': {
        'label': 'Vento 10m [m/s]',
        'unit': 'm/s',
        'render_type': 'vector',
        'convert': lambda x: x,
        'cmap': 'viridis',
        'vmin': 0,
        'vmax': 30
    }
}

def get_variable_config(var_name):
    """Restituisce la configurazione della variabile o un fallback sicuro."""
    return VARIABLE_CONFIGS.get(var_name, {
        'label': var_name,
        'unit': '',
        'render_type': 'raster',
        'convert': lambda x: x,
        'cmap': 'viridis',
        'vmin': None,
        'vmax': None
    })
