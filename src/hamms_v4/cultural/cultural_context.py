"""
Cultural Context Integration Module for HAMMS V4
Integrates all cultural analysis components for comprehensive contextual understanding
"""

import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import logging
import json

from .region_detector import RegionDetector, RegionalInfluence
from .era_classifier import EraClassifier, MusicalEra
from .fusion_analyzer import FusionAnalyzer, FusionElement, CulturalBlend

logger = logging.getLogger(__name__)


@dataclass
class CulturalContext:
    """Complete cultural context analysis result"""
    # Regional Analysis
    regional_influences: List[RegionalInfluence]
    primary_region: str
    regional_confidence: float
    
    # Temporal Analysis
    musical_era: MusicalEra
    temporal_context: Dict[str, Any]
    
    # Fusion Analysis
    fusion_element: FusionElement
    cultural_blend: Optional[CulturalBlend]
    
    # Integrated Scores
    cultural_richness: float  # 0-1 scale
    historical_significance: float  # 0-1 scale
    innovation_index: float  # 0-1 scale
    authenticity_rating: float  # 0-1 scale
    
    # HAMMS Dimension 15
    hamms_cultural_dimension: float  # 0-100 scale
    
    # Descriptive Context
    summary: str
    detailed_analysis: Dict[str, Any]
    recommendations: List[str]
    
    # Metadata
    analysis_timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    confidence_level: str = 'high'  # 'low', 'medium', 'high'


