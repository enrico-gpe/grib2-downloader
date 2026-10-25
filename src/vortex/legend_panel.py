# ----------------------------------------------------------------------
# Copyright (C) 2026 Enrico Pozzi (https://github.com/enrico-gpe)
# Distributed under the terms of the GNU General Public License v3 (GPLv3)
# Project: Weather GRIB2 Downloader / Vortex Analyzer
# ----------------------------------------------------------------------

import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib as mpl

class LegendPanel(ttk.LabelFrame):
    """
    Pannello laterale dedicato alla legenda/colorbar verticale del raster attivo.
    """
    def __init__(self, parent):
        super().__init__(parent, text=" Legenda Raster ", padding=5)

        # Creiamo una figura Matplotlib dedicata e verticale per la colorbar
        self.fig, self.ax = plt.subplots(figsize=(1.2, 4))
        self.fig.subplots_adjust(left=0.05, right=0.4, top=0.95, bottom=0.05)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=2, pady=2)

        self.current_mappable = None
        self.clear_legend()

    def update_legend(self, mappable, var_name=""):
        """Aggiorna la legenda verticale in base all'artista raster corrente."""
        self.ax.clear()
        self.current_mappable = mappable

        if mappable is not None:
            # Crea una colorbar verticale pulita
            sm = plt.cm.ScalarMappable(cmap=mappable.cmap, norm=mappable.norm)
            sm.set_array(mappable.get_array())

            cbar = self.fig.colorbar(sm, cax=self.ax, orientation='vertical')
            cbar.set_label(var_name.upper(), fontsize=9, fontweight='bold', loc='top', rotation=0)
            cbar.ax.yaxis.set_label_coords(0.5, 1.08)
            cbar.ax.tick_params(labelsize=8)
            cbar.ax.set_title(var_name.upper(), fontsize=9, fontweight='bold', pad=6)
        else:
            self.ax.axis('off')

        self.canvas.draw()

    def clear_legend(self):
        """Pulisce la legenda se nessun layer è attivo."""
        self.ax.clear()
        self.ax.axis('off')
        self.canvas.draw()
