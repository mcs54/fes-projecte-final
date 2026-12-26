import numpy as np
import csv

from src.dsp import AudioSignal
from datetime import datetime
from pathlib import Path

CSV_PATH = Path("data/output/metrics.csv")
FIELDNAMES: tuple[str, ...] = (
    "timestamp",
    "input_path",
    "snr_db",
    "cutoff_mode",
    "cutoff_hz",
    "energy_threshold",
    "mse_before",
    "mse_after",
    "err_reduction_perc",
)

def compute_mse(original: AudioSignal, processed: AudioSignal) -> float:
    # Cast to float64 to avoid precision loss and overflow when squaring differences
    og = np.asarray(original.samples, dtype = np.float64)
    proc = np.asarray(processed.samples, dtype = np.float64)

    if og.ndim != 1 or proc.ndim != 1:
        raise ValueError('MSE inputs must be a 1D array')
    if og.size != proc.size:
        raise ValueError('Signals length do not match')
    if og.size == 0:
        raise ValueError('MSE inputs must not be empty')

    return float(np.mean((og-proc) ** 2))

def compute_err_reduction(mse_before: float, mse_after: float) -> float:
    if mse_before < 0 or mse_after < 0:
        raise ValueError('MSE values can not be negative')
    if mse_before == 0:
        return 0
    return ((mse_before - mse_after) / mse_before) * 100

def print_metrics(
    cutoff_hz: float,
    mse_before: float,
    mse_after: float,
    err_reduction_perc: float,
    cutoff_mode: str
):
    print('\n--- SIMULATION METRICS ---')
    print(f'Cutoff frequency: {cutoff_hz:.2f} [Hz] (Mode: {cutoff_mode})')
    print(f'MSE before filtering (noisy): {mse_before}')
    print(f'MSE after filtering (recovered): {mse_after}')
    if err_reduction_perc > 0:
        print(f'Error reduced by: {err_reduction_perc:.2f} %')
    elif err_reduction_perc < 0:
        print(f'Error increased by: {abs(err_reduction_perc):.2f} % (filtering degraded signal, which can happen if SNR is high enough)')
    else:
        print('Error change: 0.00 % (no change)')

def save_metrics(config: dict, cutoff_hz: float, mse_before: float, mse_after: float, err_reduction_perc: float, path = CSV_PATH) -> None:
    csv_path = Path(path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not csv_path.exists() or csv_path.stat().st_size == 0

    row = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "input_path": (config["input_path"]),
            "snr_db": config["snr_db"],
            "cutoff_mode": config["cutoff_mode"],
            "cutoff_hz": cutoff_hz,
            "energy_threshold": config["energy_threshold"],
            "mse_before": mse_before,
            "mse_after": mse_after,
            "err_reduction_perc": err_reduction_perc,
        }

    file = open(csv_path, mode = "a", newline="", encoding="utf-8")
    try:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        if write_header:
            writer.writeheader()
        writer.writerow(row)
    finally:
        file.close()

def load_last_metrics(path: str | Path = CSV_PATH) -> dict[str, str] | None:
    csv_path = Path(path)
    if not csv_path.is_file():
            return None

    last_row: dict[str, str] | None = None
    file = open(csv_path, mode = 'r', newline = '', encoding = 'utf-8')
    try:
        reader = csv.DictReader(file)
        for row in reader:
            last_row = row
    finally:
        file.close()

    return last_row

def print_last_metrics(row: dict[str, str]) -> None:
    print(f'Last run: {row['timestamp']}')
    print(f'Input: {row['input_path']}')
    print(f'SNR: {float(row['err_reduction_perc'])}')
    print_metrics(
    cutoff_hz=float(row["cutoff_hz"]),
        mse_before=float(row["mse_before"]),
        mse_after=float(row["mse_after"]),
        err_reduction_perc=float(row["err_reduction_perc"]),
        cutoff_mode=row["cutoff_mode"],
            )