class CulturalContextAnalyzer:
    """
    Master class for comprehensive cultural context analysis
    Integrates regional, temporal, and fusion analysis for HAMMS V4
    """
    
    def __init__(self):
        """Initialize all cultural analysis components"""
        self.region_detector = RegionDetector()
        self.era_classifier = EraClassifier()
        self.fusion_analyzer = FusionAnalyzer()
        
        # Cache for repeated analyses
        self.context_cache = {}
    
    def analyze_cultural_context(
        self,
        audio_features: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> CulturalContext:
        """
        Perform comprehensive cultural context analysis
        
        Args:
            audio_features: Complete audio feature set
            metadata: Optional metadata (genre, artist, year, etc.)
            
        Returns:
            Complete cultural context analysis
        """
        # Check cache
        cache_key = self._generate_cache_key(audio_features, metadata)
        if cache_key in self.context_cache:
            logger.debug("Returning cached cultural context")
            return self.context_cache[cache_key]
        
        try:
            # Regional Analysis
            regional_influences = self.region_detector.detect_regional_influences(
                audio_features,
                metadata
            )
            
            # Temporal Analysis
            musical_era = self.era_classifier.classify_era(
                audio_features,
                metadata
            )
            
            # Fusion Analysis
            fusion_element = self.fusion_analyzer.analyze_cultural_fusion(
                audio_features,
                regional_influences,
                metadata
            )
            
            # Cultural Blend Analysis (if fusion detected)
            cultural_blend = None
            if fusion_element.fusion_level > 0.2:
                cultural_blend = self.fusion_analyzer.analyze_cultural_blend(
                    fusion_element,
                    audio_features
                )
            
            # Calculate integrated scores
            cultural_richness = self._calculate_cultural_richness(
                regional_influences,
                fusion_element
            )
            
            historical_significance = self._calculate_historical_significance(
                musical_era,
                regional_influences
            )
            
            innovation_index = self._calculate_innovation_index(
                fusion_element,
                musical_era,
                audio_features
            )
            
            authenticity_rating = self._calculate_authenticity_rating(
                fusion_element,
                regional_influences,
                musical_era
            )
            
            # Calculate HAMMS Dimension 15 (Cultural Context)
            hamms_cultural = self._calculate_hamms_cultural_dimension(
                cultural_richness,
                historical_significance,
                innovation_index,
                authenticity_rating
            )
            
            # Generate descriptive context
            summary = self._generate_summary(
                regional_influences,
                musical_era,
                fusion_element
            )
            
            detailed_analysis = self._generate_detailed_analysis(
                regional_influences,
                musical_era,
                fusion_element,
                cultural_blend
            )
            
            recommendations = self._generate_recommendations(
                regional_influences,
                musical_era,
                fusion_element
            )
            
            # Determine confidence level
            confidence_level = self._determine_confidence_level(
                regional_influences,
                musical_era,
                fusion_element
            )
            
            # Create result
            context = CulturalContext(
                regional_influences=regional_influences,
                primary_region=regional_influences[0].region if regional_influences else 'unknown',
                regional_confidence=regional_influences[0].confidence if regional_influences else 0.0,
                musical_era=musical_era,
                temporal_context=self.era_classifier.get_temporal_context(musical_era),
                fusion_element=fusion_element,
                cultural_blend=cultural_blend,
                cultural_richness=cultural_richness,
                historical_significance=historical_significance,
                innovation_index=innovation_index,
                authenticity_rating=authenticity_rating,
                hamms_cultural_dimension=hamms_cultural,
                summary=summary,
                detailed_analysis=detailed_analysis,
                recommendations=recommendations,
                confidence_level=confidence_level
            )
            
            # Cache result
            self.context_cache[cache_key] = context
            
            return context
            
        except Exception as e:
            logger.error(f"Error in cultural context analysis: {str(e)}")
            return self._create_default_context()
    
    def _generate_cache_key(
        self,
        audio_features: Dict[str, Any],
        metadata: Optional[Dict[str, Any]]
    ) -> str:
        """Generate cache key for analysis results"""
        # Create a simplified key from main features
        key_parts = []
        
        if 'tempo' in audio_features:
            key_parts.append(f"t{int(audio_features['tempo'])}")
        
        if metadata:
            if 'genre' in metadata:
                key_parts.append(f"g{metadata['genre']}")
            if 'year' in metadata:
                key_parts.append(f"y{metadata['year']}")
        
        return '_'.join(key_parts) if key_parts else 'unknown'
    
    def _calculate_cultural_richness(
        self,
        regional_influences: List[RegionalInfluence],
        fusion_element: FusionElement
    ) -> float:
        """Calculate cultural richness score"""
        richness = 0.0
        
        # Number of detected cultures
        num_cultures = len(regional_influences)
        richness += min(0.3, num_cultures * 0.1)
        
        # Fusion level contributes to richness
        richness += fusion_element.fusion_level * 0.3
        
        # Diversity of crossover elements
        num_crossover = len(fusion_element.crossover_elements)
        richness += min(0.2, num_crossover * 0.04)
        
        # Confidence in primary culture
        if regional_influences:
            richness += regional_influences[0].confidence * 0.2
        
        return min(1.0, richness)
    
    def _calculate_historical_significance(
        self,
        musical_era: MusicalEra,
        regional_influences: List[RegionalInfluence]
    ) -> float:
        """Calculate historical significance score"""
        significance = 0.0
        
        # Era significance
        era_weights = {
            '1950s': 0.9,  # Birth of modern music
            '1960s': 0.95,  # Revolutionary period
            '1970s': 0.85,  # Golden age
            '1980s': 0.7,  # Digital revolution
            '1990s': 0.6,  # Alternative era
            '2000s': 0.5,  # Digital transition
            '2010s': 0.4,  # Streaming era
            '2020s': 0.3   # Contemporary
        }
        
        era_weight = era_weights.get(musical_era.decade, 0.5)
        significance += era_weight * musical_era.confidence * 0.5
        
        # Regional cultural importance
        culturally_significant_regions = {
            'african': 0.9,  # Root of many genres
            'latin': 0.8,
            'caribbean': 0.8,
            'north_american': 0.7,
            'european': 0.6
        }
        
        if regional_influences:
            region_weight = culturally_significant_regions.get(
                regional_influences[0].region,
                0.5
            )
            significance += region_weight * 0.5
        
        return min(1.0, significance)
    
    def _calculate_innovation_index(
        self,
        fusion_element: FusionElement,
        musical_era: MusicalEra,
        audio_features: Dict[str, Any]
    ) -> float:
        """Calculate innovation index"""
        innovation = fusion_element.innovation_score * 0.5
        
        # Contemporary music gets innovation bonus
        if musical_era.decade in ['2010s', '2020s']:
            innovation += 0.2
        
        # Production innovation
        if 'production_features' in audio_features:
            prod = audio_features['production_features']
            if prod.get('experimental_score', 0) > 0.6:
                innovation += 0.15
            if prod.get('unique_elements', 0) > 3:
                innovation += 0.15
        
        return min(1.0, innovation)
    
    def _calculate_authenticity_rating(
        self,
        fusion_element: FusionElement,
        regional_influences: List[RegionalInfluence],
        musical_era: MusicalEra
    ) -> float:
        """Calculate overall authenticity rating"""
        # Base from fusion analysis
        authenticity = fusion_element.authenticity_score * 0.6
        
        # Regional confidence adds to authenticity
        if regional_influences:
            authenticity += regional_influences[0].confidence * 0.2
        
        # Era confidence adds to authenticity
        authenticity += musical_era.confidence * 0.2
        
        return min(1.0, authenticity)
    
    def _calculate_hamms_cultural_dimension(
        self,
        cultural_richness: float,
        historical_significance: float,
        innovation_index: float,
        authenticity_rating: float
    ) -> float:
        """
        Calculate HAMMS Dimension 15: Cultural Context (0-100)
        
        This dimension captures the cultural depth and significance of the music
        """
        # Weighted combination of all cultural factors
        hamms_score = (
            cultural_richness * 30 +  # 30% weight
            historical_significance * 25 +  # 25% weight
            innovation_index * 25 +  # 25% weight
            authenticity_rating * 20  # 20% weight
        )
        
        return round(hamms_score, 1)
    
    def _generate_summary(
        self,
        regional_influences: List[RegionalInfluence],
        musical_era: MusicalEra,
        fusion_element: FusionElement
    ) -> str:
        """Generate concise summary of cultural context"""
        parts = []
        
        # Era context
        parts.append(f"{musical_era.decade} {musical_era.cultural_context}")
        
        # Regional context
        if regional_influences:
            primary = regional_influences[0]
            if fusion_element.fusion_level > 0.3:
                fusion_desc = self.fusion_analyzer.get_fusion_description(fusion_element)
                parts.append(fusion_desc)
            else:
                parts.append(f"with strong {primary.region} influence")
        
        # Innovation note
        if fusion_element.innovation_score > 0.7:
            parts.append("showing significant cultural innovation")
        
        return ". ".join(parts)
    
    def _generate_detailed_analysis(
        self,
        regional_influences: List[RegionalInfluence],
        musical_era: MusicalEra,
        fusion_element: FusionElement,
        cultural_blend: Optional[CulturalBlend]
    ) -> Dict[str, Any]:
        """Generate detailed analysis dictionary"""
        analysis = {
            'regional_analysis': {
                'primary_region': regional_influences[0].region if regional_influences else 'unknown',
                'all_influences': [
                    {
                        'region': inf.region,
                        'confidence': inf.confidence,
                        'markers': inf.markers,
                        'sub_regions': inf.sub_regions
                    }
                    for inf in regional_influences[:3]  # Top 3
                ],
                'dominant_characteristics': self._extract_dominant_characteristics(regional_influences)
            },
            'temporal_analysis': {
                'decade': musical_era.decade,
                'year_range': musical_era.year_range,
                'confidence': musical_era.confidence,
                'production_markers': musical_era.production_markers,
                'era_characteristics': musical_era.characteristics,
                'cultural_context': musical_era.cultural_context
            },
            'fusion_analysis': {
                'fusion_level': fusion_element.fusion_level,
                'fusion_type': fusion_element.fusion_type,
                'primary_culture': fusion_element.primary_culture,
                'secondary_cultures': fusion_element.secondary_cultures,
                'crossover_elements': fusion_element.crossover_elements,
                'authenticity': fusion_element.authenticity_score,
                'innovation': fusion_element.innovation_score
            }
        }
        
        if cultural_blend:
            analysis['cultural_blend'] = {
                'cultures': cultural_blend.cultures,
                'blend_ratio': cultural_blend.blend_ratio,
                'interaction_type': cultural_blend.interaction_type,
                'coherence': cultural_blend.coherence_score,
                'market_crossover': cultural_blend.market_crossover
            }
        
        return analysis
    
    def _extract_dominant_characteristics(
        self,
        regional_influences: List[RegionalInfluence]
    ) -> List[str]:
        """Extract dominant characteristics from regional influences"""
        characteristics = []
        
        for influence in regional_influences[:2]:  # Top 2 influences
            if hasattr(influence, 'markers'):
                characteristics.extend(influence.markers[:3])
        
        return list(set(characteristics))[:5]  # Top 5 unique
    
    def _generate_recommendations(
        self,
        regional_influences: List[RegionalInfluence],
        musical_era: MusicalEra,
        fusion_element: FusionElement
    ) -> List[str]:
        """Generate contextual recommendations"""
        recommendations = []
        
        # Regional recommendations
        if regional_influences:
            primary = regional_influences[0]
            recommendations.append(
                f"Similar {primary.region} artists for cultural context"
            )
            
            if primary.sub_regions:
                recommendations.append(
                    f"Explore {', '.join(primary.sub_regions)} sub-genres"
                )
        
        # Era recommendations
        recommendations.append(
            f"Classic {musical_era.decade} tracks for temporal context"
        )
        
        # Fusion recommendations
        if fusion_element.fusion_level > 0.3:
            recommendations.append(
                "Cross-cultural fusion playlists"
            )
            
            if fusion_element.innovation_score > 0.7:
                recommendations.append(
                    "Innovative fusion artists"
                )
        
        # Authenticity recommendations
        if fusion_element.authenticity_score > 0.8:
            recommendations.append(
                "Traditional/authentic versions"
            )
        
        return recommendations[:5]  # Top 5 recommendations
    
    def _determine_confidence_level(
        self,
        regional_influences: List[RegionalInfluence],
        musical_era: MusicalEra,
        fusion_element: FusionElement
    ) -> str:
        """Determine overall confidence level of analysis"""
        confidences = []
        
        if regional_influences:
            confidences.append(regional_influences[0].confidence)
        
        confidences.append(musical_era.confidence)
        
        if fusion_element.fusion_level > 0.1:
            confidences.append(fusion_element.authenticity_score)
        
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        if avg_confidence > 0.7:
            return 'high'
        elif avg_confidence > 0.4:
            return 'medium'
        else:
            return 'low'
    
    def _create_default_context(self) -> CulturalContext:
        """Create default context when analysis fails"""
        return CulturalContext(
            regional_influences=[],
            primary_region='unknown',
            regional_confidence=0.0,
            musical_era=MusicalEra(
                decade='unknown',
                confidence=0.0,
                year_range=(0, 0),
                characteristics=[],
                production_markers=[],
                cultural_context='Unknown cultural context'
            ),
            temporal_context={},
            fusion_element=self.fusion_analyzer._create_pure_culture_result(),
            cultural_blend=None,
            cultural_richness=0.0,
            historical_significance=0.0,
            innovation_index=0.0,
            authenticity_rating=0.0,
            hamms_cultural_dimension=0.0,
            summary='Unable to determine cultural context',
            detailed_analysis={},
            recommendations=[],
            confidence_level='low'
        )
    
    def export_analysis(self, context: CulturalContext) -> Dict[str, Any]:
        """Export analysis results as dictionary"""
        return {
            'summary': context.summary,
            'hamms_dimension_15': context.hamms_cultural_dimension,
            'scores': {
                'cultural_richness': context.cultural_richness,
                'historical_significance': context.historical_significance,
                'innovation_index': context.innovation_index,
                'authenticity_rating': context.authenticity_rating
            },
            'primary_region': context.primary_region,
            'musical_era': context.musical_era.decade,
            'fusion_level': context.fusion_element.fusion_level,
            'confidence': context.confidence_level,
            'timestamp': context.analysis_timestamp,
            'detailed_analysis': context.detailed_analysis,
            'recommendations': context.recommendations
        }
    
    def generate_hamms_v4_cultural_vector(
        self,
        context: CulturalContext
    ) -> np.ndarray:
        """
        Generate HAMMS V4 cultural vector for Dimension 15
        Returns a normalized vector representing cultural characteristics
        """
        vector = np.zeros(10)  # 10 sub-dimensions for cultural analysis
        
        # Sub-dimension 1: Regional influence strength
        vector[0] = context.regional_confidence
        
        # Sub-dimension 2: Temporal context clarity
        vector[1] = context.musical_era.confidence
        
        # Sub-dimension 3: Cultural fusion level
        vector[2] = context.fusion_element.fusion_level
        
        # Sub-dimension 4: Authenticity score
        vector[3] = context.fusion_element.authenticity_score
        
        # Sub-dimension 5: Innovation index
        vector[4] = context.innovation_index
        
        # Sub-dimension 6: Cultural richness
        vector[5] = context.cultural_richness
        
        # Sub-dimension 7: Historical significance
        vector[6] = context.historical_significance
        
        # Sub-dimension 8: Blend coherence
        if context.cultural_blend:
            vector[7] = context.cultural_blend.coherence_score
        else:
            vector[7] = 1.0 if context.fusion_element.fusion_level < 0.1 else 0.5
        
        # Sub-dimension 9: Market crossover potential
        if context.cultural_blend:
            vector[8] = 1.0 if context.cultural_blend.market_crossover else 0.0
        else:
            vector[8] = 0.5
        
        # Sub-dimension 10: Overall confidence
        confidence_map = {'low': 0.3, 'medium': 0.6, 'high': 0.9}
        vector[9] = confidence_map.get(context.confidence_level, 0.5)
        
        return vector