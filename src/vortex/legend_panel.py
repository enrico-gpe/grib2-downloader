# legend_panel.py

# ----------------------------------------------------------------------
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer
# ----------------------------------------------------------------------

import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class LegendPanel(ttk.LabelFrame):
    """
    Pannello laterale dedicato alla legenda/colorbar verticale del raster attivo.
    """
    def __init__(self, parent):
        super().__init__(parent, text=" Legenda Raster ", padding=5)

        # Figura Matplotlib dedicata e verticale per la colorbar
        self.fig, self.ax = plt.subplots(figsize=(1.2, 4))
        self.fig.subplots_adjust(left=0.05, right=0.45, top=0.92, bottom=0.05)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        self.current_mappable = None
        self._last_signature = None
        self.clear_legend()

    def update_legend(self, mappable, var_name=""):
        """Aggiorna la legenda verticale solo quando cambiano variabile o limiti."""
        if mappable is None:
            self.clear_legend()
            return

        vmin = mappable.norm.vmin
        vmax = mappable.norm.vmax
        cmap = mappable.cmap
        signature = (var_name, vmin, vmax, getattr(cmap, "name", str(cmap)))

        # Se la scala e la variabile sono identiche allo step precedente, non ridisegnare
        if signature == self._last_signature:
            return

        self._last_signature = signature
        self.current_mappable = mappable

        self.ax.clear()
        self.ax.axis('on')

        sm = plt.cm.ScalarMappable(cmap=cmap, norm=mappable.norm)
        sm.set_array([])

        cbar = self.fig.colorbar(sm, cax=self.ax, orientation='vertical')
        cbar.ax.tick_params(labelsize=8)
        cbar.ax.set_title(var_name.upper(), fontsize=9, fontweight='bold', pad=8)

        self.canvas.draw_idle()

    def clear_legend(self):
        """Pulisce la legenda se nessun layer è attivo."""
        self._last_signature = None
        self.current_mappable = None
        self.ax.clear()
        self.ax.axis('off')
        self.canvas.draw_idle()
