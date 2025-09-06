#!/usr/bin/env python3
"""
MixedInKey-aware Audio Analyzer
Detects and uses pre-analyzed MixedInKey data instead of recalculating
"""

import time
import numpy as np
from typing import Dict, Optional, Tuple, Any
from pathlib import Path
from metadata_extractor import MetadataExtractor
from hamms_analyzer import HAMMSAnalyzer
from utils.logger import setup_logger

logger = setup_logger(__name__)


class MixedInKeyAwareAnalyzer:
    """Audio analyzer that respects MixedInKey pre-analyzed data"""
    
    # Camelot Wheel mapping (complete 24 keys)
    CAMELOT_TO_KEY = {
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
    
    # Reverse mapping
    KEY_TO_CAMELOT = {v: k for k, v in CAMELOT_TO_KEY.items()}
    
    def __init__(self):
        """Initialize the MixedInKey-aware analyzer"""
        self.hamms_analyzer = HAMMSAnalyzer()
        
    def analyze_file(self, file_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Analyze audio file, preferring MixedInKey data when available
        
        Args:
            file_path: Path to audio file
            metadata: Pre-extracted metadata (optional)
            
        Returns:
            Dict with analysis results including source confidence
        """
        start_time = time.time()
        
        # Extract metadata if not provided
        if metadata is None:
            metadata = MetadataExtractor.extract_metadata(file_path, with_pixmap=False)
        
        # Check for MixedInKey data
        has_mixedinkey = self._detect_mixedinkey(metadata)
        
        if has_mixedinkey:
            logger.info(f"Using MixedInKey data for: {Path(file_path).name}")
            result = self._process_mixedinkey_data(metadata)
            result['analysis_source'] = 'mixedinkey'
            result['source_confidence'] = 0.95  # High confidence for professional analysis
            result['analysis_time'] = time.time() - start_time
            
            # Validate and normalize the data
            result = self._validate_and_normalize(result)
            
            logger.debug(f"MixedInKey analysis completed in {result['analysis_time']:.2f}s")
            return result
        else:
            logger.info(f"No MixedInKey data found, calculating for: {Path(file_path).name}")
            # Fall back to librosa calculation
            result = self._calculate_with_librosa(file_path)
            result['analysis_source'] = 'hamms'
            result['source_confidence'] = 0.7  # Lower confidence for calculated
            result['analysis_time'] = time.time() - start_time
            
            logger.debug(f"HAMMS calculation completed in {result['analysis_time']:.2f}s")
            return result
    
    def _detect_mixedinkey(self, metadata: Dict) -> bool:
        """
        Detect if file has MixedInKey tags
        
        Args:
            metadata: Extracted metadata dict
            
        Returns:
            True if MixedInKey data is present
        """
        # Check for MixedInKey specific tags
        has_bpm = metadata.get('BPM') is not None
        has_key = metadata.get('INITIALKEY') is not None
        has_energy = metadata.get('ENERGYLEVEL') is not None
        
        # MixedInKey files typically have at least BPM and Key
        return has_bpm and has_key
    
    def _process_mixedinkey_data(self, metadata: Dict) -> Dict[str, Any]:
        """
        Process and normalize MixedInKey data
        
        Args:
            metadata: Metadata with MixedInKey tags
            
        Returns:
            Normalized analysis data
        """
        result = {}
        
        # Extract BPM (already a float from metadata extractor)
        bpm = metadata.get('BPM')
        if bpm:
            result['bpm'] = self._validate_bpm(float(bpm))
        
        # Extract and convert Camelot key
        camelot_key = metadata.get('INITIALKEY')
        if camelot_key:
            result['camelot'] = str(camelot_key).upper()
            result['key'] = self.CAMELOT_TO_KEY.get(result['camelot'], 'Am')
        
        # Extract and normalize energy (1-10 scale to 0.0-1.0)
        energy = metadata.get('ENERGYLEVEL')
        if energy:
            try:
                energy_int = int(energy)
                result['energy_level'] = energy_int / 10.0  # Normalize to 0.0-1.0
            except (ValueError, TypeError):
                result['energy_level'] = 0.5  # Default middle energy
        
        # Add other metadata
        result['title'] = metadata.get('title', 'Unknown')
        result['artist'] = metadata.get('artist', 'Unknown')
        result['album'] = metadata.get('album', 'Unknown')
        result['genre'] = metadata.get('genre', 'Unknown')
        result['duration'] = metadata.get('duration', 0)
        
        # Parse comment field for additional MixedInKey data
        comment = metadata.get('comment', '')
        if comment:
            additional_data = self._parse_mixedinkey_comment(comment)
            result.update(additional_data)
        
        return result
    
    def _parse_mixedinkey_comment(self, comment: str) -> Dict[str, Any]:
        """
        Parse MixedInKey data from comment field
        Format: "8A - Energy 7" or similar
        
        Args:
            comment: Comment field text
            
        Returns:
            Parsed data dict
        """
        data = {}
        
        if not comment:
            return data
        
        comment_upper = comment.upper()
        
        # Try to extract Camelot key from comment
        import re
        camelot_pattern = r'([1-9]|1[0-2])[AB]'
        camelot_match = re.search(camelot_pattern, comment_upper)
        if camelot_match:
            data['camelot_from_comment'] = camelot_match.group()
        
        # Try to extract energy level
        energy_pattern = r'ENERGY\s*(\d+)'
        energy_match = re.search(energy_pattern, comment_upper)
        if energy_match:
            try:
                energy = int(energy_match.group(1))
                data['energy_from_comment'] = energy / 10.0
            except ValueError:
                pass
        
        return data
    
    def _validate_bpm(self, bpm: float, genre_hint: Optional[str] = None) -> float:
        """
        Validate and adjust BPM for half-time/double-time
        
        Args:
            bpm: Original BPM value
            genre_hint: Genre for context-aware adjustment
            
        Returns:
            Validated BPM
        """
        if bpm < 60:
            # Very slow, probably half-time notation
            return bpm * 2
        elif bpm > 200:
            # Very fast, probably double-time notation
            return bpm / 2
        elif 70 <= bpm <= 90 and genre_hint and "drum" in genre_hint.lower() and "bass" in genre_hint.lower():
            # D&B often written in half-time (85 BPM = 170 BPM)
            return bpm * 2
        elif 160 <= bpm <= 180 and genre_hint and "dubstep" in genre_hint.lower():
            # Dubstep often written in double-time (170 BPM = 85 BPM)
            return bpm / 2
        
        return bpm
    
    def _validate_and_normalize(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and normalize all analysis data
        
        Args:
            result: Raw analysis result
            
        Returns:
            Validated and normalized result
        """
        # Ensure BPM is in valid range
        if 'bpm' in result:
            result['bpm'] = np.clip(result['bpm'], 60, 200)
        
        # Ensure energy is in valid range
        if 'energy_level' in result:
            result['energy_level'] = np.clip(result['energy_level'], 0.0, 1.0)
        
        # Ensure required fields have defaults
        result.setdefault('bpm', 120.0)
        result.setdefault('key', 'Am')
        result.setdefault('camelot', '8A')
        result.setdefault('energy_level', 0.5)
        result.setdefault('danceability', 0.5)
        result.setdefault('valence', 0.5)
        
        return result
    
    def _calculate_with_librosa(self, file_path: str) -> Dict[str, Any]:
        """
        Calculate audio features using librosa (fallback when no MixedInKey data)
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Calculated analysis data
        """
        try:
            import librosa
            import warnings
            warnings.filterwarnings('ignore', category=UserWarning)
            
            # Load audio with librosa
            y, sr = librosa.load(file_path, sr=None, duration=60)  # Analyze first 60 seconds
            
            # Calculate tempo (BPM)
            tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
            bpm = float(tempo)
            
            # Calculate energy (RMS)
            rms = librosa.feature.rms(y=y)
            energy = float(np.mean(rms))
            energy_normalized = np.clip(energy * 10, 0.0, 1.0)  # Normalize to 0-1
            
            # Estimate key using chroma features
            chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
            key_index = np.argmax(np.mean(chroma, axis=1))
            
            # Map to musical keys
            keys = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
            estimated_key = keys[key_index]
            
            # Determine major/minor (simplified)
            # This is a very basic heuristic
            major_profile = np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])
            minor_profile = np.array([1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0])
            
            chroma_vector = np.mean(chroma, axis=1)
            major_corr = np.corrcoef(chroma_vector, np.roll(major_profile, key_index))[0, 1]
            minor_corr = np.corrcoef(chroma_vector, np.roll(minor_profile, key_index))[0, 1]
            
            if minor_corr > major_corr:
                estimated_key = estimated_key + 'm'
            
            # Convert to Camelot
            camelot = self.KEY_TO_CAMELOT.get(estimated_key, '8A')
            
            # Calculate additional features
            spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)
            zero_crossing_rate = librosa.feature.zero_crossing_rate(y)
            
            return {
                'bpm': self._validate_bpm(bpm),
                'key': estimated_key,
                'camelot': camelot,
                'energy_level': energy_normalized,
                'danceability': np.clip(energy_normalized * 1.2, 0.0, 1.0),
                'valence': 0.5,  # Neutral, would need more complex analysis
                'spectral_centroid': float(np.mean(spectral_centroid)) / sr,
                'spectral_rolloff': float(np.mean(spectral_rolloff)) / sr,
                'zero_crossing_rate': float(np.mean(zero_crossing_rate))
            }
            
        except ImportError:
            logger.error("Librosa not installed. Cannot calculate audio features.")
            # Return defaults
            return {
                'bpm': 120.0,
                'key': 'Am',
                'camelot': '8A',
                'energy_level': 0.5,
                'danceability': 0.5,
                'valence': 0.5
            }
        except Exception as e:
            logger.error(f"Error calculating audio features: {e}")
            # Return defaults
            return {
                'bpm': 120.0,
                'key': 'Am',
                'camelot': '8A',
                'energy_level': 0.5,
                'danceability': 0.5,
                'valence': 0.5
            }
    
    def normalize_mixedinkey_data(self, metadata: Dict) -> Dict[str, Any]:
        """
        Public method to normalize MixedInKey data from metadata
        Used by HAMMS analyzer for integration
        
        Args:
            metadata: Raw metadata with MixedInKey tags
            
        Returns:
            Normalized data suitable for HAMMS
        """
        if self._detect_mixedinkey(metadata):
            return self._process_mixedinkey_data(metadata)
        return {}