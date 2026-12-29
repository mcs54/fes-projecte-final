import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src import metrics
from src.dsp import AudioSignal
from tests.helpers import TempDirTestCase, captured_stdout, make_config


class TestMetrics(TempDirTestCase):
    def _signal(self, values, sample_rate=8000):
        return AudioSignal(np.array(values, dtype=np.float32), sample_rate)

    def test_compute_mse_identical_and_known_value(self):
        og = self._signal([1.0, 2.0, 3.0, 4.0])
        same = self._signal([1.0, 2.0, 3.0, 4.0])
        proc = self._signal([1.0, 0.0, 3.0, 6.0])

        self.assertEqual(metrics.compute_mse(og, same), 0.0)
        # Diferències: [0, -2, 0, 2] -> quadrats: [0, 4, 0, 4] -> mitjana: 2.0
        self.assertAlmostEqual(metrics.compute_mse(og, proc), 2.0, places=6)

    def test_compute_mse_rejects_mismatched_or_empty_signals(self):
        s1 = self._signal([1.0, 2.0])
        s2 = self._signal([1.0, 2.0, 3.0])
        empty = self._signal([])

        with self.assertRaises(ValueError):
            metrics.compute_mse(s1, s2)
        with self.assertRaises(ValueError):
            metrics.compute_mse(empty, empty)

    def test_compute_err_reduction_cases(self):
        self.assertAlmostEqual(metrics.compute_err_reduction(10.0, 2.5), 75.0)
        self.assertAlmostEqual(metrics.compute_err_reduction(2.0, 3.0), -50.0)
        self.assertEqual(metrics.compute_err_reduction(0.0, 1.0), 0.0)

        with self.assertRaises(ValueError):
            metrics.compute_err_reduction(-0.1, 1.0)
        with self.assertRaises(ValueError):
            metrics.compute_err_reduction(1.0, -0.1)

    def test_print_metrics_output(self):
        with captured_stdout() as buf:
            metrics.print_metrics(
                cutoff_hz=2000.0,
                mse_before=0.01,
                mse_after=0.0025,
                err_reduction_perc=75.0,
                cutoff_mode="auto",
            )
        out = buf.getvalue()
        self.assertIn("--- SIMULATION METRICS ---", out)
        self.assertIn("2000", out)
        self.assertIn("75", out)

    def test_save_load_and_print_last_metrics(self):
        csv_path = self.tmp_path / "metrics.csv"
        cfg = make_config("data/input/test.wav", snr_db=15.0, cutoff_mode="auto")

        with patch.object(metrics, "CSV_PATH", csv_path):
            self.assertIsNone(metrics.load_last_metrics())

            metrics.save_metrics(cfg, cutoff_hz=1500.0, mse_before=0.02, mse_after=0.01, err_reduction_perc=50.0)
            metrics.save_metrics(cfg, cutoff_hz=2300.0, mse_before=0.01, mse_after=0.003, err_reduction_perc=70.0)

            last_row = metrics.load_last_metrics()
            assert last_row is not None
            self.assertEqual(float(last_row["cutoff_hz"]), 2300.0)
            self.assertEqual(float(last_row["err_reduction_perc"]), 70.0)

            with captured_stdout() as buf:
                metrics.print_last_metrics(last_row)
            self.assertIn("--- SIMULATION METRICS ---", buf.getvalue())
            self.assertIn("2300", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
