VENV := .venv

ifeq ($(OS),Windows_NT)
	PYTHON_SYS := python
	PYTHON := $(VENV)/Scripts/python.exe
else
	PYTHON_SYS := python3
	PYTHON := $(VENV)/bin/python
endif

.PHONY: setup run test clean help

help:
	@echo "Available targets:"
	@echo "  make setup  - Create virtual environment and install dependencies"
	@echo "  make run    - Run the audio simulation (main.py)"
	@echo "  make test   - Run the unit test suite with unittest"
	@echo "  make clean  - Remove generated audio/CSV outputs and Python caches"

setup:
	$(PYTHON_SYS) -m venv $(VENV)
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements.txt

run:
	$(PYTHON) main.py

test:
	$(PYTHON) -m unittest discover -s tests -t . -v

clean:
	$(PYTHON_SYS) -c "import pathlib, shutil; [p.unlink() for pat in ('data/output/*.wav', 'data/output/*.csv') for p in pathlib.Path('.').glob(pat)]; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
