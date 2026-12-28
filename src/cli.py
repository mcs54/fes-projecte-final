"""Interactive terminal menu and its configuration flows."""

import json
import math
import csv
from pathlib import Path

from src.config_manager import load_config, save_config
from src.dsp import AudioSignal
from src.simulation import OUTPUT_DIR, run_simulation
from src.metrics import load_last_metrics, print_last_metrics

CONFIG_PATH = "simulation_config.json"
RECORDING_PATH = Path("data/input/recorded.wav")
DEFAULT_RECORDING_DURATION_S = 5.0


def run_menu() -> None:
    """Display the main menu and dispatch the selected option until exit."""
    try:
        while True:
            print("\n=== Audio Noise Filter Simulator ===")
            print("1. Run simulation")
            print("2. Play audio")
            print("3. View last simulation metrics")
            print("4. Exit")
            choice = input("\nSelect an option: ").strip()

            if choice == "1":
                choose_simulation_flow()
                input("\nPress Enter to return to the menu...")
            elif choice == "2":
                play_audio()
            elif choice == "3":
                show_last_metrics()
            elif choice == "4":
                print("Goodbye!")
                return
            else:
                print("Invalid option. Please choose 1, 2 or 3.")
    except (KeyboardInterrupt, EOFError):
        print("\nExiting.")


def load_config_or_report(config_path: str = CONFIG_PATH) -> dict | None:
    """Load the config file, printing a clear error and returning None on failure."""
    # TODO: Once custom configuration flow is implemented, configuration
    # file errors should route there instead of returning to the menu.
    # For example it can ask "Setup new config instead? [Y/n]"
    try:
        return load_config(config_path)
    except FileNotFoundError as error:
        print(f"Error: Configuration file not found: {error}")
    except json.JSONDecodeError as error:
        print(f"Error: Invalid JSON format: {error}")
    except (ValueError, TypeError) as error:
        print(f"Error: Invalid configuration: {error}")
    return None


def run_simulation_with_current_config(config_path: str = CONFIG_PATH) -> None:
    """Load, display and validate the current config, then run the simulation."""
    config = load_config_or_report(config_path)
    if config is None:
        if confirm("\nSetup a new configuration instead? [y/N] "):
            run_simulation_with_custom_config(config_path)
        return

    print_config(config)

    input_path = resolve_input_path(config)
    if input_path is None:
        return

    if input_path != config["input_path"]:
        print(f'\nInput path changed: "{config["input_path"]}" -> "{input_path}"')
        if confirm("Save this input path in simulation_config.json? [y/N] "):
            config["input_path"] = input_path
            try:
                save_config(config, config_path)
                print(f"Saved updated configuration to {config_path}.")
            except OSError as error:
                print(f"Error: Failed to save configuration: {error}")

    config["input_path"] = input_path
    run_simulation(config=config)


def print_config(config: dict) -> None:
    """Print the configuration parameters in a readable format."""
    cutoff = (
        "estimated automatically"
        if config["cutoff_mode"] == "auto"
        else f"{config['cutoff_hz']:g} Hz"
    )
    print("\n--- CURRENT CONFIGURATION ---")
    print(f"Input path:       {config['input_path']}")
    print(f"SNR:              {config['snr_db']:g} dB")
    print(f"Cutoff mode:      {config['cutoff_mode']}")
    print(f"Cutoff frequency: {cutoff}")
    print(f"Energy threshold: {config['energy_threshold']:g}")


def validate_input_path(path: str) -> str | None:
    """Return an error message if `path` is not a loadable mono .wav file, else None."""
    if not path.strip():
        return "Path is empty."
    if not Path(path).is_file():
        return f"File not found: '{path}'"
    try:
        AudioSignal.load_wav(path)
    except (FileNotFoundError, ValueError, OSError) as error:
        return f"Failed to load input audio: {error}"
    return None


def resolve_input_path(config: dict) -> str | None:
    """Return a valid input path from the config, prompting to record or enter one if invalid.

    Returns None if the user cancels.
    """
    error = validate_input_path(config["input_path"])
    if error is None:
        return config["input_path"]

    print(f"\nInvalid input audio in current configuration: {error}")
    while True:
        print("Options: [r] Record new audio, [p] Enter a .wav path, [c] Cancel")
        choice = input("Choose an option: ").strip().lower()
        if choice in ("c", ""):
            print("Returning to the menu.")
            return None
        if choice == "r":
            recorded_path = record_audio()
            if recorded_path is not None:
                return recorded_path
        elif choice == "p":
            entered_path = input("Path to .wav file: ").strip()
            error = validate_input_path(entered_path)
            if error is None:
                return entered_path
            print(f"Invalid path: {error}")
        else:
            print("Unknown option. Please choose r, p or c.")


def record_audio() -> str | None:
    """Prompt for a duration, record from the microphone and save to RECORDING_PATH."""
    duration = prompt_duration()
    print(f"Recording {duration:g} s of audio... (speak now)")
    try:
        signal = AudioSignal.record(duration)
    except (ValueError, RuntimeError) as error:
        print(f"Error: Recording failed: {error}")
        return None
    try:
        signal.save_wav(RECORDING_PATH)
    except OSError as error:
        print(f"Error: Failed to save recording: {error}")
        return None
    print(f"Recording saved to {RECORDING_PATH}.")
    return str(RECORDING_PATH)


def prompt_duration() -> float:
    """Prompt for a positive recording duration in seconds (Enter uses the default)."""
    while True:
        raw = input(
            f"Recording duration in seconds [default {DEFAULT_RECORDING_DURATION_S:g}]: "
        ).strip()
        if raw == "":
            return DEFAULT_RECORDING_DURATION_S
        try:
            duration = float(raw)
        except ValueError:
            print("Please enter a valid number.")
            continue
        if not math.isfinite(duration) or duration <= 0:
            print("Duration must be a finite positive number.")
            continue
        return duration


