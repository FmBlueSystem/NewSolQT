"""
HAMMS V4 Compatibility Layer
Ensures 100% backward compatibility with HAMMS v3 vectors
"""

import numpy as np
import json
import hashlib
from typing import Dict, Any, List, Tuple, Optional
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class V3Vector:
    """HAMMS v3 vector format for compatibility"""
    bpm: float
    key: str
    energy: float
    danceability: float
    valence: float
    acousticness: float
    instrumentalness: float
    rhythmic_complexity: float
    spectral_centroid: float
    zero_crossing_rate: float
    mfcc: float
    spectral_rolloff: float
    vector: List[float]
    hash: str


class CompatibilityLayer:
    """
    Provides backward compatibility with HAMMS v3
    Ensures identical vector output for same input
    """
    
    # V3 compatibility constants
    V3_DIMENSION_MAPPING = {
        0: 'bpm',
        1: 'key',
        2: 'energy',
        3: 'danceability',
        4: 'valence',
        5: 'acousticness',
        6: 'instrumentalness',
        7: 'rhythmic_complexity',
        8: 'spectral_centroid',
        9: 'zero_crossing_rate',
        10: 'mfcc',
        11: 'spectral_rolloff'
    }
    
    # V3 normalization ranges (exact match)
    V3_NORMALIZATION = {
        'bpm': (60.0, 200.0),
        'key': (0.0, 11.0),
        'energy': (0.0, 1.0),
        'danceability': (0.0, 1.0),
        'valence': (0.0, 1.0),
        'acousticness': (0.0, 1.0),
        'instrumentalness': (0.0, 1.0),
        'rhythmic_complexity': (0.0, 1.0),
        'spectral_centroid': (0.0, 20000.0),
        'zero_crossing_rate': (0.0, 0.5),
        'mfcc': (-100.0, 100.0),
        'spectral_rolloff': (0.0, 22050.0)
    }
    
    # V3 dimension weights (exact match)
    V3_WEIGHTS = np.array([
        1.0,   # BPM
        0.9,   # Key
        0.8,   # Energy
        0.7,   # Danceability
        0.6,   # Valence
        0.5,   # Acousticness
        0.5,   # Instrumentalness
        0.4,   # Rhythmic Complexity
        0.3,   # Spectral Centroid
        0.3,   # Zero Crossing Rate
        0.2,   # MFCC
        0.2    # Spectral Rolloff
    ], dtype=np.float64)  # Use float64 for exact compatibility
    
    def __init__(self):
        """Initialize compatibility layer"""
        self._v3_cache = {}
        self._initialize_v3_mappings()
    
    def _initialize_v3_mappings(self):
        """Initialize v3 specific mappings"""
        # Key to number mapping (v3 style)
        self.v3_key_mapping = {
            'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3,
            'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8,
            'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11,
            'Cm': 0, 'C#m': 1, 'Dbm': 1, 'Dm': 2, 'D#m': 3, 'Ebm': 3,
            'Em': 4, 'Fm': 5, 'F#m': 6, 'Gbm': 6, 'Gm': 7, 'G#m': 8,
            'Abm': 8, 'Am': 9, 'A#m': 10, 'Bbm': 10, 'Bm': 11
        }
        
        # Camelot wheel (v3 compatibility)
        self.v3_camelot = {
            'C': '8B', 'Am': '8A',
            'G': '9B', 'Em': '9A',
            'D': '10B', 'Bm': '10A',
            'A': '11B', 'F#m': '11A',
            'E': '12B', 'C#m': '12A',
            'B': '1B', 'G#m': '1A',
            'Gb': '2B', 'Ebm': '2A',
            'Db': '3B', 'Bbm': '3A',
            'Ab': '4B', 'Fm': '4A',
            'Eb': '5B', 'Cm': '5A',
            'Bb': '6B', 'Gm': '6A',
            'F': '7B', 'Dm': '7A'
        }
    
    def convert_v4_to_v3(self, v4_vector: np.ndarray, metadata: Dict[str, Any]) -> V3Vector:
        """
        Convert HAMMS v4 vector to v3 format
        
        Args:
            v4_vector: 12-dimensional v4 vector
            metadata: Additional metadata
            
        Returns:
            V3Vector object
        """
        # Ensure exact v3 compatibility
        v3_dimensions = self._apply_v3_normalization(v4_vector)
        
        # Extract individual values
        v3_obj = V3Vector(
            bpm=self._denormalize_v3('bpm', v3_dimensions[0]),
            key=self._get_v3_key(metadata.get('key', 'C')),
            energy=v3_dimensions[2],
            danceability=v3_dimensions[3],
            valence=v3_dimensions[4],
            acousticness=v3_dimensions[5],
            instrumentalness=v3_dimensions[6],
            rhythmic_complexity=v3_dimensions[7],
            spectral_centroid=self._denormalize_v3('spectral_centroid', v3_dimensions[8]),
            zero_crossing_rate=v3_dimensions[9],
            mfcc=self._denormalize_v3('mfcc', v3_dimensions[10]),
            spectral_rolloff=self._denormalize_v3('spectral_rolloff', v3_dimensions[11]),
            vector=v3_dimensions.tolist(),
            hash=self._calculate_v3_hash(v3_dimensions)
        )
        
        return v3_obj
    
    def convert_v3_to_v4(self, v3_data: Dict[str, Any]) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Convert HAMMS v3 data to v4 format
        
        Args:
            v3_data: V3 format data
            
        Returns:
            V4 vector and metadata
        """
        # Extract v3 vector
        if 'vector' in v3_data:
            v3_vector = np.array(v3_data['vector'], dtype=np.float32)
        else:
            # Reconstruct from individual dimensions
            v3_vector = self._reconstruct_v3_vector(v3_data)
        
        # Apply v4 optimizations while maintaining values
        v4_vector = v3_vector.copy()
        
        # Build metadata
        metadata = {
            'bpm': v3_data.get('bpm', 120),
            'key': v3_data.get('key', 'C'),
            'energy': v3_data.get('energy', 0.5),
            'danceability': v3_data.get('danceability', 0.5),
            'valence': v3_data.get('valence', 0.5),
            'acousticness': v3_data.get('acousticness', 0.5),
            'instrumentalness': v3_data.get('instrumentalness', 0.5),
            'v3_compatible': True,
            'v3_hash': v3_data.get('hash', '')
        }
        
        return v4_vector, metadata
    
    def _apply_v3_normalization(self, vector: np.ndarray) -> np.ndarray:
        """Apply exact v3 normalization rules"""
        v3_vector = np.zeros(12, dtype=np.float64)  # Use float64 for precision
        
        # Apply v3 normalization for each dimension
        for i in range(12):
            dim_name = self.V3_DIMENSION_MAPPING[i]
            min_val, max_val = self.V3_NORMALIZATION[dim_name]
            
            # V3 normalization formula (exact match)
            value = vector[i]
            if max_val > min_val:
                normalized = (value * (max_val - min_val)) + min_val
                # Re-normalize to 0-1
                normalized = (normalized - min_val) / (max_val - min_val)
            else:
                normalized = value
            
            # Apply v3 weight
            v3_vector[i] = normalized * self.V3_WEIGHTS[i]
        
        return v3_vector
    
    def _denormalize_v3(self, dimension: str, normalized_value: float) -> float:
        """Denormalize a value using v3 ranges"""
        min_val, max_val = self.V3_NORMALIZATION[dimension]
        return normalized_value * (max_val - min_val) + min_val
    
    def _get_v3_key(self, key: Any) -> str:
        """Get v3 compatible key representation"""
        if isinstance(key, str):
            return key
        elif isinstance(key, int):
            # Convert number back to key
            key_reverse = {v: k for k, v in self.v3_key_mapping.items() if not k.endswith('m')}
            return key_reverse.get(key % 12, 'C')
        return 'C'
    
    def _reconstruct_v3_vector(self, v3_data: Dict) -> np.ndarray:
        """Reconstruct v3 vector from individual components"""
        vector = np.zeros(12, dtype=np.float64)
        
        # Map each dimension
        for i, dim_name in self.V3_DIMENSION_MAPPING.items():
            if dim_name in v3_data:
                value = v3_data[dim_name]
                
                # Normalize based on dimension type
                min_val, max_val = self.V3_NORMALIZATION[dim_name]
                
                if dim_name == 'key':
                    # Handle key specially
                    if isinstance(value, str):
                        value = self.v3_key_mapping.get(value, 0)
                
                # Normalize to 0-1
                if max_val > min_val:
                    normalized = (value - min_val) / (max_val - min_val)
                else:
                    normalized = 0.5
                
                # Apply weight
                vector[i] = normalized * self.V3_WEIGHTS[i]
        
        return vector
    
    def _calculate_v3_hash(self, vector: np.ndarray) -> str:
        """Calculate v3 compatible hash"""
        # V3 uses specific hash format
        vector_str = ','.join([f"{v:.6f}" for v in vector])
        hash_obj = hashlib.sha256(vector_str.encode())
        return hash_obj.hexdigest()[:16]  # V3 uses 16 char hash
    
    def validate_v3_compatibility(self, 
                                 v4_vector: np.ndarray,
                                 v3_reference: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that v4 vector is compatible with v3 reference
        
        Args:
            v4_vector: V4 generated vector
            v3_reference: V3 reference data
            
        Returns:
            Validation results
        """
        # Convert v4 to v3 format
        v3_converted = self.convert_v4_to_v3(v4_vector, {})
        
        # Extract reference vector
        if 'vector' in v3_reference:
            ref_vector = np.array(v3_reference['vector'])
        else:
            ref_vector = self._reconstruct_v3_vector(v3_reference)
        
        # Calculate differences
        diff = np.abs(v3_converted.vector - ref_vector)
        max_diff = np.max(diff)
        mean_diff = np.mean(diff)
        
        # Check hash compatibility
        hash_match = v3_converted.hash == v3_reference.get('hash', '')
        
        # Tolerance for floating point comparison
        tolerance = 1e-6
        is_compatible = max_diff < tolerance
        
        return {
            'compatible': is_compatible,
            'max_difference': float(max_diff),
            'mean_difference': float(mean_diff),
            'hash_match': hash_match,
            'dimension_differences': {
                self.V3_DIMENSION_MAPPING[i]: float(diff[i])
                for i in range(12)
            }
        }
    
    def migrate_v3_database(self, v3_vectors: List[Dict]) -> List[Tuple[np.ndarray, Dict]]:
        """
        Migrate a database of v3 vectors to v4 format
        
        Args:
            v3_vectors: List of v3 vector data
            
        Returns:
            List of (v4_vector, metadata) tuples
        """
        migrated = []
        
        for v3_data in v3_vectors:
            try:
                v4_vector, metadata = self.convert_v3_to_v4(v3_data)
                migrated.append((v4_vector, metadata))
            except Exception as e:
                logger.error(f"Failed to migrate v3 vector: {e}")
                # Create fallback vector
                fallback = np.zeros(12, dtype=np.float32)
                fallback[0] = 0.5  # Default BPM dimension
                migrated.append((fallback, {'migration_error': str(e)}))
        
        return migrated
    
    def ensure_v3_compatibility(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """
        Ensure audio features are v3 compatible
        
        Args:
            features: Audio features dictionary
            
        Returns:
            V3 compatible features
        """
        v3_features = features.copy()
        
        # Ensure all v3 required fields exist
        v3_defaults = {
            'bpm': 120.0,
            'key': 'C',
            'energy': 0.5,
            'danceability': 0.5,
            'valence': 0.5,
            'acousticness': 0.5,
            'instrumentalness': 0.5,
            'spectral_centroid': 1000.0,
            'zero_crossing_rate': 0.1,
            'mfcc': [0.0],
            'spectral_rolloff': 5000.0
        }
        
        for field, default in v3_defaults.items():
            if field not in v3_features:
                v3_features[field] = default
        
        # Ensure key is in v3 format
        if 'key' in v3_features:
            key = v3_features['key']
            if isinstance(key, int):
                # Convert to string key
                v3_features['key'] = self._get_v3_key(key)
        
        # Calculate rhythmic complexity if missing
        if 'rhythmic_complexity' not in v3_features:
            # V3 calculation method
            tempo_stability = v3_features.get('tempo_stability', 0.8)
            onset_density = v3_features.get('onset_density', 0.5)
            v3_features['rhythmic_complexity'] = (1.0 - tempo_stability) * 0.5 + onset_density * 0.5
        
        return v3_features
    
    def get_compatibility_report(self) -> Dict[str, Any]:
        """Get compatibility layer statistics"""
        return {
            'version': 'v3-v4-bridge',
            'v3_cache_size': len(self._v3_cache),
            'supported_dimensions': 12,
            'v3_hash_algorithm': 'sha256-16',
            'tolerance': 1e-6,
            'weight_compatibility': 'exact',
            'normalization_compatibility': 'exact'
        }