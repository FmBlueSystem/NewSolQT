#!/usr/bin/env python3
"""
Test suite for HAMMS V4 15-dimensional extension.
Tests backward compatibility and new semantic dimensions.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
import numpy as np
from src.hamms_v4.semantic_analyzer import SemanticAnalyzer
from src.hamms_v4.weight_manager import WeightManager
from src.hamms_v4.dimension_13_sentiment import LyricalSentimentAnalyzer
from src.hamms_v4.dimension_14_structure import StructuralComplexityAnalyzer
from src.hamms_v4.dimension_15_cultural import CulturalContextAnalyzer


class TestHAMMSV4Extension:
    """Test cases for HAMMS V4 15D extension."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.semantic_analyzer = SemanticAnalyzer()
        self.weight_manager = WeightManager()
        self.sentiment_analyzer = LyricalSentimentAnalyzer()
        self.structure_analyzer = StructuralComplexityAnalyzer()
        self.cultural_analyzer = CulturalContextAnalyzer()
    
    def test_semantic_analyzer_initialization(self):
        """Test semantic analyzer initializes correctly."""
        assert self.semantic_analyzer is not None
        assert len(self.semantic_analyzer.dimension_ranges) == 3
        assert 13 in self.semantic_analyzer.dimension_ranges
        assert 14 in self.semantic_analyzer.dimension_ranges
        assert 15 in self.semantic_analyzer.dimension_ranges
    
    def test_dimension_ranges(self):
        """Test that dimension ranges are correct."""
        ranges = self.semantic_analyzer.get_dimension_ranges()
        
        # Dimension 13: Lyrical Sentiment (-1.0 to 1.0)
        assert ranges[13] == (-1.0, 1.0)
        
        # Dimension 14: Structural Complexity (0.0 to 1.0)
        assert ranges[14] == (0.0, 1.0)
        
        # Dimension 15: Cultural Context (0.0 to 1.0)
        assert ranges[15] == (0.0, 1.0)
    
    def test_semantic_analysis_basic(self):
        """Test basic semantic analysis with minimal data."""
        track_data = {
            'title': 'Test Track',
            'genre': 'Electronic',
            'valence': 0.7,
            'energy': 0.8
        }
        
        results = self.semantic_analyzer.analyze(track_data)
        
        assert len(results) == 3
        assert 13 in results
        assert 14 in results
        assert 15 in results
        
        # Check ranges
        assert -1.0 <= results[13] <= 1.0  # Sentiment
        assert 0.0 <= results[14] <= 1.0   # Complexity
        assert 0.0 <= results[15] <= 1.0   # Cultural
    
    def test_lyrical_sentiment_positive(self):
        """Test positive sentiment detection."""
        track_data = {
            'title': 'Happy Dancing',
            'genre': 'Happy Hardcore',
            'valence': 0.9,
            'mode': 1  # Major
        }
        
        sentiment = self.sentiment_analyzer.analyze(track_data)
        assert sentiment > 0.5  # Should be positive
        
        description = self.sentiment_analyzer.get_sentiment_description(sentiment)
        assert 'Positive' in description
    
    def test_lyrical_sentiment_negative(self):
        """Test negative sentiment detection."""
        track_data = {
            'title': 'Sad Memories',
            'genre': 'Blues',
            'valence': 0.2,
            'mode': 0  # Minor
        }
        
        sentiment = self.sentiment_analyzer.analyze(track_data)
        assert sentiment < 0  # Should be negative
        
        description = self.sentiment_analyzer.get_sentiment_description(sentiment)
        assert 'Negative' in description
    
    def test_structural_complexity_simple(self):
        """Test simple structure detection."""
        track_data = {
            'genre': 'Pop',
            'time_signature': 4,
            'duration': 180,  # 3 minutes
            'tempo_stability': 0.95
        }
        
        complexity = self.structure_analyzer.analyze(track_data)
        assert complexity < 0.5  # Should be simple
        
        description = self.structure_analyzer.get_complexity_description(complexity)
        assert 'Simple' in description
    
    def test_structural_complexity_complex(self):
        """Test complex structure detection."""
        track_data = {
            'genre': 'Progressive Jazz',
            'time_signature': 7,
            'duration': 480,  # 8 minutes
            'tempo_stability': 0.3,
            'sections': ['intro', 'verse1', 'bridge1', 'chorus1', 
                        'verse2', 'bridge2', 'solo', 'chorus2', 
                        'bridge3', 'outro']
        }
        
        complexity = self.structure_analyzer.analyze(track_data)
        assert complexity > 0.7  # Should be complex
        
        description = self.structure_analyzer.get_complexity_description(complexity)
        assert 'Complex' in description
    
    def test_cultural_context_traditional(self):
        """Test traditional cultural context detection."""
        track_data = {
            'genre': 'Classical',
            'year': 1950,
            'acousticness': 0.95,
            'key': 'C'
        }
        
        context = self.cultural_analyzer.analyze(track_data)
        assert context < 0.3  # Should be traditional
        
        description = self.cultural_analyzer.get_context_description(context)
        assert 'Traditional' in description
    
    def test_cultural_context_experimental(self):
        """Test experimental cultural context detection."""
        track_data = {
            'genre': 'Experimental Glitch',
            'year': 2023,
            'acousticness': 0.1,
            'key': 'F#',
            'time_signature': 5
        }
        
        context = self.cultural_analyzer.analyze(track_data)
        assert context > 0.7  # Should be experimental
        
        description = self.cultural_analyzer.get_context_description(context)
        assert 'Experimental' in description
    
    def test_weight_manager_initialization(self):
        """Test weight manager initializes with 15 dimensions."""
        weights = self.weight_manager.get_weights()
        assert len(weights) == 15
        assert np.all(weights > 0)  # All weights should be positive
    
    def test_weight_manager_contexts(self):
        """Test different weight contexts."""
        mixing_weights = self.weight_manager.get_weights('mixing')
        discovery_weights = self.weight_manager.get_weights('discovery')
        
        # Mixing should prioritize harmonic dimensions (1-4)
        assert np.mean(mixing_weights[:4]) > np.mean(mixing_weights[12:])
        
        # Discovery should prioritize semantic dimensions (13-15)
        assert np.mean(discovery_weights[12:]) > np.mean(mixing_weights[12:])
    
    def test_backward_compatibility_12d(self):
        """Test backward compatibility with 12D vectors."""
        vector_12d = np.random.rand(12)
        
        # Ensure 15D conversion
        vector_15d = self.weight_manager._ensure_15d(vector_12d)
        
        assert len(vector_15d) == 15
        assert np.array_equal(vector_15d[:12], vector_12d)
        
        # New dimensions should have neutral values
        assert vector_15d[12] == 0.0  # Neutral sentiment
        assert vector_15d[13] == 0.5  # Medium complexity
        assert vector_15d[14] == 0.5  # Balanced cultural
    
    def test_weighted_distance_calculation(self):
        """Test weighted distance calculation."""
        vector1 = np.ones(15) * 0.5
        vector2 = np.ones(15) * 0.7
        
        distance = self.weight_manager.calculate_weighted_distance(
            vector1, vector2, context='mixing'
        )
        
        assert distance > 0
        assert distance < np.sqrt(15)  # Max possible distance
    
    def test_similarity_calculation(self):
        """Test similarity calculation."""
        vector1 = np.ones(15) * 0.5
        vector2 = np.ones(15) * 0.5
        
        # Identical vectors should have similarity 1.0
        similarity = self.weight_manager.calculate_similarity(vector1, vector2)
        assert similarity == pytest.approx(1.0, rel=1e-5)
        
        # Different vectors
        vector3 = np.ones(15) * 0.0
        similarity2 = self.weight_manager.calculate_similarity(vector1, vector3)
        assert 0.0 < similarity2 < 1.0
    
    def test_genre_weight_adjustments(self):
        """Test genre-specific weight adjustments."""
        electronic_weights = self.weight_manager.get_weights(
            context='mixing', genre='Electronic'
        )
        classical_weights = self.weight_manager.get_weights(
            context='mixing', genre='Classical'
        )
        
        # Electronic should emphasize BPM (dimension 1)
        assert electronic_weights[0] > classical_weights[0]
        
        # Classical should emphasize complexity (dimension 14)
        assert classical_weights[13] > electronic_weights[13]
    
    def test_dimension_importance_ranking(self):
        """Test dimension importance ranking."""
        importance = self.weight_manager.get_dimension_importance('mixing')
        
        assert len(importance) == 15
        assert all(len(item) == 3 for item in importance)
        
        # Should be sorted by weight (descending)
        weights = [item[2] for item in importance]
        assert weights == sorted(weights, reverse=True)
    
    def test_sentiment_compatibility(self):
        """Test sentiment compatibility calculation."""
        # Similar sentiments
        compat1 = self.sentiment_analyzer.calculate_sentiment_compatibility(0.7, 0.8)
        assert compat1 > 0.9
        
        # Opposite sentiments
        compat2 = self.sentiment_analyzer.calculate_sentiment_compatibility(-0.8, 0.8)
        assert compat2 < 0.3
    
    def test_complexity_compatibility(self):
        """Test complexity compatibility calculation."""
        # Similar complexity
        compat1 = self.structure_analyzer.calculate_complexity_compatibility(0.5, 0.6)
        assert compat1 > 0.8
        
        # Very different complexity
        compat2 = self.structure_analyzer.calculate_complexity_compatibility(0.1, 0.9)
        assert compat2 < 0.5
    
    def test_cultural_compatibility(self):
        """Test cultural compatibility calculation."""
        # Similar context
        compat1 = self.cultural_analyzer.calculate_cultural_compatibility(0.5, 0.6)
        assert compat1 > 0.8
        
        # Extreme contrast (can be interesting)
        compat2 = self.cultural_analyzer.calculate_cultural_compatibility(0.0, 1.0)
        assert compat2 > 0.3  # Some compatibility for contrast
    
    def test_full_15d_vector_creation(self):
        """Test creation of full 15D vector."""
        track_data = {
            'title': 'Test Track',
            'artist': 'Test Artist',
            'genre': 'Progressive House',
            'year': 2023,
            'duration': 420,
            'bpm': 128,
            'key': 'Am',
            'mode': 0,
            'energy': 0.75,
            'danceability': 0.8,
            'valence': 0.6,
            'acousticness': 0.1,
            'instrumentalness': 0.7,
            'rhythmic_pattern': 0.8,
            'spectral_centroid': 0.65,
            'tempo_stability': 0.9,
            'harmonic_complexity': 0.6,
            'dynamic_range': 0.5,
            'time_signature': 4,
            'loudness': -8,
            'sections': ['intro', 'buildup', 'drop', 'break', 'buildup2', 'drop2', 'outro']
        }
        
        # Get semantic dimensions
        semantic_dims = self.semantic_analyzer.analyze(track_data)
        
        # Create full 15D vector
        vector_15d = np.zeros(15)
        
        # First 12 dimensions (would come from existing HAMMS analyzer)
        vector_15d[0] = track_data['bpm'] / 200  # Normalize BPM
        vector_15d[1] = 0.5  # Key (simplified)
        vector_15d[2] = track_data['energy']
        vector_15d[3] = track_data['danceability']
        vector_15d[4] = track_data['valence']
        vector_15d[5] = track_data['acousticness']
        vector_15d[6] = track_data['instrumentalness']
        vector_15d[7] = track_data['rhythmic_pattern']
        vector_15d[8] = track_data['spectral_centroid']
        vector_15d[9] = track_data['tempo_stability']
        vector_15d[10] = track_data['harmonic_complexity']
        vector_15d[11] = track_data['dynamic_range']
        
        # Add semantic dimensions
        vector_15d[12] = (semantic_dims[13] + 1.0) / 2.0  # Normalize sentiment to 0-1
        vector_15d[13] = semantic_dims[14]
        vector_15d[14] = semantic_dims[15]
        
        # Verify vector
        assert len(vector_15d) == 15
        assert np.all(vector_15d >= 0.0)
        assert np.all(vector_15d <= 1.0)
    
    def test_weight_optimization(self):
        """Test weight optimization from feedback."""
        # Create sample feedback data
        feedback = [
            {
                'vectors': (np.ones(15) * 0.5, np.ones(15) * 0.6),
                'rating': 0.9  # Good match
            },
            {
                'vectors': (np.ones(15) * 0.2, np.ones(15) * 0.8),
                'rating': 0.2  # Poor match
            }
        ]
        
        initial_weights = self.weight_manager.get_weights()
        optimized_weights = self.weight_manager.optimize_weights(
            feedback, initial_weights, learning_rate=0.1
        )
        
        assert len(optimized_weights) == 15
        assert np.all(optimized_weights > 0)
        # Weights should have changed
        assert not np.array_equal(initial_weights, optimized_weights)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])