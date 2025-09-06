"""
Energy Curve Analysis Module

Analyzes energy profiles and dynamics for professional mixing transitions.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import librosa
import logging
from dataclasses import dataclass
from scipy import signal, interpolate
from enum import Enum

logger = logging.getLogger(__name__)


class EnergyProfile(Enum):
    """Types of energy profiles."""
    BUILDUP = "buildup"      # Increasing energy
    BREAKDOWN = "breakdown"   # Decreasing energy
    STEADY = "steady"        # Constant energy
    PEAK = "peak"           # High energy peak
    VALLEY = "valley"       # Low energy valley
    OSCILLATING = "oscillating"  # Varying energy


@dataclass
class EnergySegment:
    """Represents an energy segment in the track."""
    start_time: float
    end_time: float
    average_energy: float
    peak_energy: float
    profile: EnergyProfile
    transition_quality: float  # 0-1, how good for transitions
    
    @property
    def duration(self) -> float:
        """Get segment duration."""
        return self.end_time - self.start_time
    
    @property
    def energy_range(self) -> float:
        """Get energy range in segment."""
        return self.peak_energy - self.average_energy


class EnergyCurve:
    """
    Advanced energy curve analysis for DJ mixing transitions.
    """
    
    # Energy analysis parameters
    SMOOTHING_WINDOW = 2.0  # seconds
    TRANSITION_THRESHOLD = 0.3  # Energy change threshold
    
    def __init__(self, 
                 sr: int = 44100,
                 hop_length: int = 512,
                 n_fft: int = 2048):
        """
        Initialize energy analyzer.
        
        Args:
            sr: Sample rate
            hop_length: Hop length for analysis
            n_fft: FFT size
        """
        self.sr = sr
        self.hop_length = hop_length
        self.n_fft = n_fft
        self.energy_curve: Optional[np.ndarray] = None
        self.time_frames: Optional[np.ndarray] = None
        self.segments: List[EnergySegment] = []
        
    def analyze(self, audio_file: str) -> Dict[str, Any]:
        """
        Analyze energy curve of audio file.
        
        Args:
            audio_file: Path to audio file
            
        Returns:
            Dictionary with energy analysis results
        """
        try:
            # Load audio
            y, sr = librosa.load(audio_file, sr=self.sr)
            
            # Calculate multiple energy features
            features = self._extract_energy_features(y)
            
            # Create composite energy curve
            self.energy_curve = self._create_composite_curve(features)
            
            # Create time frames
            self.time_frames = librosa.frames_to_time(
                np.arange(len(self.energy_curve)),
                sr=self.sr,
                hop_length=self.hop_length
            )
            
            # Smooth energy curve
            smoothed_curve = self._smooth_curve(self.energy_curve)
            
            # Detect energy segments
            self.segments = self._detect_segments(smoothed_curve)
            
            # Find optimal mix points
            mix_points = self._find_mix_points(smoothed_curve)
            
            # Calculate transition compatibility
            transition_scores = self._calculate_transition_scores()
            
            return {
                'energy_curve': self.energy_curve.tolist(),
                'smoothed_curve': smoothed_curve.tolist(),
                'time_frames': self.time_frames.tolist(),
                'segments': [self._segment_to_dict(s) for s in self.segments],
                'mix_points': mix_points,
                'transition_scores': transition_scores,
                'statistics': self._calculate_statistics()
            }
            
        except Exception as e:
            logger.error(f"Error analyzing energy curve: {e}")
            return {}
    
    def _extract_energy_features(self, y: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Extract multiple energy-related features.
        
        Args:
            y: Audio signal
            
        Returns:
            Dictionary of energy features
        """
        features = {}
        
        # RMS energy (overall loudness)
        features['rms'] = librosa.feature.rms(
            y=y, 
            frame_length=self.n_fft,
            hop_length=self.hop_length
        )[0]
        
        # Spectral centroid (brightness)
        features['centroid'] = librosa.feature.spectral_centroid(
            y=y,
            sr=self.sr,
            hop_length=self.hop_length
        )[0]
        
        # Spectral rolloff (high frequency content)
        features['rolloff'] = librosa.feature.spectral_rolloff(
            y=y,
            sr=self.sr,
            hop_length=self.hop_length
        )[0]
        
        # Zero crossing rate (percussiveness)
        features['zcr'] = librosa.feature.zero_crossing_rate(
            y,
            frame_length=self.n_fft,
            hop_length=self.hop_length
        )[0]
        
        # Onset strength (transient energy)
        features['onset'] = librosa.onset.onset_strength(
            y=y,
            sr=self.sr,
            hop_length=self.hop_length
        )
        
        # Spectral contrast (dynamic range)
        features['contrast'] = np.mean(librosa.feature.spectral_contrast(
            y=y,
            sr=self.sr,
            hop_length=self.hop_length
        ), axis=0)
        
        return features
    
    def _create_composite_curve(self, features: Dict[str, np.ndarray]) -> np.ndarray:
        """
        Create composite energy curve from multiple features.
        
        Args:
            features: Dictionary of energy features
            
        Returns:
            Composite energy curve
        """
        # Normalize features
        normalized = {}
        for name, feature in features.items():
            if len(feature) > 0:
                # Normalize to 0-1 range
                min_val = np.min(feature)
                max_val = np.max(feature)
                if max_val > min_val:
                    normalized[name] = (feature - min_val) / (max_val - min_val)
                else:
                    normalized[name] = np.zeros_like(feature)
        
        # Weight different features
        weights = {
            'rms': 0.35,        # Overall loudness most important
            'onset': 0.25,      # Transients important for rhythm
            'centroid': 0.15,   # Brightness
            'rolloff': 0.10,    # High frequency content
            'contrast': 0.10,   # Dynamic range
            'zcr': 0.05        # Percussiveness
        }
        
        # Create weighted composite
        min_length = min(len(f) for f in normalized.values())
        composite = np.zeros(min_length)
        
        for name, weight in weights.items():
            if name in normalized:
                composite += weight * normalized[name][:min_length]
        
        return composite
    
    def _smooth_curve(self, curve: np.ndarray) -> np.ndarray:
        """
        Smooth energy curve for better segment detection.
        
        Args:
            curve: Raw energy curve
            
        Returns:
            Smoothed curve
        """
        # Calculate window size in frames
        window_frames = int(self.SMOOTHING_WINDOW * self.sr / self.hop_length)
        window_frames = max(1, min(window_frames, len(curve) // 4))
        
        # Apply Savitzky-Golay filter for smooth derivative
        if len(curve) > window_frames:
            smoothed = signal.savgol_filter(
                curve,
                window_frames if window_frames % 2 == 1 else window_frames + 1,
                3  # polynomial order
            )
        else:
            smoothed = curve
        
        return smoothed
    
    def _detect_segments(self, curve: np.ndarray) -> List[EnergySegment]:
        """
        Detect energy segments in the curve.
        
        Args:
            curve: Smoothed energy curve
            
        Returns:
            List of energy segments
        """
        segments = []
        
        # Calculate derivative for trend detection
        derivative = np.gradient(curve)
        
        # Smooth derivative
        if len(derivative) > 5:
            derivative = signal.savgol_filter(derivative, 5, 2)
        
        # Find trend changes
        trend_changes = self._find_trend_changes(derivative)
        
        # Add start and end
        trend_changes = [0] + trend_changes + [len(curve) - 1]
        
        # Create segments
        for i in range(len(trend_changes) - 1):
            start_frame = trend_changes[i]
            end_frame = trend_changes[i + 1]
            
            # Skip very short segments
            if end_frame - start_frame < 10:
                continue
            
            segment_curve = curve[start_frame:end_frame]
            segment_derivative = derivative[start_frame:end_frame]
            
            # Determine profile
            profile = self._determine_profile(segment_curve, segment_derivative)
            
            # Calculate energies
            avg_energy = float(np.mean(segment_curve))
            peak_energy = float(np.max(segment_curve))
            
            # Calculate transition quality
            transition_quality = self._calculate_transition_quality(
                segment_curve, profile
            )
            
            segment = EnergySegment(
                start_time=self.time_frames[start_frame],
                end_time=self.time_frames[end_frame],
                average_energy=avg_energy,
                peak_energy=peak_energy,
                profile=profile,
                transition_quality=transition_quality
            )
            
            segments.append(segment)
        
        return segments
    
    def _find_trend_changes(self, derivative: np.ndarray) -> List[int]:
        """
        Find points where energy trend changes.
        
        Args:
            derivative: Energy derivative
            
        Returns:
            List of trend change points
        """
        changes = []
        
        # Find zero crossings in derivative (local extrema in original)
        zero_crossings = np.where(np.diff(np.sign(derivative)))[0]
        
        # Filter significant changes
        for crossing in zero_crossings:
            if crossing > 0 and crossing < len(derivative) - 1:
                # Check if change is significant
                before = np.mean(derivative[max(0, crossing-10):crossing])
                after = np.mean(derivative[crossing:min(len(derivative), crossing+10)])
                
                if abs(before - after) > 0.01:  # Threshold for significance
                    changes.append(crossing)
        
        return changes
    
    def _determine_profile(self,
                          segment: np.ndarray,
                          derivative: np.ndarray) -> EnergyProfile:
        """
        Determine energy profile of a segment.
        
        Args:
            segment: Energy values in segment
            derivative: Derivative values in segment
            
        Returns:
            Energy profile type
        """
        if len(segment) == 0:
            return EnergyProfile.STEADY
        
        # Calculate metrics
        mean_derivative = np.mean(derivative)
        std_derivative = np.std(derivative)
        mean_energy = np.mean(segment)
        
        # Determine profile based on metrics
        if abs(mean_derivative) < 0.001 and std_derivative < 0.01:
            return EnergyProfile.STEADY
        elif mean_derivative > 0.005:
            return EnergyProfile.BUILDUP
        elif mean_derivative < -0.005:
            return EnergyProfile.BREAKDOWN
        elif mean_energy > 0.7:
            return EnergyProfile.PEAK
        elif mean_energy < 0.3:
            return EnergyProfile.VALLEY
        else:
            return EnergyProfile.OSCILLATING
    
    def _calculate_transition_quality(self,
                                     segment: np.ndarray,
                                     profile: EnergyProfile) -> float:
        """
        Calculate how suitable a segment is for transitions.
        
        Args:
            segment: Energy values
            profile: Energy profile
            
        Returns:
            Transition quality score (0-1)
        """
        quality = 0.5  # Base quality
        
        # Adjust based on profile
        if profile == EnergyProfile.BREAKDOWN:
            quality += 0.3  # Good for outgoing transitions
        elif profile == EnergyProfile.BUILDUP:
            quality += 0.2  # Good for incoming transitions
        elif profile == EnergyProfile.VALLEY:
            quality += 0.25  # Good for smooth transitions
        elif profile == EnergyProfile.STEADY:
            quality += 0.15  # Decent for transitions
        elif profile == EnergyProfile.PEAK:
            quality -= 0.2  # Harder to transition at peak
        
        # Adjust based on energy stability
        if len(segment) > 0:
            stability = 1.0 / (1.0 + np.std(segment))
            quality = quality * 0.7 + stability * 0.3
        
        return min(max(quality, 0.0), 1.0)
    
    def _find_mix_points(self, curve: np.ndarray) -> Dict[str, List[float]]:
        """
        Find optimal points for mixing.
        
        Args:
            curve: Energy curve
            
        Returns:
            Dictionary of mix point types and times
        """
        mix_points = {
            'intro_mix': [],     # Good for mixing in
            'outro_mix': [],     # Good for mixing out
            'breakdown': [],     # Breakdown points
            'buildup': [],       # Buildup points
            'drop': []          # Drop points
        }
        
        # Find intro mix points (low energy at start)
        intro_region = curve[:len(curve)//5]  # First 20%
        if len(intro_region) > 0:
            low_points = np.where(intro_region < 0.3)[0]
            for point in low_points[::10]:  # Sample every 10th point
                mix_points['intro_mix'].append(self.time_frames[point])
        
        # Find outro mix points (low energy at end)
        outro_region = curve[4*len(curve)//5:]  # Last 20%
        if len(outro_region) > 0:
            low_points = np.where(outro_region < 0.3)[0]
            for point in low_points[::10]:
                actual_frame = 4*len(curve)//5 + point
                mix_points['outro_mix'].append(self.time_frames[actual_frame])
        
        # Find breakdowns (energy valleys)
        for segment in self.segments:
            if segment.profile == EnergyProfile.VALLEY:
                mix_points['breakdown'].append(segment.start_time)
            elif segment.profile == EnergyProfile.BUILDUP:
                mix_points['buildup'].append(segment.start_time)
            elif segment.profile == EnergyProfile.PEAK:
                mix_points['drop'].append(segment.start_time)
        
        return mix_points
    
    def _calculate_transition_scores(self) -> Dict[str, float]:
        """
        Calculate overall transition compatibility scores.
        
        Returns:
            Dictionary of transition scores
        """
        scores = {
            'intro_compatibility': 0.0,
            'outro_compatibility': 0.0,
            'loop_compatibility': 0.0,
            'overall_mixability': 0.0
        }
        
        if not self.segments:
            return scores
        
        # Check intro compatibility
        intro_segments = [s for s in self.segments if s.start_time < 30.0]
        if intro_segments:
            scores['intro_compatibility'] = np.mean([
                s.transition_quality for s in intro_segments
            ])
        
        # Check outro compatibility
        if self.time_frames is not None and len(self.time_frames) > 0:
            track_duration = self.time_frames[-1]
            outro_segments = [
                s for s in self.segments 
                if s.end_time > track_duration - 30.0
            ]
            if outro_segments:
                scores['outro_compatibility'] = np.mean([
                    s.transition_quality for s in outro_segments
                ])
        
        # Check loop compatibility (steady energy sections)
        steady_segments = [
            s for s in self.segments 
            if s.profile == EnergyProfile.STEADY
        ]
        if steady_segments:
            scores['loop_compatibility'] = np.mean([
                s.transition_quality for s in steady_segments
            ])
        
        # Overall mixability
        scores['overall_mixability'] = np.mean([
            scores['intro_compatibility'],
            scores['outro_compatibility'],
            scores['loop_compatibility']
        ])
        
        return scores
    
    def _calculate_statistics(self) -> Dict[str, float]:
        """
        Calculate energy statistics.
        
        Returns:
            Dictionary of statistics
        """
        if self.energy_curve is None or len(self.energy_curve) == 0:
            return {}
        
        return {
            'mean_energy': float(np.mean(self.energy_curve)),
            'std_energy': float(np.std(self.energy_curve)),
            'min_energy': float(np.min(self.energy_curve)),
            'max_energy': float(np.max(self.energy_curve)),
            'energy_range': float(np.max(self.energy_curve) - np.min(self.energy_curve)),
            'segment_count': len(self.segments)
        }
    
    def get_transition_compatibility(self, other_track: 'EnergyCurve') -> float:
        """
        Calculate transition compatibility with another track.
        
        Args:
            other_track: Another EnergyCurve instance
            
        Returns:
            Compatibility score (0-1)
        """
        if not self.segments or not other_track.segments:
            return 0.0
        
        # Compare outro of this track with intro of other
        my_outro = [s for s in self.segments if s.end_time > self.time_frames[-1] - 30]
        other_intro = [s for s in other_track.segments if s.start_time < 30]
        
        if not my_outro or not other_intro:
            return 0.5  # Neutral compatibility
        
        # Calculate energy difference
        my_outro_energy = np.mean([s.average_energy for s in my_outro])
        other_intro_energy = np.mean([s.average_energy for s in other_intro])
        
        energy_diff = abs(my_outro_energy - other_intro_energy)
        energy_score = 1.0 - min(energy_diff, 1.0)
        
        # Check profile compatibility
        my_outro_profiles = [s.profile for s in my_outro]
        other_intro_profiles = [s.profile for s in other_intro]
        
        profile_score = 0.5  # Base score
        
        # Good combinations
        if EnergyProfile.BREAKDOWN in my_outro_profiles and \
           EnergyProfile.BUILDUP in other_intro_profiles:
            profile_score = 1.0
        elif EnergyProfile.VALLEY in my_outro_profiles and \
             EnergyProfile.VALLEY in other_intro_profiles:
            profile_score = 0.9
        elif EnergyProfile.STEADY in my_outro_profiles and \
             EnergyProfile.STEADY in other_intro_profiles:
            profile_score = 0.8
        
        # Combine scores
        return (energy_score * 0.6 + profile_score * 0.4)
    
    def _segment_to_dict(self, segment: EnergySegment) -> Dict[str, Any]:
        """
        Convert segment to dictionary.
        
        Args:
            segment: Energy segment
            
        Returns:
            Dictionary representation
        """
        return {
            'start_time': segment.start_time,
            'end_time': segment.end_time,
            'duration': segment.duration,
            'average_energy': segment.average_energy,
            'peak_energy': segment.peak_energy,
            'energy_range': segment.energy_range,
            'profile': segment.profile.value,
            'transition_quality': segment.transition_quality
        }