import unittest
from unittest.mock import MagicMock, patch

import numpy as np
from scipy.io import wavfile

from src.dsp import AudioSignal, Channel, Filter
from tests.helpers import TempDirTestCase


class TestAudioSignal(TempDirTestCase):
    # Asserts load_wav converts int16 samples to normalized float32 (consistency)
    def test_load_wav_normalizes_int16_to_float32(self):
        path = self.tmp_path / "mono_int16.wav"
        data = np.array([0, 16384, -32768, 32767], dtype=np.int16)
        wavfile.write(path, 8000, data)

        signal = AudioSignal.load_wav(path)

        self.assertEqual(signal.sample_rate, 8000)
        self.assertEqual(signal.samples.dtype, np.float32)

    # Asserts load_wav rejects multi-channel audio such as stereo (mono only)
    def test_load_wav_rejects_multichannel_audio(self):
        path = self.tmp_path / "stereo.wav"
        wavfile.write(path, 8000, np.zeros((100, 2), dtype=np.int16))

        with self.assertRaisesRegex(ValueError, "Multi-channel audio is not supported"):
            AudioSignal.load_wav(path)

    # Asserts save_wav creates directories when necessary
    def test_save_wav_creates_parent_directories_and_roundtrips(self):
        signal = AudioSignal(np.array([0.0, 0.5, -0.25], dtype=np.float32), 8000)
        path = self.tmp_path / "nested" / "dir" / "output.wav"

        signal.save_wav(path)

        self.assertTrue(path.is_file())
        loaded = AudioSignal.load_wav(path)
        # Assert loaded wav matches with the signal saved earlier
        self.assertEqual(loaded.sample_rate, signal.sample_rate)
        np.testing.assert_allclose(loaded.samples, signal.samples)

    # Asserts power() is calculated correctly (mean squared value of the samples)
    def test_power_is_mean_squared_value(self):
        signal = AudioSignal(np.array([1.0, 2.0, 3.0], dtype=np.float32), 8000)
        self.assertAlmostEqual(signal.power(), (1.0 + 4.0 + 9.0) / 3.0)

    # Asserts record() requests mono float32 audio at the given rate and returns it flattened
    def test_record_captures_mono_float32_audio(self):
        captured = {}
        wait = MagicMock() # Fake `wait()` function to simulate sounddevice `wait()`

        # Fake microphone: record the requested frames and rate (channels and dtype are hardcoded)
        # and return as 1D float32 array
        def fake_rec(frames, samplerate, channels, dtype):
            captured.update(
                frames=frames, samplerate=samplerate, channels=channels, dtype=dtype
            )
            return np.arange(frames, dtype=np.float32).reshape(frames, 1)

        # Mock the microphone + wait so no audio device is needed
        with patch("src.dsp.sd.rec", fake_rec), patch("src.dsp.sd.wait", wait):
            signal = AudioSignal.record(duration=0.5, sample_rate=8000)

        self.assertEqual(
            captured,
            {
                "frames": 4000,  # 0.5 s at 8 kHz
                "samplerate": 8000,
                "channels": 1,
                "dtype": "float32",
            },
        )
        wait.assert_called_once() # sounddevice `wait()` should only run once
        self.assertEqual(signal.sample_rate, 8000)
        self.assertEqual(signal.samples.dtype, np.float32)
        np.testing.assert_allclose(signal.samples, np.arange(4000, dtype=np.float32))

    # Asserts play() sends the samples and sample rate to sounddevice
    def test_play_sends_samples_to_sounddevice(self):
        signal = AudioSignal(np.array([0.1, -0.1], dtype=np.float32), 8000)
        play = MagicMock()
        wait = MagicMock()

        # Mock the sounddevice functions (play and wait) so no audio output device is needed
        with patch("src.dsp.sd.play", play), patch("src.dsp.sd.wait", wait):
            signal.play()

        play.assert_called_once()
        args, _ = play.call_args
        np.testing.assert_allclose(args[0], signal.samples)
        self.assertEqual(args[1], signal.sample_rate)
        wait.assert_called_once()


