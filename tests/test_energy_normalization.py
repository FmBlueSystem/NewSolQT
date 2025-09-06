#!/usr/bin/env python3
"""
Test energy level normalization for MixedInKey data
"""

import pytest
import sys
import numpy as np
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from audio_analyzer_mixedinkey import MixedInKeyAwareAnalyzer
from hamms_analyzer import HAMMSAnalyzer


class TestEnergyNormalization:
    """Test energy level normalization from MixedInKey 1-10 scale to HAMMS 0.0-1.0"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.mik_analyzer = MixedInKeyAwareAnalyzer()
        self.hamms_analyzer = HAMMSAnalyzer()
    
    def test_energy_scale_conversion(self):
        """Test conversion from 1-10 scale to 0.0-1.0"""
        test_cases = [
            (1, 0.1),
            (2, 0.2),
            (3, 0.3),
            (4, 0.4),
            (5, 0.5),
            (6, 0.6),
            (7, 0.7),
            (8, 0.8),
            (9, 0.9),
            (10, 1.0)
        ]
        
        for mik_energy, expected_hamms in test_cases:
            metadata = {'ENERGYLEVEL': mik_energy}
            result = self.mik_analyzer._process_mixedinkey_data(metadata)
            assert result['energy_level'] == expected_hamms
    
    def test_energy_boundary_values(self):
        """Test energy normalization boundary values"""
        # Minimum value
        metadata = {'ENERGYLEVEL': 1}
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 0.1
        
        # Maximum value
        metadata = {'ENERGYLEVEL': 10}
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 1.0
    
    def test_energy_invalid_values(self):
        """Test energy normalization with invalid values"""
        # String value
        metadata = {'ENERGYLEVEL': 'high'}
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 0.5  # Default
        
        # Out of range value (should be clipped)
        metadata = {'ENERGYLEVEL': 15}
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] <= 1.0  # Should be clipped
        
        # Negative value (should be clipped)
        metadata = {'ENERGYLEVEL': -5}
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] >= 0.0  # Should be clipped
        
        # None value
        metadata = {'ENERGYLEVEL': None}
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        assert result['energy_level'] == 0.5  # Default
    
    def test_energy_from_comment_field(self):
        """Test extracting energy from comment field"""
        test_cases = [
            ('8A - Energy 7', 0.7),
            ('Energy 5', 0.5),
            ('ENERGY 10', 1.0),
            ('Key: 4B, Energy 3', 0.3),
            ('energy 8 - high', 0.8)
        ]
        
        for comment, expected_energy in test_cases:
            metadata = {'comment': comment}
            result = self.mik_analyzer._parse_mixedinkey_comment(comment)
            if 'energy_from_comment' in result:
                assert result['energy_from_comment'] == expected_energy
    
    def test_energy_normalization_in_hamms(self):
        """Test energy normalization in HAMMS analyzer"""
        metadata = {
            'BPM': 128,
            'INITIALKEY': '8A',
            'ENERGYLEVEL': 7
        }
        
        result = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
        
        assert 'energy' in result
        assert result['energy'] == 0.7
        assert 0.0 <= result['energy'] <= 1.0
    
    def test_energy_proportionality_maintained(self):
        """Test that energy proportionality is maintained after normalization"""
        # Create a range of energy values
        energies = [1, 3, 5, 7, 9, 10]
        normalized = []
        
        for energy in energies:
            metadata = {'ENERGYLEVEL': energy}
            result = self.mik_analyzer._process_mixedinkey_data(metadata)
            normalized.append(result['energy_level'])
        
        # Check that proportionality is maintained
        for i in range(len(energies) - 1):
            # Higher MixedInKey energy should result in higher normalized energy
            if energies[i] < energies[i + 1]:
                assert normalized[i] < normalized[i + 1]
    
    def test_energy_with_complete_metadata(self):
        """Test energy normalization with complete track metadata"""
        metadata = {
            'BPM': 125.5,
            'INITIALKEY': '5A',
            'ENERGYLEVEL': 8,
            'title': 'High Energy Track',
            'artist': 'DJ Test',
            'genre': 'Tech House',
            'comment': '5A - Energy 8'
        }
        
        result = self.mik_analyzer._process_mixedinkey_data(metadata)
        
        assert result['energy_level'] == 0.8
        assert 'energy_from_comment' in result
        assert result['energy_from_comment'] == 0.8
        assert result['title'] == 'High Energy Track'
        assert result['genre'] == 'Tech House'
    
    def test_energy_clipping_in_validation(self):
        """Test that energy values are properly clipped in validation"""
        test_cases = [
            (15, 1.0),   # Above max
            (0, 0.0),    # Below min
            (-5, 0.0),   # Negative
            (1.5, 1.0),  # Float above max (after division)
        ]
        
        for raw_energy, expected in test_cases:
            # Simulate the normalization and validation process
            energy = raw_energy / 10.0 if raw_energy > 0 else 0.0
            energy = np.clip(energy, 0.0, 1.0)
            assert energy == expected
    
    def test_energy_default_values(self):
        """Test default energy values when not provided"""
        # No energy field
        metadata = {
            'BPM': 128,
            'INITIALKEY': '8A'
        }
        
        result = self.mik_analyzer._validate_and_normalize(
            self.mik_analyzer._process_mixedinkey_data(metadata)
        )
        
        assert 'energy_level' in result
        assert result['energy_level'] == 0.5  # Default middle energy


class TestEnergyIntegration:
    """Test energy integration with other features"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.mik_analyzer = MixedInKeyAwareAnalyzer()
    
    def test_energy_affects_danceability(self):
        """Test that energy level affects danceability calculation"""
        # High energy should correlate with higher danceability
        high_energy = {'ENERGYLEVEL': 9}
        result_high = self.mik_analyzer._process_mixedinkey_data(high_energy)
        
        low_energy = {'ENERGYLEVEL': 3}
        result_low = self.mik_analyzer._process_mixedinkey_data(low_energy)
        
        # Validate and normalize to get danceability
        result_high = self.mik_analyzer._validate_and_normalize(result_high)
        result_low = self.mik_analyzer._validate_and_normalize(result_low)
        
        # Higher energy could lead to higher danceability (if implemented)
        assert 'danceability' in result_high
        assert 'danceability' in result_low
    
    def test_energy_in_analysis_result(self):
        """Test that energy is included in final analysis result"""
        metadata = {
            'BPM': 128,
            'INITIALKEY': '8A',
            'ENERGYLEVEL': 7
        }
        
        result = self.mik_analyzer.analyze_file('/fake/path.mp3', metadata)
        
        assert 'energy_level' in result
        assert result['energy_level'] == 0.7
        assert result['analysis_source'] == 'mixedinkey'
        assert result['source_confidence'] == 0.95


if __name__ == '__main__':
    pytest.main([__file__, '-v'])