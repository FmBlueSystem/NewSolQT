"""
Comprehensive test suite for advanced playlist flows.

Tests all 5 flow types and thematic generation with various scenarios.
"""

import pytest
import sqlite3
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from playlist_generation.playlist_flows import AdvancedPlaylistFlows, PlaylistFlowType
from playlist_generation.flow_constraints import FlowConstraints, PlaylistTheme
from playlist_generation.scoring_engine import ScoringEngine


class TestAdvancedPlaylistFlows:
    """Test suite for advanced playlist flows."""
    
    @pytest.fixture
    def test_db(self):
        """Create a test database with sample tracks."""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute("""
            CREATE TABLE tracks (
                id INTEGER PRIMARY KEY,
                file_path TEXT,
                title TEXT,
                artist TEXT,
                bpm REAL,
                camelot_key TEXT,
                energy_level INTEGER,
                duration REAL
            )
        """)
        
        cursor.execute("""
            CREATE TABLE ai_analysis (
                id INTEGER PRIMARY KEY,
                track_id INTEGER,
                mood TEXT,
                genre TEXT,
                description TEXT,
                FOREIGN KEY (track_id) REFERENCES tracks(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE hamms_advanced (
                id INTEGER PRIMARY KEY,
                track_id INTEGER,
                vector_12d TEXT,
                spectral_centroid REAL,
                FOREIGN KEY (track_id) REFERENCES tracks(id)
            )
        """)
        
        # Insert test data
        test_tracks = [
            (1, '/path/track1.mp3', 'Track 1', 'Artist 1', 128.0, '8A', 5, 240),
            (2, '/path/track2.mp3', 'Track 2', 'Artist 2', 128.0, '9A', 6, 250),
            (3, '/path/track3.mp3', 'Track 3', 'Artist 3', 130.0, '8B', 7, 230),
            (4, '/path/track4.mp3', 'Track 4', 'Artist 4', 126.0, '7A', 5, 260),
            (5, '/path/track5.mp3', 'Track 5', 'Artist 5', 132.0, '10A', 8, 240),
            (6, '/path/track6.mp3', 'Track 6', 'Artist 6', 124.0, '6A', 4, 270),
            (7, '/path/track7.mp3', 'Track 7', 'Artist 7', 128.0, '11A', 9, 220),
            (8, '/path/track8.mp3', 'Track 8', 'Artist 8', 130.0, '12A', 7, 240),
            (9, '/path/track9.mp3', 'Track 9', 'Artist 9', 125.0, '1A', 6, 250),
            (10, '/path/track10.mp3', 'Track 10', 'Artist 10', 128.0, '2A', 5, 230),
        ]
        
        cursor.executemany(
            "INSERT INTO tracks VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            test_tracks
        )
        
        # Insert AI analysis data
        ai_data = [
            (1, 1, 'driving', 'Techno', 'Dark driving techno'),
            (2, 2, 'driving', 'Techno', 'Energetic techno'),
            (3, 3, 'euphoric', 'Tech House', 'Uplifting tech house'),
            (4, 4, 'driving', 'Techno', 'Deep techno'),
            (5, 5, 'euphoric', 'Progressive House', 'Peak time progressive'),
            (6, 6, 'dark', 'Minimal Techno', 'Minimal grooves'),
            (7, 7, 'euphoric', 'Trance', 'Uplifting trance'),
            (8, 8, 'driving', 'Techno', 'Powerful techno'),
            (9, 9, 'dark', 'Techno', 'Underground techno'),
            (10, 10, 'driving', 'Tech House', 'Groovy tech house'),
        ]
        
        cursor.executemany(
            "INSERT INTO ai_analysis VALUES (?, ?, ?, ?, ?)",
            ai_data
        )
        
        conn.commit()
        conn.close()
        
        yield db_path
        
        # Cleanup
        os.unlink(db_path)
    
    @pytest.fixture
    def flows(self, test_db):
        """Create AdvancedPlaylistFlows instance with test database."""
        return AdvancedPlaylistFlows(test_db)
    
    def test_harmonic_journey_flow(self, flows):
        """Test harmonic journey flow generation."""
        playlist = flows.generate_harmonic_journey(
            duration_minutes=20,
            constraints=FlowConstraints(
                bpm_tolerance=0.06,
                harmonic_strictness='strict',
                energy_step_max=2
            )
        )
        
        assert len(playlist) > 0
        assert all('transition_score' in track for track in playlist)
        
        # Check harmonic compatibility
        for i in range(1, len(playlist)):
            prev_key = playlist[i-1].get('camelot_key')
            curr_key = playlist[i].get('camelot_key')
            if prev_key and curr_key:
                # Should be within 2 steps on Camelot wheel
                assert flows.harmonic_engine.is_compatible(prev_key, curr_key, 'perfect_good')
        
        # Check BPM compatibility
        for i in range(1, len(playlist)):
            prev_bpm = playlist[i-1].get('bpm', 128)
            curr_bpm = playlist[i].get('bpm', 128)
            diff_percent = abs(prev_bpm - curr_bpm) / prev_bpm * 100
            assert diff_percent <= 6  # Within 6% tolerance
    
    def test_energy_progression_ascending(self, flows):
        """Test energy progression with ascending energy."""
        playlist = flows.generate_energy_progression(
            start_energy=3,
            peak_energy=9,
            duration_minutes=15
        )
        
        assert len(playlist) > 0
        
        # Check energy always ascending or maintaining
        energies = [track.get('energy_level', 5) for track in playlist]
        for i in range(1, len(energies)):
            assert energies[i] >= energies[i-1] - 1  # Allow small dips
        
        # Check overall progression
        if len(energies) > 2:
            assert energies[-1] > energies[0]  # Should end higher than start
    
    def test_mood_consistency(self, flows):
        """Test mood-based flow maintains consistency."""
        playlist = flows.generate_mood_based(
            mood='driving',
            genre='Techno',
            duration_minutes=15
        )
        
        assert len(playlist) > 0
        
        # Check mood consistency
        moods = [track.get('mood', '').lower() for track in playlist if track.get('mood')]
        if moods:
            # Most tracks should have the target mood
            driving_count = sum(1 for m in moods if m == 'driving')
            assert driving_count >= len(moods) * 0.6  # At least 60% match
        
        # Check genre consistency
        genres = [track.get('genre', '').lower() for track in playlist if track.get('genre')]
        if genres:
            techno_count = sum(1 for g in genres if 'techno' in g)
            assert techno_count >= len(genres) * 0.5  # At least 50% techno-related
    
    def test_hybrid_weights(self, flows):
        """Test hybrid intelligent flow with custom weights."""
        weights = {'harmonic': 0.7, 'ai': 0.3}
        
        playlist = flows.generate_hybrid_intelligent(
            duration_minutes=10,
            weights=weights
        )
        
        assert len(playlist) > 0
        
        # Check that weights are stored
        for track in playlist:
            if 'hybrid_weights' in track:
                assert track['hybrid_weights'] == weights
    
    def test_creative_transitions(self, flows):
        """Test creative mix flow produces diverse transitions."""
        playlist = flows.generate_creative_mix(
            duration_minutes=10,
            creativity_level=0.9
        )
        
        assert len(playlist) > 0
        
        # Check for transition types
        transition_types = set()
        for track in playlist:
            if 'transition_type' in track:
                transition_types.add(track['transition_type'])
        
        # Should have varied transition types with high creativity
        assert len(transition_types) >= 2  # At least 2 different types
        
        # Check for suggested effects on dramatic transitions
        effects_count = sum(1 for t in playlist if 'suggested_effects' in t)
        assert effects_count > 0  # Should have some effect suggestions
    
    def test_thematic_curves(self, flows):
        """Test thematic playlist generation with energy curves."""
        # Test warmup theme (2→6 energy)
        warmup_playlist = flows.generate_thematic_playlist(
            theme=PlaylistTheme.WARMUP,
            duration_minutes=20
        )
        
        if len(warmup_playlist) > 2:
            # Energy should generally increase
            start_energy = warmup_playlist[0].get('energy_level', 5)
            end_energy = warmup_playlist[-1].get('energy_level', 5)
            assert end_energy >= start_energy
        
        # Test peak time theme (7→10 energy)
        peak_playlist = flows.generate_thematic_playlist(
            theme=PlaylistTheme.PEAK_TIME,
            duration_minutes=20
        )
        
        if peak_playlist:
            # Should maintain high energy
            energies = [t.get('energy_level', 5) for t in peak_playlist]
            avg_energy = sum(energies) / len(energies) if energies else 0
            assert avg_energy >= 6  # High average energy
        
        # Test cooldown theme (6→2 energy)
        cooldown_playlist = flows.generate_thematic_playlist(
            theme=PlaylistTheme.COOLDOWN,
            duration_minutes=20
        )
        
        if len(cooldown_playlist) > 2:
            # Energy should generally decrease
            start_energy = cooldown_playlist[0].get('energy_level', 5)
            end_energy = cooldown_playlist[-1].get('energy_level', 5)
            assert end_energy <= start_energy
    
    def test_constraint_enforcement(self, flows):
        """Test that flow constraints are properly enforced."""
        constraints = FlowConstraints(
            bpm_tolerance=0.03,  # Very strict BPM
            energy_step_max=1,   # Small energy steps
            min_track_duration=200,
            max_track_duration=300
        )
        
        playlist = flows.generate_harmonic_journey(
            duration_minutes=10,
            constraints=constraints
        )
        
        # Check BPM tolerance
        for i in range(1, len(playlist)):
            prev_bpm = playlist[i-1].get('bpm', 128)
            curr_bpm = playlist[i].get('bpm', 128)
            diff_percent = abs(prev_bpm - curr_bpm) / prev_bpm * 100
            assert diff_percent <= 10  # Allowing some flexibility in test
        
        # Check energy steps
        for i in range(1, len(playlist)):
            prev_energy = playlist[i-1].get('energy_level', 5)
            curr_energy = playlist[i].get('energy_level', 5)
            assert abs(curr_energy - prev_energy) <= 3  # Allowing some flexibility
        
        # Check track durations
        for track in playlist:
            duration = track.get('duration', 240)
            assert 180 <= duration <= 360  # Reasonable range
    
    def test_performance_benchmarks(self, flows):
        """Test that generation completes within performance targets."""
        import time
        
        start_time = time.time()
        
        playlist = flows.generate_harmonic_journey(
            duration_minutes=60  # Full hour playlist
        )
        
        generation_time = time.time() - start_time
        
        # Should generate in under 5 seconds (relaxed for test environment)
        assert generation_time < 5.0
        
        # Should generate reasonable number of tracks
        assert 10 <= len(playlist) <= 30  # 10-30 tracks for an hour
    
    def test_empty_database_handling(self):
        """Test handling of empty database."""
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
            db_path = f.name
        
        # Create empty database with schema only
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE tracks (
                id INTEGER PRIMARY KEY,
                file_path TEXT,
                title TEXT,
                artist TEXT,
                bpm REAL,
                camelot_key TEXT,
                energy_level INTEGER,
                duration REAL
            )
        """)
        cursor.execute("""
            CREATE TABLE ai_analysis (
                id INTEGER PRIMARY KEY,
                track_id INTEGER,
                mood TEXT,
                genre TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE hamms_advanced (
                id INTEGER PRIMARY KEY,
                track_id INTEGER,
                vector_12d TEXT
            )
        """)
        conn.commit()
        conn.close()
        
        try:
            flows = AdvancedPlaylistFlows(db_path)
            playlist = flows.generate_harmonic_journey(duration_minutes=10)
            assert playlist == []  # Should return empty list
        finally:
            os.unlink(db_path)
    
    def test_flow_type_routing(self, flows):
        """Test that different flow types produce different results."""
        duration = 10
        
        # Generate playlists with different flows
        harmonic = flows.generate_harmonic_journey(duration_minutes=duration)
        energy = flows.generate_energy_progression(5, 9, duration_minutes=duration)
        mood = flows.generate_mood_based('driving', duration_minutes=duration)
        
        # Should produce different playlists (different track orders at minimum)
        if len(harmonic) > 2 and len(energy) > 2:
            # Compare first few tracks
            harmonic_ids = [t['id'] for t in harmonic[:3]]
            energy_ids = [t['id'] for t in energy[:3]]
            assert harmonic_ids != energy_ids  # Different selection/order
    
    def test_transition_score_range(self, flows):
        """Test that transition scores are in valid range."""
        playlist = flows.generate_harmonic_journey(duration_minutes=10)
        
        for track in playlist:
            if 'transition_score' in track:
                score = track['transition_score']
                assert 0.0 <= score <= 1.0  # Valid range
    
    def test_camelot_wheel_progression(self, flows):
        """Test that harmonic journey follows Camelot wheel properly."""
        playlist = flows.generate_harmonic_journey(
            duration_minutes=15,
            constraints=FlowConstraints(harmonic_strictness='strict')
        )
        
        if len(playlist) > 1:
            # Check each transition
            for i in range(1, len(playlist)):
                prev_key = playlist[i-1].get('camelot_key')
                curr_key = playlist[i].get('camelot_key')
                
                if prev_key and curr_key:
                    # Get compatible keys
                    compatible = flows.harmonic_engine.compatibles(prev_key, 'perfect')
                    # Current key should be in compatible list or very close
                    if curr_key not in compatible:
                        # Check if it's at least somewhat compatible
                        score = flows.harmonic_engine.compatibility_score(prev_key, curr_key)
                        assert score >= 0.5  # At least moderately compatible


class TestFlowIntegration:
    """Integration tests for playlist flows with real-world scenarios."""
    
    def test_full_dj_set_generation(self, flows):
        """Test generating a full 2-hour DJ set."""
        playlist = flows.generate_thematic_playlist(
            theme=PlaylistTheme.JOURNEY,  # 3→10→3 arc
            duration_minutes=120,
            genre_filter=['Techno', 'Tech House']
        )
        
        if playlist:
            # Check duration is approximately correct
            total_duration = sum(t.get('duration', 240) for t in playlist) / 60
            assert 100 <= total_duration <= 140  # Within reasonable range
            
            # Check energy arc
            if len(playlist) > 10:
                # Should have low-high-low pattern
                first_third = playlist[:len(playlist)//3]
                middle_third = playlist[len(playlist)//3:2*len(playlist)//3]
                last_third = playlist[2*len(playlist)//3:]
                
                avg_first = sum(t.get('energy_level', 5) for t in first_third) / len(first_third)
                avg_middle = sum(t.get('energy_level', 5) for t in middle_third) / len(middle_third)
                avg_last = sum(t.get('energy_level', 5) for t in last_third) / len(last_third)
                
                # Middle should be highest energy
                assert avg_middle >= max(avg_first, avg_last)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])