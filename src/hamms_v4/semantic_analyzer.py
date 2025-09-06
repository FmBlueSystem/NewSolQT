"""
HAMMS V4 Semantic Analyzer - Dimensions 13-15
Handles semantic analysis for the three new dimensions in HAMMS V4.
"""

import numpy as np
from typing import Dict, Optional, List, Tuple
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)


class SemanticAnalyzer:
    """
    Analyzes semantic dimensions for HAMMS V4 extension.
    
    Dimensions:
    - 13: Lyrical Sentiment (-1.0 to 1.0)
    - 14: Structural Complexity (0.0 to 1.0)
    - 15: Cultural Context (0.0 to 1.0)
    """
    
    def __init__(self):
        """Initialize the semantic analyzer with default configurations."""
        self.dimension_ranges = {
            13: (-1.0, 1.0),  # Lyrical Sentiment
            14: (0.0, 1.0),   # Structural Complexity
            15: (0.0, 1.0)    # Cultural Context
        }
        
        self.dimension_names = {
            13: 'lyrical_sentiment',
            14: 'structural_complexity',
            15: 'cultural_context'
        }
        
        # Cache for analyzed results
        self._cache = {}
        self._max_cache_size = 1000
    
    def analyze(self, track_data: Dict) -> Dict[int, float]:
        """
        Analyze semantic dimensions for a track.
        
        Args:
            track_data: Dictionary containing track metadata and features
            
        Returns:
            Dictionary mapping dimension numbers (13-15) to their values
        """
        try:
            # Check cache first
            track_id = self._get_track_id(track_data)
            if track_id in self._cache:
                return self._cache[track_id]
            
            results = {}
            
            # Dimension 13: Lyrical Sentiment
            results[13] = self._analyze_lyrical_sentiment(track_data)
            
            # Dimension 14: Structural Complexity
            results[14] = self._analyze_structural_complexity(track_data)
            
            # Dimension 15: Cultural Context
            results[15] = self._analyze_cultural_context(track_data)
            
            # Validate ranges
            for dim, value in results.items():
                min_val, max_val = self.dimension_ranges[dim]
                if not min_val <= value <= max_val:
                    logger.warning(f"Dimension {dim} value {value} out of range [{min_val}, {max_val}]")
                    results[dim] = np.clip(value, min_val, max_val)
            
            # Cache results
            if len(self._cache) < self._max_cache_size:
                self._cache[track_id] = results
            
            return results
            
        except Exception as e:
            logger.error(f"Error in semantic analysis: {e}")
            # Return neutral values on error
            return {
                13: 0.0,   # Neutral sentiment
                14: 0.5,   # Medium complexity
                15: 0.5    # Balanced cultural context
            }
    
    def _get_track_id(self, track_data: Dict) -> str:
        """Generate unique track identifier for caching."""
        # Use file path if available, otherwise combine artist and title
        if 'file_path' in track_data:
            return track_data['file_path']
        elif 'artist' in track_data and 'title' in track_data:
            return f"{track_data['artist']}_{track_data['title']}"
        else:
            return str(hash(json.dumps(track_data, sort_keys=True)))
    
    def _analyze_lyrical_sentiment(self, track_data: Dict) -> float:
        """
        Analyze lyrical sentiment (Dimension 13).
        
        Returns value from -1.0 (negative) to 1.0 (positive).
        """
        # Check for direct sentiment data
        if 'lyrical_sentiment' in track_data:
            return float(track_data['lyrical_sentiment'])
        
        # Analyze based on available metadata
        sentiment = 0.0
        
        # Use valence as a proxy if available
        if 'valence' in track_data:
            # Valence is 0-1, convert to -1 to 1
            sentiment = (track_data['valence'] * 2) - 1
        
        # Adjust based on genre characteristics
        if 'genre' in track_data:
            genre = track_data['genre'].lower()
            genre_sentiments = {
                'happy hardcore': 0.8,
                'uplifting trance': 0.7,
                'dark ambient': -0.6,
                'doom metal': -0.7,
                'blues': -0.3,
                'gospel': 0.6,
                'party': 0.7,
                'melancholic': -0.5
            }
            
            for key, adjustment in genre_sentiments.items():
                if key in genre:
                    sentiment = (sentiment + adjustment) / 2
                    break
        
        # Adjust based on mode (major/minor)
        if 'mode' in track_data:
            if track_data['mode'] == 1:  # Major
                sentiment += 0.2
            else:  # Minor
                sentiment -= 0.2
        
        # Normalize to range
        return np.clip(sentiment, -1.0, 1.0)
    
    def _analyze_structural_complexity(self, track_data: Dict) -> float:
        """
        Analyze structural complexity (Dimension 14).
        
        Returns value from 0.0 (simple) to 1.0 (complex).
        """
        # Check for direct complexity data
        if 'structural_complexity' in track_data:
            return float(track_data['structural_complexity'])
        
        complexity = 0.5  # Start with medium complexity
        
        # Factor 1: Time signature complexity
        if 'time_signature' in track_data:
            ts = track_data['time_signature']
            if ts == 4:  # Standard 4/4
                complexity -= 0.1
            elif ts in [3, 6]:  # Waltz time
                complexity += 0.1
            elif ts in [5, 7, 9, 11]:  # Complex signatures
                complexity += 0.3
        
        # Factor 2: Tempo variations
        if 'tempo_stability' in track_data:
            # Lower stability = higher complexity
            stability = track_data['tempo_stability']
            complexity += (1.0 - stability) * 0.2
        
        # Factor 3: Harmonic complexity
        if 'harmonic_complexity' in track_data:
            complexity = (complexity + track_data['harmonic_complexity']) / 2
        
        # Factor 4: Section count (if available)
        if 'sections' in track_data:
            section_count = len(track_data['sections'])
            if section_count > 8:
                complexity += 0.2
            elif section_count < 4:
                complexity -= 0.2
        
        # Factor 5: Duration (longer tracks tend to be more complex)
        if 'duration' in track_data:
            duration_minutes = track_data['duration'] / 60
            if duration_minutes > 6:
                complexity += 0.15
            elif duration_minutes < 3:
                complexity -= 0.15
        
        # Factor 6: Genre-based adjustments
        if 'genre' in track_data:
            genre = track_data['genre'].lower()
            genre_complexity = {
                'progressive': 0.8,
                'jazz': 0.75,
                'classical': 0.85,
                'minimal': 0.3,
                'ambient': 0.4,
                'pop': 0.35,
                'punk': 0.25,
                'experimental': 0.9
            }
            
            for key, base_complexity in genre_complexity.items():
                if key in genre:
                    complexity = (complexity + base_complexity) / 2
                    break
        
        return np.clip(complexity, 0.0, 1.0)
    
    def _analyze_cultural_context(self, track_data: Dict) -> float:
        """
        Analyze cultural context (Dimension 15).
        
        Returns value from 0.0 (traditional) to 1.0 (experimental).
        """
        # Check for direct cultural context data
        if 'cultural_context' in track_data:
            return float(track_data['cultural_context'])
        
        context = 0.5  # Start neutral
        
        # Factor 1: Year of release (newer tends to be more experimental)
        if 'year' in track_data:
            year = track_data['year']
            if year > 2020:
                context += 0.15
            elif year > 2010:
                context += 0.05
            elif year < 1980:
                context -= 0.2
            elif year < 2000:
                context -= 0.1
        
        # Factor 2: Genre indicators
        if 'genre' in track_data:
            genre = track_data['genre'].lower()
            
            # Traditional genres
            traditional_genres = [
                'classical', 'folk', 'country', 'blues', 
                'gospel', 'traditional', 'roots', 'oldies'
            ]
            
            # Experimental genres
            experimental_genres = [
                'experimental', 'avant-garde', 'noise', 'glitch',
                'idm', 'future', 'vaporwave', 'hyperpop',
                'deconstructed', 'post-'
            ]
            
            for trad in traditional_genres:
                if trad in genre:
                    context -= 0.3
                    break
            
            for exp in experimental_genres:
                if exp in genre:
                    context += 0.3
                    break
        
        # Factor 3: Production style indicators
        if 'acousticness' in track_data:
            # High acousticness suggests more traditional
            context -= track_data['acousticness'] * 0.2
        
        if 'instrumentalness' in track_data:
            # Instrumental can be either, slight lean to experimental
            context += track_data['instrumentalness'] * 0.1
        
        # Factor 4: Energy and danceability correlation
        if 'energy' in track_data and 'danceability' in track_data:
            # Unusual combinations suggest experimental
            energy = track_data['energy']
            dance = track_data['danceability']
            
            # High energy but low danceability or vice versa
            divergence = abs(energy - dance)
            if divergence > 0.5:
                context += divergence * 0.2
        
        # Factor 5: Key characteristics
        if 'key' in track_data and 'mode' in track_data:
            key = track_data['key']
            mode = track_data['mode']
            
            # Uncommon keys suggest experimental
            common_keys = [0, 2, 5, 7, 9]  # C, D, F, G, A
            if key not in common_keys:
                context += 0.1
        
        return np.clip(context, 0.0, 1.0)
    
    def get_dimension_names(self) -> Dict[int, str]:
        """Return mapping of dimension numbers to names."""
        return self.dimension_names.copy()
    
    def get_dimension_ranges(self) -> Dict[int, Tuple[float, float]]:
        """Return valid ranges for each dimension."""
        return self.dimension_ranges.copy()
    
    def validate_dimensions(self, dimensions: Dict[int, float]) -> Tuple[bool, List[str]]:
        """
        Validate semantic dimension values.
        
        Args:
            dimensions: Dictionary mapping dimension numbers to values
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        for dim_num in [13, 14, 15]:
            if dim_num not in dimensions:
                errors.append(f"Missing dimension {dim_num} ({self.dimension_names[dim_num]})")
                continue
            
            value = dimensions[dim_num]
            min_val, max_val = self.dimension_ranges[dim_num]
            
            if not isinstance(value, (int, float)):
                errors.append(f"Dimension {dim_num} must be numeric, got {type(value)}")
            elif not min_val <= value <= max_val:
                errors.append(f"Dimension {dim_num} value {value} out of range [{min_val}, {max_val}]")
        
        return len(errors) == 0, errors