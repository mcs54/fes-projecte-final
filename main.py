import json
from pathlib import Path

from src.dsp import AudioSignal, Channel, Filter
from src.config_manager import load_config
from src.metrics import compute_err_reduction, compute_mse, print_metrics

OUTPUT_DIR = Path("data/output") # Audio files are saved here

def run_simulation(config_path = "simulation_config.json") -> None:
    # 1. Load JSON config (config_path)
    try:
        config = load_config(config_path)
    except FileNotFoundError as error:
        print(f'Error: Configuration file not found: {error}')
        return
    except json.JSONDecodeError as error:
        print(f'Error: Invalid JSON format: {error}')
        return
    except ValueError as error:
        print(f'Error: Invalid configuration: {error}')
        return

    # 2. Load input signal (wav)
    try:
        original = AudioSignal.load_wav(config['input_path'])
    except (FileNotFoundError, ValueError) as error:
        print(f'Error: Failed to load input audio: {error}')
        return

    # 3. Add noise to signal (AWGN)
    channel = Channel(config['snr_db'])
    try:
        noisy = channel.transmit(original)
    except ValueError as error:
        print(f'Error: Channel transmission failed: {error}')
        return

    # 4. Determine cutoff freq and apply low pass filter (FFT and LPF)
    lpf = Filter(cutoff_hz=config['cutoff_hz'], energy_threshold=config['energy_threshold'])
    if config['cutoff_mode'] == 'auto':
        cutoff_hz = lpf.estimate_cutoff(original)
    else:
        cutoff_hz = config['cutoff_hz']

    try:
        recovered = lpf.apply_lowpass(noisy, cutoff_hz)
    except ValueError as error:
        print(f'Error: Filtering failed: {error}')
        return

    # 5. Export output audio (wav)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True) # Create dir if not existing
    noisy.save_wav(OUTPUT_DIR / 'noisy.wav')
    recovered.save_wav(OUTPUT_DIR / 'recovered.wav')

    # 6. Compute metrics (display and also save to csv)
    mse_before = compute_mse(original, noisy)
    mse_after = compute_mse(original, recovered)
    err_reduction = compute_err_reduction(mse_before, mse_after)
    print_metrics(cutoff_hz, mse_before, mse_after, err_reduction, cutoff_mode = config['cutoff_mode'])
    print(f'\nCheck the {OUTPUT_DIR} folder to find and playback noisy.wav and recovered.wav!')

if __name__ == "__main__":
    run_simulation()
