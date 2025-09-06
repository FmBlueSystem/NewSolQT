"""
Cultural Fusion Analyzer for HAMMS V4
Detects and analyzes cultural blending and fusion elements in music
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Set
from dataclasses import dataclass
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class FusionElement:
    """Represents a detected cultural fusion element"""
    primary_culture: str
    secondary_cultures: List[str]
    fusion_level: float  # 0.0 = pure, 1.0 = maximum fusion
    fusion_type: str  # 'blend', 'juxtaposition', 'synthesis', 'appropriation'
    authenticity_score: float
    crossover_elements: List[str]
    innovation_score: float


@dataclass
class CulturalBlend:
    """Detailed analysis of cultural blending"""
    cultures: List[str]
    blend_ratio: Dict[str, float]
    interaction_type: str
    coherence_score: float
    market_crossover: bool


class FusionAnalyzer:
    """
    Advanced system for analyzing cultural fusion and cross-cultural elements in music
    """
    
    # Fusion type definitions
    FUSION_TYPES = {
        'blend': {
            'description': 'Seamless integration of cultural elements',
            'min_cultures': 2,
            'integration_threshold': 0.7,
            'examples': ['latin_jazz', 'afrobeat', 'indo_jazz']
        },
        'juxtaposition': {
            'description': 'Distinct cultural elements placed side by side',
            'min_cultures': 2,
            'integration_threshold': 0.3,
            'examples': ['world_music', 'ethno_electronic']
        },
        'synthesis': {
            'description': 'Creation of new style from multiple cultures',
            'min_cultures': 3,
            'integration_threshold': 0.8,
            'examples': ['bhangra_pop', 'reggaeton', 'k_pop']
        },
        'appropriation': {
            'description': 'Adoption of cultural elements into different context',
            'min_cultures': 2,
            'integration_threshold': 0.4,
            'examples': ['western_yoga_music', 'mainstream_reggae']
        }
    }
    
    # Cross-cultural fusion patterns
    FUSION_PATTERNS = {
        'afro_latin': {
            'cultures': ['african', 'latin'],
            'elements': ['polyrhythm', 'clave', 'call_response'],
            'genres': ['salsa', 'afro_cuban', 'samba'],
            'authenticity_weight': 0.9
        },
        'indo_western': {
            'cultures': ['asian', 'western'],
            'elements': ['raga_scales', 'western_harmony', 'tabla_beats'],
            'genres': ['indo_jazz', 'bollywood_pop', 'psychedelic'],
            'authenticity_weight': 0.7
        },
        'euro_african': {
            'cultures': ['european', 'african'],
            'elements': ['african_rhythm', 'european_harmony', 'electronic_production'],
            'genres': ['afrobeat', 'afro_house', 'gqom'],
            'authenticity_weight': 0.8
        },
        'asian_pop': {
            'cultures': ['asian', 'western_pop'],
            'elements': ['asian_melody', 'western_production', 'hybrid_language'],
            'genres': ['k_pop', 'j_pop', 'c_pop'],
            'authenticity_weight': 0.6
        },
        'caribbean_urban': {
            'cultures': ['caribbean', 'north_american'],
            'elements': ['caribbean_rhythm', 'hip_hop_production', 'patois'],
            'genres': ['dancehall', 'reggaeton', 'afrobeats'],
            'authenticity_weight': 0.85
        },
        'middle_eastern_electronic': {
            'cultures': ['middle_eastern', 'electronic'],
            'elements': ['maqam_scales', 'electronic_beats', 'traditional_instruments'],
            'genres': ['electro_dabke', 'oriental_house', 'arabic_trap'],
            'authenticity_weight': 0.7
        },
        'nordic_electronic': {
            'cultures': ['nordic', 'electronic'],
            'elements': ['folk_melodies', 'ambient_textures', 'nature_sounds'],
            'genres': ['nordic_house', 'scandinavian_techno'],
            'authenticity_weight': 0.75
        }
    }
    
    # Cultural authenticity markers
    AUTHENTICITY_MARKERS = {
        'traditional_instruments': 0.3,
        'native_language': 0.25,
        'authentic_rhythm_patterns': 0.2,
        'cultural_scales': 0.15,
        'production_techniques': 0.1
    }
    
    def __init__(self):
        """Initialize the fusion analyzer"""
        self.fusion_cache = {}
    
    def analyze_cultural_fusion(
        self,
        audio_features: Dict[str, Any],
        regional_influences: List[Any],  # RegionalInfluence objects
        metadata: Optional[Dict[str, Any]] = None
    ) -> FusionElement:
        """
        Analyze cultural fusion elements in music
        
        Args:
            audio_features: Extracted audio features
            regional_influences: Detected regional influences
            metadata: Optional metadata
            
        Returns:
            Detailed fusion analysis
        """
        if not regional_influences:
            return self._create_pure_culture_result()
        
        # Identify cultural components
        cultures = [inf.region for inf in regional_influences]
        culture_scores = {inf.region: inf.confidence for inf in regional_influences}
        
        # Analyze fusion characteristics
        fusion_level = self._calculate_fusion_level(culture_scores)
        fusion_type = self._determine_fusion_type(cultures, fusion_level, audio_features)
        
        # Identify crossover elements
        crossover_elements = self._identify_crossover_elements(
            audio_features,
            regional_influences
        )
        
        # Calculate authenticity
        authenticity = self._assess_cultural_authenticity(
            audio_features,
            regional_influences,
            metadata
        )
        
        # Calculate innovation score
        innovation = self._calculate_innovation_score(
            fusion_level,
            crossover_elements,
            fusion_type
        )
        
        # Determine primary and secondary cultures
        sorted_cultures = sorted(culture_scores.items(), key=lambda x: x[1], reverse=True)
        primary = sorted_cultures[0][0] if sorted_cultures else 'unknown'
        secondary = [c[0] for c in sorted_cultures[1:] if c[1] > 0.3]
        
        return FusionElement(
            primary_culture=primary,
            secondary_cultures=secondary,
            fusion_level=fusion_level,
            fusion_type=fusion_type,
            authenticity_score=authenticity,
            crossover_elements=crossover_elements,
            innovation_score=innovation
        )
    
    def _create_pure_culture_result(self) -> FusionElement:
        """Create result for music with no cultural fusion"""
        return FusionElement(
            primary_culture='unknown',
            secondary_cultures=[],
            fusion_level=0.0,
            fusion_type='pure',
            authenticity_score=1.0,
            crossover_elements=[],
            innovation_score=0.0
        )
    
    def _calculate_fusion_level(self, culture_scores: Dict[str, float]) -> float:
        """
        Calculate the level of cultural fusion
        0.0 = single culture, 1.0 = maximum fusion
        """
        if len(culture_scores) <= 1:
            return 0.0
        
        # Sort scores in descending order
        scores = sorted(culture_scores.values(), reverse=True)
        
        # Calculate fusion based on distribution of cultural influences
        primary_score = scores[0]
        secondary_scores = scores[1:]
        
        # Higher fusion when multiple cultures have similar influence
        fusion = 0.0
        
        for secondary in secondary_scores:
            # Weight decreases for each additional culture
            weight = 1.0 / (scores.index(secondary) + 1)
            fusion += (secondary / primary_score) * weight
        
        # Normalize to 0-1 range
        fusion = min(1.0, fusion / 2.0)
        
        # Bonus for balanced fusion
        if len(scores) >= 2:
            balance = 1.0 - abs(scores[0] - scores[1])
            fusion = fusion * 0.7 + balance * 0.3
        
        return fusion
    
    def _determine_fusion_type(
        self,
        cultures: List[str],
        fusion_level: float,
        audio_features: Dict[str, Any]
    ) -> str:
        """Determine the type of cultural fusion"""
        if fusion_level < 0.1:
            return 'pure'
        
        num_cultures = len(cultures)
        
        # Check integration level
        integration = self._calculate_integration_level(audio_features, cultures)
        
        # Determine type based on characteristics
        if num_cultures >= 3 and integration > 0.8:
            return 'synthesis'
        elif integration > 0.7:
            return 'blend'
        elif integration < 0.3:
            return 'juxtaposition'
        else:
            # Check for appropriation patterns
            if self._detect_appropriation_patterns(audio_features, cultures):
                return 'appropriation'
            return 'blend'
    
    def _calculate_integration_level(
        self,
        audio_features: Dict[str, Any],
        cultures: List[str]
    ) -> float:
        """Calculate how well cultural elements are integrated"""
        integration_score = 0.0
        
        # Check for smooth transitions between cultural elements
        if 'structure_analysis' in audio_features:
            structure = audio_features['structure_analysis']
            if structure.get('smooth_transitions', False):
                integration_score += 0.3
        
        # Check for hybrid instrumentation
        if 'instrument_detection' in audio_features:
            instruments = audio_features['instrument_detection']
            if self._has_hybrid_instrumentation(instruments, cultures):
                integration_score += 0.3
        
        # Check for blended rhythmic patterns
        if 'rhythm_features' in audio_features:
            if audio_features['rhythm_features'].get('polyrhythm_score', 0) > 0.5:
                integration_score += 0.2
        
        # Check for harmonic fusion
        if 'harmonic_features' in audio_features:
            if self._has_harmonic_fusion(audio_features['harmonic_features']):
                integration_score += 0.2
        
        return min(1.0, integration_score)
    
    def _has_hybrid_instrumentation(
        self,
        instruments: List[str],
        cultures: List[str]
    ) -> bool:
        """Check if instrumentation combines multiple cultural elements"""
        cultural_instruments = {
            'african': ['djembe', 'kora', 'balafon'],
            'latin': ['congas', 'timbales', 'tres'],
            'asian': ['sitar', 'tabla', 'erhu'],
            'middle_eastern': ['oud', 'qanun', 'ney'],
            'western': ['piano', 'guitar', 'drums']
        }
        
        found_cultures = set()
        for instrument in instruments:
            for culture, cult_instruments in cultural_instruments.items():
                if instrument in cult_instruments:
                    found_cultures.add(culture)
        
        return len(found_cultures) >= 2
    
    def _has_harmonic_fusion(self, harmonic_features: Dict[str, Any]) -> bool:
        """Check for harmonic fusion patterns"""
        # Check for mixed scale systems
        if 'scale_type' in harmonic_features:
            scale = harmonic_features['scale_type']
            fusion_scales = ['chromatic', 'mixed', 'hybrid', 'exotic']
            if any(s in scale.lower() for s in fusion_scales):
                return True
        
        # Check for unusual progressions
        if 'progression_complexity' in harmonic_features:
            return harmonic_features['progression_complexity'] > 0.7
        
        return False
    
    def _detect_appropriation_patterns(
        self,
        audio_features: Dict[str, Any],
        cultures: List[str]
    ) -> bool:
        """Detect potential cultural appropriation patterns"""
        # Simplified detection - looks for surface-level adoption
        # without deep integration
        
        # Check for superficial use of cultural elements
        if 'production_features' in audio_features:
            prod = audio_features['production_features']
            if prod.get('commercial_polish', 0) > 0.8:
                # High commercial polish with cultural elements
                # might indicate appropriation
                return True
        
        return False
    
    def _identify_crossover_elements(
        self,
        audio_features: Dict[str, Any],
        regional_influences: List[Any]
    ) -> List[str]:
        """Identify specific crossover elements between cultures"""
        crossover_elements = []
        
        # Check for known fusion patterns
        cultures = [inf.region for inf in regional_influences]
        for pattern_name, pattern_data in self.FUSION_PATTERNS.items():
            if all(c in cultures for c in pattern_data['cultures']):
                crossover_elements.extend(pattern_data['elements'])
        
        # Check for rhythmic crossover
        if 'rhythm_features' in audio_features:
            rhythm = audio_features['rhythm_features']
            if rhythm.get('polyrhythm_score', 0) > 0.5:
                crossover_elements.append('polyrhythmic_fusion')
            if rhythm.get('syncopation', 0) > 0.6:
                crossover_elements.append('syncopated_blend')
        
        # Check for melodic crossover
        if 'melodic_features' in audio_features:
            melody = audio_features['melodic_features']
            if melody.get('ornamental_score', 0) > 0.5:
                crossover_elements.append('ornamental_melody')
        
        # Check for production crossover
        if 'production_features' in audio_features:
            prod = audio_features['production_features']
            if prod.get('traditional_modern_blend', 0) > 0.5:
                crossover_elements.append('traditional_modern_production')
        
        return list(set(crossover_elements))  # Remove duplicates
    
    def _assess_cultural_authenticity(
        self,
        audio_features: Dict[str, Any],
        regional_influences: List[Any],
        metadata: Optional[Dict[str, Any]]
    ) -> float:
        """
        Assess the cultural authenticity of the fusion
        1.0 = highly authentic, 0.0 = inauthentic
        """
        authenticity_score = 0.0
        
        # Check for traditional instruments
        if 'instrument_detection' in audio_features:
            instruments = audio_features['instrument_detection']
            traditional_score = self._check_traditional_instruments(
                instruments,
                regional_influences
            )
            authenticity_score += traditional_score * self.AUTHENTICITY_MARKERS['traditional_instruments']
        
        # Check for native language
        if metadata and 'language' in metadata:
            if self._is_native_language(metadata['language'], regional_influences):
                authenticity_score += self.AUTHENTICITY_MARKERS['native_language']
        
        # Check for authentic rhythm patterns
        if 'rhythm_features' in audio_features:
            rhythm_score = self._check_authentic_rhythms(
                audio_features['rhythm_features'],
                regional_influences
            )
            authenticity_score += rhythm_score * self.AUTHENTICITY_MARKERS['authentic_rhythm_patterns']
        
        # Check for cultural scales
        if 'harmonic_features' in audio_features:
            scale_score = self._check_cultural_scales(
                audio_features['harmonic_features'],
                regional_influences
            )
            authenticity_score += scale_score * self.AUTHENTICITY_MARKERS['cultural_scales']
        
        # Check production techniques
        if 'production_features' in audio_features:
            prod_score = self._check_production_authenticity(
                audio_features['production_features'],
                regional_influences
            )
            authenticity_score += prod_score * self.AUTHENTICITY_MARKERS['production_techniques']
        
        # Apply fusion pattern weights
        for pattern_name, pattern_data in self.FUSION_PATTERNS.items():
            cultures = [inf.region for inf in regional_influences]
            if all(c in cultures for c in pattern_data['cultures']):
                authenticity_score *= pattern_data['authenticity_weight']
                break
        
        return min(1.0, authenticity_score)
    
    def _check_traditional_instruments(
        self,
        instruments: List[str],
        regional_influences: List[Any]
    ) -> float:
        """Check for presence of traditional instruments"""
        traditional_count = 0
        total_expected = 0
        
        for influence in regional_influences:
            if hasattr(influence, 'characteristics'):
                expected_instruments = influence.characteristics.get('detected_instruments', [])
                total_expected += len(expected_instruments)
                for inst in expected_instruments:
                    if inst in instruments:
                        traditional_count += 1
        
        if total_expected == 0:
            return 0.5  # Neutral if no expected instruments
        
        return traditional_count / total_expected
    
    def _is_native_language(
        self,
        language: str,
        regional_influences: List[Any]
    ) -> bool:
        """Check if language matches cultural regions"""
        language_map = {
            'latin': ['spanish', 'portuguese'],
            'african': ['swahili', 'yoruba', 'zulu'],
            'asian': ['mandarin', 'hindi', 'japanese', 'korean'],
            'middle_eastern': ['arabic', 'persian', 'turkish'],
            'caribbean': ['patois', 'creole']
        }
        
        for influence in regional_influences:
            if influence.region in language_map:
                if language.lower() in language_map[influence.region]:
                    return True
        
        return False
    
    def _check_authentic_rhythms(
        self,
        rhythm_features: Dict[str, Any],
        regional_influences: List[Any]
    ) -> float:
        """Check for authentic rhythmic patterns"""
        authenticity = 0.0
        
        for influence in regional_influences:
            if hasattr(influence, 'markers'):
                for marker in influence.markers:
                    if 'rhythm' in marker or 'beat' in marker:
                        # Simplified check - in production would be more sophisticated
                        authenticity += 0.5
        
        return min(1.0, authenticity)
    
    def _check_cultural_scales(
        self,
        harmonic_features: Dict[str, Any],
        regional_influences: List[Any]
    ) -> float:
        """Check for culturally authentic scales"""
        if 'scale' not in harmonic_features:
            return 0.5
        
        detected_scale = harmonic_features['scale'].lower()
        
        for influence in regional_influences:
            if hasattr(influence, 'characteristics'):
                expected_scales = influence.characteristics.get('characteristic_scales', [])
                for scale in expected_scales:
                    if scale in detected_scale:
                        return 1.0
        
        return 0.0
    
    def _check_production_authenticity(
        self,
        production_features: Dict[str, Any],
        regional_influences: List[Any]
    ) -> float:
        """Check production authenticity"""
        # Check if production maintains cultural characteristics
        # vs overly commercialized
        
        commercial_score = production_features.get('commercial_polish', 0.5)
        traditional_elements = production_features.get('traditional_elements', 0.5)
        
        # Higher authenticity with less commercial polish
        # and more traditional elements
        authenticity = (1.0 - commercial_score * 0.3) * traditional_elements
        
        return authenticity
    
    def _calculate_innovation_score(
        self,
        fusion_level: float,
        crossover_elements: List[str],
        fusion_type: str
    ) -> float:
        """Calculate innovation score for the fusion"""
        innovation = 0.0
        
        # Base score from fusion level
        innovation += fusion_level * 0.4
        
        # Score from unique crossover elements
        unique_elements = len(set(crossover_elements))
        innovation += min(0.3, unique_elements * 0.05)
        
        # Bonus for synthesis type (most innovative)
        if fusion_type == 'synthesis':
            innovation += 0.3
        elif fusion_type == 'blend':
            innovation += 0.2
        elif fusion_type == 'juxtaposition':
            innovation += 0.1
        
        return min(1.0, innovation)
    
    def analyze_cultural_blend(
        self,
        fusion_element: FusionElement,
        audio_features: Dict[str, Any]
    ) -> CulturalBlend:
        """Analyze the detailed cultural blend"""
        cultures = [fusion_element.primary_culture] + fusion_element.secondary_cultures
        
        # Calculate blend ratios
        blend_ratio = self._calculate_blend_ratios(cultures, audio_features)
        
        # Determine interaction type
        interaction_type = self._determine_interaction_type(
            fusion_element.fusion_type,
            fusion_element.fusion_level
        )
        
        # Calculate coherence
        coherence = self._calculate_blend_coherence(
            cultures,
            fusion_element.crossover_elements
        )
        
        # Check market crossover potential
        market_crossover = self._assess_market_crossover(
            fusion_element,
            coherence
        )
        
        return CulturalBlend(
            cultures=cultures,
            blend_ratio=blend_ratio,
            interaction_type=interaction_type,
            coherence_score=coherence,
            market_crossover=market_crossover
        )
    
    def _calculate_blend_ratios(
        self,
        cultures: List[str],
        audio_features: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate the ratio of each culture in the blend"""
        ratios = {}
        total = 0
        
        # Simplified calculation - in production would analyze
        # specific cultural markers in detail
        for i, culture in enumerate(cultures):
            # Primary culture gets higher weight
            weight = 1.0 / (i + 1)
            ratios[culture] = weight
            total += weight
        
        # Normalize to sum to 1.0
        for culture in ratios:
            ratios[culture] /= total
        
        return ratios
    
    def _determine_interaction_type(
        self,
        fusion_type: str,
        fusion_level: float
    ) -> str:
        """Determine how cultures interact in the music"""
        if fusion_type == 'synthesis':
            return 'transformative'
        elif fusion_type == 'blend':
            return 'integrative'
        elif fusion_type == 'juxtaposition':
            return 'contrastive'
        elif fusion_type == 'appropriation':
            return 'adoptive'
        else:
            return 'singular'
    
    def _calculate_blend_coherence(
        self,
        cultures: List[str],
        crossover_elements: List[str]
    ) -> float:
        """Calculate how coherent the cultural blend is"""
        # Check if cultures naturally blend well
        compatible_pairs = [
            {'african', 'latin'},
            {'asian', 'western'},
            {'caribbean', 'north_american'},
            {'middle_eastern', 'european'}
        ]
        
        coherence = 0.5  # Base coherence
        
        # Check for compatible culture pairs
        culture_set = set(cultures)
        for pair in compatible_pairs:
            if len(culture_set.intersection(pair)) >= 2:
                coherence += 0.2
        
        # More crossover elements indicate better integration
        if len(crossover_elements) > 5:
            coherence += 0.3
        elif len(crossover_elements) > 2:
            coherence += 0.15
        
        return min(1.0, coherence)
    
    def _assess_market_crossover(
        self,
        fusion_element: FusionElement,
        coherence: float
    ) -> bool:
        """Assess if the fusion has market crossover potential"""
        # High coherence, moderate fusion, and good authenticity
        # indicate crossover potential
        
        crossover_score = (
            coherence * 0.4 +
            fusion_element.fusion_level * 0.3 +
            fusion_element.authenticity_score * 0.3
        )
        
        return crossover_score > 0.6
    
    def get_fusion_description(self, fusion_element: FusionElement) -> str:
        """Generate human-readable description of the fusion"""
        if fusion_element.fusion_level < 0.1:
            return f"Pure {fusion_element.primary_culture} music with no significant fusion"
        
        desc_parts = []
        
        # Primary description
        if fusion_element.fusion_type == 'synthesis':
            desc_parts.append(f"Innovative synthesis creating new style from ")
        elif fusion_element.fusion_type == 'blend':
            desc_parts.append(f"Seamless blend of ")
        elif fusion_element.fusion_type == 'juxtaposition':
            desc_parts.append(f"Contrasting juxtaposition of ")
        else:
            desc_parts.append(f"Fusion of ")
        
        # Cultures
        if fusion_element.secondary_cultures:
            cultures_str = f"{fusion_element.primary_culture} with {', '.join(fusion_element.secondary_cultures)}"
        else:
            cultures_str = fusion_element.primary_culture
        
        desc_parts.append(cultures_str)
        
        # Authenticity note
        if fusion_element.authenticity_score > 0.8:
            desc_parts.append(" maintaining high cultural authenticity")
        elif fusion_element.authenticity_score < 0.4:
            desc_parts.append(" with commercialized interpretation")
        
        # Innovation note
        if fusion_element.innovation_score > 0.7:
            desc_parts.append(" showing significant innovation")
        
        return ''.join(desc_parts)