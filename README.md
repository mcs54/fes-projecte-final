# Simulador de Transmissió i Filtratge de Senyals d'Àudio amb Soroll

Projecte final de l'assignatura (FES). Simula la transmissió d'un senyal d'àudio mono per un canal amb soroll blanc gaussià additiu (AWGN), aplica un filtratge passabaix ideal en el domini freqüencial i avalua la recuperació mitjançant l'error quadràtic mitjà (MSE).

**Equip:** Ricardo Christmann i Martí Carreras Serra

## Documentació

* [L1 - Definició del Projecte](docs/L1_Intro.md)
* [L2 - Disseny Inicial i Especificació de l'MVP](docs/L2_Design_MVP.md)
* [L3 - MVP](docs/L3_MVP.md)

## Instal·lació i Ús

```bash
# 1. Crear entorn virtual i instal·lar dependències (numpy, scipy, sounddevice)
make setup
# Alternativa directa:
#   Linux/macOS: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
#   Windows:     python -m venv .venv && .venv\Scripts\pip install -r requirements.txt

# 2. Configurar paràmetres a simulation_config.json i executar
make run
# En executar-se s'obre un menú interactiu: "Run simulation" (usa la
# configuració actual, amb opció de gravar un àudio nou si la ruta no és vàlida),
# "Play audio" (reprodueix l'àudio original, el sorollós o el recuperat) o "Exit".
# Alternativa directa:
#   Linux/macOS: .venv/bin/python main.py
#   Windows:     .venv\Scripts\python main.py

# 3. Netejar fitxers generats
make clean

# 4. Executar els tests unitaris
make test
# Alternativa directa:
#   Linux/macOS: .venv/bin/python -m unittest discover -s tests -t . -v
#   Windows:     .venv\Scripts\python -m unittest discover -s tests -t . -v
```

## Configuració (simulation_config.json)

Els paràmetres de cada simulació es defineixen a simulation_config.json (a l'arrel del projecte):
```python
{
    "input_path": "data/input/test.wav",  ## str: ruta al fitxer .wav mono d'entrada
    "snr_db": 15.0,                       ## float: relació senyal-soroll objectiu en dB
    "cutoff_mode": "auto",                ## "auto" | "manual"
    "cutoff_hz": null,                    ## float | null: freqüència de tall manual en Hz (null si mode "auto")
    "energy_threshold": 0.995             ## float (0 < x <= 1): llindar d'energia acumulada per al mode "auto"
}
```

## Estructura del Projecte
- main.py — Punt d'entrada; inicia el menú interactiu.
- src/cli.py — Menú per terminal i fluxos de configuració (validació de rutes, gravació, etc.).
- src/simulation.py — Orquestració de la simulació a partir d'un diccionari de configuració.
- src/dsp.py — Classes de processament de senyal (AudioSignal, Channel, Filter) i gravació/reproducció.
- src/config_manager.py — Lectura, validació i escriptura de simulation_config.json.
- src/metrics.py — Càlcul de mètriques (MSE, reducció d'error) i exportació d'històric.
- data/input/ — Fitxers .wav mono d'entrada (recorded.wav es genera en gravar des del menú).
- data/output/ — Fitxers generats (noisy.wav, recovered.wav).
- tests/ — Tests unitaris amb unittest.
- docs/ — Documentació dels lliuraments.
