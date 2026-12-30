import json
import math

required_keys = {
    "input_path",
    "snr_db",
    "cutoff_mode",
    "cutoff_hz",
    "energy_threshold",
}

def validate_config(config: dict) -> None:
    if not isinstance(config, dict):
        raise TypeError('Configuration must be a dictionary')
    # Check for missing keys
    missing_keys = required_keys - config.keys()
    if missing_keys:
        raise ValueError('Missing required configuration keys')
    # Validate `input_path`
    input_path = config['input_path']
    if not isinstance(input_path, str) or not input_path.strip():
        raise ValueError('"input_path" must be a non-empty string')
    # Validate  `snr_db`
    snr_db = config['snr_db']
    if isinstance(snr_db, bool) or not isinstance(snr_db, (int, float)):
        raise TypeError('"snr_db" must be a number (int or float)')
    if not math.isfinite(snr_db):
        raise ValueError('"snr_db" must be a finite number')
    # Validate `cutoff_mode`
    cutoff_mode = config['cutoff_mode']
    if cutoff_mode != 'auto' and cutoff_mode != 'manual':
        raise ValueError('"cutoff_mode" must be either "auto" or "manual"')
    # Validate `cutoff_hz`
    cutoff_hz = config['cutoff_hz']
    if cutoff_mode == 'manual':
        if isinstance(cutoff_hz, bool) or not isinstance(cutoff_hz, (int, float)) or not math.isfinite(cutoff_hz) or cutoff_hz <= 0:
            raise ValueError('"cutoff_hz" must be a positive number when "cutoff_mode" is "manual"')
    elif cutoff_hz is not None and (isinstance(cutoff_hz, bool) or not isinstance(cutoff_hz, (int, float)) or not math.isfinite(cutoff_hz) or cutoff_hz <= 0):
        raise ValueError('"cutoff_hz" must be null or a positive finite number when "cutoff_mode" is "auto"')
    # Validate `energy_threshold`
    energy_threshold = config['energy_threshold']
    if isinstance(energy_threshold, bool) or not isinstance(energy_threshold, (int, float)):
        raise TypeError('"energy_threshold" must be a number (int or float).')
    if not (0 < energy_threshold < 1):
        raise ValueError('"energy_threshold" must be strictly between 0 and 1')

def load_config(path: str = 'simulation_config.json') -> dict:
    with open(path, 'r', encoding = 'utf-8') as file:
        config = json.load(file)

    validate_config(config)

    config['snr_db'] = float(config['snr_db'])
    config['energy_threshold'] = float(config['energy_threshold'])
    if config['cutoff_hz'] != None:
        config['cutoff_hz'] = float(config['cutoff_hz'])

    return config

def save_config(config: dict, path: str = 'simulation_config.json') -> None:
    validate_config(config)

    with open(path, 'w', encoding = 'utf-8') as file:
        json.dump(config, file, indent = 4) # save the file as a readable format
