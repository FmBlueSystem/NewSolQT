"""
Onset Detection Module

Advanced onset detection for precise transient analysis.
"""

import numpy as np
from typing import List, Tuple, Dict, Optional, Any
import librosa
import logging
from dataclasses import dataclass
from scipy import signal
from enum import Enum

logger = logging.getLogger(__name__)


class OnsetType(Enum):
    """Types of onsets."""
    PERCUSSIVE = "percussive"   # Drum hits, percussion
    HARMONIC = "harmonic"       # Note changes, chords
    COMPLEX = "complex"         # Mixed onsets
    TRANSIENT = "transient"     # Sharp transients


@dataclass
class Onset:
    """Represents a detected onset."""
    time: float
    frame: int
    strength: float
    onset_type: OnsetType
    frequency_content: Dict[str, float]
    confidence: float
    
    @property
    def is_strong(self) -> bool:
        """Check if this is a strong onset."""
        return self.strength > 0.5
    
    @property
    def is_percussive(self) -> bool:
        """Check if onset is percussive."""
        return self.onset_type == OnsetType.PERCUSSIVE


class OnsetDetector:
    """
    Professional onset detection system for accurate transient analysis.
    """
    
    def __init__(self,
                 sr: int = 44100,
                 hop_length: int = 512,
                 n_fft: int = 2048):
        """
        Initialize onset detector.
        
        Args:
            sr: Sample rate
            hop_length: Hop length for analysis
            n_fft: FFT size
        """
        self.sr = sr
        self.hop_length = hop_length
        self.n_fft = n_fft
        self.onsets: List[Onset] = []
        
    def detect_onsets(self,
                      audio_file: str,
                      use_backtrack: bool = True) -> List[Onset]:
        """
        Detect onsets in audio file.
        
        Args:
            audio_file: Path to audio file
            use_backtrack: Use backtracking for precise timing
            
        Returns:
            List of detected onsets
        """
        try:
            # Load audio
            y, sr = librosa.load(audio_file, sr=self.sr)
            
            # Separate harmonic and percussive
            y_harmonic, y_percussive = librosa.effects.hpss(y)
            
            # Detect different types of onsets
            percussive_onsets = self._detect_percussive_onsets(
                y_percussive, use_backtrack
            )
            harmonic_onsets = self._detect_harmonic_onsets(
                y_harmonic, use_backtrack
            )
            complex_onsets = self._detect_complex_onsets(
                y, use_backtrack
            )
            
            # Merge and deduplicate onsets
            all_onsets = self._merge_onsets(
                percussive_onsets, harmonic_onsets, complex_onsets
            )
            
            # Sort by time
            all_onsets.sort(key=lambda x: x.time)
            
            self.onsets = all_onsets
            return all_onsets
            
        except Exception as e:
            logger.error(f"Error detecting onsets: {e}")
            return []
    
    def _detect_percussive_onsets(self,
                                 y_percussive: np.ndarray,
                                 use_backtrack: bool) -> List[Onset]:
        """
        Detect percussive onsets (drums, percussion).
        
        Args:
            y_percussive: Percussive audio component
            use_backtrack: Use backtracking
            
        Returns:
            List of percussive onsets
        """
        # Calculate onset strength using spectral flux
        onset_env = librosa.onset.onset_strength(
            y=y_percussive,
            sr=self.sr,
            hop_length=self.hop_length,
            aggregate=np.median,  # More robust to outliers
            n_mels=128
        )
        
        # Find peaks
        onset_frames = librosa.onset.onset_detect(
            onset_envelope=onset_env,
            sr=self.sr,
            hop_length=self.hop_length,
            backtrack=use_backtrack,
            pre_max=3,
            post_max=3,
            pre_avg=3,
            post_avg=5,
            delta=0.05,
            wait=10
        )
        
        # Backtrack to find precise onset time
        if use_backtrack and len(onset_frames) > 0:
            onset_frames = self._backtrack_onsets(onset_env, onset_frames)
        
        # Create onset objects
        onsets = []
        for frame in onset_frames:
            time = librosa.frames_to_time(
                frame, sr=self.sr, hop_length=self.hop_length
            )
            
            # Calculate frequency content
            freq_content = self._analyze_frequency_content(
                y_percussive, frame
            )
            
            # Calculate strength and confidence
            strength = onset_env[frame] if frame < len(onset_env) else 0.0
            confidence = self._calculate_confidence(
                onset_env, frame, 'percussive'
            )
            
            onset = Onset(
                time=float(time),
                frame=int(frame),
                strength=float(strength),
                onset_type=OnsetType.PERCUSSIVE,
                frequency_content=freq_content,
                confidence=float(confidence)
            )
            
            onsets.append(onset)
        
        return onsets
    
    def _detect_harmonic_onsets(self,
                               y_harmonic: np.ndarray,
                               use_backtrack: bool) -> List[Onset]:
        """
        Detect harmonic onsets (note changes, chords).
        
        Args:
            y_harmonic: Harmonic audio component
            use_backtrack: Use backtracking
            
        Returns:
            List of harmonic onsets
        """
        # Use chroma-based onset detection
        chroma = librosa.feature.chroma_cqt(
            y=y_harmonic,
            sr=self.sr,
            hop_length=self.hop_length
        )
        
        # Calculate chroma change
        chroma_diff = np.sum(np.abs(np.diff(chroma, axis=1)), axis=0)
        
        # Normalize
        if len(chroma_diff) > 0 and np.max(chroma_diff) > 0:
            chroma_diff = chroma_diff / np.max(chroma_diff)
        
        # Find peaks in chroma change
        peaks, properties = signal.find_peaks(
            chroma_diff,
            height=0.3,
            distance=10,
            prominence=0.2
        )
        
        # Create onset objects
        onsets = []
        for i, peak in enumerate(peaks):
            time = librosa.frames_to_time(
                peak, sr=self.sr, hop_length=self.hop_length
            )
            
            freq_content = self._analyze_frequency_content(
                y_harmonic, peak
            )
            
            strength = properties['peak_heights'][i] if i < len(properties['peak_heights']) else 0.0
            confidence = self._calculate_confidence(
                chroma_diff, peak, 'harmonic'
            )
            
            onset = Onset(
                time=float(time),
                frame=int(peak),
                strength=float(strength),
                onset_type=OnsetType.HARMONIC,
                frequency_content=freq_content,
                confidence=float(confidence)
            )
            
            onsets.append(onset)
        
        return onsets
    
    def _detect_complex_onsets(self,
                              y: np.ndarray,
                              use_backtrack: bool) -> List[Onset]:
        """
        Detect complex onsets using multiple methods.
        
        Args:
            y: Full audio signal
            use_backtrack: Use backtracking
            
        Returns:
            List of complex onsets
        """
        # Spectral novelty function
        spectral_novelty = self._spectral_novelty(y)
        
        # High frequency content for transient detection
        hfc = self._high_frequency_content(y)
        
        # Combine features
        combined = (spectral_novelty + hfc) / 2
        
        # Find peaks
        peaks, properties = signal.find_peaks(
            combined,
            height=np.percentile(combined, 75),
            distance=5,
            prominence=0.1
        )
        
        # Create onset objects
        onsets = []
        for i, peak in enumerate(peaks):
            time = librosa.frames_to_time(
                peak, sr=self.sr, hop_length=self.hop_length
            )
            
            freq_content = self._analyze_frequency_content(y, peak)
            
            # Determine if transient or complex
            if hfc[peak] > np.percentile(hfc, 90):
                onset_type = OnsetType.TRANSIENT
            else:
                onset_type = OnsetType.COMPLEX
            
            strength = combined[peak]
            confidence = self._calculate_confidence(
                combined, peak, 'complex'
            )
            
            onset = Onset(
                time=float(time),
                frame=int(peak),
                strength=float(strength),
                onset_type=onset_type,
                frequency_content=freq_content,
                confidence=float(confidence)
            )
            
            onsets.append(onset)
        
        return onsets
    
    def _spectral_novelty(self, y: np.ndarray) -> np.ndarray:
        """
        Calculate spectral novelty function.
        
        Args:
            y: Audio signal
            
        Returns:
            Spectral novelty curve
        """
        # STFT
        D = librosa.stft(y, n_fft=self.n_fft, hop_length=self.hop_length)
        magnitude = np.abs(D)
        
        # Calculate spectral difference
        diff = np.diff(magnitude, axis=1)
        
        # Half-wave rectification
        diff[diff < 0] = 0
        
        # Sum across frequency bins
        novelty = np.sum(diff, axis=0)
        
        # Normalize
        if np.max(novelty) > 0:
            novelty = novelty / np.max(novelty)
        
        return novelty
    
    def _high_frequency_content(self, y: np.ndarray) -> np.ndarray:
        """
        Calculate high frequency content.
        
        Args:
            y: Audio signal
            
        Returns:
            HFC curve
        """
        # STFT
        D = librosa.stft(y, n_fft=self.n_fft, hop_length=self.hop_length)
        magnitude = np.abs(D)
        
        # Frequency weighting
        freqs = librosa.fft_frequencies(sr=self.sr, n_fft=self.n_fft)
        weights = freqs / (self.sr / 2)  # Normalize to 0-1
        
        # Calculate weighted sum
        hfc = np.sum(magnitude * weights[:, np.newaxis], axis=0)
        
        # Normalize
        if np.max(hfc) > 0:
            hfc = hfc / np.max(hfc)
        
        return hfc
    
    def _backtrack_onsets(self,
                         onset_env: np.ndarray,
                         onset_frames: np.ndarray) -> np.ndarray:
        """
        Backtrack onset frames to find precise onset time.
        
        Args:
            onset_env: Onset strength envelope
            onset_frames: Initial onset frames
            
        Returns:
            Refined onset frames
        """
        refined = []
        
        for frame in onset_frames:
            # Search backwards for energy minimum
            search_start = max(0, frame - 10)
            search_region = onset_env[search_start:frame]
            
            if len(search_region) > 0:
                min_idx = np.argmin(search_region)
                refined_frame = search_start + min_idx
            else:
                refined_frame = frame
            
            refined.append(refined_frame)
        
        return np.array(refined)
    
    def _analyze_frequency_content(self,
                                  y: np.ndarray,
                                  frame: int) -> Dict[str, float]:
        """
        Analyze frequency content at onset.
        
        Args:
            y: Audio signal
            frame: Onset frame
            
        Returns:
            Frequency content dictionary
        """
        # Get window around onset
        window_size = self.n_fft
        start_sample = frame * self.hop_length
        end_sample = start_sample + window_size
        
        if end_sample > len(y):
            end_sample = len(y)
            start_sample = max(0, end_sample - window_size)
        
        window = y[start_sample:end_sample]
        
        if len(window) < window_size:
            window = np.pad(window, (0, window_size - len(window)))
        
        # FFT
        spectrum = np.abs(np.fft.rfft(window * np.hanning(len(window))))
        freqs = np.fft.rfftfreq(len(window), 1/self.sr)
        
        # Calculate frequency bands
        content = {
            'low': 0.0,      # 20-250 Hz
            'mid_low': 0.0,  # 250-500 Hz
            'mid': 0.0,      # 500-2000 Hz
            'mid_high': 0.0, # 2000-4000 Hz
            'high': 0.0      # 4000+ Hz
        }
        
        for i, freq in enumerate(freqs):
            if freq < 250:
                content['low'] += spectrum[i]
            elif freq < 500:
                content['mid_low'] += spectrum[i]
            elif freq < 2000:
                content['mid'] += spectrum[i]
            elif freq < 4000:
                content['mid_high'] += spectrum[i]
            else:
                content['high'] += spectrum[i]
        
        # Normalize
        total = sum(content.values())
        if total > 0:
            for key in content:
                content[key] = float(content[key] / total)
        
        return content
    
    def _calculate_confidence(self,
                            envelope: np.ndarray,
                            frame: int,
                            onset_type: str) -> float:
        """
        Calculate confidence score for onset detection.
        
        Args:
            envelope: Detection envelope
            frame: Onset frame
            onset_type: Type of onset
            
        Returns:
            Confidence score (0-1)
        """
        if frame >= len(envelope):
            return 0.0
        
        # Peak prominence
        window = 10
        start = max(0, frame - window)
        end = min(len(envelope), frame + window)
        
        if start < end:
            local_region = envelope[start:end]
            peak_value = envelope[frame]
            mean_value = np.mean(local_region)
            
            if mean_value > 0:
                prominence = peak_value / mean_value
            else:
                prominence = 0.0
        else:
            prominence = 0.0
        
        # Type-specific adjustments
        if onset_type == 'percussive':
            confidence = min(prominence / 2.0, 1.0)
        elif onset_type == 'harmonic':
            confidence = min(prominence / 3.0, 1.0)
        else:
            confidence = min(prominence / 2.5, 1.0)
        
        return confidence
    
    def _merge_onsets(self,
                     percussive: List[Onset],
                     harmonic: List[Onset],
                     complex: List[Onset]) -> List[Onset]:
        """
        Merge and deduplicate onsets from different methods.
        
        Args:
            percussive: Percussive onsets
            harmonic: Harmonic onsets
            complex: Complex onsets
            
        Returns:
            Merged onset list
        """
        all_onsets = percussive + harmonic + complex
        
        if not all_onsets:
            return []
        
        # Sort by time
        all_onsets.sort(key=lambda x: x.time)
        
        # Deduplicate (merge onsets within 20ms)
        merged = []
        last_time = -1.0
        
        for onset in all_onsets:
            if onset.time - last_time > 0.02:  # 20ms threshold
                merged.append(onset)
                last_time = onset.time
            else:
                # Merge with previous if stronger
                if merged and onset.strength > merged[-1].strength:
                    merged[-1] = onset
        
        return merged
    
    def get_onsets_in_range(self,
                           start_time: float,
                           end_time: float) -> List[Onset]:
        """
        Get onsets within a time range.
        
        Args:
            start_time: Start time in seconds
            end_time: End time in seconds
            
        Returns:
            List of onsets in range
        """
        return [
            o for o in self.onsets
            if start_time <= o.time <= end_time
        ]
    
    def get_onset_density(self,
                         window_size: float = 1.0) -> np.ndarray:
        """
        Calculate onset density over time.
        
        Args:
            window_size: Window size in seconds
            
        Returns:
            Onset density curve
        """
        if not self.onsets:
            return np.array([])
        
        # Create time grid
        max_time = self.onsets[-1].time
        time_grid = np.arange(0, max_time, window_size)
        density = np.zeros(len(time_grid))
        
        # Count onsets in each window
        for i, t in enumerate(time_grid):
            window_onsets = self.get_onsets_in_range(
                t, t + window_size
            )
            density[i] = len(window_onsets)
        
        return density
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert onset data to dictionary.
        
        Returns:
            Dictionary with onset information
        """
        return {
            'onsets': [
                {
                    'time': onset.time,
                    'frame': onset.frame,
                    'strength': onset.strength,
                    'type': onset.onset_type.value,
                    'frequency_content': onset.frequency_content,
                    'confidence': onset.confidence,
                    'is_strong': onset.is_strong,
                    'is_percussive': onset.is_percussive
                }
                for onset in self.onsets
            ],
            'statistics': {
                'total_onsets': len(self.onsets),
                'percussive_count': len([o for o in self.onsets if o.is_percussive]),
                'strong_count': len([o for o in self.onsets if o.is_strong]),
                'average_strength': np.mean([o.strength for o in self.onsets]) if self.onsets else 0,
                'average_confidence': np.mean([o.confidence for o in self.onsets]) if self.onsets else 0
            }
        }