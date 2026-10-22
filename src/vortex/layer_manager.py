import tkinter as tk
from tkinter import ttk

class LayerManagerPanel(ttk.LabelFrame):
    """
    Pannello stile GIS per attivare e selezionare le variabili/layer da visualizzare.
    """
    def __init__(self, parent, on_var_change=None):
        super().__init__(parent, text=" Layer & Parametri GIS ", padding=8)
        self.on_var_change = on_var_change

        ttk.Label(self, text="Seleziona Variabile/Raster:").pack(anchor="w", pady=(2, 4))

        self.cmb_vars = ttk.Combobox(self, state="readonly")
        self.cmb_vars.pack(fill=tk.X, pady=4)
        self.cmb_vars.bind("<<ComboboxSelected>>", self._on_select)

        # Sezione opzioni layer sovrapposti
        ttk.Separator(self, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=8)
        ttk.Label(self, text="Overlays Attivi:").pack(anchor="w")

        self.var_cities = tk.BooleanVar(value=True)
        chk_cities = ttk.Checkbutton(self, text="Città di Riferimento", variable=self.var_cities, command=self._on_select)
        chk_cities.pack(anchor="w", pady=2)

        self.var_grid = tk.BooleanVar(value=True)
        chk_grid = ttk.Checkbutton(self, text="Griglia Lat/Lon", variable=self.var_grid, command=self._on_select)
        chk_grid.pack(anchor="w", pady=2)

    def update_variables(self, datasets):
        """Popola la tendina dando priorità alle variabili 2D di superficie (es. t2m, prmsl)."""
        var_list = []
        for ds in datasets:
            for v in ds.data_vars:
                var_list.append(v)

        unique_vars = sorted(list(set(var_list)))

        # Ordina la lista mettendo prima le variabili meteo standard di superficie
        priorities = ['t2m', 'prmsl', 'msl', 't', 'u10', 'v10', 'tp']
        sorted_vars = []
        for p in priorities:
            if p in unique_vars:
                sorted_vars.append(p)
                unique_vars.remove(p)

        # Aggiunge le restanti
        sorted_vars.extend(unique_vars)

        self.cmb_vars['values'] = sorted_vars
        if sorted_vars:
            self.cmb_vars.current(0)  # Seleziona automaticamente la prima (es. t2m o prmsl)

    def get_selected_variable(self):
        return self.cmb_vars.get()

    def _on_select(self, event=None):
        if self.on_var_change:
            self.on_var_change()
