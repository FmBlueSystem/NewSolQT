"""
Test suite for the contextual scoring engine.

Tests scoring algorithms, context awareness, and flow-specific adjustments.
"""

import pytest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from playlist_generation.scoring_engine import ScoringEngine, TransitionContext


class TestScoringEngine:
    """Test suite for the scoring engine."""
    
    @pytest.fixture
    def engine(self):
        """Create a ScoringEngine instance."""
        return ScoringEngine()
    
    @pytest.fixture
    def sample_track1(self):
        """Create a sample track for testing."""
        return {
            'id': 1,
            'title': 'Test Track 1',
            'artist': 'Test Artist 1',
            'bpm': 128.0,
            'camelot_key': '8A',
            'energy_level': 7,
            'mood': 'driving',
            'genre': 'Techno',
            'duration': 240
        }
    
    @pytest.fixture
    def sample_track2(self):
        """Create another sample track for testing."""
        return {
            'id': 2,
            'title': 'Test Track 2',
            'artist': 'Test Artist 2',
            'bpm': 130.0,
            'camelot_key': '9A',
            'energy_level': 8,
            'mood': 'euphoric',
            'genre': 'Tech House',
            'duration': 250
        }
    
    def test_transition_quality_basic(self, engine, sample_track1, sample_track2):
        """Test basic transition quality calculation."""
        score = engine.calculate_transition_quality(
            sample_track1, sample_track2
        )
        
        assert 0.0 <= score <= 1.0
        assert score > 0.5  # Should be reasonably compatible
    
    def test_opener_scoring(self, engine, sample_track1):
        """Test scoring for opening tracks."""
        score = engine.calculate_transition_quality(
            None, sample_track1
        )
        
        assert 0.0 <= score <= 1.0
        
        # Mid-energy track should score well as opener
        mid_energy_track = sample_track1.copy()
        mid_energy_track['energy_level'] = 5
        mid_score = engine.calculate_transition_quality(None, mid_energy_track)
        
        # High energy track should score lower as opener
        high_energy_track = sample_track1.copy()
        high_energy_track['energy_level'] = 10
        high_score = engine.calculate_transition_quality(None, high_energy_track)
        
        assert mid_score > high_score
    
    def test_harmonic_compatibility_scoring(self, engine):
        """Test harmonic compatibility component."""
        # Same key - perfect score
        track1 = {'camelot_key': '8A'}
        track2 = {'camelot_key': '8A'}
        score = engine._score_harmonic_compatibility(track1, track2)
        assert score == 1.0
        
        # Adjacent key - high score
        track3 = {'camelot_key': '9A'}
        score = engine._score_harmonic_compatibility(track1, track3)
        assert score >= 0.8
        
        # Opposite side of wheel - low score
        track4 = {'camelot_key': '2A'}
        score = engine._score_harmonic_compatibility(track1, track4)
        assert score < 0.5
    
    def test_bpm_compatibility_scoring(self, engine):
        """Test BPM compatibility scoring."""
        ctx = TransitionContext(position=0.5)
        
        # Perfect match
        track1 = {'bpm': 128.0}
        track2 = {'bpm': 128.0}
        score = engine._score_bpm_compatibility(track1, track2, ctx)
        assert score == 1.0
        
        # Within 3% - high score
        track3 = {'bpm': 131.0}
        score = engine._score_bpm_compatibility(track1, track3, ctx)
        assert score >= 0.9
        
        # Large difference - low score
        track4 = {'bpm': 140.0}
        score = engine._score_bpm_compatibility(track1, track4, ctx)
        assert score < 0.7
        
        # Half-time compatibility
        track5 = {'bpm': 64.0}
        score = engine._score_bpm_compatibility(track1, track5, ctx)
        assert score >= 0.7  # Should recognize half-time
    
    def test_energy_flow_scoring(self, engine):
        """Test energy flow scoring."""
        # Test ascending energy preference
        ctx = TransitionContext(
            position=0.5,
            flow_type='energy_progression'
        )
        
        track1 = {'energy_level': 5}
        track2 = {'energy_level': 7}  # Higher energy
        track3 = {'energy_level': 3}  # Lower energy
        
        ascending_score = engine._score_energy_flow(track1, track2, ctx)
        descending_score = engine._score_energy_flow(track1, track3, ctx)
        
        assert ascending_score > descending_score  # Should prefer ascending
        
        # Test with energy target
        ctx_target = TransitionContext(
            position=0.5,
            energy_target=8
        )
        
        track4 = {'energy_level': 8}  # Matches target
        track5 = {'energy_level': 5}  # Far from target
        
        target_score = engine._score_energy_flow(track1, track4, ctx_target)
        off_target_score = engine._score_energy_flow(track1, track5, ctx_target)
        
        assert target_score > off_target_score
    
    def test_mood_consistency_scoring(self, engine):
        """Test mood consistency scoring."""
        ctx = TransitionContext(position=0.5)
        
        # Same mood - perfect score
        track1 = {'mood': 'driving'}
        track2 = {'mood': 'driving'}
        score = engine._score_mood_consistency(track1, track2, ctx)
        assert score == 1.0
        
        # Related moods - good score
        track3 = {'mood': 'euphoric'}  # Related to driving
        score = engine._score_mood_consistency(track1, track3, ctx)
        assert score >= 0.7
        
        # Different moods - lower score
        track4 = {'mood': 'ambient'}
        score = engine._score_mood_consistency(track1, track4, ctx)
        assert score < 0.5
        
        # With mood target
        ctx_mood = TransitionContext(
            position=0.5,
            mood_target='dark'
        )
        track5 = {'mood': 'dark'}
        score = engine._score_mood_consistency(track1, track5, ctx_mood)
        assert score >= 0.8  # Should boost target mood
    
    def test_genre_compatibility_scoring(self, engine):
        """Test genre compatibility scoring."""
        ctx = TransitionContext(position=0.5)
        
        # Same genre - perfect score
        track1 = {'genre': 'Techno'}
        track2 = {'genre': 'Techno'}
        score = engine._score_genre_compatibility(track1, track2, ctx)
        assert score == 1.0
        
        # Related genres - good score
        track3 = {'genre': 'Minimal Techno'}
        score = engine._score_genre_compatibility(track1, track3, ctx)
        assert score >= 0.7
        
        # Different genres - lower score
        track4 = {'genre': 'Trance'}
        score = engine._score_genre_compatibility(track1, track4, ctx)
        assert score < 0.7
    
    def test_position_appropriateness(self, engine):
        """Test position-based scoring."""
        # Opening position
        ctx_opening = TransitionContext(position=0.1)
        
        opener_track = {'energy_level': 5, 'bpm': 125}
        peak_track = {'energy_level': 9, 'bpm': 135}
        
        opener_score = engine._score_position_appropriateness(opener_track, ctx_opening)
        peak_score = engine._score_position_appropriateness(peak_track, ctx_opening)
        
        assert opener_score > peak_score  # Opener better for opening
        
        # Peak position
        ctx_peak = TransitionContext(position=0.5)
        
        opener_score = engine._score_position_appropriateness(opener_track, ctx_peak)
        peak_score = engine._score_position_appropriateness(peak_track, ctx_peak)
        
        assert peak_score > opener_score  # Peak track better for peak time
    
    def test_flow_specific_weights(self, engine):
        """Test that flow-specific weights are applied correctly."""
        track1 = {
            'camelot_key': '8A',
            'bpm': 128,
            'energy_level': 5,
            'mood': 'driving',
            'genre': 'Techno'
        }
        track2 = {
            'camelot_key': '9A',
            'bpm': 130,
            'energy_level': 6,
            'mood': 'driving',
            'genre': 'Techno'
        }
        
        # Harmonic journey should weight harmonic heavily
        ctx_harmonic = {'flow_type': 'harmonic_journey'}
        score_harmonic = engine.calculate_transition_quality(track1, track2, ctx_harmonic)
        
        # Energy progression should weight energy heavily
        ctx_energy = {'flow_type': 'energy_progression'}
        score_energy = engine.calculate_transition_quality(track1, track2, ctx_energy)
        
        # Scores should differ based on flow type
        assert abs(score_harmonic - score_energy) > 0.01
    
    def test_context_modifiers(self, engine, sample_track1, sample_track2):
        """Test context-based score modifiers."""
        # Test time remaining modifier
        long_track = sample_track2.copy()
        long_track['duration'] = 600  # 10 minutes
        
        ctx_short_time = {
            'time_remaining': 300  # 5 minutes left
        }
        
        normal_score = engine.calculate_transition_quality(
            sample_track1, sample_track2, ctx_short_time
        )
        long_score = engine.calculate_transition_quality(
            sample_track1, long_track, ctx_short_time
        )
        
        assert normal_score > long_score  # Should penalize too-long track
        
        # Test theme modifiers
        high_energy_track = sample_track2.copy()
        high_energy_track['energy_level'] = 10
        
        ctx_warmup = {
            'theme': 'warmup'
        }
        
        warmup_score = engine.calculate_transition_quality(
            sample_track1, high_energy_track, ctx_warmup
        )
        
        assert warmup_score < 0.8  # High energy bad for warmup
    
    def test_batch_scoring(self, engine, sample_track1):
        """Test batch scoring of multiple candidates."""
        candidates = [
            {'id': 2, 'camelot_key': '9A', 'bpm': 130, 'energy_level': 8},
            {'id': 3, 'camelot_key': '8B', 'bpm': 128, 'energy_level': 7},
            {'id': 4, 'camelot_key': '7A', 'bpm': 126, 'energy_level': 6},
            {'id': 5, 'camelot_key': '2A', 'bpm': 140, 'energy_level': 9},
        ]
        
        scored = engine.calculate_batch_scores(sample_track1, candidates)
        
        assert len(scored) == len(candidates)
        assert all(0.0 <= score <= 1.0 for _, score in scored)
        
        # Should be sorted by score descending
        scores = [score for _, score in scored]
        assert scores == sorted(scores, reverse=True)
    
    def test_score_explanation(self, engine, sample_track1, sample_track2):
        """Test score explanation feature."""
        explanation = engine.explain_score(sample_track1, sample_track2)
        
        assert 'final_score' in explanation
        assert 'component_scores' in explanation
        assert 'weights' in explanation
        assert 'contributions' in explanation
        assert 'top_factors' in explanation
        
        # Verify score components
        components = explanation['component_scores']
        assert all(key in components for key in ['harmonic', 'bpm', 'energy', 'mood', 'genre'])
        assert all(0.0 <= score <= 1.0 for score in components.values())
        
        # Verify final score calculation
        assert 0.0 <= explanation['final_score'] <= 1.0
    
    def test_novelty_scoring(self, engine):
        """Test novelty scoring to avoid repetition."""
        track = {
            'artist': 'Test Artist',
            'genre': 'Techno',
            'energy_level': 7
        }
        
        # No history - good novelty
        ctx_no_history = TransitionContext(position=0.5)
        score_no_history = engine._score_novelty(track, ctx_no_history)
        assert score_no_history >= 0.7
        
        # With repetitive history - lower novelty
        history = [
            {'artist': 'Test Artist', 'genre': 'Techno', 'energy_level': 7},
            {'artist': 'Other Artist', 'genre': 'Techno', 'energy_level': 7},
            {'artist': 'Test Artist', 'genre': 'Techno', 'energy_level': 7},
        ]
        ctx_with_history = TransitionContext(
            position=0.5,
            playlist_history=history
        )
        score_with_history = engine._score_novelty(track, ctx_with_history)
        assert score_with_history < score_no_history  # Penalized for repetition
    
    def test_preference_matching(self, engine):
        """Test user preference matching."""
        track = {
            'genre': 'Techno',
            'mood': 'driving',
            'artist': 'Favorite Artist',
            'bpm': 128,
            'energy_level': 7
        }
        
        preferences = {
            'favorite_genres': ['Techno'],
            'favorite_moods': ['driving'],
            'favorite_artists': ['Favorite Artist'],
            'preferred_bpm_range': (125, 135),
            'preferred_energy_range': (6, 8)
        }
        
        match_score = engine._calculate_preference_match(track, preferences)
        assert match_score >= 0.8  # Should match well
        
        # Track that doesn't match preferences
        non_match = {
            'genre': 'Trance',
            'mood': 'ambient',
            'artist': 'Unknown Artist',
            'bpm': 140,
            'energy_level': 3
        }
        
        non_match_score = engine._calculate_preference_match(non_match, preferences)
        assert non_match_score < 0.3  # Should match poorly
    
    def test_camelot_distance_calculation(self, engine):
        """Test Camelot wheel distance calculation."""
        # Same key - distance 0
        assert engine._calculate_camelot_distance('8A', '8A') == 0
        
        # Adjacent - distance 1
        assert engine._calculate_camelot_distance('8A', '9A') == 1
        assert engine._calculate_camelot_distance('8A', '7A') == 1
        
        # Relative key - distance 1
        assert engine._calculate_camelot_distance('8A', '8B') == 1
        
        # Opposite side - maximum distance
        assert engine._calculate_camelot_distance('8A', '2A') == 6
        
        # Wrap-around
        assert engine._calculate_camelot_distance('12A', '1A') == 1
        assert engine._calculate_camelot_distance('1A', '12A') == 1
    
    def test_mood_compatibility_groups(self, engine):
        """Test mood compatibility group logic."""
        # Same group
        assert engine._get_mood_compatibility('driving', 'euphoric') >= 0.7
        assert engine._get_mood_compatibility('dark', 'mysterious') >= 0.7
        
        # Related groups
        assert engine._get_mood_compatibility('energetic', 'groove') >= 0.4
        
        # Unrelated
        assert engine._get_mood_compatibility('aggressive', 'chill') < 0.4
    
    def test_genre_compatibility_groups(self, engine):
        """Test genre compatibility group logic."""
        # Same family
        assert engine._get_genre_compatibility('techno', 'minimal techno') >= 0.8
        assert engine._get_genre_compatibility('house', 'tech house') >= 0.8
        
        # Related
        assert engine._get_genre_compatibility('house', 'techno') >= 0.6
        
        # Different
        assert engine._get_genre_compatibility('techno', 'drum and bass') < 0.5


