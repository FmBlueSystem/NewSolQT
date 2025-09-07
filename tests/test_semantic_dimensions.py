#!/usr/bin/env python3
"""
Detailed test suite for semantic dimensions (13-15) in HAMMS V4.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest
import numpy as np
from src.hamms_v4.semantic_analyzer import SemanticAnalyzer
from src.hamms_v4.dimension_13_sentiment import LyricalSentimentAnalyzer
from src.hamms_v4.dimension_14_structure import StructuralComplexityAnalyzer
from src.hamms_v4.dimension_15_cultural import CulturalContextAnalyzer


class TestDimension13Sentiment:
    """Test cases for Dimension 13: Lyrical Sentiment."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = LyricalSentimentAnalyzer()
    
    def test_lyrics_analysis(self):
        """Test sentiment analysis from lyrics."""
        # Positive lyrics
        positive_sentiment = self.analyzer._analyze_lyrics(
            "I love dancing in the sunshine, feeling so happy and free"
        )
        assert positive_sentiment > 0.5
        
        # Negative lyrics
        negative_sentiment = self.analyzer._analyze_lyrics(
            "Crying in the dark, feeling so alone and broken"
        )
        assert negative_sentiment < -0.3
        
        # Neutral lyrics
        neutral_sentiment = self.analyzer._analyze_lyrics(
            "Walking down the street, looking at the buildings"
        )
        assert -0.3 < neutral_sentiment < 0.3
    
    def test_title_sentiment(self):
        """Test sentiment from track titles."""
        # Positive title
        pos_sentiment = self.analyzer._analyze_text("Happy Birthday Celebration")
        assert pos_sentiment > 0
        
        # Negative title
        neg_sentiment = self.analyzer._analyze_text("Sad Goodbye")
        assert neg_sentiment < 0
    
    def test_musical_features_sentiment(self):
        """Test sentiment from musical characteristics."""
        # Major key, high energy
        happy_track = {
            'key': 'C',
            'mode': 1,  # Major
            'bpm': 128,
            'energy': 0.8
        }
        sentiment = self.analyzer._analyze_musical_features(happy_track)
        assert sentiment > 0
        
        # Minor key, low energy
        sad_track = {
            'key': 'Am',
            'mode': 0,  # Minor
            'bpm': 70,
            'energy': 0.3
        }
        sentiment = self.analyzer._analyze_musical_features(sad_track)
        assert sentiment < 0
    
    def test_genre_sentiment_baseline(self):
        """Test genre-based sentiment baselines."""
        # Happy genre
        happy_sentiment = self.analyzer._get_genre_sentiment("Happy Hardcore")
        assert happy_sentiment > 0.7
        
        # Sad genre
        sad_sentiment = self.analyzer._get_genre_sentiment("Doom Metal")
        assert sad_sentiment < -0.5
        
        # Neutral genre
        neutral_sentiment = self.analyzer._get_genre_sentiment("Techno")
        assert neutral_sentiment == 0.0
    
    def test_sentiment_edge_cases(self):
        """Test edge cases for sentiment analysis."""
        # Empty data
        empty_sentiment = self.analyzer.analyze({})
        assert empty_sentiment == 0.0
        
        # Only valence
        valence_only = self.analyzer.analyze({'valence': 0.8})
        assert valence_only > 0
        
        # Conflicting signals
        conflicting = self.analyzer.analyze({
            'title': 'Happy Song',
            'genre': 'Doom Metal',
            'valence': 0.2
        })
        assert -0.5 < conflicting < 0.5  # Should be moderated