class TestChannel(unittest.TestCase):
    # Asserts transmit() rejects silent signals (zero power => undefined SNR)
    def test_transmit_rejects_silent_signal(self):
        silence = AudioSignal(np.zeros(100, dtype=np.float32), 8000)
        with self.assertRaisesRegex(ValueError, "zero-power"):
            Channel(10.0).transmit(silence)

    # Asserts transmit() adds AWGN with noise power derived from the target SNR
    def test_transmit_adds_noise_with_power_derived_from_snr(self):
        signal = AudioSignal(np.full(100, 2.0, dtype=np.float32), 8000)  # power = 4.0

        # Deterministic noise: mock np.random.normal so the added noise is known exactly
        noise = np.full(100, 0.5, dtype=np.float64)
        normal = MagicMock(return_value=noise)
        with patch("src.dsp.np.random.normal", normal):
            noisy = Channel(20.0).transmit(signal)  # Pn = 4 / 10^(20/10) = 0.04

        normal.assert_called_once()
        kwargs = normal.call_args.kwargs
        self.assertEqual(kwargs["loc"], 0.0)
        self.assertAlmostEqual(kwargs["scale"], 0.2)  # sqrt(0.04) == sqrt(signal.power())
        self.assertEqual(kwargs["size"], signal.samples.shape)
        # Asserts that `transmit` returns a new signal with sample rate and shape (dimension) preserved
        self.assertIsNot(noisy, signal)
        self.assertEqual(noisy.sample_rate, signal.sample_rate)
        self.assertEqual(noisy.samples.dtype, np.float32)
        np.testing.assert_allclose(
            noisy.samples, (signal.samples + noise).astype(np.float32)
        )


class TestFilter(unittest.TestCase):
    # Asserts Filter rejects invalid energy thresholds outside (0, 1]
    def test_rejects_invalid_energy_threshold(self):
        # Invalid thresholds raise a ValueError
        for threshold in [0.0, -0.1, 1.0001, 2.0]:
            with self.subTest(threshold=threshold), self.assertRaisesRegex(ValueError, "energy threshold"):
                Filter(energy_threshold=threshold)

    # Asserts estimate_cutoff() finds the dominant frequency bin (even and odd lengths)
    def test_estimate_cutoff_finds_dominant_frequency_bin(self):
        sample_rate = 8000
        bin_index = 125
        for length in [1000, 1001]:
            with self.subTest(length=length):
                n = np.arange(length)
                # Cosine sitting exactly on one FFT bin, so the estimate is exact
                samples = np.cos(2.0 * np.pi * bin_index * n / length)
                signal = AudioSignal(samples, sample_rate)

                cutoff = Filter(energy_threshold=0.995).estimate_cutoff(signal)

                expected_freq = bin_index * sample_rate / length # f = (fs/N)*k
                self.assertAlmostEqual(cutoff, expected_freq, places=4)

    # Asserts apply_lowpass() rejects cutoffs at or below 0 Hz and at/above Nyquist (aliasing protection)
    def test_apply_lowpass_rejects_cutoff_outside_nyquist(self):
        signal = AudioSignal(np.zeros(100, dtype=np.float32), 8000)
        for cutoff_hz in [0.0, -1.0, 4000.0, 4001.0]:  # Nyquist = 8000 / 2 = 4 kHz
            with self.subTest(cutoff_hz=cutoff_hz), self.assertRaisesRegex(ValueError, "Nyquist"):
                Filter().apply_lowpass(signal, cutoff_hz=cutoff_hz)

    # Asserts apply_lowpass() removes the component above the cutoff, keeping the rest
    def test_apply_lowpass_removes_high_frequency_component(self):
        sample_rate = 8000
        length = sample_rate
        t = np.arange(length) / sample_rate
        low = np.sin(2.0 * np.pi * 500.0 * t)
        high = np.sin(2.0 * np.pi * 2000.0 * t)
        signal = AudioSignal(low + high, sample_rate)

        recovered = Filter().apply_lowpass(signal, cutoff_hz=1000.0)

        # Filtering preserves sample rate, shape and dtype
        self.assertEqual(recovered.sample_rate, signal.sample_rate)
        self.assertEqual(recovered.samples.shape, signal.samples.shape)
        self.assertEqual(recovered.samples.dtype, np.float32)
        # Nothing remains above the cutoff (> 1 kHz)
        freqs = np.fft.rfftfreq(length, d=1.0 / sample_rate)
        spectrum = np.abs(np.fft.rfft(recovered.samples.astype(np.float64)))
        self.assertLess(np.max(spectrum[freqs > 1000.0]), 1e-3)

        # And the recovered signal matches filtering the low component alone,
        # i.e. the 2 kHz component (high) was filtered out with the 1 kHz cutoff.
        expected = Filter().apply_lowpass(AudioSignal(low, sample_rate), cutoff_hz=1000.0)
        np.testing.assert_allclose(recovered.samples, expected.samples, atol=1e-4)
