"""
HAMMS V4 - Dimension 15: Cultural Context Analysis
Analyzes the cultural and stylistic context of music.
Range: 0.0 (traditional) to 1.0 (experimental)
"""

import numpy as np
from typing import Dict, Optional, List, Set
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class CulturalContextAnalyzer:
    """
    Analyzes cultural context for HAMMS Dimension 15.
    
    This dimension captures the cultural positioning through:
    - Traditional vs experimental genre elements
    - Production era and techniques
    - Cultural/regional influences
    - Innovation vs convention adherence
    - Cross-genre fusion elements
    """
    
    def __init__(self):
        """Initialize cultural context analyzer with classification data."""
        # Traditional genres and styles
        self.traditional_markers = {
            'genres': {
                'classical', 'folk', 'country', 'blues', 'gospel',
                'traditional', 'roots', 'oldies', 'standards',
                'bluegrass', 'celtic', 'reggae', 'flamenco',
                'opera', 'chamber', 'baroque', 'romantic'
            },
            'keywords': {
                'acoustic', 'vintage', 'retro', 'classic',
                'original', 'authentic', 'heritage', 'roots'
            },
            'production_years': {
                'very_traditional': (1900, 1960),
                'traditional': (1960, 1980),
                'semi_traditional': (1980, 1995)
            }
        }
        
        # Experimental genres and styles
        self.experimental_markers = {
            'genres': {
                'experimental', 'avant-garde', 'noise', 'glitch',
                'idm', 'future', 'vaporwave', 'hyperpop',
                'deconstructed', 'post-rock', 'post-punk',
                'industrial', 'ambient', 'drone', 'electroacoustic',
                'musique concrete', 'sound art', 'microsound'
            },
            'keywords': {
                'experimental', 'innovative', 'fusion', 'hybrid',
                'neo', 'post', 'future', 'cyber', 'glitch',
                'deconstructed', 'abstract', 'avant'
            },
            'production_years': {
                'modern': (1995, 2010),
                'contemporary': (2010, 2020),
                'cutting_edge': (2020, 2030)
            }
        }
        
        # Regional/cultural influences
        self.regional_traditions = {
            'western_classical': 0.2,
            'american_folk': 0.25,
            'african': 0.35,
            'latin': 0.4,
            'asian': 0.45,
            'middle_eastern': 0.5,
            'electronic_western': 0.6,
            'global_fusion': 0.7
        }
        
        # Production technique indicators
        self.production_indicators = {
            'analog': 0.3,
            'digital': 0.6,
            'hybrid': 0.7,
            'ai_assisted': 0.9,
            'generative': 0.95
        }
    
    def analyze(self, track_data: Dict) -> float:
        """
        Analyze cultural context from track data.
        
        Args:
            track_data: Dictionary containing track metadata
            
        Returns:
            Cultural context value from 0.0 (traditional) to 1.0 (experimental)
        """
        try:
            context_scores = []
            weights = []
            
            # 1. Genre analysis
            genre_score = self._analyze_genre_context(track_data.get('genre', ''))
            if genre_score is not None:
                context_scores.append(genre_score)
                weights.append(3.0)  # High weight for genre
            
            # 2. Production era
            era_score = self._analyze_production_era(track_data)
            if era_score is not None:
                context_scores.append(era_score)
                weights.append(2.0)
            
            # 3. Production style
            production_score = self._analyze_production_style(track_data)
            if production_score is not None:
                context_scores.append(production_score)
                weights.append(2.5)
            
            # 4. Musical characteristics
            musical_score = self._analyze_musical_characteristics(track_data)
            if musical_score is not None:
                context_scores.append(musical_score)
                weights.append(2.0)
            
            # 5. Innovation indicators
            innovation_score = self._analyze_innovation_indicators(track_data)
            if innovation_score is not None:
                context_scores.append(innovation_score)
                weights.append(1.5)
            
            # Calculate weighted average
            if context_scores:
                weighted_sum = sum(s * w for s, w in zip(context_scores, weights))
                total_weight = sum(weights)
                final_context = weighted_sum / total_weight
            else:
                # Default to neutral if no data
                final_context = 0.5
            
            return np.clip(final_context, 0.0, 1.0)
            
        except Exception as e:
            logger.error(f"Error analyzing cultural context: {e}")
            return 0.5  # Neutral on error
    
    def _analyze_genre_context(self, genre: str) -> Optional[float]:
        """Analyze cultural context from genre information."""
        if not genre:
            return None
        
        genre_lower = genre.lower()
        
        # Count traditional and experimental markers
        traditional_count = 0
        experimental_count = 0
        
        # Check genre markers
        for trad_genre in self.traditional_markers['genres']:
            if trad_genre in genre_lower:
                traditional_count += 2  # Double weight for direct genre match
        
        for exp_genre in self.experimental_markers['genres']:
            if exp_genre in genre_lower:
                experimental_count += 2
        
        # Check keyword markers
        for trad_keyword in self.traditional_markers['keywords']:
            if trad_keyword in genre_lower:
                traditional_count += 1
        
        for exp_keyword in self.experimental_markers['keywords']:
            if exp_keyword in genre_lower:
                experimental_count += 1
        
        # Calculate score
        if traditional_count == 0 and experimental_count == 0:
            return 0.5  # Neutral/mainstream
        
        total_markers = traditional_count + experimental_count
        experimental_ratio = experimental_count / total_markers
        
        # Apply non-linear scaling for stronger differentiation
        if experimental_ratio > 0.7:
            return 0.8 + (experimental_ratio - 0.7) * 0.667
        elif experimental_ratio < 0.3:
            return experimental_ratio * 0.667
        else:
            return 0.3 + (experimental_ratio - 0.3) * 0.5
    
    def _analyze_production_era(self, track_data: Dict) -> Optional[float]:
        """Analyze cultural context from production era."""
        if 'year' not in track_data:
            return None
        
        year = track_data['year']
        current_year = datetime.now().year
        
        # Map year ranges to cultural context scores
        if year < 1960:
            base_score = 0.1
        elif year < 1970:
            base_score = 0.15
        elif year < 1980:
            base_score = 0.2
        elif year < 1990:
            base_score = 0.3
        elif year < 2000:
            base_score = 0.4
        elif year < 2010:
            base_score = 0.5
        elif year < 2020:
            base_score = 0.65
        elif year <= current_year:
            base_score = 0.75
        else:
            base_score = 0.85  # Future/unreleased
        
        # Adjust for reissues/remasters
        if 'remaster' in track_data.get('album', '').lower():
            base_score = min(1.0, base_score * 1.1)
        
        if 'remix' in track_data.get('title', '').lower():
            base_score = min(1.0, base_score * 1.2)
        
        return base_score
    
    def _analyze_production_style(self, track_data: Dict) -> Optional[float]:
        """Analyze production style indicators."""
        style_score = 0.5  # Start neutral
        
        # Acousticness indicates traditional production
        if 'acousticness' in track_data:
            acoustic = track_data['acousticness']
            # High acousticness = more traditional
            style_score -= acoustic * 0.3
        
        # Electronic elements indicate modern/experimental
        if 'instrumentalness' in track_data:
            instrumental = track_data['instrumentalness']
            # Combined with low acousticness suggests electronic
            if 'acousticness' in track_data and track_data['acousticness'] < 0.3:
                style_score += instrumental * 0.2
        
        # Loudness and compression (modern production)
        if 'loudness' in track_data:
            loudness = track_data['loudness']
            # Louder (closer to 0) indicates modern production
            if loudness > -10:
                style_score += 0.2
            elif loudness > -14:
                style_score += 0.1
            elif loudness < -20:
                style_score -= 0.1
        
        # Check for specific production keywords
        all_text = ' '.join([
            track_data.get('title', ''),
            track_data.get('album', ''),
            track_data.get('genre', '')
        ]).lower()
        
        if 'remastered' in all_text or 'remix' in all_text:
            style_score += 0.15
        if 'live' in all_text or 'unplugged' in all_text:
            style_score -= 0.15
        if 'demo' in all_text or 'bootleg' in all_text:
            style_score -= 0.1
        
        return np.clip(style_score, 0.0, 1.0)
    
    def _analyze_musical_characteristics(self, track_data: Dict) -> Optional[float]:
        """Analyze musical characteristics for cultural positioning."""
        char_scores = []
        
        # Tempo extremes suggest experimental
        if 'bpm' in track_data:
            bpm = track_data['bpm']
            if bpm < 60 or bpm > 180:
                char_scores.append(0.7)
            elif 90 <= bpm <= 130:
                char_scores.append(0.3)  # Common range
            else:
                char_scores.append(0.5)
        
        # Energy-danceability divergence
        if 'energy' in track_data and 'danceability' in track_data:
            divergence = abs(track_data['energy'] - track_data['danceability'])
            if divergence > 0.5:
                char_scores.append(0.65)  # Unusual combination
            else:
                char_scores.append(0.35)
        
        # Uncommon keys
        if 'key' in track_data:
            common_keys = ['C', 'G', 'D', 'A', 'F', 'Am', 'Em', 'Dm']
            key = track_data.get('key_name', '')
            if key and key not in common_keys:
                char_scores.append(0.6)
            else:
                char_scores.append(0.3)
        
        # Time signature
        if 'time_signature' in track_data:
            ts = track_data['time_signature']
            if ts != 4:
                char_scores.append(0.65)  # Non-4/4
            else:
                char_scores.append(0.25)
        
        if char_scores:
            return np.mean(char_scores)
        return None
    
    def _analyze_innovation_indicators(self, track_data: Dict) -> Optional[float]:
        """Analyze indicators of musical innovation."""
        innovation_score = 0.5
        
        # Check for fusion/hybrid genres
        if 'genre' in track_data:
            genre = track_data['genre'].lower()
            fusion_indicators = ['fusion', 'crossover', 'hybrid', 'neo-', 'post-', 'nu-']
            
            for indicator in fusion_indicators:
                if indicator in genre:
                    innovation_score += 0.15
                    break
        
        # Unusual combinations of characteristics
        if all(k in track_data for k in ['valence', 'energy', 'danceability']):
            # Calculate standard deviation of these three
            values = [track_data['valence'], track_data['energy'], track_data['danceability']]
            std_dev = np.std(values)
            
            if std_dev > 0.3:
                innovation_score += 0.1
        
        # Length extremes
        if 'duration' in track_data:
            duration_minutes = track_data['duration'] / 60
            if duration_minutes < 1 or duration_minutes > 10:
                innovation_score += 0.15
        
        return np.clip(innovation_score, 0.0, 1.0)
    
    def get_context_description(self, value: float) -> str:
        """
        Get human-readable description of cultural context value.
        
        Args:
            value: Cultural context value from 0.0 to 1.0
            
        Returns:
            Description string
        """
        if value >= 0.8:
            return "Highly Experimental"
        elif value >= 0.65:
            return "Experimental"
        elif value >= 0.5:
            return "Contemporary"
        elif value >= 0.35:
            return "Modern Traditional"
        elif value >= 0.2:
            return "Traditional"
        else:
            return "Highly Traditional"
    
    def calculate_cultural_compatibility(self, context1: float, context2: float,
                                        flexibility: float = 0.4) -> float:
        """
        Calculate compatibility between two cultural context values.
        
        Args:
            context1: First track cultural context
            context2: Second track cultural context
            flexibility: How much difference is acceptable (default 0.4)
            
        Returns:
            Compatibility score from 0.0 to 1.0
        """
        difference = abs(context1 - context2)
        
        # Similar cultural contexts mix well
        if difference <= flexibility:
            compatibility = 1.0 - (difference / flexibility) * 0.4
        else:
            # Extreme opposites can create interesting contrasts
            if difference > 0.7:
                # Bonus for extreme contrast
                compatibility = 0.4 + (difference - 0.7) * 0.5
            else:
                # Mid-range differences are less compatible
                compatibility = 0.6 - (difference - flexibility) * 0.8
        
        return np.clip(compatibility, 0.0, 1.0)