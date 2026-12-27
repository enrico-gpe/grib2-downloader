# src/saved_points_manager.py
import csv
import os

DEFAULT_CSV_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "saved_points.csv")
)

class SavedPointsManager:
    def __init__(self, csv_path=DEFAULT_CSV_PATH):
        self.csv_path = csv_path
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.csv_path):
            with open(self.csv_path, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["name", "lat", "lon"])

    def load_all(self):
        """Restituisce un dizionario {nome: (lat, lon)} ordinato per nome."""
        points = {}
        if not os.path.exists(self.csv_path):
            return points
        with open(self.csv_path, "r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = (row.get("name") or "").strip()
                if not name:
                    continue
                try:
                    lat = float(row["lat"])
                    lon = float(row["lon"])
                    points[name] = (lat, lon)
                except (ValueError, KeyError, TypeError):
                    continue
        return dict(sorted(points.items(), key=lambda x: x[0].lower()))

    def save_point(self, name, lat, lon):
        """Aggiunge o aggiorna un punto salvato."""
        name = name.strip()
        if not name:
            raise ValueError("Il nome del punto non può essere vuoto.")
        points = self.load_all()
        points[name] = (float(lat), float(lon))
        self._write_all(points)

    def delete_point(self, name):
        """Rimuove un punto salvato per nome."""
        points = self.load_all()
        if name in points:
            del points[name]
            self._write_all(points)

    def _write_all(self, points):
        with open(self.csv_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["name", "lat", "lon"])
            for name, (lat, lon) in points.items():
                writer.writerow([name, f"{lat:.4f}", f"{lon:.4f}"])
