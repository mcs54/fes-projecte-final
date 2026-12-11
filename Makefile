VENV := .venv

ifeq ($(OS),Windows_NT)
	PYTHON_SYS := python
	PYTHON := $(VENV)/Scripts/python.exe
	PIP := $(VENV)/Scripts/pip.exe
else
	PYTHON_SYS := python3
	PYTHON := $(VENV)/bin/python
	PIP := $(VENV)/bin/pip
endif

.PHONY: setup run clean help

help:
	@echo "Available targets:"
	@echo "  make setup  - Create virtual environment and install dependencies"
	@echo "  make run    - Run the audio simulation (main.py)"
	@echo "  make clean  - Remove generated audio/CSV outputs and Python caches"

setup:
	$(PYTHON_SYS) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

run:
	$(PYTHON) main.py

clean:
	$(PYTHON_SYS) -c "import pathlib, shutil; [p.unlink() for pat in ('data/output/*.wav', 'data/output/*.csv') for p in pathlib.Path('.').glob(pat)]; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