def play_audio() -> None:
    """Show a submenu to play the original, noisy or recovered audio signal."""
    while True:
        print("\n--- PLAY AUDIO ---")
        print("1. Original")
        print("2. Noisy")
        print("3. Recovered")
        print("4. Back")
        choice = input("\nSelect an option: ").strip()

        if choice in ("4", ""):
            return
        if choice == "1":
            path = str(OUTPUT_DIR / "original.wav")
        elif choice == "2":
            path = str(OUTPUT_DIR / "noisy.wav")
        elif choice == "3":
            path = str(OUTPUT_DIR / "recovered.wav")
        else:
            print("Invalid option. Please choose 1, 2, 3 or 4.")
            continue

        play_audio_file(path)


def play_audio_file(path: str) -> None:
    """Load a .wav file and play it, reporting errors instead of crashing."""
    try:
        signal = AudioSignal.load_wav(path)
    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"Error: Failed to load audio '{path}': {error}")
        return
    print(f"Playing '{path}'...")
    try:
        signal.play()
    except RuntimeError as error:
        print(f"Error: {error}")


def confirm(prompt: str) -> bool:
    """Return True only if the user answers 'yes' to a [y/N] prompt."""
    return input(prompt).strip().lower() in ("y", "yes")


def choose_simulation_flow(config_path: str = CONFIG_PATH) -> None:
    """Let the user run with the current config or create a custom one."""
    while True:
        print("\n--- RUN SIMULATION ---")
        print("1. Use current configuration")
        print("2. Use custom configuration")
        print("3. Back")
        choice = input("\nSelect an option: ").strip()

        if choice == "1":
            run_simulation_with_current_config(config_path)
            return
        elif choice == "2":
            run_simulation_with_custom_config(config_path)
            return
        elif choice in ("3", ""):
            return
        else:
            print("Invalid option. Please choose 1, 2 or 3.")


def run_simulation_with_custom_config(config_path: str = CONFIG_PATH) -> None:
    """Prompt the user for all simulation parameters, optionally save, and run."""
    print("\n--- CUSTOM CONFIGURATION ---")
    input_path = prompt_input_path()
    if input_path == None:
        return

    snr_db = prompt_snr()
    cutoff_mode, cutoff_hz = prompt_cutoff()
    energy_threshold = prompt_energy_threshold()

    config = {
        "input_path": input_path,
        "snr_db": snr_db,
        "cutoff_mode": cutoff_mode,
        "cutoff_hz": cutoff_hz,
        "energy_threshold": energy_threshold,
    }

    print_config(config)

    if confirm(f"\nSave this configuration to {config_path}? [y/N] "):
        try:
            save_config(config, config_path)
            print(f"Saved configuration to {config_path}")
        except (OSError, ValueError, TypeError) as error:
            print(f"Failed to save configuration: {error}")
    run_simulation(config = config)


def prompt_input_path() -> str | None:
    """Ask the user to record new audio or enter a valid .wav path."""
    while True:
        print("Input audio: [r] Record new audio, [p] Enter a .wav path, [c] Cancel")
        choice = input("Choose an option: ").strip().lower()
        if choice in ("c", ""):
            print("Returning to the menu.")
            return None
        if choice == "r":
            recorded_path = record_audio()
            if recorded_path is not None:
                return recorded_path
        elif choice == "p":
            entered_path = input("Path to .wav file: ").strip()
            error = validate_input_path(entered_path)
            if error is None:
                return entered_path
            print(f"invalid path: {error}")
        else:
            print("Unknown option. Please choose r, p or c.")


def prompt_snr() -> float:
    """Prompt for a finite SNR value in dB."""
    while True:
        raw = input("SNR in dB [default 15]: ").strip()
        if raw == "":
            return 15.0
        try:
            snr = float(raw)
        except ValueError:
            print("SNR must be a finite number.")
            continue
        if not math.isfinite(snr):
            print("SNR must be a finite number.")
            continue
        return snr


def prompt_cutoff() -> tuple[str, float | None]:
    """Prompt for cutoff frequency in Hz, or blank for automatic mode."""
    while True:
        raw = input("Cutoff frequency in Hz [blank for auto]: ").strip()
        if raw == "":
            return "auto", None
        try:
            cutoff_hz = float(raw)
        except ValueError:
            print("Please enter a valid number or leave blank for auto.")
            continue
        if not math.isfinite(cutoff_hz) or cutoff_hz <= 0:
            print("Cutoff frequency must be a finite positive number.")
            continue
        return "manual", cutoff_hz


def prompt_energy_threshold() -> float:
    """Prompt for energy threshold strictly between 0 and 1."""
    while True:
            raw = input("Energy threshold (0 < x < 1) [default 0.995]: ").strip()
            if raw == "":
                return 0.995
            try:
                threshold = float(raw)
            except ValueError:
                print("Please enter a valid number.")
                continue
            if not math.isfinite(threshold) or not (0.0 < threshold < 1.0):
                print("Energy threshold must be strictly between 0 and 1.")
                continue
            return threshold


def show_last_metrics() -> None:
    """Read and display the last recorded simulation metrics from CSV."""
    try:
        row = load_last_metrics()
    except (OSError, csv.Error) as error:
        print(f"Failed to read metrics history: {error}")
        return
    if row is None:
        print("No simulation history found. Run a simulation first.")
        return

    try:
        print_last_metrics(row)
    except (KeyError, ValueError) as error:
        print(f"Malformed metrics entry: {error}")
        return

    input("\nPress Enter to return to the menu...")
