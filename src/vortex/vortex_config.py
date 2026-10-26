# src/vortex/vortex_config.py

VARIABLE_CONFIGS = {
    # --- RASTER CONTINUI (Sfondo termico) ---
    't2m': {
        'label': 'Temperatura 2m',
        'unit': '°C',
        'render_type': 'raster',
        'convert': lambda x: x - 273.15,
        'cmap': 'coolwarm',
        'vmin': None,  # Calcolato dinamicamente dal file GRIB
        'vmax': None
    },
    't': {
        'label': 'Temperatura (850 hPa)',
        'unit': '°C',
        'render_type': 'raster',
        'convert': lambda x: x - 273.15,
        'cmap': 'coolwarm',
        'vmin': None,
        'vmax': None
    },

    # --- ISOLINEE (Campi sinottici: Pressione e Geopotenziale) ---
    'msl': {
        'label': 'Pressione s.l.m. (MSL)',
        'unit': 'hPa',
        'render_type': 'contour',
        'convert': lambda x: x / 100.0,
        'cmap': 'bone',
        'vmin': None,
        'vmax': None
    },
    'z': {
        'label': 'Geopotenziale (500 hPa)',
        'unit': 'dam',
        'render_type': 'contour',
        'convert': lambda x: x / 9.80665 / 10.0,
        'cmap': 'winter',
        'vmin': None,
        'vmax': None
    },

    # --- OVERLAY A MACCHIA (Aree di rischio ed energia) ---
    'cape': {
        'label': 'CAPE (Energia Convettiva)',
        'unit': 'J/kg',
        'render_type': 'overlay',
        'convert': lambda x: x,
        'cmap': 'plasma',
        'vmin': 0,
        'vmax': 2500  # Fisso per soglie di pericolo
    },
    'tp': {
        'label': 'Precipitazioni Totali',
        'unit': 'mm',
        'render_type': 'overlay',
        'convert': lambda x: x * 1000.0,
        'cmap': 'Blues',
        'vmin': 0,
        'vmax': 50
    },

    # --- VETTORI (Vento / Navigazione) ---
    'wind': {
        'label': 'Vento 10m',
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
        'cmap': 'jet',
        'vmin': None,
        'vmax': None
    })
