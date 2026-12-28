from pathlib import Path

from src.config_manager import validate_config
from src.dsp import AudioSignal, Channel, Filter
from src.metrics import compute_err_reduction, compute_mse, print_metrics, save_metrics

OUTPUT_DIR = Path("data/output") # Audio files are saved here

def run_simulation(config: dict) -> None:
    """Run the simulation flow from an already-loaded configuration dictionary."""
    try:
        validate_config(config) # Should be validated already, but better safe than sorry
    except (ValueError, TypeError) as error:
        print(f'Error: Invalid configuration: {error}')
        return

    # 1. Load input signal (wav)
    try:
        original = AudioSignal.load_wav(config['input_path'])
    except (FileNotFoundError, ValueError) as error:
        print(f'Error: Failed to load input audio: {error}')
        return

    # 2. Add noise to signal (AWGN)
    channel = Channel(config['snr_db'])
    try:
        noisy = channel.transmit(original)
    except ValueError as error:
        print(f'Error: Channel transmission failed: {error}')
        return

    # 3. Determine cutoff freq and apply low pass filter (FFT and LPF)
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

    # 4. Export output audio (wav)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True) # Create dir if not existing
    original.save_wav(OUTPUT_DIR / 'original.wav')
    noisy.save_wav(OUTPUT_DIR / 'noisy.wav')
    recovered.save_wav(OUTPUT_DIR / 'recovered.wav')

    # 5. Compute metrics (display and also save to csv)
    mse_before = compute_mse(original, noisy)
    mse_after = compute_mse(original, recovered)
    err_reduction = compute_err_reduction(mse_before, mse_after)
    print_metrics(cutoff_hz, mse_before, mse_after, err_reduction, cutoff_mode = config['cutoff_mode'])
    try:
        save_metrics(config, cutoff_hz, mse_before, mse_after, err_reduction)
    except OSError as error:
        print(f'Failed to save metrics history: {error}')
    print(f'\nCheck the {OUTPUT_DIR} folder to find and playback noisy.wav and recovered.wav!')
