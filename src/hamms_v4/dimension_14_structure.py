"""
HAMMS V4 - Dimension 14: Structural Complexity Analysis
Analyzes the structural complexity of musical compositions.
Range: 0.0 (simple) to 1.0 (complex)
"""

import numpy as np
from typing import Dict, Optional, List, Tuple
import logging

logger = logging.getLogger(__name__)


class StructuralComplexityAnalyzer:
    """
    Analyzes structural complexity for HAMMS Dimension 14.
    
    This dimension captures the compositional complexity through:
    - Section variations and transitions
    - Time signature complexity
    - Harmonic progression sophistication
    - Rhythmic pattern diversity
    - Dynamic range and variation
    """
    
    def __init__(self):
        """Initialize complexity analyzer with scoring weights."""
        # Complexity weights for different aspects
        self.aspect_weights = {
            'time_signature': 0.15,
            'section_count': 0.20,
            'harmonic_progression': 0.25,
            'rhythmic_diversity': 0.15,
            'dynamic_range': 0.10,
            'tempo_variation': 0.15
        }
        
        # Time signature complexity scores
        self.time_signature_complexity = {
            4: 0.0,    # 4/4 - most common, simplest
            2: 0.1,    # 2/4
            3: 0.3,    # 3/4 - waltz time
            6: 0.2,    # 6/8
            5: 0.6,    # 5/4 - complex
            7: 0.7,    # 7/8 - very complex
            9: 0.75,   # 9/8
            11: 0.85,  # 11/8
            13: 0.9    # 13/8 - extremely complex
        }
        
        # Genre complexity baselines
        self.genre_complexity = {
            'progressive': 0.85,
            'jazz': 0.80,
            'fusion': 0.75,
            'classical': 0.85,
            'orchestral': 0.90,
            'experimental': 0.85,
            'math rock': 0.90,
            'bebop': 0.85,
            'avant-garde': 0.90,
            'minimal': 0.20,
            'techno': 0.30,
            'house': 0.35,
            'pop': 0.25,
            'punk': 0.15,
            'trap': 0.25,
            'ambient': 0.40,
            'drone': 0.30
        }
    
    def analyze(self, track_data: Dict) -> float:
        """
        Analyze structural complexity from track data.
        
        Args:
            track_data: Dictionary containing track metadata
            
        Returns:
            Complexity value from 0.0 to 1.0
        """
        try:
            complexity_scores = {}
            
            # 1. Time signature complexity
            if 'time_signature' in track_data:
                complexity_scores['time_signature'] = self._analyze_time_signature(
                    track_data['time_signature']
                )
            
            # 2. Section complexity
            section_score = self._analyze_sections(track_data)
            if section_score is not None:
                complexity_scores['section_count'] = section_score
            
            # 3. Harmonic complexity
            harmonic_score = self._analyze_harmonic_complexity(track_data)
            if harmonic_score is not None:
                complexity_scores['harmonic_progression'] = harmonic_score
            
            # 4. Rhythmic diversity
            rhythmic_score = self._analyze_rhythmic_diversity(track_data)
            if rhythmic_score is not None:
                complexity_scores['rhythmic_diversity'] = rhythmic_score
            
            # 5. Dynamic range
            dynamic_score = self._analyze_dynamic_range(track_data)
            if dynamic_score is not None:
                complexity_scores['dynamic_range'] = dynamic_score
            
            # 6. Tempo variation
            tempo_score = self._analyze_tempo_variation(track_data)
            if tempo_score is not None:
                complexity_scores['tempo_variation'] = tempo_score
            
            # Calculate weighted average
            if complexity_scores:
                total_complexity = 0.0
                total_weight = 0.0
                
                for aspect, score in complexity_scores.items():
                    if aspect in self.aspect_weights:
                        weight = self.aspect_weights[aspect]
                        total_complexity += score * weight
                        total_weight += weight
                
                if total_weight > 0:
                    final_complexity = total_complexity / total_weight
                else:
                    final_complexity = self._get_baseline_complexity(track_data)
            else:
                final_complexity = self._get_baseline_complexity(track_data)
            
            return np.clip(final_complexity, 0.0, 1.0)
            
        except Exception as e:
            logger.error(f"Error analyzing structural complexity: {e}")
            return 0.5  # Medium complexity on error
    
    def _analyze_time_signature(self, time_signature: int) -> float:
        """Analyze complexity based on time signature."""
        if time_signature in self.time_signature_complexity:
            return self.time_signature_complexity[time_signature]
        elif time_signature > 13:
            return 0.95  # Very complex for unusual signatures
        else:
            return 0.5  # Unknown signature, assume moderate
    
    def _analyze_sections(self, track_data: Dict) -> Optional[float]:
        """Analyze complexity based on song sections."""
        # Check for explicit section data
        if 'sections' in track_data:
            section_count = len(track_data['sections'])
            
            # Map section count to complexity
            if section_count <= 3:
                return 0.1  # Very simple structure
            elif section_count <= 5:
                return 0.3  # Standard pop structure
            elif section_count <= 8:
                return 0.5  # Moderate complexity
            elif section_count <= 12:
                return 0.7  # Complex structure
            else:
                return 0.9  # Very complex structure
        
        # Estimate from duration
        if 'duration' in track_data:
            duration_minutes = track_data['duration'] / 60
            
            if duration_minutes < 2:
                return 0.1  # Too short for complexity
            elif duration_minutes < 3.5:
                return 0.3  # Standard song length
            elif duration_minutes < 5:
                return 0.5  # Extended composition
            elif duration_minutes < 8:
                return 0.7  # Long-form composition
            else:
                return 0.85  # Epic/suite length
        
        return None
    
    def _analyze_harmonic_complexity(self, track_data: Dict) -> Optional[float]:
        """Analyze harmonic complexity."""
        complexity_factors = []
        
        # Direct harmonic complexity if available
        if 'harmonic_complexity' in track_data:
            complexity_factors.append(track_data['harmonic_complexity'])
        
        # Key and mode analysis
        if 'key' in track_data and 'mode' in track_data:
            # Common keys are simpler
            common_keys = ['C', 'G', 'D', 'A', 'F', 'Am', 'Em', 'Dm']
            key = track_data['key']
            
            if key in common_keys:
                complexity_factors.append(0.2)
            else:
                complexity_factors.append(0.6)
        
        # Chord progression complexity (if available)
        if 'chord_changes' in track_data:
            changes_per_minute = track_data['chord_changes']
            if changes_per_minute < 4:
                complexity_factors.append(0.1)
            elif changes_per_minute < 8:
                complexity_factors.append(0.3)
            elif changes_per_minute < 16:
                complexity_factors.append(0.6)
            else:
                complexity_factors.append(0.9)
        
        if complexity_factors:
            return np.mean(complexity_factors)
        return None
    
    def _analyze_rhythmic_diversity(self, track_data: Dict) -> Optional[float]:
        """Analyze rhythmic pattern diversity."""
        diversity_score = 0.5  # Start neutral
        
        # Analyze from available rhythm data
        if 'rhythmic_pattern' in track_data:
            # Assuming rhythmic_pattern is 0-1 normalized
            diversity_score = track_data['rhythmic_pattern']
        
        # Adjust based on genre
        if 'genre' in track_data:
            genre = track_data['genre'].lower()
            
            # Genres with complex rhythms
            complex_rhythm_genres = ['jazz', 'funk', 'afrobeat', 'latin', 
                                    'breakbeat', 'drum and bass', 'idm']
            simple_rhythm_genres = ['minimal', 'ambient', 'drone', 'techno']
            
            for complex_g in complex_rhythm_genres:
                if complex_g in genre:
                    diversity_score = max(diversity_score, 0.7)
                    break
            
            for simple_g in simple_rhythm_genres:
                if simple_g in genre:
                    diversity_score = min(diversity_score, 0.3)
                    break
        
        # Tempo stability as inverse indicator
        if 'tempo_stability' in track_data:
            # Less stable tempo = more complex rhythm
            stability = track_data['tempo_stability']
            diversity_score = (diversity_score + (1.0 - stability)) / 2
        
        return diversity_score
    
    def _analyze_dynamic_range(self, track_data: Dict) -> Optional[float]:
        """Analyze dynamic range and variation."""
        if 'dynamic_range' in track_data:
            # Direct dynamic range value
            dr = track_data['dynamic_range']
            
            # Map to complexity (higher range = more complex)
            if dr < 3:
                return 0.1  # Very compressed
            elif dr < 6:
                return 0.3  # Moderately compressed
            elif dr < 10:
                return 0.5  # Good dynamic range
            elif dr < 14:
                return 0.7  # High dynamic range
            else:
                return 0.9  # Exceptional range
        
        # Estimate from loudness variation
        if 'loudness' in track_data and 'peak_loudness' in track_data:
            loudness_diff = abs(track_data['peak_loudness'] - track_data['loudness'])
            return min(1.0, loudness_diff / 20)  # Normalize to 0-1
        
        return None
    
    def _analyze_tempo_variation(self, track_data: Dict) -> Optional[float]:
        """Analyze tempo variation and changes."""
        if 'tempo_stability' in track_data:
            # Inverse relationship: less stable = more complex
            stability = track_data['tempo_stability']
            return 1.0 - stability
        
        if 'tempo_changes' in track_data:
            changes = track_data['tempo_changes']
            if changes == 0:
                return 0.0
            elif changes <= 2:
                return 0.3
            elif changes <= 5:
                return 0.6
            else:
                return 0.9
        
        return None
    
    def _get_baseline_complexity(self, track_data: Dict) -> float:
        """Get baseline complexity from genre or other indicators."""
        complexity = 0.5  # Default medium
        
        # Genre-based estimation
        if 'genre' in track_data:
            genre = track_data['genre'].lower()
            
            for genre_key, base_complexity in self.genre_complexity.items():
                if genre_key in genre:
                    complexity = base_complexity
                    break
        
        # Adjust based on general indicators
        if 'instrumentalness' in track_data:
            # Instrumental tracks tend to be more complex
            inst = track_data['instrumentalness']
            if inst > 0.8:
                complexity = min(1.0, complexity * 1.2)
        
        if 'speechiness' in track_data:
            # High speechiness usually means simpler structure
            speech = track_data['speechiness']
            if speech > 0.5:
                complexity = max(0.0, complexity * 0.7)
        
        return complexity
    
    def get_complexity_description(self, value: float) -> str:
        """
        Get human-readable description of complexity value.
        
        Args:
            value: Complexity value from 0.0 to 1.0
            
        Returns:
            Description string
        """
        if value >= 0.8:
            return "Very Complex"
        elif value >= 0.6:
            return "Complex"
        elif value >= 0.4:
            return "Moderate"
        elif value >= 0.2:
            return "Simple"
        else:
            return "Very Simple"
    
    def calculate_complexity_compatibility(self, complexity1: float, complexity2: float,
                                          tolerance: float = 0.3) -> float:
        """
        Calculate compatibility between two complexity values.
        
        Args:
            complexity1: First track complexity
            complexity2: Second track complexity
            tolerance: Maximum acceptable difference (default 0.3)
            
        Returns:
            Compatibility score from 0.0 to 1.0
        """
        difference = abs(complexity1 - complexity2)
        
        if difference <= tolerance:
            # Within tolerance, high compatibility
            compatibility = 1.0 - (difference / tolerance) * 0.3
        else:
            # Outside tolerance, compatibility drops faster
            compatibility = max(0.0, 0.7 - (difference - tolerance) * 2)
        
        return compatibility