class TestDimension14Structure:
    """Test cases for Dimension 14: Structural Complexity."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = StructuralComplexityAnalyzer()
    
    def test_time_signature_complexity(self):
        """Test complexity from time signatures."""
        # Simple 4/4
        simple = self.analyzer._analyze_time_signature(4)
        assert simple == 0.0
        
        # Complex 7/8
        complex_sig = self.analyzer._analyze_time_signature(7)
        assert complex_sig > 0.6
        
        # Very complex 13/8
        very_complex = self.analyzer._analyze_time_signature(13)
        assert very_complex > 0.8
    
    def test_section_complexity(self):
        """Test complexity from song sections."""
        # Simple structure
        simple_track = {'sections': ['verse', 'chorus', 'verse', 'chorus']}
        simple_complexity = self.analyzer._analyze_sections(simple_track)
        assert simple_complexity < 0.3
        
        # Complex structure
        complex_track = {
            'sections': ['intro', 'verse1', 'pre-chorus', 'chorus1', 
                        'verse2', 'pre-chorus2', 'chorus2', 'bridge',
                        'solo', 'breakdown', 'chorus3', 'outro']
        }
        complex_complexity = self.analyzer._analyze_sections(complex_track)
        assert complex_complexity > 0.6
    
    def test_duration_based_complexity(self):
        """Test complexity estimation from duration."""
        # Short track
        short_track = {'duration': 90}  # 1.5 minutes
        short_complexity = self.analyzer._analyze_sections(short_track)
        assert short_complexity < 0.2
        
        # Long track
        long_track = {'duration': 600}  # 10 minutes
        long_complexity = self.analyzer._analyze_sections(long_track)
        assert long_complexity > 0.7
    
    def test_harmonic_complexity(self):
        """Test harmonic complexity analysis."""
        # Simple harmony
        simple_harmony = {
            'key': 'C',
            'mode': 1,
            'harmonic_complexity': 0.2
        }
        complexity = self.analyzer._analyze_harmonic_complexity(simple_harmony)
        assert complexity < 0.3
        
        # Complex harmony
        complex_harmony = {
            'key': 'F#',
            'mode': 0,
            'chord_changes': 20  # Many changes per minute
        }
        complexity = self.analyzer._analyze_harmonic_complexity(complex_harmony)
        assert complexity > 0.6
    
    def test_genre_complexity_baseline(self):
        """Test genre-based complexity baselines."""
        # Complex genre
        jazz_track = {'genre': 'Progressive Jazz'}
        jazz_complexity = self.analyzer._get_baseline_complexity(jazz_track)
        assert jazz_complexity > 0.7
        
        # Simple genre
        punk_track = {'genre': 'Punk Rock'}
        punk_complexity = self.analyzer._get_baseline_complexity(punk_track)
        assert punk_complexity < 0.3


class TestDimension15Cultural:
    """Test cases for Dimension 15: Cultural Context."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = CulturalContextAnalyzer()
    
    def test_genre_cultural_context(self):
        """Test cultural context from genres."""
        # Traditional
        traditional = self.analyzer._analyze_genre_context("Classical Folk")
        assert traditional < 0.3
        
        # Experimental
        experimental = self.analyzer._analyze_genre_context("Experimental Glitch IDM")
        assert experimental > 0.7
        
        # Mainstream
        mainstream = self.analyzer._analyze_genre_context("Pop Rock")
        assert 0.3 < mainstream < 0.7
    
    def test_production_era_context(self):
        """Test cultural context from production year."""
        # Old recording
        old_track = {'year': 1955}
        old_context = self.analyzer._analyze_production_era(old_track)
        assert old_context < 0.2
        
        # Modern recording
        modern_track = {'year': 2023}
        modern_context = self.analyzer._analyze_production_era(modern_track)
        assert modern_context > 0.7
        
        # 90s recording
        nineties_track = {'year': 1995}
        nineties_context = self.analyzer._analyze_production_era(nineties_track)
        assert 0.3 < nineties_context < 0.5
    
    def test_production_style_context(self):
        """Test cultural context from production style."""
        # Acoustic/traditional
        acoustic_track = {
            'acousticness': 0.9,
            'loudness': -18
        }
        acoustic_context = self.analyzer._analyze_production_style(acoustic_track)
        assert acoustic_context < 0.4
        
        # Electronic/modern
        electronic_track = {
            'acousticness': 0.05,
            'instrumentalness': 0.9,
            'loudness': -6
        }
        electronic_context = self.analyzer._analyze_production_style(electronic_track)
        assert electronic_context > 0.6
    
    def test_musical_characteristics_context(self):
        """Test cultural context from musical characteristics."""
        # Traditional characteristics
        traditional_track = {
            'bpm': 120,
            'energy': 0.5,
            'danceability': 0.5,
            'key': 'C',
            'time_signature': 4
        }
        trad_context = self.analyzer._analyze_musical_characteristics(traditional_track)
        assert trad_context < 0.4
        
        # Experimental characteristics
        experimental_track = {
            'bpm': 43,  # Very slow
            'energy': 0.9,
            'danceability': 0.1,  # High energy but not danceable
            'key': 'Eb',
            'time_signature': 7
        }
        exp_context = self.analyzer._analyze_musical_characteristics(experimental_track)
        assert exp_context > 0.6
    
    def test_innovation_indicators(self):
        """Test innovation indicator detection."""
        # Fusion genre
        fusion_track = {'genre': 'Neo-Soul Jazz Fusion'}
        fusion_context = self.analyzer._analyze_innovation_indicators(fusion_track)
        assert fusion_context > 0.6
        
        # Unusual characteristic combination
        unusual_track = {
            'valence': 0.9,
            'energy': 0.1,
            'danceability': 0.9,
            'duration': 30  # 30 seconds
        }
        unusual_context = self.analyzer._analyze_innovation_indicators(unusual_track)
        assert unusual_context > 0.5


