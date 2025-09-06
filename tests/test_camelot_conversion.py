#!/usr/bin/env python3
"""
Test Camelot Wheel conversion functionality
"""

import pytest
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from audio_analyzer_mixedinkey import MixedInKeyAwareAnalyzer
from hamms_analyzer import HAMMSAnalyzer


class TestCamelotConversion:
    """Test Camelot Wheel bidirectional conversion"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.mik_analyzer = MixedInKeyAwareAnalyzer()
        self.hamms_analyzer = HAMMSAnalyzer()
    
    def test_complete_camelot_to_key_mapping(self):
        """Test all 24 Camelot Wheel mappings"""
        expected_mappings = {
            '1A': 'Abm', '1B': 'B',
            '2A': 'Ebm', '2B': 'Gb',
            '3A': 'Bbm', '3B': 'Db',
            '4A': 'Fm', '4B': 'Ab',
            '5A': 'Cm', '5B': 'Eb',
            '6A': 'Gm', '6B': 'Bb',
            '7A': 'Dm', '7B': 'F',
            '8A': 'Am', '8B': 'C',
            '9A': 'Em', '9B': 'G',
            '10A': 'Bm', '10B': 'D',
            '11A': 'F#m', '11B': 'A',
            '12A': 'C#m', '12B': 'E'
        }
        
        # Test MixedInKey analyzer mappings
        for camelot, key in expected_mappings.items():
            assert self.mik_analyzer.CAMELOT_TO_KEY[camelot] == key
            assert self.mik_analyzer.KEY_TO_CAMELOT[key] == camelot
        
        # Test HAMMS analyzer mappings
        for camelot, key in expected_mappings.items():
            assert self.hamms_analyzer.CAMELOT_TO_KEY[camelot] == key
    
    def test_key_to_camelot_reverse_mapping(self):
        """Test reverse mapping from musical keys to Camelot"""
        test_cases = [
            ('Am', '8A'),
            ('C', '8B'),
            ('Em', '9A'),
            ('G', '9B'),
            ('Bm', '10A'),
            ('D', '10B'),
            ('F#m', '11A'),
            ('A', '11B'),
            ('C#m', '12A'),
            ('E', '12B'),
            ('Abm', '1A'),
            ('B', '1B'),
            ('Ebm', '2A'),
            ('Gb', '2B'),
            ('Bbm', '3A'),
            ('Db', '3B'),
            ('Fm', '4A'),
            ('Ab', '4B'),
            ('Cm', '5A'),
            ('Eb', '5B'),
            ('Gm', '6A'),
            ('Bb', '6B'),
            ('Dm', '7A'),
            ('F', '7B')
        ]
        
        for key, expected_camelot in test_cases:
            assert self.mik_analyzer.KEY_TO_CAMELOT[key] == expected_camelot
    
    def test_hamms_is_camelot_validation(self):
        """Test HAMMS Camelot format validation"""
        # Valid Camelot codes
        valid_codes = ['1A', '1B', '2A', '2B', '3A', '3B', '4A', '4B',
                      '5A', '5B', '6A', '6B', '7A', '7B', '8A', '8B',
                      '9A', '9B', '10A', '10B', '11A', '11B', '12A', '12B']
        
        for code in valid_codes:
            assert self.hamms_analyzer._is_camelot(code) is True
            assert self.hamms_analyzer._is_camelot(code.lower()) is True  # Case insensitive
        
        # Invalid Camelot codes
        invalid_codes = ['13A', '0A', '1C', 'AA', '1', 'A', '', None, 123]
        
        for code in invalid_codes:
            assert self.hamms_analyzer._is_camelot(code) is False
    
    def test_hamms_to_camelot_conversion(self):
        """Test HAMMS to_camelot conversion method"""
        # Test with already Camelot codes
        assert self.hamms_analyzer._to_camelot('8A') == '8A'
        assert self.hamms_analyzer._to_camelot('8a') == '8A'  # Case normalization
        
        # Test with standard keys
        assert self.hamms_analyzer._to_camelot('Am') == '8A'
        assert self.hamms_analyzer._to_camelot('C') == '8B'
        assert self.hamms_analyzer._to_camelot('F#m') == '11A'
        
        # Test with invalid/unknown keys (should default to 8B)
        assert self.hamms_analyzer._to_camelot('XYZ') == '8B'
        assert self.hamms_analyzer._to_camelot('') == '8B'
        assert self.hamms_analyzer._to_camelot(None) == '8B'
    
    def test_camelot_to_numeric_position(self):
        """Test conversion of Camelot key to numeric position [0,1]"""
        # Test major keys (B side)
        assert 0 <= self.hamms_analyzer.camelot_to_numeric('1B') <= 0.1
        assert 0.4 <= self.hamms_analyzer.camelot_to_numeric('6B') <= 0.6
        assert 0.9 <= self.hamms_analyzer.camelot_to_numeric('12B') <= 1.0
        
        # Test minor keys (A side) - should be slightly offset
        pos_1a = self.hamms_analyzer.camelot_to_numeric('1A')
        pos_1b = self.hamms_analyzer.camelot_to_numeric('1B')
        assert pos_1a < pos_1b  # Minor should be slightly less than major
    
    def test_mixedinkey_camelot_processing(self):
        """Test MixedInKey Camelot processing in metadata"""
        metadata = {
            'INITIALKEY': '8A'
        }
        
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        
        assert result['camelot'] == '8A'
        assert result['key'] == 'Am'
    
    def test_mixedinkey_non_camelot_key(self):
        """Test MixedInKey processing with non-Camelot key format"""
        metadata = {
            'INITIALKEY': 'Am'  # Standard key notation instead of Camelot
        }
        
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        
        # Should still process correctly
        assert 'key' in result
        assert 'camelot' in result
    
    def test_camelot_harmonic_mixing_compatibility(self):
        """Test harmonic mixing compatibility between Camelot keys"""
        # Adjacent keys on the wheel are compatible
        compatible_pairs = [
            ('8A', '7A'),  # -1 on the wheel
            ('8A', '9A'),  # +1 on the wheel
            ('8A', '8B'),  # Major/minor switch
            ('1A', '12A'), # Wrap around
            ('12A', '1A')  # Wrap around other direction
        ]
        
        for key1, key2 in compatible_pairs:
            # Convert to numeric and check they're relatively close
            pos1 = self.hamms_analyzer.camelot_to_numeric(key1)
            pos2 = self.hamms_analyzer.camelot_to_numeric(key2)
            
            # Adjacent keys should have relatively small position difference
            # (accounting for wrap-around at 12->1)
            diff = abs(pos1 - pos2)
            if diff > 0.5:  # Handle wrap-around
                diff = 1.0 - diff
            
            assert diff < 0.2, f"Keys {key1} and {key2} should be close"


class TestHAMMSNormalization:
    """Test HAMMS normalization of MixedInKey data"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.hamms_analyzer = HAMMSAnalyzer()
    
    def test_normalize_complete_mixedinkey_data(self):
        """Test normalization of complete MixedInKey metadata"""
        metadata = {
            'BPM': '128.5',
            'INITIALKEY': '8A',
            'ENERGYLEVEL': 7,
            'genre': 'House'
        }
        
        result = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
        
        assert result['bpm'] == 128.5
        assert result['camelot'] == '8A'
        assert result['key'] == 'Am'
        assert result['energy'] == 0.7
        assert result['analysis_source'] == 'mixedinkey'
        assert result['source_confidence'] == 0.95
    
    def test_normalize_with_bpm_adjustment(self):
        """Test normalization with BPM adjustment for genres"""
        # Test Drum & Bass half-time adjustment
        metadata = {
            'BPM': 85,
            'INITIALKEY': '5A',
            'genre': 'Drum & Bass'
        }
        
        result = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
        
        assert result['bpm'] == 170.0  # Doubled for D&B
        
        # Test Dubstep double-time adjustment
        metadata = {
            'BPM': 150,
            'INITIALKEY': '6A',
            'genre': 'Dubstep'
        }
        
        result = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
        
        assert result['bpm'] == 75.0  # Halved for Dubstep
    
    def test_normalize_without_mixedinkey_tags(self):
        """Test normalization returns empty dict when no MixedInKey tags"""
        metadata = {
            'title': 'Test Track',
            'artist': 'Test Artist'
        }
        
        result = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
        
        assert result == {}
    
    def test_normalize_partial_mixedinkey_data(self):
        """Test normalization with partial MixedInKey data"""
        # Only BPM
        metadata = {'BPM': 120}
        result = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
        assert result == {}  # Need at least BPM and Key
        
        # Only Key
        metadata = {'INITIALKEY': '8A'}
        result = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
        assert result == {}  # Need at least BPM and Key
        
        # BPM and Key (minimum requirement)
        metadata = {'BPM': 120, 'INITIALKEY': '8A'}
        result = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
        assert result['analysis_source'] == 'mixedinkey'
        assert result['bpm'] == 120.0
        assert result['key'] == 'Am'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])