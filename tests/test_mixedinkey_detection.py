#!/usr/bin/env python3
"""
Test MixedInKey detection functionality
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from audio_analyzer_mixedinkey import MixedInKeyAwareAnalyzer
from metadata_extractor import MetadataExtractor


class TestMixedInKeyDetection:
    """Test MixedInKey tag detection"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.analyzer = MixedInKeyAwareAnalyzer()
    
    def test_detect_mixedinkey_with_all_tags(self):
        """Test detection when all MixedInKey tags are present"""
        metadata = {
            'BPM': 128.5,
            'INITIALKEY': '8A',
            'ENERGYLEVEL': 7
        }
        
        assert self.analyzer._detect_mixedinkey(metadata) is True
    
    def test_detect_mixedinkey_with_bpm_and_key(self):
        """Test detection with BPM and key (minimum requirement)"""
        metadata = {
            'BPM': 115.71,
            'INITIALKEY': '5A'
        }
        
        assert self.analyzer._detect_mixedinkey(metadata) is True
    
    def test_detect_mixedinkey_missing_key(self):
        """Test detection fails when key is missing"""
        metadata = {
            'BPM': 128.0,
            'ENERGYLEVEL': 7
        }
        
        assert self.analyzer._detect_mixedinkey(metadata) is False
    
    def test_detect_mixedinkey_missing_bpm(self):
        """Test detection fails when BPM is missing"""
        metadata = {
            'INITIALKEY': '8A',
            'ENERGYLEVEL': 7
        }
        
        assert self.analyzer._detect_mixedinkey(metadata) is False
    
    def test_detect_mixedinkey_empty_metadata(self):
        """Test detection with empty metadata"""
        metadata = {}
        
        assert self.analyzer._detect_mixedinkey(metadata) is False
    
    def test_process_mixedinkey_data_complete(self):
        """Test processing complete MixedInKey data"""
        metadata = {
            'BPM': 128.5,
            'INITIALKEY': '8A',
            'ENERGYLEVEL': 7,
            'title': 'Test Track',
            'artist': 'Test Artist',
            'album': 'Test Album',
            'genre': 'House',
            'duration': 240.5
        }
        
        result = self.analyzer._process_mixedinkey_data(metadata)
        
        assert result['bpm'] == 128.5
        assert result['camelot'] == '8A'
        assert result['key'] == 'Am'
        assert result['energy_level'] == 0.7
        assert result['title'] == 'Test Track'
        assert result['artist'] == 'Test Artist'
    
    def test_process_mixedinkey_data_with_comment(self):
        """Test processing MixedInKey data from comment field"""
        metadata = {
            'BPM': 128.0,
            'INITIALKEY': '8A',
            'comment': '8A - Energy 7'
        }
        
        result = self.analyzer._process_mixedinkey_data(metadata)
        
        assert 'camelot_from_comment' in result
        assert result['camelot_from_comment'] == '8A'
        assert 'energy_from_comment' in result
        assert result['energy_from_comment'] == 0.7
    
    @patch('audio_analyzer_mixedinkey.MetadataExtractor')
    def test_analyze_file_with_mixedinkey(self, mock_extractor):
        """Test analyzing file with MixedInKey data"""
        # Mock metadata with MixedInKey tags
        mock_metadata = {
            'BPM': 128.5,
            'INITIALKEY': '8A',
            'ENERGYLEVEL': 7,
            'title': 'Test Track',
            'artist': 'Test Artist'
        }
        mock_extractor.extract_metadata.return_value = mock_metadata
        
        result = self.analyzer.analyze_file('/path/to/test.mp3')
        
        assert result['analysis_source'] == 'mixedinkey'
        assert result['source_confidence'] == 0.95
        assert result['bpm'] == 128.5
        assert result['key'] == 'Am'
        assert result['camelot'] == '8A'
        assert result['energy_level'] == 0.7
        assert result['analysis_time'] < 1.0  # Should be fast
    
    @patch('audio_analyzer_mixedinkey.MetadataExtractor')
    @patch('audio_analyzer_mixedinkey.librosa')
    def test_analyze_file_without_mixedinkey(self, mock_librosa, mock_extractor):
        """Test analyzing file without MixedInKey data (falls back to librosa)"""
        # Mock metadata without MixedInKey tags
        mock_metadata = {
            'title': 'Test Track',
            'artist': 'Test Artist'
        }
        mock_extractor.extract_metadata.return_value = mock_metadata
        
        # Mock librosa functions
        mock_librosa.load.return_value = (MagicMock(), 44100)
        mock_librosa.beat.beat_track.return_value = (120.0, MagicMock())
        mock_librosa.feature.rms.return_value = [[0.05]]
        mock_librosa.feature.chroma_cqt.return_value = MagicMock()
        
        result = self.analyzer.analyze_file('/path/to/test.mp3')
        
        assert result['analysis_source'] == 'hamms'
        assert result['source_confidence'] == 0.7
        assert 'bpm' in result
        assert 'key' in result
        assert 'camelot' in result


class TestBPMValidation:
    """Test BPM validation and half-time/double-time detection"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.analyzer = MixedInKeyAwareAnalyzer()
    
    def test_validate_bpm_very_slow(self):
        """Test BPM validation for very slow tempo (half-time)"""
        bpm = 45.0
        result = self.analyzer._validate_bpm(bpm)
        assert result == 90.0  # Doubled
    
    def test_validate_bpm_very_fast(self):
        """Test BPM validation for very fast tempo (double-time)"""
        bpm = 220.0
        result = self.analyzer._validate_bpm(bpm)
        assert result == 110.0  # Halved
    
    def test_validate_bpm_drum_and_bass(self):
        """Test BPM validation for Drum & Bass (often half-time)"""
        bpm = 85.0
        genre = "Drum & Bass"
        result = self.analyzer._validate_bpm(bpm, genre)
        assert result == 170.0  # Doubled for D&B
    
    def test_validate_bpm_dubstep(self):
        """Test BPM validation for Dubstep (often double-time)"""
        bpm = 150.0
        genre = "Dubstep"
        result = self.analyzer._validate_bpm(bpm, genre)
        assert result == 75.0  # Halved for Dubstep
    
    def test_validate_bpm_normal_range(self):
        """Test BPM validation for normal range"""
        bpm = 128.0
        result = self.analyzer._validate_bpm(bpm)
        assert result == 128.0  # No change


class TestEnergyNormalization:
    """Test energy level normalization"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.analyzer = MixedInKeyAwareAnalyzer()
    
    def test_energy_normalization_min(self):
        """Test energy normalization for minimum value"""
        metadata = {'ENERGYLEVEL': 1}
        result = self.analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 0.1
    
    def test_energy_normalization_max(self):
        """Test energy normalization for maximum value"""
        metadata = {'ENERGYLEVEL': 10}
        result = self.analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 1.0
    
    def test_energy_normalization_middle(self):
        """Test energy normalization for middle value"""
        metadata = {'ENERGYLEVEL': 5}
        result = self.analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 0.5
    
    def test_energy_normalization_seven(self):
        """Test energy normalization for value 7"""
        metadata = {'ENERGYLEVEL': 7}
        result = self.analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 0.7
    
    def test_energy_normalization_invalid(self):
        """Test energy normalization with invalid value"""
        metadata = {'ENERGYLEVEL': 'invalid'}
        result = self.analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 0.5  # Default


if __name__ == '__main__':
    pytest.main([__file__, '-v'])