class TestSemanticAnalyzerIntegration:
    """Integration tests for the complete semantic analyzer."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.analyzer = SemanticAnalyzer()
    
    def test_complete_track_analysis(self):
        """Test complete semantic analysis of a track."""
        track_data = {
            'title': 'Experimental Symphony',
            'artist': 'Modern Composer',
            'genre': 'Neo-Classical Electronic',
            'year': 2022,
            'duration': 540,  # 9 minutes
            'bpm': 75,
            'key': 'F#m',
            'mode': 0,
            'energy': 0.6,
            'danceability': 0.3,
            'valence': 0.4,
            'acousticness': 0.3,
            'instrumentalness': 0.85,
            'time_signature': 5,
            'loudness': -12,
            'sections': list(range(10)),  # 10 sections
            'tempo_stability': 0.6,
            'harmonic_complexity': 0.8,
            'dynamic_range': 0.7
        }
        
        results = self.analyzer.analyze(track_data)
        
        # Should return all three dimensions
        assert len(results) == 3
        assert 13 in results
        assert 14 in results
        assert 15 in results
        
        # Validate ranges
        assert -1.0 <= results[13] <= 1.0  # Sentiment
        assert 0.0 <= results[14] <= 1.0   # Complexity
        assert 0.0 <= results[15] <= 1.0   # Cultural
        
        # Based on the data, expect:
        # - Slightly negative sentiment (minor key, low valence)
        assert results[13] < 0
        
        # - High complexity (5/4 time, long duration, many sections)
        assert results[14] > 0.6
        
        # - Modern/experimental context (neo-classical electronic, recent year)
        assert results[15] > 0.5
    
    def test_caching_mechanism(self):
        """Test that results are cached properly."""
        track_data = {
            'file_path': '/test/track.mp3',
            'genre': 'Test Genre',
            'valence': 0.5
        }
        
        # First analysis
        results1 = self.analyzer.analyze(track_data)
        
        # Second analysis (should use cache)
        results2 = self.analyzer.analyze(track_data)
        
        # Results should be identical
        assert results1 == results2
        
        # Cache should contain the track
        track_id = self.analyzer._get_track_id(track_data)
        assert track_id in self.analyzer._cache
    
    def test_error_handling(self):
        """Test error handling returns neutral values."""
        # Invalid data that might cause errors
        invalid_track = {
            'invalid_field': 'test',
            'another_invalid': None
        }
        
        results = self.analyzer.analyze(invalid_track)
        
        # Should return neutral values
        assert results[13] == 0.0   # Neutral sentiment
        assert results[14] == 0.5   # Medium complexity
        assert results[15] == 0.5   # Balanced cultural
    
    def test_dimension_validation(self):
        """Test dimension value validation."""
        dimensions = {
            13: 0.5,
            14: 0.7,
            15: 0.3
        }
        
        is_valid, errors = self.analyzer.validate_dimensions(dimensions)
        assert is_valid
        assert len(errors) == 0
        
        # Test invalid dimensions
        invalid_dimensions = {
            13: 1.5,   # Out of range
            14: -0.1,  # Out of range
            # Missing dimension 15
        }
        
        is_valid, errors = self.analyzer.validate_dimensions(invalid_dimensions)
        assert not is_valid
        assert len(errors) == 3  # Two out of range, one missing
    
    def test_genre_keywords_interaction(self):
        """Test interaction between genre and keyword markers."""
        # Traditional genre with experimental keywords
        mixed_track = {'genre': 'Folk Experimental Fusion'}
        context = self.analyzer.analyze(mixed_track)
        
        # Should be somewhere in the middle
        assert 0.3 < context[15] < 0.7
    
    def test_extreme_values(self):
        """Test handling of extreme input values."""
        extreme_track = {
            'bpm': 300,  # Extremely fast
            'valence': 0.0,  # Extremely negative
            'energy': 1.0,  # Maximum energy
            'acousticness': 1.0,  # Fully acoustic
            'duration': 3600,  # 1 hour
            'time_signature': 17,  # Very unusual
            'year': 2050  # Future year
        }
        
        results = self.analyzer.analyze(extreme_track)
        
        # All values should still be in valid ranges
        assert -1.0 <= results[13] <= 1.0
        assert 0.0 <= results[14] <= 1.0
        assert 0.0 <= results[15] <= 1.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])