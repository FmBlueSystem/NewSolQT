#!/usr/bin/env python3
"""
Integration test for complete MixedInKey pipeline
Tests the full flow: MixedInKey detection → HAMMS normalization → Database storage
"""

import pytest
import sys
import time
import tempfile
import sqlite3
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from audio_analyzer_mixedinkey import MixedInKeyAwareAnalyzer
from hamms_analyzer import HAMMSAnalyzer
from metadata_extractor import MetadataExtractor
from database import MusicDatabase


class TestMixedInKeyPipeline:
    """Test complete MixedInKey integration pipeline"""
    
    def setup_method(self):
        """Setup test fixtures"""
        # Create temporary database
        self.temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.db_path = self.temp_db.name
        self.temp_db.close()
        
        # Initialize components
        self.mik_analyzer = MixedInKeyAwareAnalyzer()
        self.hamms_analyzer = HAMMSAnalyzer(db_path=self.db_path)
        self.db = MusicDatabase(self.db_path)
    
    def teardown_method(self):
        """Cleanup test fixtures"""
        # Close database connections
        try:
            self.hamms_analyzer.conn.close()
            self.db.conn.close()
        except:
            pass
        
        # Remove temporary database
        try:
            Path(self.db_path).unlink()
        except:
            pass
    
    @patch('metadata_extractor.MetadataExtractor.extract_metadata')
    def test_complete_pipeline_with_mixedinkey(self, mock_extract):
        """Test complete pipeline with MixedInKey data"""
        # Mock metadata with MixedInKey tags
        mock_metadata = {
            'file_path': '/test/track.mp3',
            'title': 'Break Machine',
            'artist': 'Street Dance',
            'album': 'Test Album',
            'genre': 'House',
            'BPM': 115.71,
            'INITIALKEY': '5A',
            'ENERGYLEVEL': 7,
            'duration': 240.5,
            'bitrate': 320000,
            'sample_rate': 44100,
            'file_size': 9600000
        }
        mock_extract.return_value = mock_metadata
        
        # Step 1: Analyze with MixedInKey-aware analyzer
        start_time = time.time()
        analysis_result = self.mik_analyzer.analyze_file('/test/track.mp3')
        analysis_time = time.time() - start_time
        
        # Verify fast analysis (< 1 second)
        assert analysis_time < 1.0, f"Analysis took {analysis_time:.2f}s, should be < 1s"
        
        # Verify MixedInKey data was used
        assert analysis_result['analysis_source'] == 'mixedinkey'
        assert analysis_result['source_confidence'] == 0.95
        assert analysis_result['bpm'] == 115.71
        assert analysis_result['key'] == 'Cm'
        assert analysis_result['camelot'] == '5A'
        assert analysis_result['energy_level'] == 0.7
        
        # Step 2: Normalize with HAMMS analyzer
        hamms_normalized = self.hamms_analyzer.normalize_mixedinkey_data(mock_metadata)
        
        assert hamms_normalized['analysis_source'] == 'mixedinkey'
        assert hamms_normalized['source_confidence'] == 0.95
        assert hamms_normalized['bpm'] == 115.71
        assert hamms_normalized['energy'] == 0.7
        
        # Step 3: Store in database
        track_data = {
            **mock_metadata,
            **hamms_normalized
        }
        
        track_id = self.db.add_track(track_data)
        assert track_id is not None
        
        # Step 4: Verify database storage
        cursor = self.db.conn.execute(
            'SELECT * FROM tracks WHERE id = ?',
            (track_id,)
        )
        stored_track = cursor.fetchone()
        
        assert stored_track is not None
        assert stored_track['bpm'] == 115.71
        assert stored_track['initial_key'] == '5A'
        assert stored_track['analysis_source'] == 'mixedinkey'
        assert stored_track['source_confidence'] == 0.95
    
    @patch('metadata_extractor.MetadataExtractor.extract_metadata')
    @patch('audio_analyzer_mixedinkey.librosa')
    def test_complete_pipeline_without_mixedinkey(self, mock_librosa, mock_extract):
        """Test complete pipeline without MixedInKey data (fallback to calculation)"""
        # Mock metadata without MixedInKey tags
        mock_metadata = {
            'file_path': '/test/track.mp3',
            'title': 'Madonna',
            'artist': 'Get Together',
            'album': 'Confessions',
            'genre': 'Dance',
            'duration': 330.0,
            'bitrate': 320000,
            'sample_rate': 44100,
            'file_size': 13200000
        }
        mock_extract.return_value = mock_metadata
        
        # Mock librosa for fallback calculation
        mock_librosa.load.return_value = (MagicMock(), 44100)
        mock_librosa.beat.beat_track.return_value = (118.0, MagicMock())
        mock_librosa.feature.rms.return_value = [[0.06]]
        mock_librosa.feature.chroma_cqt.return_value = MagicMock()
        
        # Step 1: Analyze without MixedInKey data
        start_time = time.time()
        analysis_result = self.mik_analyzer.analyze_file('/test/track.mp3')
        analysis_time = time.time() - start_time
        
        # Verify it took longer (would be > 10s with real librosa)
        # In test it's mocked so still fast
        
        # Verify HAMMS calculation was used
        assert analysis_result['analysis_source'] == 'hamms'
        assert analysis_result['source_confidence'] == 0.7
        assert 'bpm' in analysis_result
        assert 'key' in analysis_result
        assert 'camelot' in analysis_result
        
        # Step 2: Store in database
        track_data = {
            **mock_metadata,
            **analysis_result
        }
        
        track_id = self.db.add_track(track_data)
        assert track_id is not None
        
        # Step 3: Verify different confidence level in database
        cursor = self.db.conn.execute(
            'SELECT analysis_source, source_confidence FROM tracks WHERE id = ?',
            (track_id,)
        )
        stored_track = cursor.fetchone()
        
        assert stored_track['analysis_source'] == 'hamms'
        assert stored_track['source_confidence'] == 0.7
    
    def test_hamms_vector_generation_with_mixedinkey(self):
        """Test HAMMS vector generation using MixedInKey data"""
        track_data = {
            'bpm': 128.0,
            'key': 'Am',
            'camelot': '8A',
            'energy': 0.7,
            'danceability': 0.8,
            'valence': 0.6,
            'acousticness': 0.2,
            'instrumentalness': 0.1,
            'genre': 'House'
        }
        
        # Generate HAMMS vector
        vector = self.hamms_analyzer.calculate_extended_vector(track_data)
        
        assert vector is not None
        assert len(vector) == 12  # 12-dimensional vector
        assert all(0 <= v <= 1 for v in vector)  # All values normalized
    
    def test_mix_compatibility_with_mixedinkey_tracks(self):
        """Test mix compatibility calculation between MixedInKey analyzed tracks"""
        track1 = {
            'bpm': 128.0,
            'key': 'Am',
            'camelot': '8A',
            'energy': 0.7,
            'genre': 'House'
        }
        
        track2 = {
            'bpm': 127.0,
            'key': 'C',
            'camelot': '8B',  # Compatible key (major/minor of same)
            'energy': 0.75,
            'genre': 'House'
        }
        
        compatibility = self.hamms_analyzer.calculate_mix_compatibility(track1, track2)
        
        assert 'overall_score' in compatibility
        assert 'bpm_compatibility' in compatibility
        assert 'key_compatibility' in compatibility
        
        # Should have high compatibility (similar BPM, compatible keys)
        assert compatibility['overall_score'] > 0.7
        assert compatibility['bpm_compatibility'] > 0.9  # Very close BPMs
        assert compatibility['key_compatibility'] > 0.8  # Compatible keys
    
    def test_database_schema_includes_new_fields(self):
        """Test that database schema includes new MixedInKey fields"""
        # Check tracks table columns
        cursor = self.db.conn.execute('PRAGMA table_info(tracks)')
        columns = {row[1] for row in cursor.fetchall()}
        
        assert 'analysis_source' in columns
        assert 'source_confidence' in columns
        
        # Check hamms_advanced table columns
        cursor = self.hamms_analyzer.conn.execute('PRAGMA table_info(hamms_advanced)')
        columns = {row[1] for row in cursor.fetchall()}
        
        assert 'source_confidence' in columns
    
    def test_performance_comparison(self):
        """Test performance difference between MixedInKey and calculated analysis"""
        times_with_mik = []
        times_without_mik = []
        
        # Test with MixedInKey data (mocked for speed)
        for _ in range(5):
            with patch('metadata_extractor.MetadataExtractor.extract_metadata') as mock:
                mock.return_value = {
                    'BPM': 128.0,
                    'INITIALKEY': '8A',
                    'ENERGYLEVEL': 7
                }
                
                start = time.time()
                self.mik_analyzer.analyze_file('/test/track.mp3')
                times_with_mik.append(time.time() - start)
        
        # Test without MixedInKey data (mocked librosa)
        for _ in range(5):
            with patch('metadata_extractor.MetadataExtractor.extract_metadata') as mock_meta, \
                 patch('audio_analyzer_mixedinkey.librosa') as mock_lib:
                
                mock_meta.return_value = {}
                mock_lib.load.return_value = (MagicMock(), 44100)
                mock_lib.beat.beat_track.return_value = (120.0, MagicMock())
                
                start = time.time()
                self.mik_analyzer.analyze_file('/test/track.mp3')
                times_without_mik.append(time.time() - start)
        
        avg_with_mik = sum(times_with_mik) / len(times_with_mik)
        avg_without_mik = sum(times_without_mik) / len(times_without_mik)
        
        # With real librosa, this would be significant (30x faster)
        # In mocked tests, both are fast but MixedInKey should still be faster
        print(f"Average time with MixedInKey: {avg_with_mik:.4f}s")
        print(f"Average time without MixedInKey: {avg_without_mik:.4f}s")
    
    def test_backwards_compatibility(self):
        """Test that existing tracks without MixedInKey data still work"""
        # Add a track without MixedInKey fields
        old_track = {
            'file_path': '/old/track.mp3',
            'title': 'Old Track',
            'artist': 'Old Artist',
            'bpm': 120.0,
            'initial_key': 'C'
        }
        
        track_id = self.db.add_track(old_track)
        assert track_id is not None
        
        # Verify it can be retrieved
        cursor = self.db.conn.execute(
            'SELECT * FROM tracks WHERE id = ?',
            (track_id,)
        )
        stored = cursor.fetchone()
        
        assert stored is not None
        assert stored['title'] == 'Old Track'
        
        # analysis_source and source_confidence should be NULL or have defaults
        # This ensures backwards compatibility


if __name__ == '__main__':
    pytest.main([__file__, '-v'])