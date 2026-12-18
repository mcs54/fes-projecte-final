import json
from pathlib import Path

from src.dsp import AudioSignal, Channel, Filter
from src.config_manager import load_config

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
    original = AudioSignal.load_wav(config['config_path'])

    # 3. Add noise to signal (AWGN)
    channel = Channel(config['snr_db'])
    noisy = channel.transmit(original)

    # 4. Determine cutoff freq and apply low pass filter (FFT and LPF)
    lpf = Filter(cutoff_hz = config['cutoff_hz'], energy_threshold = config['energy_threshold'])
    if config['cutoff_mode'] == 'auto':
        cutoff_hz = lpf.estimate_cutoff(original)
    else:
        cutoff_hz = config['cutoff_mode']
    recovered = lpf.apply_lowpass(noisy, cutoff_hz)

    # 5. Export output audio (wav)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True) # Create dir if not existing
    noisy.save_wav(OUTPUT_DIR / 'noisy.wav')
    recovered.save_wav(OUTPUT_DIR / 'recovered.wav')

    # 6. Compute metrics (display and also save to csv)
    # ...

if __name__ == "__main__":
    run_simulation()
