import numpy as np

from src.dsp import AudioSignal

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
