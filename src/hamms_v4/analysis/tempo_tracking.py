"""
Advanced Tempo Tracking Module

Robust tempo detection and tracking for DJ-quality beat matching.
"""

import numpy as np
from typing import List, Tuple, Dict, Optional, Any
import librosa
import logging
from dataclasses import dataclass
from scipy import signal, stats
from enum import Enum

logger = logging.getLogger(__name__)


class TempoStability(Enum):
    """Tempo stability levels."""
    VERY_STABLE = "very_stable"      # <1% variation
    STABLE = "stable"                 # 1-3% variation
    SLIGHTLY_VARIABLE = "slightly_variable"  # 3-5% variation
    VARIABLE = "variable"             # 5-10% variation
    HIGHLY_VARIABLE = "highly_variable"  # >10% variation


@dataclass
class TempoEstimate:
    """Represents a tempo estimate."""
    bpm: float
    confidence: float
    start_time: float
    end_time: float
    stability: TempoStability
    beat_positions: List[float]
    
    @property
    def duration(self) -> float:
        """Get duration of tempo segment."""
        return self.end_time - self.start_time
    
    @property
    def is_stable(self) -> bool:
        """Check if tempo is stable."""
        return self.stability in [TempoStability.VERY_STABLE, TempoStability.STABLE]


@dataclass
class TempoChange:
    """Represents a tempo change point."""
    time: float
    from_bpm: float
    to_bpm: float
    change_rate: float  # BPM per second
    is_gradual: bool


