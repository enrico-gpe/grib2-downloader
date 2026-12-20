import os
from datetime import datetime, timedelta
from herbie import Herbie


def _find_latest_cfs_monthly(
    kind: str = "pgbf",
    member: int = 1,
    month: int = 1,
    hour=None,
    max_lookback_days: int = 5,
    save_dir: str = ".",
):
    """Trova l'ultimo run CFSv2 monthly_means disponibile."""
    today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

    for delta in range(max_lookback_days):
        candidate_date = today - timedelta(days=delta)
        date_str = candidate_date.strftime("%Y-%m-%d")
        try:
            H = Herbie(
                date_str,
                model="cfs",
                product="monthly_means",
                kind=kind,
                member=member,
                month=month,
                hour=hour,
                save_dir=save_dir,
            )
            if H.grib is not None:
                return H, date_str
        except Exception:
            continue

    return None, None


def download_cfs_monthly_means(
    months=None,
    kinds=None,
    member: int = 1,
    hour=None,
    save_dir: str = ".",
    progress_callback=None,
    status_callback=None,
):
    """Scarica i file GRIB2 mensili pre-calcolati da CFSv2 (Herbie).

    Parametri:
        months: lista di mesi forecast (es. [1, 2, 3]). Default: [1, 2, 3].
        kinds: lista di tipologie ('pgbf' = pressione/quota, 'flxf' = superficie/flussi).
        member: membro ensemble (default 1).
        hour: None per la media mensile intera (oppure 0, 6, 12, 18).
        save_dir: cartella di destinazione.
    Restituisce:
        (lista_percorsi_scaricati, lista_step_mancanti)
    """
    if months is None:
        months = [1, 2, 3]
    if kinds is None:
        kinds = ["pgbf"]

    os.makedirs(save_dir, exist_ok=True)
    downloaded_files = []
    missing_steps = []

    tasks = [(k, m) for k in kinds for m in months]
    total = len(tasks)

    for idx, (kind, month) in enumerate(tasks, start=1):
        if status_callback:
            status_callback(
                f"Download CFSv2 monthly_means ({kind}, mese +{month}) [{idx}/{total}]..."
            )

        H, run_date = _find_latest_cfs_monthly(
            kind=kind,
            member=member,
            month=month,
            hour=hour,
            save_dir=save_dir,
        )

        if H is None:
            missing_steps.append(month)
            if progress_callback:
                progress_callback(idx, total)
            continue

        local_path = H.download(save_dir=save_dir)
        if local_path and os.path.exists(local_path):
            downloaded_files.append(str(local_path))
        else:
            missing_steps.append(month)

        if progress_callback:
            progress_callback(idx, total)

    return downloaded_files, missing_steps