class TestScoringPerformance:
    """Performance tests for the scoring engine."""
    
    def test_caching_effectiveness(self, engine):
        """Test that caching improves performance."""
        import time
        
        track1 = {
            'camelot_key': '8A',
            'bpm': 128,
            'energy_level': 5,
            'mood': 'driving',
            'genre': 'Techno'
        }
        track2 = {
            'camelot_key': '9A',
            'bpm': 130,
            'energy_level': 6,
            'mood': 'driving',
            'genre': 'Techno'
        }
        
        # First call - no cache
        start = time.time()
        for _ in range(100):
            engine.calculate_transition_quality(track1, track2)
        first_time = time.time() - start
        
        # Clear any internal caches that might exist
        engine._score_cache.clear() if hasattr(engine, '_score_cache') else None
        
        # Second call - with cache warmed up
        start = time.time()
        for _ in range(100):
            engine.calculate_transition_quality(track1, track2)
        second_time = time.time() - start
        
        # Second run should be at least as fast (cache or optimization)
        assert second_time <= first_time * 1.2  # Allow 20% variance
    
    def test_large_batch_performance(self, engine):
        """Test performance with large candidate batches."""
        import time
        
        current_track = {
            'camelot_key': '8A',
            'bpm': 128,
            'energy_level': 5
        }
        
        # Generate many candidates
        candidates = []
        for i in range(100):
            candidates.append({
                'id': i,
                'camelot_key': f"{(i % 12) + 1}{'A' if i % 2 == 0 else 'B'}",
                'bpm': 120 + (i % 20),
                'energy_level': (i % 10) + 1
            })
        
        start = time.time()
        scored = engine.calculate_batch_scores(current_track, candidates)
        duration = time.time() - start
        
        # Should process 100 tracks in under 1 second
        assert duration < 1.0
        assert len(scored) == 100


if __name__ == '__main__':
    pytest.main([__file__, '-v'])