class TempoTracker:
    """
    Professional tempo tracking system with high accuracy.
    """
    
    # Common tempo ranges for different genres
    GENRE_TEMPO_RANGES = {
        'house': (118, 130),
        'techno': (120, 140),
        'trance': (128, 140),
        'drum_and_bass': (160, 180),
        'dubstep': (135, 145),
        'hip_hop': (70, 110),
        'pop': (100, 130),
        'rock': (110, 140)
    }
    
    def __init__(self,
                 sr: int = 44100,
                 hop_length: int = 512):
        """
        Initialize tempo tracker.
        
        Args:
            sr: Sample rate
            hop_length: Hop length for analysis
        """
        self.sr = sr
        self.hop_length = hop_length
        self.tempo_estimates: List[TempoEstimate] = []
        self.tempo_changes: List[TempoChange] = []
        
    def track_tempo(self,
                   audio_file: str,
                   genre: Optional[str] = None) -> Tuple[List[TempoEstimate], List[TempoChange]]:
        """
        Track tempo throughout the audio file.
        
        Args:
            audio_file: Path to audio file
            genre: Optional genre for tempo prior
            
        Returns:
            Tuple of (tempo estimates, tempo changes)
        """
        try:
            # Load audio
            y, sr = librosa.load(audio_file, sr=self.sr)
            
            # Get onset strength
            onset_env = librosa.onset.onset_strength(
                y=y, sr=sr, hop_length=self.hop_length
            )
            
            # Global tempo estimation
            global_tempo = self._estimate_global_tempo(
                onset_env, genre
            )
            
            # Local tempo tracking
            local_tempos = self._track_local_tempo(
                onset_env, global_tempo
            )
            
            # Detect tempo changes
            self.tempo_changes = self._detect_tempo_changes(local_tempos)
            
            # Create tempo segments
            self.tempo_estimates = self._create_tempo_segments(
                local_tempos, self.tempo_changes
            )
            
            # Refine with beat tracking
            self.tempo_estimates = self._refine_with_beats(
                y, self.tempo_estimates
            )
            
            return self.tempo_estimates, self.tempo_changes
            
        except Exception as e:
            logger.error(f"Error tracking tempo: {e}")
            return [], []
    
    def _estimate_global_tempo(self,
                              onset_env: np.ndarray,
                              genre: Optional[str]) -> float:
        """
        Estimate global tempo using multiple methods.
        
        Args:
            onset_env: Onset strength envelope
            genre: Optional genre hint
            
        Returns:
            Global BPM estimate
        """
        # Method 1: Librosa tempo estimation
        tempo_librosa = librosa.beat.tempo(
            onset_envelope=onset_env,
            sr=self.sr,
            hop_length=self.hop_length
        )[0]
        
        # Method 2: Autocorrelation
        tempo_autocorr = self._tempo_from_autocorrelation(onset_env)
        
        # Method 3: Fourier tempogram
        tempo_fourier = self._tempo_from_tempogram(onset_env)
        
        # Combine estimates
        candidates = [tempo_librosa, tempo_autocorr, tempo_fourier]
        
        # Apply genre prior if available
        if genre and genre.lower() in self.GENRE_TEMPO_RANGES:
            min_bpm, max_bpm = self.GENRE_TEMPO_RANGES[genre.lower()]
            candidates = [
                t for t in candidates 
                if min_bpm <= t <= max_bpm
            ]
            
            if not candidates:
                # Fall back to genre center
                candidates = [(min_bpm + max_bpm) / 2]
        
        # Use median of candidates
        global_tempo = np.median(candidates)
        
        # Check for half/double tempo
        global_tempo = self._resolve_tempo_octave(global_tempo, onset_env)
        
        return float(global_tempo)
    
    def _tempo_from_autocorrelation(self, onset_env: np.ndarray) -> float:
        """
        Estimate tempo using autocorrelation.
        
        Args:
            onset_env: Onset envelope
            
        Returns:
            BPM estimate
        """
        # Autocorrelation
        autocorr = signal.correlate(onset_env, onset_env, mode='full')
        autocorr = autocorr[len(autocorr)//2:]
        
        # Convert lag to BPM range (60-200 BPM)
        min_lag = int(60 * self.sr / (200 * self.hop_length))  # 200 BPM
        max_lag = int(60 * self.sr / (60 * self.hop_length))   # 60 BPM
        
        min_lag = max(1, min_lag)
        max_lag = min(len(autocorr) - 1, max_lag)
        
        if min_lag >= max_lag:
            return 120.0  # Default
        
        # Find peaks in valid range
        autocorr_valid = autocorr[min_lag:max_lag]
        peaks, _ = signal.find_peaks(autocorr_valid, distance=20)
        
        if len(peaks) > 0:
            # Get strongest peak
            strongest_peak = peaks[np.argmax(autocorr_valid[peaks])]
            lag = min_lag + strongest_peak
            
            # Convert to BPM
            bpm = 60.0 * self.sr / (lag * self.hop_length)
            return float(bpm)
        
        return 120.0  # Default
    
    def _tempo_from_tempogram(self, onset_env: np.ndarray) -> float:
        """
        Estimate tempo using Fourier tempogram.
        
        Args:
            onset_env: Onset envelope
            
        Returns:
            BPM estimate
        """
        # Create tempogram
        tempogram = librosa.feature.fourier_tempogram(
            onset_envelope=onset_env,
            sr=self.sr,
            hop_length=self.hop_length
        )
        
        # Get tempo frequencies
        tempo_frequencies = librosa.fourier_tempo_frequencies(
            sr=self.sr,
            hop_length=self.hop_length,
            n_bins=tempogram.shape[0]
        )
        
        # Average magnitude across time
        avg_tempogram = np.mean(np.abs(tempogram), axis=1)
        
        # Find peak in reasonable range (60-200 BPM)
        valid_idx = np.where((tempo_frequencies >= 60) & (tempo_frequencies <= 200))[0]
        
        if len(valid_idx) > 0:
            valid_tempogram = avg_tempogram[valid_idx]
            valid_frequencies = tempo_frequencies[valid_idx]
            
            peak_idx = np.argmax(valid_tempogram)
            bpm = valid_frequencies[peak_idx]
            
            return float(bpm)
        
        return 120.0  # Default
    
    def _resolve_tempo_octave(self,
                             tempo: float,
                             onset_env: np.ndarray) -> float:
        """
        Resolve tempo octave errors (half/double tempo).
        
        Args:
            tempo: Initial tempo estimate
            onset_env: Onset envelope
            
        Returns:
            Corrected tempo
        """
        # Test original, half, and double tempo
        candidates = [tempo, tempo / 2, tempo * 2]
        scores = []
        
        for candidate in candidates:
            # Skip if out of reasonable range
            if candidate < 60 or candidate > 200:
                scores.append(0)
                continue
            
            # Calculate beat period
            beat_period = int(60 * self.sr / (candidate * self.hop_length))
            
            if beat_period >= len(onset_env):
                scores.append(0)
                continue
            
            # Create comb filter at beat period
            comb = np.zeros_like(onset_env)
            for i in range(0, len(onset_env), beat_period):
                comb[i] = 1
            
            # Correlate with onset envelope
            correlation = np.corrcoef(onset_env, comb)[0, 1]
            scores.append(abs(correlation))
        
        # Return candidate with highest score
        best_idx = np.argmax(scores)
        return candidates[best_idx]
    
    def _track_local_tempo(self,
                          onset_env: np.ndarray,
                          global_tempo: float) -> List[Dict[str, Any]]:
        """
        Track local tempo variations.
        
        Args:
            onset_env: Onset envelope
            global_tempo: Global tempo estimate
            
        Returns:
            List of local tempo measurements
        """
        local_tempos = []
        
        # Window parameters
        window_length = int(8 * self.sr / self.hop_length)  # 8 seconds
        hop = window_length // 2  # 50% overlap
        
        for i in range(0, len(onset_env) - window_length, hop):
            window = onset_env[i:i + window_length]
            
            # Estimate tempo in window
            local_tempo = librosa.beat.tempo(
                onset_envelope=window,
                sr=self.sr,
                hop_length=self.hop_length,
                start_bpm=global_tempo,
                prior=stats.lognorm(0.1, loc=np.log2(global_tempo))
            )[0]
            
            # Calculate confidence
            confidence = self._calculate_tempo_confidence(
                window, local_tempo
            )
            
            # Calculate stability
            if i > 0 and local_tempos:
                prev_tempo = local_tempos[-1]['bpm']
                variation = abs(local_tempo - prev_tempo) / prev_tempo
            else:
                variation = 0.0
            
            local_tempos.append({
                'bpm': float(local_tempo),
                'confidence': float(confidence),
                'start_frame': i,
                'end_frame': i + window_length,
                'variation': variation
            })
        
        return local_tempos
    
    def _calculate_tempo_confidence(self,
                                   onset_env: np.ndarray,
                                   tempo: float) -> float:
        """
        Calculate confidence in tempo estimate.
        
        Args:
            onset_env: Onset envelope
            tempo: Tempo estimate
            
        Returns:
            Confidence score (0-1)
        """
        # Calculate beat period
        beat_period = int(60 * self.sr / (tempo * self.hop_length))
        
        if beat_period >= len(onset_env):
            return 0.0
        
        # Autocorrelation at beat period
        autocorr = np.correlate(onset_env, onset_env, mode='full')
        autocorr = autocorr[len(autocorr)//2:]
        
        if beat_period < len(autocorr):
            # Strength at beat period
            beat_strength = autocorr[beat_period]
            
            # Normalize by maximum
            if np.max(autocorr[1:]) > 0:
                confidence = beat_strength / np.max(autocorr[1:])
            else:
                confidence = 0.0
        else:
            confidence = 0.0
        
        return min(max(confidence, 0.0), 1.0)
    
    def _detect_tempo_changes(self,
                             local_tempos: List[Dict[str, Any]]) -> List[TempoChange]:
        """
        Detect significant tempo changes.
        
        Args:
            local_tempos: Local tempo measurements
            
        Returns:
            List of tempo changes
        """
        changes = []
        
        if len(local_tempos) < 2:
            return changes
        
        for i in range(1, len(local_tempos)):
            prev = local_tempos[i - 1]
            curr = local_tempos[i]
            
            # Calculate change
            tempo_diff = abs(curr['bpm'] - prev['bpm'])
            
            # Significant change threshold (>3 BPM)
            if tempo_diff > 3.0:
                # Calculate time
                time = librosa.frames_to_time(
                    curr['start_frame'],
                    sr=self.sr,
                    hop_length=self.hop_length
                )
                
                # Calculate change rate
                time_diff = librosa.frames_to_time(
                    curr['start_frame'] - prev['start_frame'],
                    sr=self.sr,
                    hop_length=self.hop_length
                )
                
                if time_diff > 0:
                    change_rate = tempo_diff / time_diff
                else:
                    change_rate = 0.0
                
                # Determine if gradual
                is_gradual = change_rate < 5.0  # Less than 5 BPM/second
                
                change = TempoChange(
                    time=time,
                    from_bpm=prev['bpm'],
                    to_bpm=curr['bpm'],
                    change_rate=change_rate,
                    is_gradual=is_gradual
                )
                
                changes.append(change)
        
        return changes
    
    def _create_tempo_segments(self,
                              local_tempos: List[Dict[str, Any]],
                              changes: List[TempoChange]) -> List[TempoEstimate]:
        """
        Create tempo segments from local measurements.
        
        Args:
            local_tempos: Local tempo measurements
            changes: Detected tempo changes
            
        Returns:
            List of tempo segments
        """
        segments = []
        
        if not local_tempos:
            return segments
        
        # Group similar tempos
        current_group = [local_tempos[0]]
        
        for i in range(1, len(local_tempos)):
            tempo = local_tempos[i]
            
            # Check if similar to group average
            group_avg = np.mean([t['bpm'] for t in current_group])
            
            if abs(tempo['bpm'] - group_avg) < 2.0:  # Within 2 BPM
                current_group.append(tempo)
            else:
                # Create segment from group
                segment = self._create_segment_from_group(current_group)
                if segment:
                    segments.append(segment)
                
                # Start new group
                current_group = [tempo]
        
        # Add final group
        if current_group:
            segment = self._create_segment_from_group(current_group)
            if segment:
                segments.append(segment)
        
        return segments
    
    def _create_segment_from_group(self,
                                  group: List[Dict[str, Any]]) -> Optional[TempoEstimate]:
        """
        Create tempo segment from grouped measurements.
        
        Args:
            group: Group of similar tempo measurements
            
        Returns:
            Tempo estimate or None
        """
        if not group:
            return None
        
        # Calculate average BPM
        avg_bpm = np.mean([t['bpm'] for t in group])
        
        # Calculate confidence
        avg_confidence = np.mean([t['confidence'] for t in group])
        
        # Calculate stability
        variations = [t['variation'] for t in group if t['variation'] > 0]
        if variations:
            avg_variation = np.mean(variations)
            
            if avg_variation < 0.01:
                stability = TempoStability.VERY_STABLE
            elif avg_variation < 0.03:
                stability = TempoStability.STABLE
            elif avg_variation < 0.05:
                stability = TempoStability.SLIGHTLY_VARIABLE
            elif avg_variation < 0.10:
                stability = TempoStability.VARIABLE
            else:
                stability = TempoStability.HIGHLY_VARIABLE
        else:
            stability = TempoStability.STABLE
        
        # Get time range
        start_frame = group[0]['start_frame']
        end_frame = group[-1]['end_frame']
        
        start_time = librosa.frames_to_time(
            start_frame, sr=self.sr, hop_length=self.hop_length
        )
        end_time = librosa.frames_to_time(
            end_frame, sr=self.sr, hop_length=self.hop_length
        )
        
        return TempoEstimate(
            bpm=float(avg_bpm),
            confidence=float(avg_confidence),
            start_time=start_time,
            end_time=end_time,
            stability=stability,
            beat_positions=[]  # Will be filled by beat tracking
        )
    
    def _refine_with_beats(self,
                          y: np.ndarray,
                          estimates: List[TempoEstimate]) -> List[TempoEstimate]:
        """
        Refine tempo estimates with actual beat positions.
        
        Args:
            y: Audio signal
            estimates: Initial tempo estimates
            
        Returns:
            Refined estimates with beat positions
        """
        refined = []
        
        for estimate in estimates:
            # Get audio segment
            start_sample = int(estimate.start_time * self.sr)
            end_sample = int(estimate.end_time * self.sr)
            
            if end_sample > len(y):
                end_sample = len(y)
            
            segment = y[start_sample:end_sample]
            
            if len(segment) > 0:
                # Track beats in segment
                tempo, beats = librosa.beat.beat_track(
                    y=segment,
                    sr=self.sr,
                    hop_length=self.hop_length,
                    start_bpm=estimate.bpm
                )
                
                # Convert to absolute times
                beat_times = librosa.frames_to_time(
                    beats, sr=self.sr, hop_length=self.hop_length
                )
                beat_times = beat_times + estimate.start_time
                
                # Update estimate
                estimate.beat_positions = beat_times.tolist()
                
                # Refine BPM from actual beats
                if len(beat_times) > 1:
                    intervals = np.diff(beat_times)
                    refined_bpm = 60.0 / np.mean(intervals)
                    estimate.bpm = float(refined_bpm)
            
            refined.append(estimate)
        
        return refined
    
    def get_tempo_at_time(self, time: float) -> Optional[float]:
        """
        Get tempo at specific time.
        
        Args:
            time: Time in seconds
            
        Returns:
            BPM at time or None
        """
        for estimate in self.tempo_estimates:
            if estimate.start_time <= time <= estimate.end_time:
                return estimate.bpm
        return None
    
    def get_stable_sections(self) -> List[TempoEstimate]:
        """
        Get sections with stable tempo.
        
        Returns:
            List of stable tempo sections
        """
        return [e for e in self.tempo_estimates if e.is_stable]
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert tempo tracking data to dictionary.
        
        Returns:
            Dictionary with tempo information
        """
        return {
            'estimates': [
                {
                    'bpm': est.bpm,
                    'confidence': est.confidence,
                    'start_time': est.start_time,
                    'end_time': est.end_time,
                    'duration': est.duration,
                    'stability': est.stability.value,
                    'is_stable': est.is_stable,
                    'beat_count': len(est.beat_positions)
                }
                for est in self.tempo_estimates
            ],
            'changes': [
                {
                    'time': change.time,
                    'from_bpm': change.from_bpm,
                    'to_bpm': change.to_bpm,
                    'change_rate': change.change_rate,
                    'is_gradual': change.is_gradual
                }
                for change in self.tempo_changes
            ],
            'statistics': {
                'average_bpm': np.mean([e.bpm for e in self.tempo_estimates]) if self.tempo_estimates else 0,
                'tempo_range': (
                    min([e.bpm for e in self.tempo_estimates]) if self.tempo_estimates else 0,
                    max([e.bpm for e in self.tempo_estimates]) if self.tempo_estimates else 0
                ),
                'stable_percentage': (
                    len([e for e in self.tempo_estimates if e.is_stable]) / len(self.tempo_estimates) * 100
                    if self.tempo_estimates else 0
                ),
                'change_count': len(self.tempo_changes)
            }
        }