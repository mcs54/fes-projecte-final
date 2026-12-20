from __future__ import annotations

from pathlib import Path

import numpy as np
import sounddevice as sd
from scipy.io import wavfile


class AudioSignal:
    """Encapsulates a mono float32 audio signal and its sample rate."""

    def __init__(self, samples: np.ndarray, sample_rate: int) -> None:
        if samples.ndim != 1:
            raise ValueError(f"AudioSignal requires a 1D mono array, got shape {samples.shape}.")
        if sample_rate <= 0:
            raise ValueError(f"Sample rate must be positive, got {sample_rate}.")

        self.samples: np.ndarray = np.asarray(samples, dtype=np.float32)
        self.sample_rate: int = int(sample_rate)

    @classmethod
    def load_wav(cls, path: str | Path) -> AudioSignal:
        """Load a mono .wav file and normalize to float32. Rejects multi-channel audio."""
        sample_rate, data = wavfile.read(path)

        # Same as data.ndim > 1 (but type checker complains of possible out of range when accessing data.shape[1])
        if len(data.shape) > 1:
            raise ValueError(
                f"Multi-channel audio is not supported (got {data.shape[1]} channels). "
                "Provide a mono .wav file."
            )
        if data.size == 0:
            raise ValueError(f"Audio file '{path}' contains no samples.")

        # Normalize wav data to float32 samples [-1.0, 1.0] (standard in audio software)
        if data.dtype == np.int16:
            # Range: [-2^15, 2^15 - 1]
            samples = data.astype(np.float32) / (2**15)
        elif data.dtype == np.int32:
            # Range: [-2^31, 2^31 - 1]
            samples = data.astype(np.float32) / (2**31)
        elif np.issubdtype(data.dtype, np.floating):
            samples = data.astype(np.float32)
        else:
            raise ValueError(f"Unsupported WAV sample dtype: {data.dtype}")

        return cls(samples=samples, sample_rate=sample_rate)

    def save_wav(self, path: str | Path) -> None:
        """Write samples to a float32 .wav file using the defined sample rate."""
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        wavfile.write(out_path, self.sample_rate, self.samples.astype(np.float32))

    def power(self) -> float:
        """Average signal power P_s = mean(x[n]^2)."""
        # Cast to float64 to avoid precision loss
        return float(np.mean(self.samples.astype(np.float64) ** 2))

    @classmethod
    def record(cls, duration: float, sample_rate: int = 44100) -> AudioSignal:
        """Record mono float32 audio from the microphone via sounddevice."""
        if duration <= 0:
            raise ValueError(f"Recording duration must be positive, got {duration}.")
        if sample_rate <= 0:
            raise ValueError(f"Sample rate must be positive, got {sample_rate}.")

        frames = round(duration * sample_rate)
        try:
            recording = sd.rec(frames, samplerate=sample_rate, channels=1, dtype="float32")
            sd.wait()
        except sd.PortAudioError as error:
            raise RuntimeError(f"Microphone capture failed: {error}") from error

        samples = recording[:, 0] # Take all elements of first column: [rows, columns] (mono audio)
        return cls(samples=samples, sample_rate=sample_rate)

    def play(self) -> None:
        """Play the audio signal directly using sounddevice."""
        try:
            sd.play(self.samples, self.sample_rate)
            sd.wait()
        except sd.PortAudioError as error:
            raise RuntimeError(f"Audio playback failed: {error}") from error

class Channel:
    """Simulates an Additive White Gaussian Noise (AWGN) channel."""

    def __init__(self, snr_db: float) -> None:
        self.snr_db: float = float(snr_db)

    def transmit(self, signal: AudioSignal) -> AudioSignal:
        """Compute noise power P_n from SNR [dB], add WGN, and return a new float32 AudioSignal."""
        signal_power = signal.power()
        if signal_power <= 0.0:
            raise ValueError("Cannot compute SNR for a zero-power (silent) audio signal.")

        # snr_db = 10log_10(Ps/Pn) => Pn = Ps/10^(snr/10)
        noise_power = signal_power / (10.0 ** (self.snr_db / 10.0))
        # Generate WGN: w[n] ~ N(0, Pn)
        w = np.random.normal(
            loc=0.0,
            scale=np.sqrt(noise_power), # Standard deviation
            size=signal.samples.shape,
        )
        # Add gaussian noise to original signal: y[n] = x[n] + w[n]
        noisy_samples = (signal.samples + w).astype(np.float32)
        return AudioSignal(samples=noisy_samples, sample_rate=signal.sample_rate)

