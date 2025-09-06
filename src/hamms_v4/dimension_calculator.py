"""
Dimension Calculator for HAMMS V4
Handles calculation and normalization of all 12 HAMMS dimensions
"""

import numpy as np
from typing import Dict, Any, Optional, List, Tuple
import logging
from scipy import signal
from scipy.stats import entropy

logger = logging.getLogger(__name__)


class DimensionCalculator:
    """
    Calculate individual dimensions for HAMMS vectors
    Each dimension represents a specific musical characteristic
    """
    
    # Musical key circle of fifths for key distance calculation
    CIRCLE_OF_FIFTHS = {
        'C': 0, 'G': 1, 'D': 2, 'A': 3, 'E': 4, 'B': 5,
        'F#': 6, 'Gb': 6, 'C#': 7, 'Db': 7, 'Ab': 8, 'G#': 8,
        'Eb': 9, 'D#': 9, 'Bb': 10, 'A#': 10, 'F': 11
    }
    
    # Camelot wheel for harmonic mixing
    CAMELOT_WHEEL = {
        'C': '8B', 'Am': '8A',
        'G': '9B', 'Em': '9A', 
        'D': '10B', 'Bm': '10A',
        'A': '11B', 'F#m': '11A',
        'E': '12B', 'C#m': '12A',
        'B': '1B', 'G#m': '1A',
        'Gb': '2B', 'Ebm': '2A',
        'Db': '3B', 'Bbm': '3A',
        'Ab': '4B', 'Fm': '4A',
        'Eb': '5B', 'Cm': '5A',
        'Bb': '6B', 'Gm': '6A',
        'F': '7B', 'Dm': '7A'
    }
    
    def __init__(self):
        """Initialize dimension calculator"""
        self._initialize_lookup_tables()
    
    def _initialize_lookup_tables(self):
        """Pre-compute lookup tables for performance"""
        # BPM clustering ranges
        self.bpm_clusters = [
            (60, 70, 'Very Slow'),
            (70, 90, 'Slow'),
            (90, 110, 'Moderate'),
            (110, 128, 'Upbeat'),
            (128, 140, 'Fast'),
            (140, 160, 'Very Fast'),
            (160, 200, 'Extreme')
        ]
        
        # Energy mapping curves
        self.energy_curve = lambda x: 1 / (1 + np.exp(-10 * (x - 0.5)))
        
    # ============= Core Dimensions (1-7) =============
    
    def calculate_bpm_dimension(self, bpm: float, confidence: float = 1.0) -> Tuple[float, Dict]:
        """
        Dimension 1: BPM (Tempo)
        
        Args:
            bpm: Beats per minute
            confidence: Confidence in BPM detection
            
        Returns:
            Normalized value and metadata
        """
        # Normalize to 0-1 range with logarithmic scaling
        # Most music is between 60-180 BPM
        normalized = np.log(bpm / 60) / np.log(180 / 60)
        normalized = np.clip(normalized, 0, 1)
        
        # Find BPM cluster
        cluster = 'Unknown'
        for min_bpm, max_bpm, name in self.bpm_clusters:
            if min_bpm <= bpm < max_bpm:
                cluster = name
                break
        
        metadata = {
            'raw_value': bpm,
            'normalized': normalized,
            'cluster': cluster,
            'confidence': confidence,
            'doubled_bpm': bpm * 2,  # For half-time detection
            'halved_bpm': bpm / 2    # For double-time detection
        }
        
        return normalized, metadata
    
    def calculate_key_dimension(self, key: str, mode: str = 'major') -> Tuple[float, Dict]:
        """
        Dimension 2: Musical Key
        
        Args:
            key: Musical key (e.g., 'C', 'F#', 'Bb')
            mode: 'major' or 'minor'
            
        Returns:
            Normalized value and metadata
        """
        # Map to circle of fifths position
        fifths_position = self.CIRCLE_OF_FIFTHS.get(key, 0)
        
        # Normalize to 0-1 (12 positions)
        normalized = fifths_position / 11.0
        
        # Adjust for mode (minor keys shifted by 0.5)
        if mode == 'minor':
            normalized = (normalized + 0.5) % 1.0
        
        # Get Camelot code
        camelot_key = key + ('m' if mode == 'minor' else '')
        camelot_code = self.CAMELOT_WHEEL.get(camelot_key, '8B')
        
        metadata = {
            'key': key,
            'mode': mode,
            'fifths_position': fifths_position,
            'normalized': normalized,
            'camelot_code': camelot_code,
            'compatible_keys': self._get_compatible_keys(key, mode)
        }
        
        return normalized, metadata
    
    def calculate_energy_dimension(self, 
                                  rms: float = None,
                                  spectral_energy: float = None,
                                  loudness: float = None) -> Tuple[float, Dict]:
        """
        Dimension 3: Energy
        
        Args:
            rms: RMS energy
            spectral_energy: Spectral energy concentration
            loudness: Perceived loudness
            
        Returns:
            Normalized value and metadata
        """
        # Combine multiple energy indicators
        energy_components = []
        
        if rms is not None:
            energy_components.append(rms)
        if spectral_energy is not None:
            energy_components.append(spectral_energy)
        if loudness is not None:
            # Normalize loudness from LUFS (-70 to 0)
            normalized_loudness = (loudness + 70) / 70
            energy_components.append(normalized_loudness)
        
        if not energy_components:
            energy_components = [0.5]  # Default medium energy
        
        # Weighted average
        energy = np.mean(energy_components)
        
        # Apply psychoacoustic curve
        normalized = self.energy_curve(energy)
        
        metadata = {
            'raw_energy': energy,
            'normalized': normalized,
            'rms': rms,
            'spectral_energy': spectral_energy,
            'loudness': loudness,
            'energy_level': self._classify_energy_level(normalized)
        }
        
        return normalized, metadata
    
    def calculate_danceability_dimension(self,
                                        bpm: float,
                                        beat_strength: float = 0.5,
                                        rhythm_stability: float = 0.5) -> Tuple[float, Dict]:
        """
        Dimension 4: Danceability
        
        Args:
            bpm: Tempo
            beat_strength: Strength of beat
            rhythm_stability: Consistency of rhythm
            
        Returns:
            Normalized value and metadata
        """
        # Ideal dance BPM range is 120-130
        bpm_score = 1.0 - abs(bpm - 125) / 125
        bpm_score = max(0, bpm_score)
        
        # Combine factors
        danceability = (bpm_score * 0.4 + 
                       beat_strength * 0.4 + 
                       rhythm_stability * 0.2)
        
        metadata = {
            'bpm': bpm,
            'bpm_score': bpm_score,
            'beat_strength': beat_strength,
            'rhythm_stability': rhythm_stability,
            'normalized': danceability,
            'dance_classification': self._classify_danceability(danceability)
        }
        
        return danceability, metadata
    
    def calculate_valence_dimension(self,
                                   mode: str = 'major',
                                   brightness: float = 0.5,
                                   harmonic_complexity: float = 0.5) -> Tuple[float, Dict]:
        """
        Dimension 5: Valence (Musical positivity)
        
        Args:
            mode: 'major' or 'minor'
            brightness: Spectral brightness
            harmonic_complexity: Harmonic complexity
            
        Returns:
            Normalized value and metadata
        """
        # Major mode contributes to higher valence
        mode_score = 0.7 if mode == 'major' else 0.3
        
        # Combine factors
        valence = (mode_score * 0.5 + 
                  brightness * 0.3 + 
                  (1.0 - harmonic_complexity) * 0.2)
        
        metadata = {
            'mode': mode,
            'brightness': brightness,
            'harmonic_complexity': harmonic_complexity,
            'normalized': valence,
            'mood': self._classify_mood(valence)
        }
        
        return valence, metadata
    
    def calculate_acousticness_dimension(self,
                                        spectral_flatness: float = 0.5,
                                        zero_crossing_rate: float = 0.5) -> Tuple[float, Dict]:
        """
        Dimension 6: Acousticness
        
        Args:
            spectral_flatness: Measure of tonality
            zero_crossing_rate: High-frequency content indicator
            
        Returns:
            Normalized value and metadata
        """
        # Lower spectral flatness indicates more acoustic
        # Lower ZCR also indicates more acoustic
        acousticness = 1.0 - (spectral_flatness * 0.6 + zero_crossing_rate * 0.4)
        
        metadata = {
            'spectral_flatness': spectral_flatness,
            'zero_crossing_rate': zero_crossing_rate,
            'normalized': acousticness,
            'classification': 'Acoustic' if acousticness > 0.7 else 'Electronic'
        }
        
        return acousticness, metadata
    
    def calculate_instrumentalness_dimension(self,
                                           vocal_presence: float = 0.0,
                                           speech_presence: float = 0.0) -> Tuple[float, Dict]:
        """
        Dimension 7: Instrumentalness
        
        Args:
            vocal_presence: Amount of vocals detected
            speech_presence: Amount of speech detected
            
        Returns:
            Normalized value and metadata
        """
        # Inverse of vocal/speech presence
        instrumentalness = 1.0 - (vocal_presence * 0.7 + speech_presence * 0.3)
        
        metadata = {
            'vocal_presence': vocal_presence,
            'speech_presence': speech_presence,
            'normalized': instrumentalness,
            'classification': self._classify_instrumentalness(instrumentalness)
        }
        
        return instrumentalness, metadata
    
    # ============= Extended Dimensions (8-12) =============
    
    def calculate_rhythmic_complexity_dimension(self,
                                              onset_rate: float = 0.5,
                                              tempo_stability: float = 0.5,
                                              beat_histogram: np.ndarray = None) -> Tuple[float, Dict]:
        """
        Dimension 8: Rhythmic Complexity
        
        Args:
            onset_rate: Rate of note onsets
            tempo_stability: Stability of tempo
            beat_histogram: Distribution of beat strengths
            
        Returns:
            Normalized value and metadata
        """
        complexity_factors = []
        
        # High onset rate = more complex
        complexity_factors.append(onset_rate)
        
        # Low tempo stability = more complex
        complexity_factors.append(1.0 - tempo_stability)
        
        # Beat histogram entropy
        if beat_histogram is not None and len(beat_histogram) > 0:
            beat_entropy = entropy(beat_histogram + 1e-10)
            normalized_entropy = beat_entropy / np.log(len(beat_histogram))
            complexity_factors.append(normalized_entropy)
        
        complexity = np.mean(complexity_factors) if complexity_factors else 0.5
        
        metadata = {
            'onset_rate': onset_rate,
            'tempo_stability': tempo_stability,
            'normalized': complexity,
            'complexity_level': self._classify_complexity(complexity)
        }
        
        return complexity, metadata
    
    def calculate_spectral_centroid_dimension(self,
                                             centroid_hz: float,
                                             sample_rate: int = 44100) -> Tuple[float, Dict]:
        """
        Dimension 9: Spectral Centroid (Brightness)
        
        Args:
            centroid_hz: Spectral centroid in Hz
            sample_rate: Audio sample rate
            
        Returns:
            Normalized value and metadata
        """
        # Normalize to Nyquist frequency
        nyquist = sample_rate / 2
        normalized = centroid_hz / nyquist
        normalized = np.clip(normalized, 0, 1)
        
        metadata = {
            'centroid_hz': centroid_hz,
            'sample_rate': sample_rate,
            'normalized': normalized,
            'brightness': 'Bright' if normalized > 0.6 else 'Dark'
        }
        
        return normalized, metadata
    
    def calculate_zero_crossing_rate_dimension(self,
                                              zcr: float,
                                              max_zcr: float = 0.5) -> Tuple[float, Dict]:
        """
        Dimension 10: Zero Crossing Rate
        
        Args:
            zcr: Zero crossing rate
            max_zcr: Maximum expected ZCR
            
        Returns:
            Normalized value and metadata
        """
        normalized = zcr / max_zcr
        normalized = np.clip(normalized, 0, 1)
        
        metadata = {
            'zcr': zcr,
            'normalized': normalized,
            'percussiveness': 'Percussive' if normalized > 0.7 else 'Tonal'
        }
        
        return normalized, metadata
    
    def calculate_mfcc_dimension(self,
                                mfcc_coefficients: List[float]) -> Tuple[float, Dict]:
        """
        Dimension 11: MFCC (Mel-frequency cepstral coefficients)
        
        Args:
            mfcc_coefficients: List of MFCC coefficients
            
        Returns:
            Normalized value and metadata
        """
        if not mfcc_coefficients:
            mfcc_coefficients = [0]
        
        # Use first coefficient (overall spectral shape)
        mfcc_1 = mfcc_coefficients[0]
        
        # Normalize (MFCCs typically range from -100 to 100)
        normalized = (mfcc_1 + 100) / 200
        normalized = np.clip(normalized, 0, 1)
        
        # Calculate spectral shape descriptor
        if len(mfcc_coefficients) > 1:
            spectral_shape = np.mean(mfcc_coefficients[1:4])  # Use coefficients 2-4
        else:
            spectral_shape = 0
        
        metadata = {
            'mfcc_1': mfcc_1,
            'total_coefficients': len(mfcc_coefficients),
            'normalized': normalized,
            'spectral_shape': spectral_shape
        }
        
        return normalized, metadata
    
    def calculate_spectral_rolloff_dimension(self,
                                            rolloff_hz: float,
                                            sample_rate: int = 44100) -> Tuple[float, Dict]:
        """
        Dimension 12: Spectral Rolloff
        
        Args:
            rolloff_hz: Frequency below which 85% of energy is contained
            sample_rate: Audio sample rate
            
        Returns:
            Normalized value and metadata
        """
        # Normalize to Nyquist frequency
        nyquist = sample_rate / 2
        normalized = rolloff_hz / nyquist
        normalized = np.clip(normalized, 0, 1)
        
        metadata = {
            'rolloff_hz': rolloff_hz,
            'sample_rate': sample_rate,
            'normalized': normalized,
            'frequency_concentration': 'High' if normalized > 0.7 else 'Low'
        }
        
        return normalized, metadata
    
    # ============= Helper Methods =============
    
    def _get_compatible_keys(self, key: str, mode: str) -> List[str]:
        """Get harmonically compatible keys"""
        compatible = []
        
        # Same key, different mode
        compatible.append(f"{key} {'minor' if mode == 'major' else 'major'}")
        
        # Circle of fifths neighbors
        fifths_pos = self.CIRCLE_OF_FIFTHS.get(key, 0)
        
        # Previous and next in circle
        prev_pos = (fifths_pos - 1) % 12
        next_pos = (fifths_pos + 1) % 12
        
        for k, pos in self.CIRCLE_OF_FIFTHS.items():
            if pos in [prev_pos, next_pos]:
                compatible.append(f"{k} {mode}")
        
        return compatible[:4]  # Return top 4 compatible keys
    
    def _classify_energy_level(self, energy: float) -> str:
        """Classify energy level"""
        if energy < 0.2:
            return 'Very Low'
        elif energy < 0.4:
            return 'Low'
        elif energy < 0.6:
            return 'Medium'
        elif energy < 0.8:
            return 'High'
        else:
            return 'Very High'
    
    def _classify_danceability(self, danceability: float) -> str:
        """Classify danceability"""
        if danceability < 0.3:
            return 'Not Danceable'
        elif danceability < 0.5:
            return 'Slightly Danceable'
        elif danceability < 0.7:
            return 'Danceable'
        else:
            return 'Very Danceable'
    
    def _classify_mood(self, valence: float) -> str:
        """Classify mood based on valence"""
        if valence < 0.2:
            return 'Very Dark'
        elif valence < 0.4:
            return 'Dark'
        elif valence < 0.6:
            return 'Neutral'
        elif valence < 0.8:
            return 'Bright'
        else:
            return 'Very Bright'
    
    def _classify_instrumentalness(self, instrumentalness: float) -> str:
        """Classify instrumentalness"""
        if instrumentalness < 0.3:
            return 'Vocal'
        elif instrumentalness < 0.7:
            return 'Mixed'
        else:
            return 'Instrumental'
    
    def _classify_complexity(self, complexity: float) -> str:
        """Classify rhythmic complexity"""
        if complexity < 0.3:
            return 'Simple'
        elif complexity < 0.7:
            return 'Moderate'
        else:
            return 'Complex'