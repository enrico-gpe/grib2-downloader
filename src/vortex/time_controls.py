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
