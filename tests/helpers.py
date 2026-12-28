import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import numpy as np

from src.dsp import AudioSignal


def make_valid_wav(directory: Path, name: str = "input.wav", sample_rate: int = 8000) -> Path:
    """Create a valid 1-second mono float32 WAV file inside `directory`."""
    t = np.arange(sample_rate, dtype=np.float64) / sample_rate
    samples = (0.5 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    path = directory / name
    AudioSignal(samples, sample_rate).save_wav(path)
    return path


def make_config(input_path, **overrides):
    """Return a valid simulation configuration dictionary (matches defaults)."""
    config = {
        "input_path": str(input_path),
        "snr_db": 15.0,
        "cutoff_mode": "auto",
        "cutoff_hz": None,
        "energy_threshold": 0.995,
    }
    config.update(overrides)
    return config


@contextlib.contextmanager
def captured_stdout():
    """Capture print() output from the code being tested."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        yield buffer


class TempDirTestCase(unittest.TestCase):
    """TestCase with a clean temporary directory for each test."""

    def setUp(self):
        super().setUp()
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.tmp_path = Path(temp_dir.name)
