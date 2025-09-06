"""
HAMMS V4 Weight Manager - Adaptive Weight System
Manages dynamic dimension weights for context-aware similarity calculations.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple
import json
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class WeightManager:
    """
    Manages adaptive weights for HAMMS V4 15-dimensional system.
    
    Provides context-aware weight adjustments based on:
    - Use case (mixing, discovery, analysis)
    - Genre context
    - User preferences
    - Historical performance
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize weight manager with default or custom configuration.
        
        Args:
            config_path: Optional path to weight configuration file
        """
        # Default dimension groupings
        self.dimension_groups = {
            'harmonic': [1, 2, 3, 4],      # BPM, Key, Energy, Danceability
            'timbral': [5, 6, 7, 8, 9],    # Valence, Acousticness, Instrumentalness, Rhythmic, Spectral
            'rhythmic': [10, 11, 12],      # Tempo Stability, Harmonic Complexity, Dynamic Range
            'semantic': [13, 14, 15]       # Sentiment, Structural Complexity, Cultural Context
        }
        
        # Base weights for all 15 dimensions
        self.base_weights = {
            1: 1.3,   # BPM
            2: 1.4,   # Key
            3: 1.2,   # Energy
            4: 0.9,   # Danceability
            5: 0.8,   # Valence
            6: 0.6,   # Acousticness
            7: 0.5,   # Instrumentalness
            8: 1.1,   # Rhythmic Pattern
            9: 0.7,   # Spectral Centroid
            10: 0.9,  # Tempo Stability
            11: 0.8,  # Harmonic Complexity
            12: 0.6,  # Dynamic Range
            13: 0.7,  # Lyrical Sentiment (new)
            14: 0.8,  # Structural Complexity (new)
            15: 0.6   # Cultural Context (new)
        }
        
        # Context-specific weight profiles
        self.weight_profiles = {
            'mixing': {
                'harmonic': 1.5,   # Critical for mixing
                'timbral': 1.0,
                'rhythmic': 1.3,   # Important for beat matching
                'semantic': 0.6    # Less critical for mixing
            },
            'discovery': {
                'harmonic': 0.9,
                'timbral': 1.1,
                'rhythmic': 0.8,
                'semantic': 1.4    # More important for discovery
            },
            'analysis': {
                'harmonic': 1.0,
                'timbral': 1.0,
                'rhythmic': 1.0,
                'semantic': 1.0    # Balanced for analysis
            },
            'mood_matching': {
                'harmonic': 0.8,
                'timbral': 1.2,
                'rhythmic': 0.7,
                'semantic': 1.5    # Sentiment and cultural context crucial
            }
        }
        
        # Genre-specific adjustments
        self.genre_adjustments = {
            'electronic': {
                1: 1.5,   # BPM very important
                2: 1.3,   # Key important
                8: 1.4,   # Rhythmic pattern crucial
                13: 0.5   # Sentiment less important
            },
            'classical': {
                11: 1.8,  # Harmonic complexity very important
                14: 1.6,  # Structural complexity crucial
                15: 1.4,  # Cultural context important
                4: 0.3    # Danceability not relevant
            },
            'jazz': {
                11: 1.7,  # Harmonic complexity
                14: 1.5,  # Structural complexity
                8: 1.3,   # Rhythmic pattern
                1: 0.7    # BPM less rigid
            },
            'pop': {
                4: 1.4,   # Danceability important
                5: 1.3,   # Valence important
                13: 1.2,  # Sentiment matters
                11: 0.6   # Harmonic complexity less important
            },
            'ambient': {
                9: 1.5,   # Spectral centroid important
                15: 1.3,  # Cultural context
                12: 1.4,  # Dynamic range
                1: 0.4    # BPM less important
            }
        }
        
        # Load custom configuration if provided
        if config_path and config_path.exists():
            self._load_config(config_path)
        
        # Cache for computed weights
        self._weight_cache = {}
        self._max_cache_size = 100
    
    def get_weights(self, context: str = 'analysis', 
                   genre: Optional[str] = None,
                   custom_weights: Optional[Dict[int, float]] = None) -> np.ndarray:
        """
        Get adaptive weights for given context.
        
        Args:
            context: Use case context ('mixing', 'discovery', 'analysis', 'mood_matching')
            genre: Optional genre for genre-specific adjustments
            custom_weights: Optional custom weight overrides
            
        Returns:
            15-dimensional weight array
        """
        # Check cache
        cache_key = f"{context}_{genre}_{str(custom_weights)}"
        if cache_key in self._weight_cache:
            return self._weight_cache[cache_key].copy()
        
        # Start with base weights
        weights = self.base_weights.copy()
        
        # Apply context profile
        if context in self.weight_profiles:
            profile = self.weight_profiles[context]
            for group_name, dimensions in self.dimension_groups.items():
                if group_name in profile:
                    multiplier = profile[group_name]
                    for dim in dimensions:
                        weights[dim] *= multiplier
        
        # Apply genre adjustments
        if genre:
            genre_lower = genre.lower()
            for genre_key, adjustments in self.genre_adjustments.items():
                if genre_key in genre_lower:
                    for dim, multiplier in adjustments.items():
                        weights[dim] *= multiplier
                    break
        
        # Apply custom weights
        if custom_weights:
            weights.update(custom_weights)
        
        # Normalize weights (sum to 15 for consistency)
        weight_array = np.array([weights[i] for i in range(1, 16)])
        weight_array = weight_array * 15.0 / weight_array.sum()
        
        # Cache result
        if len(self._weight_cache) < self._max_cache_size:
            self._weight_cache[cache_key] = weight_array.copy()
        
        return weight_array
    
    def get_group_weights(self, group: str, normalize: bool = True) -> Dict[int, float]:
        """
        Get weights for a specific dimension group.
        
        Args:
            group: Group name ('harmonic', 'timbral', 'rhythmic', 'semantic')
            normalize: Whether to normalize weights to sum to 1.0
            
        Returns:
            Dictionary mapping dimension numbers to weights
        """
        if group not in self.dimension_groups:
            raise ValueError(f"Unknown dimension group: {group}")
        
        dimensions = self.dimension_groups[group]
        group_weights = {dim: self.base_weights[dim] for dim in dimensions}
        
        if normalize:
            total = sum(group_weights.values())
            group_weights = {dim: w/total for dim, w in group_weights.items()}
        
        return group_weights
    
    def calculate_weighted_distance(self, vector1: np.ndarray, vector2: np.ndarray,
                                   weights: Optional[np.ndarray] = None,
                                   context: str = 'analysis') -> float:
        """
        Calculate weighted Euclidean distance between two vectors.
        
        Args:
            vector1: First 15D vector
            vector2: Second 15D vector
            weights: Optional weight array (uses context weights if None)
            context: Context for weight selection if weights not provided
            
        Returns:
            Weighted distance value
        """
        if weights is None:
            weights = self.get_weights(context)
        
        # Ensure vectors are 15D
        if len(vector1) < 15 or len(vector2) < 15:
            # Pad with neutral values for backward compatibility
            vector1 = self._ensure_15d(vector1)
            vector2 = self._ensure_15d(vector2)
        
        # Calculate weighted difference
        diff = vector1 - vector2
        weighted_diff = diff * np.sqrt(weights)
        
        return np.linalg.norm(weighted_diff)
    
    def calculate_similarity(self, vector1: np.ndarray, vector2: np.ndarray,
                           weights: Optional[np.ndarray] = None,
                           context: str = 'analysis') -> float:
        """
        Calculate similarity score between two vectors.
        
        Args:
            vector1: First 15D vector
            vector2: Second 15D vector
            weights: Optional weight array
            context: Context for weight selection
            
        Returns:
            Similarity score from 0.0 to 1.0
        """
        distance = self.calculate_weighted_distance(vector1, vector2, weights, context)
        
        # Maximum possible distance (all dimensions differ by 1.0)
        max_distance = np.sqrt(np.sum(weights if weights is not None 
                                     else self.get_weights(context)))
        
        # Convert distance to similarity
        similarity = 1.0 - (distance / max_distance)
        return np.clip(similarity, 0.0, 1.0)
    
    def _ensure_15d(self, vector: np.ndarray) -> np.ndarray:
        """
        Ensure vector is 15-dimensional for backward compatibility.
        
        Args:
            vector: Input vector (may be 12D from HAMMS v3)
            
        Returns:
            15D vector with neutral values for missing dimensions
        """
        if len(vector) >= 15:
            return vector[:15]
        
        # Pad with neutral values for new dimensions
        padded = np.zeros(15)
        padded[:len(vector)] = vector
        
        # Set neutral values for semantic dimensions
        if len(vector) < 13:
            padded[12] = 0.0   # Neutral sentiment
        if len(vector) < 14:
            padded[13] = 0.5   # Medium complexity
        if len(vector) < 15:
            padded[14] = 0.5   # Balanced cultural context
        
        return padded
    
    def optimize_weights(self, feedback_data: List[Dict],
                        current_weights: Optional[np.ndarray] = None,
                        learning_rate: float = 0.1) -> np.ndarray:
        """
        Optimize weights based on user feedback.
        
        Args:
            feedback_data: List of feedback entries with 'vectors' and 'rating'
            current_weights: Starting weights (uses base if None)
            learning_rate: Learning rate for optimization
            
        Returns:
            Optimized weight array
        """
        if current_weights is None:
            current_weights = self.get_weights()
        
        optimized = current_weights.copy()
        
        for feedback in feedback_data:
            if 'vectors' not in feedback or 'rating' not in feedback:
                continue
            
            v1, v2 = feedback['vectors']
            rating = feedback['rating']  # 0-1, higher is better match
            
            # Calculate current similarity
            current_sim = self.calculate_similarity(v1, v2, optimized)
            
            # Error between expected and actual
            error = rating - current_sim
            
            # Gradient descent update
            diff = np.abs(v1 - v2)
            gradient = diff * error
            
            # Update weights
            optimized += learning_rate * gradient
            
            # Keep weights positive
            optimized = np.maximum(optimized, 0.1)
        
        # Normalize
        optimized = optimized * 15.0 / optimized.sum()
        
        return optimized
    
    def save_weights(self, weights: np.ndarray, filepath: Path,
                    metadata: Optional[Dict] = None):
        """
        Save weight configuration to file.
        
        Args:
            weights: Weight array to save
            filepath: Path to save file
            metadata: Optional metadata to include
        """
        config = {
            'weights': weights.tolist(),
            'dimension_mapping': {
                1: 'bpm',
                2: 'key',
                3: 'energy',
                4: 'danceability',
                5: 'valence',
                6: 'acousticness',
                7: 'instrumentalness',
                8: 'rhythmic_pattern',
                9: 'spectral_centroid',
                10: 'tempo_stability',
                11: 'harmonic_complexity',
                12: 'dynamic_range',
                13: 'lyrical_sentiment',
                14: 'structural_complexity',
                15: 'cultural_context'
            },
            'metadata': metadata or {}
        }
        
        with open(filepath, 'w') as f:
            json.dump(config, f, indent=2)
    
    def _load_config(self, filepath: Path):
        """Load weight configuration from file."""
        try:
            with open(filepath, 'r') as f:
                config = json.load(f)
            
            if 'weights' in config:
                weights = config['weights']
                if len(weights) == 15:
                    self.base_weights = {i+1: w for i, w in enumerate(weights)}
            
            if 'profiles' in config:
                self.weight_profiles.update(config['profiles'])
            
            if 'genre_adjustments' in config:
                self.genre_adjustments.update(config['genre_adjustments'])
                
        except Exception as e:
            logger.error(f"Error loading weight configuration: {e}")
    
    def get_dimension_importance(self, context: str = 'analysis') -> List[Tuple[int, str, float]]:
        """
        Get ranked list of dimension importance for given context.
        
        Args:
            context: Use case context
            
        Returns:
            List of (dimension_number, dimension_name, weight) tuples, sorted by weight
        """
        weights = self.get_weights(context)
        
        dimension_names = {
            1: 'BPM',
            2: 'Key',
            3: 'Energy',
            4: 'Danceability',
            5: 'Valence',
            6: 'Acousticness',
            7: 'Instrumentalness',
            8: 'Rhythmic Pattern',
            9: 'Spectral Centroid',
            10: 'Tempo Stability',
            11: 'Harmonic Complexity',
            12: 'Dynamic Range',
            13: 'Lyrical Sentiment',
            14: 'Structural Complexity',
            15: 'Cultural Context'
        }
        
        importance = [(i+1, dimension_names[i+1], weights[i]) 
                     for i in range(15)]
        
        return sorted(importance, key=lambda x: x[2], reverse=True)