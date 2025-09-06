"""
Regional Influence Detector for HAMMS V4
Identifies geographical and cultural influences in music through spectral and rhythmic analysis
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class RegionalInfluence:
    """Represents a detected regional influence in music"""
    region: str
    confidence: float
    markers: List[str]
    sub_regions: List[str]
    characteristics: Dict[str, Any]


class RegionDetector:
    """
    Advanced regional influence detection system
    Analyzes audio features to identify geographical and cultural origins
    """
    
    # Comprehensive regional influence database
    REGIONAL_INFLUENCES = {
        'latin': {
            'genres': ['reggaeton', 'salsa', 'bachata', 'cumbia', 'merengue', 'latin_pop', 'bossa_nova'],
            'markers': ['clave_rhythm', 'montuno', 'tumbao', 'syncopation', 'call_response'],
            'instruments': ['congas', 'timbales', 'guiro', 'maracas', 'accordion', 'tres'],
            'tempo_range': (90, 180),
            'characteristic_keys': ['minor', 'phrygian', 'mixolydian']
        },
        'african': {
            'genres': ['afrobeat', 'amapiano', 'gqom', 'kwaito', 'highlife', 'soukous', 'mbalax'],
            'markers': ['polyrhythm', 'cross_rhythm', 'call_response', 'repetitive_patterns'],
            'instruments': ['djembe', 'kora', 'balafon', 'talking_drum', 'mbira'],
            'tempo_range': (100, 140),
            'characteristic_keys': ['pentatonic', 'blues_scale', 'natural_minor']
        },
        'asian': {
            'genres': ['k-pop', 'j-pop', 'bollywood', 'gamelan', 'c-pop', 'qawwali'],
            'markers': ['pentatonic_scales', 'microtones', 'ornamental_melody', 'drone'],
            'instruments': ['sitar', 'tabla', 'erhu', 'pipa', 'gamelan_ensemble', 'koto'],
            'tempo_range': (80, 160),
            'characteristic_keys': ['pentatonic', 'raga_scales', 'slendro', 'pelog']
        },
        'middle_eastern': {
            'genres': ['arabic_pop', 'persian_pop', 'turkish_pop', 'dabke', 'khaliji'],
            'markers': ['maqam_scales', 'quarter_tones', 'ornamental_vocals', 'complex_rhythm'],
            'instruments': ['oud', 'qanun', 'ney', 'darbuka', 'zurna', 'santoor'],
            'tempo_range': (100, 140),
            'characteristic_keys': ['maqam', 'hijaz', 'kurd', 'bayati']
        },
        'european': {
            'genres': ['euro_dance', 'uk_garage', 'french_house', 'italo_disco', 'schlager', 'folk'],
            'markers': ['four_on_floor', 'offbeat_bass', 'accordion_melody', 'waltz_rhythm'],
            'instruments': ['accordion', 'bagpipes', 'bouzouki', 'mandolin', 'hurdy_gurdy'],
            'tempo_range': (120, 140),
            'characteristic_keys': ['major', 'harmonic_minor', 'dorian']
        },
        'caribbean': {
            'genres': ['dancehall', 'soca', 'calypso', 'zouk', 'reggae', 'ska', 'mento'],
            'markers': ['one_drop', 'riddim', 'syncopation', 'offbeat_emphasis', 'steel_drums'],
            'instruments': ['steel_pan', 'djembe', 'cowbell', 'claves', 'guiro'],
            'tempo_range': (70, 160),
            'characteristic_keys': ['major', 'mixolydian', 'blues_scale']
        },
        'north_american': {
            'genres': ['hip_hop', 'trap', 'country', 'bluegrass', 'jazz', 'blues', 'rock'],
            'markers': ['swing_rhythm', 'blues_progression', 'trap_hi_hats', 'country_twang'],
            'instruments': ['banjo', 'harmonica', 'pedal_steel', 'fiddle', 'drumkit'],
            'tempo_range': (60, 180),
            'characteristic_keys': ['blues_scale', 'major', 'mixolydian', 'pentatonic']
        },
        'south_american': {
            'genres': ['samba', 'tango', 'forro', 'cumbia', 'andean', 'candombe'],
            'markers': ['samba_rhythm', 'tango_habanera', 'andean_pentatonic', 'syncopation'],
            'instruments': ['charango', 'panpipes', 'berimbau', 'cuica', 'bandoneon'],
            'tempo_range': (80, 160),
            'characteristic_keys': ['minor', 'harmonic_minor', 'pentatonic']
        },
        'oceanic': {
            'genres': ['pacific_reggae', 'aboriginal', 'maori', 'hawaiian'],
            'markers': ['slack_key', 'didgeridoo_drone', 'ukulele_strumming', 'vocal_harmony'],
            'instruments': ['ukulele', 'didgeridoo', 'pahu', 'toere', 'nose_flute'],
            'tempo_range': (60, 120),
            'characteristic_keys': ['major', 'natural_minor', 'pentatonic']
        },
        'nordic': {
            'genres': ['scandinavian_folk', 'nordic_jazz', 'viking_metal', 'swedish_pop'],
            'markers': ['drone_notes', 'parallel_fifths', 'modal_harmony', 'folk_rhythms'],
            'instruments': ['hardanger_fiddle', 'nyckelharpa', 'kantele', 'lur'],
            'tempo_range': (90, 140),
            'characteristic_keys': ['dorian', 'natural_minor', 'lydian']
        }
    }
    
    def __init__(self):
        """Initialize the regional influence detector"""
        self.detection_cache = {}
        
    def detect_regional_influences(
        self, 
        audio_features: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[RegionalInfluence]:
        """
        Detect regional influences in music
        
        Args:
            audio_features: Extracted audio features (spectral, rhythmic, tonal)
            metadata: Optional metadata (genre, artist origin, etc.)
            
        Returns:
            List of detected regional influences with confidence scores
        """
        influences = []
        
        # Analyze each regional category
        for region, characteristics in self.REGIONAL_INFLUENCES.items():
            confidence = self._calculate_regional_confidence(
                audio_features, 
                characteristics,
                metadata
            )
            
            if confidence > 0.3:  # Threshold for detection
                markers = self._identify_regional_markers(
                    audio_features,
                    characteristics
                )
                
                sub_regions = self._detect_sub_regions(
                    audio_features,
                    region,
                    characteristics
                )
                
                influence = RegionalInfluence(
                    region=region,
                    confidence=confidence,
                    markers=markers,
                    sub_regions=sub_regions,
                    characteristics=self._extract_characteristics(
                        audio_features,
                        characteristics
                    )
                )
                influences.append(influence)
        
        # Sort by confidence
        influences.sort(key=lambda x: x.confidence, reverse=True)
        
        return influences
    
    def _calculate_regional_confidence(
        self,
        audio_features: Dict[str, Any],
        characteristics: Dict[str, Any],
        metadata: Optional[Dict[str, Any]]
    ) -> float:
        """Calculate confidence score for regional influence"""
        scores = []
        
        # Genre matching
        if metadata and 'genre' in metadata:
            genre_score = self._match_genre(
                metadata['genre'],
                characteristics['genres']
            )
            scores.append(genre_score * 0.3)
        
        # Tempo matching
        if 'tempo' in audio_features:
            tempo_score = self._match_tempo(
                audio_features['tempo'],
                characteristics['tempo_range']
            )
            scores.append(tempo_score * 0.2)
        
        # Rhythmic pattern matching
        if 'rhythm_features' in audio_features:
            rhythm_score = self._match_rhythm_patterns(
                audio_features['rhythm_features'],
                characteristics['markers']
            )
            scores.append(rhythm_score * 0.25)
        
        # Harmonic/scale matching
        if 'harmonic_features' in audio_features:
            harmonic_score = self._match_harmonic_patterns(
                audio_features['harmonic_features'],
                characteristics['characteristic_keys']
            )
            scores.append(harmonic_score * 0.25)
        
        return sum(scores) if scores else 0.0
    
    def _match_genre(self, detected_genre: str, regional_genres: List[str]) -> float:
        """Match detected genre with regional genres"""
        detected_lower = detected_genre.lower()
        
        # Direct match
        if detected_lower in regional_genres:
            return 1.0
        
        # Partial match
        for genre in regional_genres:
            if genre in detected_lower or detected_lower in genre:
                return 0.7
        
        return 0.0
    
    def _match_tempo(self, tempo: float, tempo_range: Tuple[float, float]) -> float:
        """Match tempo with regional tempo range"""
        min_tempo, max_tempo = tempo_range
        
        if min_tempo <= tempo <= max_tempo:
            # Calculate how well it fits in the range
            range_center = (min_tempo + max_tempo) / 2
            distance = abs(tempo - range_center)
            max_distance = (max_tempo - min_tempo) / 2
            return 1.0 - (distance / max_distance) * 0.3
        
        # Outside range but close
        if tempo < min_tempo:
            distance = min_tempo - tempo
        else:
            distance = tempo - max_tempo
        
        if distance < 20:
            return 0.5 - (distance / 40)
        
        return 0.0
    
    def _match_rhythm_patterns(
        self,
        rhythm_features: Dict[str, Any],
        regional_markers: List[str]
    ) -> float:
        """Match rhythmic patterns with regional markers"""
        matches = 0
        total_markers = len(regional_markers)
        
        if total_markers == 0:
            return 0.0
        
        for marker in regional_markers:
            if self._has_rhythm_marker(rhythm_features, marker):
                matches += 1
        
        return matches / total_markers
    
    def _has_rhythm_marker(self, rhythm_features: Dict[str, Any], marker: str) -> bool:
        """Check if rhythm features contain a specific marker"""
        # Simplified rhythm marker detection
        # In production, this would use sophisticated pattern matching
        
        marker_patterns = {
            'clave_rhythm': lambda f: f.get('syncopation', 0) > 0.6,
            'polyrhythm': lambda f: f.get('polyrhythm_score', 0) > 0.5,
            'four_on_floor': lambda f: f.get('beat_regularity', 0) > 0.8,
            'swing_rhythm': lambda f: f.get('swing_factor', 0) > 0.3,
            'one_drop': lambda f: f.get('offbeat_emphasis', 0) > 0.6,
            'trap_hi_hats': lambda f: f.get('hihat_density', 0) > 0.7,
        }
        
        if marker in marker_patterns:
            return marker_patterns[marker](rhythm_features)
        
        return False
    
    def _match_harmonic_patterns(
        self,
        harmonic_features: Dict[str, Any],
        characteristic_keys: List[str]
    ) -> float:
        """Match harmonic patterns with characteristic keys/scales"""
        if 'scale' not in harmonic_features:
            return 0.0
        
        detected_scale = harmonic_features['scale'].lower()
        
        for key in characteristic_keys:
            if key in detected_scale or detected_scale in key:
                return 1.0
        
        # Check for related scales
        scale_families = {
            'major': ['ionian', 'major'],
            'minor': ['aeolian', 'natural_minor', 'harmonic_minor', 'melodic_minor'],
            'pentatonic': ['pentatonic', 'penta'],
            'blues': ['blues', 'blue'],
            'modal': ['dorian', 'phrygian', 'lydian', 'mixolydian', 'locrian']
        }
        
        for family, members in scale_families.items():
            if any(m in detected_scale for m in members):
                if family in str(characteristic_keys):
                    return 0.7
        
        return 0.0
    
    def _identify_regional_markers(
        self,
        audio_features: Dict[str, Any],
        characteristics: Dict[str, Any]
    ) -> List[str]:
        """Identify specific regional markers present in the audio"""
        markers = []
        
        # Check for rhythmic markers
        if 'rhythm_features' in audio_features:
            for marker in characteristics.get('markers', []):
                if self._has_rhythm_marker(audio_features['rhythm_features'], marker):
                    markers.append(marker)
        
        # Check for instrumental markers
        if 'instrument_detection' in audio_features:
            detected_instruments = audio_features['instrument_detection']
            for instrument in characteristics.get('instruments', []):
                if instrument in detected_instruments:
                    markers.append(f"instrument:{instrument}")
        
        return markers
    
    def _detect_sub_regions(
        self,
        audio_features: Dict[str, Any],
        region: str,
        characteristics: Dict[str, Any]
    ) -> List[str]:
        """Detect specific sub-regional influences"""
        sub_regions = []
        
        # Sub-regional detection logic
        sub_regional_map = {
            'latin': {
                'caribbean': ['reggaeton', 'salsa'],
                'brazilian': ['bossa_nova', 'samba'],
                'mexican': ['cumbia', 'mariachi'],
                'argentine': ['tango']
            },
            'african': {
                'west_african': ['afrobeat', 'highlife'],
                'south_african': ['amapiano', 'gqom', 'kwaito'],
                'north_african': ['rai', 'chaabi']
            },
            'asian': {
                'east_asian': ['k-pop', 'j-pop', 'c-pop'],
                'south_asian': ['bollywood', 'qawwali'],
                'southeast_asian': ['gamelan', 'thai_pop']
            }
        }
        
        if region in sub_regional_map:
            for sub_region, genres in sub_regional_map[region].items():
                if metadata and 'genre' in metadata:
                    if any(g in metadata['genre'].lower() for g in genres):
                        sub_regions.append(sub_region)
        
        return sub_regions
    
    def _extract_characteristics(
        self,
        audio_features: Dict[str, Any],
        regional_chars: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Extract specific characteristics for the detected region"""
        return {
            'detected_tempo': audio_features.get('tempo'),
            'expected_tempo_range': regional_chars.get('tempo_range'),
            'detected_scale': audio_features.get('harmonic_features', {}).get('scale'),
            'characteristic_scales': regional_chars.get('characteristic_keys'),
            'rhythmic_complexity': audio_features.get('rhythm_features', {}).get('complexity', 0),
            'detected_instruments': audio_features.get('instrument_detection', [])
        }
    
    def get_cultural_context(
        self,
        influences: List[RegionalInfluence]
    ) -> Dict[str, Any]:
        """Generate cultural context from detected influences"""
        if not influences:
            return {
                'primary_region': None,
                'cultural_blend': False,
                'context': 'No clear regional influence detected'
            }
        
        primary = influences[0]
        is_blend = len(influences) > 1 and influences[1].confidence > 0.4
        
        context = {
            'primary_region': primary.region,
            'primary_confidence': primary.confidence,
            'cultural_blend': is_blend,
            'blend_regions': [inf.region for inf in influences[:3]] if is_blend else [],
            'markers': primary.markers,
            'sub_regions': primary.sub_regions,
            'characteristics': primary.characteristics
        }
        
        # Generate descriptive context
        if is_blend:
            context['context'] = f"Cultural fusion of {primary.region} ({primary.confidence:.1%}) " \
                                f"with {influences[1].region} ({influences[1].confidence:.1%}) influences"
        else:
            context['context'] = f"Strong {primary.region} influence ({primary.confidence:.1%})"
        
        return context