class Filter:
    """Ideal frequency-domain low-pass filter with optional automatic cutoff estimation."""

    def __init__(self, cutoff_hz: float | None = None, energy_threshold: float = 0.995) -> None:
        if not (0.0 < energy_threshold <= 1.0):
            raise ValueError(f'energy threshold must be in (0, 1], got {energy_threshold}.')

        self.cutoff_hz : float | None = cutoff_hz
        self.energy_threshold = energy_threshold

    def estimate_cutoff(self, signal: AudioSignal) -> float:
        """Estimate cutoff frequency containing `energy_threshold` of total signal energy."""
        spectrum = np.fft.rfft(signal.samples) # X[k] = fft{x[n]}
        energy_spectrum = np.abs(spectrum).astype(np.float64) ** 2 # E[k] = |X[k]|^2 (1/N factor omitted because it would cancel in target_energy calculation)

        # Account for conjugate-symmetric negative frequencies omitted by rfft
        # Every frequency bin between DC (0) and Nyquist (fs/2; last bin) has a mirror twin (negative frequency) we need to account for
        if signal.samples.size % 2 == 0:
            # NumPy arrays can be modified by slicing (see: https://towardsdatascience.com/two-cool-features-of-python-numpy-mutating-by-slicing-and-broadcasting-3b0b86e8b4c7/)
            energy_spectrum[1:-1] *= 2.0
        else:
            energy_spectrum[1:] *= 2.0

        cumulative_energy = np.cumsum(energy_spectrum) # Vector of accumulated energy on each frequency bin
        total_energy = cumulative_energy[-1] # Last element of accumulated energy is total energy

        if total_energy <= 0: return 0.0

        target_energy = self.energy_threshold * total_energy # Get energy that satisfies the threshold
        cutoff_idx = int(np.searchsorted(cumulative_energy, target_energy)) # The idx of our target energy is where we want to cut off from (rest is "negligible")
        freqs = np.fft.rfftfreq(signal.samples.size, d=1.0/signal.sample_rate)
        # Last freq corresponds to Nyquist, hence `len(freqs) - 2` ensures we stay below fs/2
        max_valid_idx = max(0, len(freqs) - 2)
        cutoff_idx = min(cutoff_idx, max_valid_idx)

        return float(freqs[cutoff_idx])

    def apply_lowpass(self, signal: AudioSignal, cutoff_hz: float | None = None) -> AudioSignal:
        """Validate Nyquist limit (f_c < f_s / 2) and apply ideal low-pass filter."""
        fc = self.cutoff_hz if cutoff_hz is None else cutoff_hz
        if fc is None:
            raise ValueError('No cutoff frequency provided to apply_lowpass (if cutoff_mode is set to "manual", do not forget to set cutoff_hz).')

        nyquist = signal.sample_rate / 2.0
        if not (0.0 < fc < nyquist):
            raise ValueError(
                f"Cutoff frequency ({fc} Hz) must satisfy 0 < f_c < Nyquist ({nyquist} Hz)."
            )

        # Get spectrum and filter all frequencies above cutoff
        spectrum = np.fft.rfft(signal.samples)
        freqs = np.fft.rfftfreq(signal.samples.size, d=1.0 / signal.sample_rate)
        spectrum[freqs > fc] = 0.0

        ## Inverse transform of newly filtered signal to construct the recovered audio signal
        recovered_samples = np.fft.irfft(spectrum, n=signal.samples.size).astype(np.float32)
        return AudioSignal(samples=recovered_samples, sample_rate=signal.sample_rate)
