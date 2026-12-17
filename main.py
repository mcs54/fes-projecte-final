import json
from pathlib import Path

from src.dsp import AudioSignal, Channel, Filter
from src.config_manager import load_config

OUTPUT_DIR = Path("data/output") # Audio files are saved here

def run_simulation(config_path = "simulation_config.json") -> None:
    print('TODO: Load config, use config values and compute metrics.')

    # TODO:
    # 1. Load JSON config (config_path)
    try:
        config = load_config(config_path)
    except FileNotFoundError:
        print('Error: Configuration file not found')
        return
    except json.JSONDecodeError as error:
        print('Error: Invalid JSON format in')
        return
    except ValueError as error:
        print('Error: Invalid configuration')
        return

    # 2. Load input signal (wav)
    original = AudioSignal.load_wav('data/input/test.wav') # TODO: Replace hardcoded path!

    # 3. Add noise to signal (AWGN)
    channel = Channel(snr_db=15.0) # TODO: Replace hardcoded SNR!
    noisy = channel.transmit(original)

    # 4. Determine cutoff freq and apply low pass filter (FFT and LPF)
    lpf = Filter(cutoff_hz=None, energy_threshold=0.995) # TODO: Replace hardcoded args!
    # TODO: Only run cutoff estimation if cutoff_mode is set to "auto" in config
    cutoff_hz = lpf.estimate_cutoff(original)
    recovered = lpf.apply_lowpass(noisy, cutoff_hz)

    # 5. Export output audio (wav)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True) # Create dir if not existing
    noisy.save_wav(OUTPUT_DIR / 'noisy.wav')
    recovered.save_wav(OUTPUT_DIR / 'recovered.wav')

    # 6. Compute metrics (display and also save to csv)
    # ...

if __name__ == "__main__":
    run_simulation()
