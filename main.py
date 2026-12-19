import json

from src.config_manager import load_config
from src.simulation import run_simulation

if __name__ == "__main__":
    try:
        config = load_config("simulation_config.json")
    except FileNotFoundError as error:
        print(f'Error: Configuration file not found: {error}')
    except json.JSONDecodeError as error:
        print(f'Error: Invalid JSON format: {error}')
    except ValueError as error:
        print(f'Error: Invalid configuration: {error}')
    else:
        run_simulation(config)
