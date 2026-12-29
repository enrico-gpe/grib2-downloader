# Weather GRIB2 Downloader
# Copyright (C) 2026 Enrico
#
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


from ..config_manager import ConfigManager

def save_current_settings(self, show_feedback=False):
    model_name = self.cmb_model.get()
    selected_vars = [
        name for name, is_sel in self.var_checks.items() if is_sel.get()
    ]
    if "Open-Meteo" in model_name:
        self.config["selected_vars_openmeteo"] = selected_vars
    elif "AIGFS" in model_name:
        self.config["selected_vars_aigfs"] = selected_vars
    elif "CFSv2 Monthly" in model_name:
        self.config["selected_vars_cfs_monthly"] = selected_vars
    elif "CFSv2" in model_name:
        self.config["selected_vars_cfs"] = selected_vars
    elif "GFS + WW3" in model_name:
        self.config["selected_vars_gfs_ww3"] = selected_vars
    elif "GFS" in model_name:
        self.config["selected_vars_gfs"] = selected_vars
    elif "WW3" in model_name:
        self.config["selected_vars_ww3"] = selected_vars
    else:
        self.config["selected_vars_icon"] = selected_vars

    self.config["model"] = model_name
    self.config["north"] = self.ent_north.get().strip()
    self.config["south"] = self.ent_south.get().strip()
    self.config["west"] = self.ent_west.get().strip()
    self.config["east"] = self.ent_east.get().strip()
    self.config["start_h"] = self.ent_start_h.get().strip()
    self.config["end_h"] = self.ent_end_h.get().strip()
    self.config["step_h"] = self.ent_step_h.get().strip()
    self.config["output_dir"] = self.ent_dir_path.get().strip()
    self.config["output_file"] = self.ent_out_name.get().strip()
    self.config["show_borders"] = self.var_show_borders.get()
    self.config["show_lakes"] = self.var_show_lakes.get()
    self.config["show_rivers"] = self.var_show_rivers.get()
    city_pop = self.var_city_pop.get()
    if city_pop in ("1k+", "10k+", "50k+", "100k+"):
        self.config["show_cities"] = False
        self.config["city_pop"] = "1M+"
    else:
        self.config["show_cities"] = self.var_show_cities.get()
        self.config["city_pop"] = city_pop
    ConfigManager.save_config(self.config)

    if show_feedback:
        self.lbl_status.config(
            text="Impostazioni salvate con successo!", foreground="green"
        )
        print("[DEBUG] Configurazione salvata manualmente dall'utente.")
