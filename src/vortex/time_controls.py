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


import tkinter as tk
from tkinter import ttk

class TimeControlPanel(ttk.Frame):
    """
    Barra di controllo temporale per avanzare nei forecast step.
    """
    def __init__(self, parent, on_step_change=None):
        super().__init__(parent, padding=5)
        self.on_step_change = on_step_change

        self.btn_prev = ttk.Button(self, text="◀", width=3, command=self._prev_step)
        self.btn_prev.pack(side=tk.LEFT, padx=2)

        self.btn_next = ttk.Button(self, text="▶", width=3, command=self._next_step)
        self.btn_next.pack(side=tk.LEFT, padx=2)

        self.lbl_step = ttk.Label(self, text="Step: 0 (t=1)")
        self.lbl_step.pack(side=tk.LEFT, padx=8)

        self.slider = ttk.Scale(self, from_=0, to=0, orient=tk.HORIZONTAL, command=self._on_slider_move)
        self.slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

    def set_max_steps(self, total_steps):
        max_val = max(0, total_steps - 1)
        self.slider.config(to=max_val)
        self.slider.set(0)

    def _prev_step(self):
        curr = int(self.slider.get())
        if curr > 0:
            self.slider.set(curr - 1)

    def _next_step(self):
        curr = int(self.slider.get())
        if curr < float(self.slider.cget("to")):
            self.slider.set(curr + 1)

    def _on_slider_move(self, val):
        step_idx = int(float(val))
        self.lbl_step.config(text=f"Step: {step_idx} (t={step_idx + 1})")
        if self.on_step_change:
            self.on_step_change(step_idx)
