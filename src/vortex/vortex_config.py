# src/vortex/vortex_config.py
import numpy as np
from matplotlib.colors import LinearSegmentedColormap


def _build_t2m_colormap(vmin=-30.0, vmax=45.0):
    """Costruisce la scala termica estesa (-30°C -> +45°C) con stacco netto allo 0°C."""
    def _norm(val):
        return (val - vmin) / (vmax - vmin)

    colors = [
        (_norm(-30), "#2e004f"),  # viola scuro (gelo estremo)
        (_norm(-20), "#3b0f8f"),  # indaco
        (_norm(-10), "#0044cc"),  # blu intenso
        (_norm(  0), "#80d4ff"),  # azzurro ghiaccio (zero termico netto)
        (_norm(  5), "#a8f0c6"),  # verde acqua chiaro
        (_norm( 12), "#d4f570"),  # verde-giallo
        (_norm( 20), "#ffd147"),  # giallo-ambra
        (_norm( 28), "#ff801a"),  # arancione
        (_norm( 35), "#e61919"),  # rosso
        (_norm( 40), "#990024"),  # rosso scuro / bordeaux
        (_norm( 45), "#ff00aa"),  # magenta (caldo estremo)
    ]
    return LinearSegmentedColormap.from_list("meteo_t2m_ext", colors, N=256)


T2M_VMIN = -30.0
T2M_VMAX = 45.0
T2M_CMAP = _build_t2m_colormap(T2M_VMIN, T2M_VMAX)


def _build_tp_colormap(vmin=0.1, vmax=60.0):
    """Scala precipitazioni non lineare (più contrasto tra 0.5 e 15 mm)."""
    def _norm(val):
        return (val - vmin) / (vmax - vmin)

    colors = [
        (_norm( 0.1), "#e6f7ff"),  # pioviggine leggerissima
        (_norm( 1.0), "#99ddff"),  # pioggia debole
        (_norm( 5.0), "#3399ff"),  # pioggia moderata
        (_norm(15.0), "#0044cc"),  # pioggia forte
        (_norm(30.0), "#7a00cc"),  # molto forte (viola)
        (_norm(45.0), "#cc0099"),  # nubifragio (magenta)
        (_norm(60.0), "#ff3300"),  # estremo (rosso-arancio)
    ]
    return LinearSegmentedColormap.from_list("meteo_tp", colors, N=256)


TP_VMIN = 0.1
TP_VMAX = 60.0
TP_CMAP = _build_tp_colormap(TP_VMIN, TP_VMAX)


VARIABLE_CONFIGS = {
    # --- RASTER CONTINUI (Sfondo termico / igrometrico) ---
    't2m': {
        'label': 'Temperatura 2m (T2M) [°C]',
        'unit': '°C',
        'render_type': 'raster',
        'convert': lambda x: x - 273.15,
        'cmap': T2M_CMAP,
        'vmin': T2M_VMIN,
        'vmax': T2M_VMAX
    },
    't': {
        'label': 'Temperatura superficiale (TMPSFC) [°C]',
        'unit': '°C',
        'render_type': 'raster',
        'convert': lambda x: x - 273.15,
        'cmap': T2M_CMAP,
        'vmin': T2M_VMIN,
        'vmax': T2M_VMAX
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
        'label': 'Precipitazioni Cumulate (TP) [mm]',
        'unit': 'mm',
        'render_type': 'overlay',
        'convert': lambda x: x * 1000.0 if np.nanmax(x) < 1.0 else x,
        'cmap': TP_CMAP,
        'vmin': TP_VMIN,
        'vmax': TP_VMAX
    },
    'apcp': {
        'label': 'Precipitazioni Cumulate GFS (APCP) [mm]',
        'unit': 'mm',
        'render_type': 'overlay',
        'convert': lambda x: x,
        'cmap': TP_CMAP,
        'vmin': TP_VMIN,
        'vmax': TP_VMAX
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
