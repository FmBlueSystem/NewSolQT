"""
Beat Tracking Module

Advanced beat and tempo tracking for professional DJ mixing.
"""

import numpy as np
from typing import List, Tuple, Dict, Optional, Any
import librosa
import logging
from dataclasses import dataclass
from scipy import signal

logger = logging.getLogger(__name__)


@dataclass
class BeatInfo:
    """Information about a single beat."""
    time: float
    frame: int
    strength: float
    beat_number: int
    bar_number: int
    is_downbeat: bool
    
    
@dataclass 
class TempoInfo:
    """Tempo information for a track segment."""
    bpm: float
    confidence: float
    start_time: float
    end_time: float
    is_stable: bool


class BeatTracker:
    """
    Professional beat tracking system for DJ-quality mixing.
    """
    
    def __init__(self, sr: int = 44100, hop_length: int = 512):
        """
        Initialize beat tracker.
        
        Args:
            sr: Sample rate
            hop_length: Hop length for analysis
        """
        self.sr = sr
        self.hop_length = hop_length
        self.beats: List[BeatInfo] = []
        self.tempo_segments: List[TempoInfo] = []
        
    def track_beats(self, 
                   audio_file: str,
                   use_dynamic: bool = True) -> Tuple[List[BeatInfo], List[TempoInfo]]:
        """
        Track beats and tempo in audio file.
        
        Args:
            audio_file: Path to audio file
            use_dynamic: Use dynamic programming for better accuracy
            
        Returns:
            Tuple of (beat list, tempo segments)
        """
        try:
            # Load audio
            y, sr = librosa.load(audio_file, sr=self.sr)
            
            # Get onset envelope
            onset_env = librosa.onset.onset_strength(
                y=y, sr=sr, hop_length=self.hop_length
            )
            
            # Track beats
            if use_dynamic:
                tempo, beats = self._dynamic_beat_tracking(y, onset_env)
            else:
                tempo, beats = librosa.beat.beat_track(
                    onset_envelope=onset_env,
                    sr=sr,
                    hop_length=self.hop_length
                )
            
            # Detect downbeats
            downbeats = self._detect_downbeats(y, beats)
            
            # Create beat info objects
            self.beats = self._create_beat_info(beats, onset_env, downbeats)
            
            # Detect tempo changes
            self.tempo_segments = self._detect_tempo_segments(y, self.beats)
            
            return self.beats, self.tempo_segments
            
        except Exception as e:
            logger.error(f"Error tracking beats: {e}")
            return [], []
    
    def _dynamic_beat_tracking(self,
                              y: np.ndarray,
                              onset_env: np.ndarray) -> Tuple[float, np.ndarray]:
        """
        Enhanced beat tracking using dynamic programming.
        
        Args:
            y: Audio signal
            onset_env: Onset strength envelope
            
        Returns:
            Tuple of (tempo, beat frames)
        """
        # Estimate global tempo
        tempo = librosa.beat.tempo(
            onset_envelope=onset_env,
            sr=self.sr,
            hop_length=self.hop_length
        )[0]
        
        # Use dynamic programming for beat tracking
        beats = librosa.beat.beat_track(
            onset_envelope=onset_env,
            sr=self.sr,
            hop_length=self.hop_length,
            trim=False
        )[1]
        
        # Refine beats using onset peaks
        refined_beats = self._refine_beats_with_onsets(beats, onset_env)
        
        return tempo, refined_beats
    
    def _refine_beats_with_onsets(self,
                                 beats: np.ndarray,
                                 onset_env: np.ndarray) -> np.ndarray:
        """
        Refine beat positions using onset peaks.
        
        Args:
            beats: Initial beat frames
            onset_env: Onset envelope
            
        Returns:
            Refined beat frames
        """
        refined = []
        window = 5  # Search window in frames
        
        for beat in beats:
            # Search for local maximum near beat
            start = max(0, beat - window)
            end = min(len(onset_env), beat + window + 1)
            
            if start < end:
                local_max = start + np.argmax(onset_env[start:end])
                refined.append(local_max)
            else:
                refined.append(beat)
        
        return np.array(refined)
    
    def _detect_downbeats(self,
                         y: np.ndarray,
                         beats: np.ndarray) -> np.ndarray:
        """
        Detect downbeats (first beat of each bar).
        
        Args:
            y: Audio signal
            beats: Beat frames
            
        Returns:
            Boolean array indicating downbeats
        """
        # Extract chroma features
        chroma = librosa.feature.chroma_cqt(
            y=y, sr=self.sr, hop_length=self.hop_length
        )
        
        # Calculate chroma change at each beat
        beat_chroma = chroma[:, beats]
        chroma_change = np.sum(np.abs(np.diff(beat_chroma, axis=1)), axis=0)
        
        # Downbeats typically have larger harmonic changes
        # Assume 4/4 time signature
        downbeats = np.zeros(len(beats), dtype=bool)
        
        # Find periodic peaks (every 4 beats)
        for i in range(0, len(beats), 4):
            downbeats[i] = True
            
        # Refine using chroma changes
        if len(chroma_change) > 0:
            threshold = np.percentile(chroma_change, 75)
            for i in range(len(beats) - 1):
                if chroma_change[i] > threshold and i % 4 == 0:
                    downbeats[i] = True
        
        return downbeats
    
    def _create_beat_info(self,
                         beats: np.ndarray,
                         onset_env: np.ndarray,
                         downbeats: np.ndarray) -> List[BeatInfo]:
        """
        Create BeatInfo objects from beat frames.
        
        Args:
            beats: Beat frames
            onset_env: Onset envelope
            downbeats: Downbeat indicators
            
        Returns:
            List of BeatInfo objects
        """
        beat_info_list = []
        bar_number = 0
        
        for i, beat_frame in enumerate(beats):
            # Convert frame to time
            beat_time = librosa.frames_to_time(
                beat_frame, sr=self.sr, hop_length=self.hop_length
            )
            
            # Get onset strength
            strength = onset_env[beat_frame] if beat_frame < len(onset_env) else 0.0
            
            # Check if downbeat
            is_downbeat = downbeats[i] if i < len(downbeats) else False
            
            # Update bar number
            if is_downbeat:
                bar_number += 1
            
            beat_info = BeatInfo(
                time=float(beat_time),
                frame=int(beat_frame),
                strength=float(strength),
                beat_number=i,
                bar_number=bar_number,
                is_downbeat=is_downbeat
            )
            
            beat_info_list.append(beat_info)
        
        return beat_info_list
    
    def _detect_tempo_segments(self,
                              y: np.ndarray,
                              beats: List[BeatInfo]) -> List[TempoInfo]:
        """
        Detect tempo changes and create tempo segments.
        
        Args:
            y: Audio signal
            beats: List of beats
            
        Returns:
            List of tempo segments
        """
        if len(beats) < 2:
            return []
        
        segments = []
        window_size = 16  # Analyze 16 beats at a time
        overlap = 8       # 50% overlap
        
        for i in range(0, len(beats) - window_size, overlap):
            window_beats = beats[i:i + window_size]
            
            # Calculate tempo from beat intervals
            intervals = np.diff([b.time for b in window_beats])
            
            if len(intervals) > 0:
                # Calculate BPM
                mean_interval = np.mean(intervals)
                bpm = 60.0 / mean_interval if mean_interval > 0 else 120.0
                
                # Calculate tempo stability
                std_interval = np.std(intervals)
                confidence = 1.0 / (1.0 + std_interval) if std_interval >= 0 else 1.0
                is_stable = std_interval < 0.01  # Very stable tempo
                
                segment = TempoInfo(
                    bpm=float(bpm),
                    confidence=float(confidence),
                    start_time=window_beats[0].time,
                    end_time=window_beats[-1].time,
                    is_stable=is_stable
                )
                
                segments.append(segment)
        
        # Merge similar segments
        segments = self._merge_similar_tempo_segments(segments)
        
        return segments
    
    def _merge_similar_tempo_segments(self,
                                     segments: List[TempoInfo]) -> List[TempoInfo]:
        """
        Merge adjacent segments with similar tempo.
        
        Args:
            segments: List of tempo segments
            
        Returns:
            Merged tempo segments
        """
        if len(segments) <= 1:
            return segments
        
        merged = []
        current = segments[0]
        
        for next_segment in segments[1:]:
            # Check if tempos are similar (within 2 BPM)
            if abs(current.bpm - next_segment.bpm) < 2.0:
                # Merge segments
                current = TempoInfo(
                    bpm=(current.bpm + next_segment.bpm) / 2,
                    confidence=(current.confidence + next_segment.confidence) / 2,
                    start_time=current.start_time,
                    end_time=next_segment.end_time,
                    is_stable=current.is_stable and next_segment.is_stable
                )
            else:
                merged.append(current)
                current = next_segment
        
        merged.append(current)
        return merged
    
    def get_beat_at_time(self, time: float) -> Optional[BeatInfo]:
        """
        Get the nearest beat at a specific time.
        
        Args:
            time: Time in seconds
            
        Returns:
            Nearest beat or None
        """
        if not self.beats:
            return None
        
        # Find nearest beat
        distances = [abs(beat.time - time) for beat in self.beats]
        nearest_idx = np.argmin(distances)
        
        return self.beats[nearest_idx]
    
    def get_tempo_at_time(self, time: float) -> Optional[float]:
        """
        Get tempo at a specific time.
        
        Args:
            time: Time in seconds
            
        Returns:
            BPM at given time or None
        """
        for segment in self.tempo_segments:
            if segment.start_time <= time <= segment.end_time:
                return segment.bpm
        return None
    
    def get_downbeats(self) -> List[BeatInfo]:
        """
        Get all downbeats.
        
        Returns:
            List of downbeats
        """
        return [beat for beat in self.beats if beat.is_downbeat]
    
    def get_beat_grid(self, 
                     start_time: float,
                     end_time: float,
                     quantize: int = 4) -> List[float]:
        """
        Get quantized beat grid for a time range.
        
        Args:
            start_time: Start time in seconds
            end_time: End time in seconds
            quantize: Quantization (4=quarter notes, 8=eighth notes, etc.)
            
        Returns:
            List of quantized beat times
        """
        grid = []
        
        for beat in self.beats:
            if start_time <= beat.time <= end_time:
                # Add main beat
                grid.append(beat.time)
                
                # Add subdivisions if needed
                if quantize > 4 and beat != self.beats[-1]:
                    next_beat_idx = self.beats.index(beat) + 1
                    if next_beat_idx < len(self.beats):
                        next_beat = self.beats[next_beat_idx]
                        interval = (next_beat.time - beat.time) / (quantize / 4)
                        
                        for i in range(1, quantize // 4):
                            subdivision_time = beat.time + (i * interval)
                            if subdivision_time < end_time:
                                grid.append(subdivision_time)
        
        return sorted(grid)
    
    def calculate_phase_alignment(self,
                                 time1: float,
                                 time2: float) -> float:
        """
        Calculate phase alignment between two time points.
        
        Args:
            time1: First time point
            time2: Second time point
            
        Returns:
            Phase alignment score (0-1, 1=perfect alignment)
        """
        beat1 = self.get_beat_at_time(time1)
        beat2 = self.get_beat_at_time(time2)
        
        if not beat1 or not beat2:
            return 0.0
        
        # Calculate phase difference
        phase_diff = abs((beat1.beat_number % 4) - (beat2.beat_number % 4))
        
        # Perfect alignment when both are on same beat position in bar
        alignment = 1.0 - (phase_diff / 4.0)
        
        return alignment
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert beat tracking data to dictionary.
        
        Returns:
            Dictionary with beat and tempo information
        """
        return {
            'beats': [
                {
                    'time': beat.time,
                    'frame': beat.frame,
                    'strength': beat.strength,
                    'beat_number': beat.beat_number,
                    'bar_number': beat.bar_number,
                    'is_downbeat': beat.is_downbeat
                }
                for beat in self.beats
            ],
            'tempo_segments': [
                {
                    'bpm': segment.bpm,
                    'confidence': segment.confidence,
                    'start_time': segment.start_time,
                    'end_time': segment.end_time,
                    'is_stable': segment.is_stable
                }
                for segment in self.tempo_segments
            ],
            'summary': {
                'total_beats': len(self.beats),
                'total_bars': max([b.bar_number for b in self.beats]) if self.beats else 0,
                'average_bpm': np.mean([s.bpm for s in self.tempo_segments]) if self.tempo_segments else 0,
                'tempo_stable': all(s.is_stable for s in self.tempo_segments) if self.tempo_segments else False
            }
        }