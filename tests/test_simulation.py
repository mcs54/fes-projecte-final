import csv
from unittest.mock import patch

import numpy as np

import src.metrics as metrics
import src.simulation as simulation
from src.dsp import AudioSignal, Filter
from tests.helpers import (
    TempDirTestCase,
    captured_stdout,
    make_config,
    make_valid_wav,
)


class TestRunSimulation(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.output_dir = self.tmp_path / "output"
        self.csv_path = self.tmp_path / "metrics.csv"
        output_patcher = patch.object(simulation, "OUTPUT_DIR", self.output_dir)
        csv_patcher = patch.object(metrics, "CSV_PATH", self.csv_path)
        output_patcher.start()
        self.addCleanup(output_patcher.stop)
        csv_patcher.start()
        self.addCleanup(csv_patcher.stop)
        np.random.seed(0)
        self.valid_wav = make_valid_wav(self.tmp_path)

    # Test helper
    def read_metrics_rows(self):
        with self.csv_path.open(newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    # Asserts simulation behavior against invalid configurations
    def test_reports_invalid_configuration(self):
        bad_configs = [
            {}, # Empty JSON
            [], # Invalid data type
            {
                "input_path": "clip.wav",
                "snr_db": 15,
                "cutoff_mode": "invalid", # cutoff_mode = 'auto' | 'manual'
                "cutoff_hz": None,
                "energy_threshold": 0.995,
            },
        ]
        # Run a unit test for each bad config variant
        for bad_config in bad_configs:
            with self.subTest(bad_config=bad_config):
                with captured_stdout() as output:
                    simulation.run_simulation(bad_config)
                self.assertIn("Error: Invalid configuration", output.getvalue())
                self.assertFalse(self.output_dir.exists())

    # Asserts behavior against invalid input file paths (missing file, invalid format, etc.)
    def test_reports_missing_input_file(self):
        missing = self.tmp_path / "missing.wav"

        with captured_stdout() as output:
            simulation.run_simulation(make_config(missing))

        self.assertIn("Failed to load input audio", output.getvalue())
        self.assertFalse(self.output_dir.exists())

    # Asserts simulation flow with auto cutoff estimation and expected metrics output
    def test_auto_mode_writes_audio_and_metrics(self):
        config = make_config(
            self.valid_wav,
            snr_db=15.0,
            cutoff_mode="auto",
            cutoff_hz=None,
            energy_threshold=0.995,
        )

        with captured_stdout() as output:
            simulation.run_simulation(config)

        self.assertIn("SIMULATION METRICS", output.getvalue())

        noisy_path = self.output_dir / "noisy.wav"
        recovered_path = self.output_dir / "recovered.wav"
        self.assertTrue(noisy_path.is_file())
        self.assertTrue(recovered_path.is_file())

        # Assert that all signals have same shape (mono), same sample rate (44.1kHz) and same length
        original = AudioSignal.load_wav(self.valid_wav)
        noisy = AudioSignal.load_wav(noisy_path)
        recovered = AudioSignal.load_wav(recovered_path)
        self.assertEqual(noisy.sample_rate, original.sample_rate)
        self.assertEqual(recovered.sample_rate, original.sample_rate)
        self.assertEqual(noisy.samples.shape, original.samples.shape)
        self.assertEqual(recovered.samples.shape, original.samples.shape)
        self.assertFalse(np.allclose(noisy.samples, original.samples))

        rows = self.read_metrics_rows()
        self.assertEqual(len(rows), 1) # 1 simulation run => 1 metric row
        row = rows[0]
        expected_cutoff = Filter(energy_threshold=0.995).estimate_cutoff(original)
        # Assert that the captured metrics contain the simulation config values
        self.assertEqual(row["input_path"], str(self.valid_wav))
        self.assertAlmostEqual(float(row["snr_db"]), 15.0)
        self.assertEqual(row["cutoff_mode"], "auto")
        self.assertAlmostEqual(float(row["cutoff_hz"]), expected_cutoff)
        self.assertAlmostEqual(float(row["energy_threshold"]), 0.995)
        # Assert metrics also include mse and expected error reduction %
        mse_before = float(row["mse_before"])
        mse_after = float(row["mse_after"])
        self.assertGreater(mse_before, 0)
        self.assertGreaterEqual(mse_after, 0)
        expected_reduction = 100.0 * (mse_before - mse_after) / mse_before
        self.assertAlmostEqual(float(row["err_reduction_perc"]), expected_reduction)

    # Asserts that manual cutoff mode (custom cutoff_hz) does not run cutoff estimation logic
    def test_manual_mode_uses_configured_cutoff(self):
        def fail_estimate(self, signal):
            raise AssertionError("estimate_cutoff must not be called in manual mode")

        config = make_config(self.valid_wav, cutoff_mode="manual", cutoff_hz=1000.0)

        # If estimate_cutoff runs even if cutoff mode is set to manual, fail_estimate will raise an error
        # Triggers if we leave out the `if config['cutoff_mode'] == 'auto'` condition
        with patch.object(simulation.Filter, "estimate_cutoff", fail_estimate):
            simulation.run_simulation(config)

        # Assert metrics handle manual cutoff mode and cutoff_hz is set to the user's value
        rows = self.read_metrics_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["cutoff_mode"], "manual")
        self.assertAlmostEqual(float(rows[0]["cutoff_hz"]), 1000.0)
