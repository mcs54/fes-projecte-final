from __future__ import annotations

from pathlib import Path

import numpy as np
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
        return float(np.mean(self.samples**2))

    # --- Post-MVP ---
    @classmethod
    def record(cls, duration: float, sample_rate: int = 44100) -> AudioSignal:
        """Record mono float32 audio from the microphone via sounddevice."""
        raise NotImplementedError("Microphone capture is scheduled for Post-MVP.")

    # --- Post-MVP ---
    def play(self) -> None:
        """Play the audio signal directly using sounddevice."""
        raise NotImplementedError("Direct audio playback is scheduled for Post-MVP.")
