import json
import unittest
from unittest.mock import MagicMock, patch

import numpy as np

import src.cli as cli
from src.dsp import AudioSignal
from tests.helpers import (
    TempDirTestCase,
    captured_stdout,
    make_config,
    make_valid_wav,
)


class TestConfigAndPaths(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.valid_wav = make_valid_wav(self.tmp_path)

    # Asserts load_config_or_report() prints the matching error and returns None for each failure type
    def test_load_config_or_report_reports_errors(self):
        cases = [
            (FileNotFoundError("missing.json"), "Configuration file not found"),
            (json.JSONDecodeError("bad json", "{", 0), "Invalid JSON format"),
            (ValueError("missing key"), "Invalid configuration"),
        ]
        for error, expected_message in cases:
            with self.subTest(error=type(error).__name__):
                def fail_load(path, error=error):
                    raise error

                # Mock load_config to always raise an error
                with patch.object(cli, "load_config", fail_load), captured_stdout() as output:
                    result = cli.load_config_or_report("config.json")
                self.assertIsNone(result)
                self.assertIn(expected_message, output.getvalue())

    def test_validate_input_path_accepts_valid_mono_wav(self):
        # Successful input path validation returns None
        self.assertIsNone(cli.validate_input_path(str(self.valid_wav)))

    def test_validate_input_path_reports_missing_file(self):
        missing = self.tmp_path / "missing.wav"

        error = cli.validate_input_path(str(missing))

        self.assertIsNotNone(error)
        self.assertIn("File not found", error) # type: ignore
        self.assertIn(str(missing), error) # type: ignore

    # Asserts resolve_input_path() keeps prompting until a valid path is entered
    def test_resolve_input_path_prompts_until_a_valid_path_is_given(self):
        still_missing = self.tmp_path / "still_missing.wav"
        config = make_config(self.tmp_path / "missing.wav")

        # "p" with another missing path first, then "p" with the valid path
        with patch(
            "builtins.input",
            side_effect=["p", str(still_missing), "p", str(self.valid_wav)],
        ), captured_stdout() as output:
            result = cli.resolve_input_path(config)

        # Assert that the first attempt failed with the missing wav file
        self.assertIn("Invalid path:", output.getvalue())
        # Assert that finally it succeeded once a valid wav was provided
        self.assertEqual(result, str(self.valid_wav))


class TestRecordingAndDuration(TempDirTestCase):
    # Asserts record_audio() records for the prompted duration and saves to RECORDING_PATH
    def test_record_audio_records_duration_and_saves_file(self):
        recording_path = self.tmp_path / "recorded.wav"
        recorded_signal = AudioSignal(np.zeros(800, dtype=np.float32), 8000)
        record = MagicMock(return_value=recorded_signal)

        # Mock the prompt and the microphone boundary; keep the real save_wav
        with patch.object(cli, "RECORDING_PATH", recording_path), patch.object(
            cli, "prompt_duration", lambda: 2.5
        ), patch.object(
            cli.AudioSignal, "record", record
        ), captured_stdout() as output:
            result = cli.record_audio()

        record.assert_called_once_with(2.5)
        self.assertEqual(result, str(recording_path))
        self.assertTrue(recording_path.is_file())
        self.assertIn(f"Recording saved to {recording_path}.", output.getvalue())


class TestPlaybackAndConfirm(TempDirTestCase):
    # Asserts play_audio() maps menu choices 2/3 to the noisy/recovered outputs
    def test_play_audio_plays_generated_audio(self):
        output_dir = self.tmp_path / "output"
        cases = [("2", "noisy.wav"), ("3", "recovered.wav")]
        for choice, filename in cases:
            with self.subTest(choice=choice):
                played = MagicMock()
                # First input is the playback choice and second input ("4") returns to the menu
                with patch.object(cli, "OUTPUT_DIR", output_dir), patch.object(
                    cli, "play_audio_file", played
                ), patch("builtins.input", side_effect=[choice, "4"]):
                    cli.play_audio()
                played.assert_called_once_with(str(output_dir / filename))

    # Asserts play_audio_file() loads the given file and plays the loaded signal
    def test_play_audio_file_loads_and_plays(self):
        fake_signal = MagicMock()
        load_wav = MagicMock(return_value=fake_signal)

        with patch.object(cli.AudioSignal, "load_wav", load_wav), captured_stdout() as output:
            cli.play_audio_file("clip.wav")

        load_wav.assert_called_once_with("clip.wav")
        fake_signal.play.assert_called_once_with()
        self.assertIn("Playing 'clip.wav'...", output.getvalue())


class TestMetricsAndMenu(TempDirTestCase):
    def test_show_last_metrics_prints_row_and_waits_for_enter(self):
        row = {"timestamp": "2026-01-01T00:00:00"}
        printed = MagicMock()
        entered = MagicMock(return_value="")

        with patch.object(cli, "load_last_metrics", lambda: row), patch.object(
            cli, "print_last_metrics", printed
        ), patch("builtins.input", entered):
            cli.show_last_metrics()

        printed.assert_called_once_with(row)
        self.assertEqual(entered.call_count, 1)

    def test_run_menu_choices_and_exits(self):
        calls = []
        simulation_entry = (
            "choose_simulation_flow"
            if hasattr(cli, "choose_simulation_flow")
            else "run_simulation_with_current_config"
        )

        # Mock all three actions and finally exit ("4")
        with patch.object(
            cli, simulation_entry, lambda: calls.append("simulation")
        ), patch.object(cli, "play_audio", lambda: calls.append("play")), patch.object(
            cli, "show_last_metrics", lambda: calls.append("metrics")
        ), patch(
            "builtins.input", side_effect=["1", "", "2", "3", "4"]
        ), captured_stdout() as output:
            cli.run_menu()

        self.assertEqual(calls, ["simulation", "play", "metrics"])
        self.assertIn("Goodbye!", output.getvalue())


class TestRunSimulationWithCurrentConfig(TempDirTestCase):
    def setUp(self):
        super().setUp()
        self.valid_wav = make_valid_wav(self.tmp_path)

    # Asserts the current config is loaded, shown and run without saving anything
    def test_runs_simulation(self):
        config = make_config(self.valid_wav)
        load_config_or_report = MagicMock(return_value=config)
        run_simulation = MagicMock()
        save_config = MagicMock()

        with patch.object(
            cli, "load_config_or_report", load_config_or_report
        ), patch.object(cli, "run_simulation", run_simulation), patch.object(
            cli, "save_config", save_config
        ), captured_stdout() as output:
            cli.run_simulation_with_current_config("config.json")

        load_config_or_report.assert_called_once_with("config.json")
        save_config.assert_not_called()
        run_simulation.assert_called_once_with(config=config)
        self.assertIn("CURRENT CONFIGURATION", output.getvalue())

    # Asserts a changed input path is saved after confirmation (before running simulation).
    # This is relevant for cases where the config has an invalid input path and the cli
    # prompts the user to change it (also asking if it should be saved to the config)
    def test_saves_new_input_path_when_confirmed(self):
        config = make_config(self.tmp_path / "missing.wav")
        run_simulation = MagicMock()
        save_config = MagicMock()

        # "p" + valid path, then "y" to confirm saving the new path
        with patch.object(
            cli, "load_config_or_report", MagicMock(return_value=config)
        ), patch.object(cli, "run_simulation", run_simulation), patch.object(
            cli, "save_config", save_config
        ), patch(
            "builtins.input", side_effect=["p", str(self.valid_wav), "y"]
        ):
            cli.run_simulation_with_current_config("config.json")

        save_config.assert_called_once_with(config, "config.json")
        self.assertEqual(config["input_path"], str(self.valid_wav))
        run_simulation.assert_called_once_with(config=config)


if __name__ == "__main__":
    unittest.main()
