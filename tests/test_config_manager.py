import json
import unittest
from pathlib import Path

from src.config_manager import load_config, save_config, validate_config
from tests.helpers import TempDirTestCase, make_config


class TestConfigManager(TempDirTestCase):
    def test_validate_config_accepts_valid_auto_and_manual(self):
        auto_cfg = make_config("data/input/test.wav", cutoff_mode="auto", cutoff_hz=None)
        manual_cfg = make_config("data/input/test.wav", cutoff_mode="manual", cutoff_hz=1500)

        validate_config(auto_cfg)
        validate_config(manual_cfg)

    def test_validate_config_rejects_missing_keys(self):
        cfg = make_config("data/input/test.wav")
        del cfg["snr_db"]

        with self.assertRaises(ValueError):
            validate_config(cfg)

    def test_validate_config_rejects_invalid_types_and_values(self):
        cases = [
            {"input_path": ""},
            {"input_path": 123},
            {"snr_db": True},          # bool is a subclass of int, so it must be rejected
            {"snr_db": "15"},
            {"snr_db": float("inf")},
            {"snr_db": float("nan")},
            {"snr_db": float("-inf")},
            {"cutoff_mode": "invalid"},
            {"cutoff_mode": "manual", "cutoff_hz": None},
            {"cutoff_mode": "manual", "cutoff_hz": 0},
            {"cutoff_mode": "manual", "cutoff_hz": -100},
            {"cutoff_mode": "manual", "cutoff_hz": float("inf")},
            {"cutoff_mode": "auto", "cutoff_hz": -50},
            {"cutoff_mode": "auto", "cutoff_hz": float("inf")},
            {"cutoff_mode": "auto", "cutoff_hz": float("nan")},
            {"energy_threshold": 0},
            {"energy_threshold": 1.0},
            {"energy_threshold": 1.2},
            {"energy_threshold": -0.1},
        ]

        for override in cases:
            with self.subTest(override=override):
                cfg = make_config("data/input/test.wav")
                cfg.update(override)
                with self.assertRaises((TypeError, ValueError)):
                    validate_config(cfg)

    def test_save_and_load_config_roundtrip_and_float_casting(self):
        cfg_path = self.tmp_path / "test_config.json"
        cfg = make_config(
            "data/input/test.wav",
            snr_db=15,               # int -> converted to float by load_config()
            cutoff_mode="manual",
            cutoff_hz=2000,          # int -> converted to float by load_config()
            energy_threshold=0.99,
        )

        save_config(cfg, path=str(cfg_path))
        raw_text = cfg_path.read_text(encoding="utf-8")
        self.assertIn('\n    "input_path":', raw_text)  # 4-space indentation

        loaded = load_config(path=str(cfg_path))
        self.assertIsInstance(loaded["snr_db"], float)
        self.assertIsInstance(loaded["cutoff_hz"], float)
        self.assertIsInstance(loaded["energy_threshold"], float)
        self.assertEqual(loaded["snr_db"], 15.0)
        self.assertEqual(loaded["cutoff_hz"], 2000.0)
        self.assertEqual(loaded["energy_threshold"], 0.99)

    def test_load_config_missing_or_invalid_json(self):
        missing_path = self.tmp_path / "does_not_exist.json"
        with self.assertRaises(FileNotFoundError):
            load_config(path=str(missing_path))

        bad_json_path = self.tmp_path / "bad.json"
        bad_json_path.write_text("{not valid json", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            load_config(path=str(bad_json_path))


if __name__ == "__main__":
    unittest.main()
