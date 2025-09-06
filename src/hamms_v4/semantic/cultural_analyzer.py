"""
Cultural Analyzer for HAMMS V4

Analyzes cultural impact and relevance (dimension 15) using LLM and data analysis.
"""

import re
from typing import Dict, Any, Optional, List
from datetime import datetime
from utils.logger import setup_logger

logger = setup_logger(__name__)


class CulturalAnalyzer:
    """
    Cultural impact and relevance analysis for music tracks.
    Provides dimension 15 of HAMMS V4 vector.
    """
    
    # Mainstream/iconic artists (sample list)
    MAINSTREAM_ARTISTS = {
        'the beatles', 'michael jackson', 'madonna', 'prince', 'david bowie',
        'queen', 'elton john', 'beyonce', 'taylor swift', 'drake', 'ed sheeran',
        'billie eilish', 'the weeknd', 'dua lipa', 'bruno mars', 'lady gaga',
        'justin bieber', 'ariana grande', 'post malone', 'kanye west', 'jay-z',
        'eminem', 'rihanna', 'adele', 'coldplay', 'maroon 5', 'imagine dragons'
    }
    
    # Underground/niche artists indicators
    UNDERGROUND_INDICATORS = [
        'underground', 'indie', 'experimental', 'avant-garde', 'obscure',
        'lo-fi', 'bedroom', 'diy', 'alternative', 'cult'
    ]
    
    # Cultural movement indicators
    CULTURAL_MOVEMENTS = {
        'disco': (1975, 1985, 0.8),  # (start_year, end_year, impact)
        'punk': (1975, 1985, 0.7),
        'new wave': (1978, 1988, 0.7),
        'hip hop': (1980, 2025, 0.9),
        'grunge': (1988, 1998, 0.7),
        'edm': (2008, 2025, 0.8),
        'trap': (2012, 2025, 0.7),
    }
    
    def __init__(
        self,
        llm_analyzer: Optional[Any] = None,
        use_fallback: bool = True
    ):
        """
        Initialize cultural analyzer.
        
        Args:
            llm_analyzer: LLM analyzer instance
            use_fallback: Use heuristic fallback
        """
        self.llm_analyzer = llm_analyzer
        self.use_fallback = use_fallback
        self.current_year = datetime.now().year
    
    def analyze(
        self,
        metadata: Dict[str, Any],
        additional_context: Optional[Dict[str, Any]] = None
    ) -> float:
        """
        Analyze cultural impact and relevance.
        
        Args:
            metadata: Track metadata
            additional_context: Optional additional context (chart positions, etc.)
            
        Returns:
            Cultural impact score from 0.0 (niche) to 1.0 (mainstream/iconic)
        """
        # Try LLM analysis first
        if self.llm_analyzer:
            try:
                impact = self.llm_analyzer.analyze_cultural_context(metadata)
                logger.debug(f"LLM cultural analysis: {impact:.2f}")
                return impact
            except Exception as e:
                logger.warning(f"LLM cultural analysis failed: {e}")
        
        # Fallback to heuristic analysis
        if self.use_fallback:
            return self._heuristic_cultural_impact(metadata, additional_context)
        
        # Default medium impact
        return 0.5
    
    def _heuristic_cultural_impact(
        self,
        metadata: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> float:
        """
        Calculate cultural impact using heuristics.
        
        Args:
            metadata: Track metadata
            context: Additional context
            
        Returns:
            Impact score from 0.0 to 1.0
        """
        impact_factors = []
        weights = []
        
        # Artist popularity factor
        artist_impact = self._artist_popularity(metadata.get('artist', ''))
        impact_factors.append(artist_impact)
        weights.append(0.4)  # 40% weight
        
        # Genre mainstream factor
        genre_impact = self._genre_mainstream(metadata.get('genre', ''))
        impact_factors.append(genre_impact)
        weights.append(0.2)  # 20% weight
        
        # Era/timing factor
        era_impact = self._era_relevance(metadata)
        impact_factors.append(era_impact)
        weights.append(0.15)  # 15% weight
        
        # Cultural movement factor
        movement_impact = self._cultural_movement(metadata)
        impact_factors.append(movement_impact)
        weights.append(0.15)  # 15% weight
        
        # Commercial indicators (if available)
        if context:
            commercial_impact = self._commercial_success(context)
            impact_factors.append(commercial_impact)
            weights.append(0.1)  # 10% weight
        
        # Calculate weighted average
        if impact_factors:
            total_weight = sum(weights[:len(impact_factors)])
            weighted_sum = sum(f * w for f, w in zip(impact_factors, weights))
            impact = weighted_sum / total_weight if total_weight > 0 else 0.5
        else:
            impact = 0.5
        
        return max(0.0, min(1.0, impact))
    
    def _artist_popularity(self, artist: str) -> float:
        """
        Estimate artist popularity/recognition.
        
        Args:
            artist: Artist name
            
        Returns:
            Popularity score from 0.0 to 1.0
        """
        if not artist:
            return 0.3
        
        artist_lower = artist.lower().strip()
        
        # Check if mainstream artist
        if artist_lower in self.MAINSTREAM_ARTISTS:
            return 0.9
        
        # Check for mainstream indicators in name
        for mainstream in self.MAINSTREAM_ARTISTS:
            if mainstream in artist_lower or artist_lower in mainstream:
                return 0.8
        
        # Check for underground indicators
        if any(indicator in artist_lower for indicator in self.UNDERGROUND_INDICATORS):
            return 0.2
        
        # Check for featuring mainstream artists
        if 'feat' in artist_lower or 'ft' in artist_lower:
            for mainstream in self.MAINSTREAM_ARTISTS:
                if mainstream in artist_lower:
                    return 0.7
        
        # Default to medium-low (unknown artist)
        return 0.4
    
    def _genre_mainstream(self, genre: str) -> float:
        """
        Estimate genre mainstream appeal.
        
        Args:
            genre: Genre name
            
        Returns:
            Mainstream score from 0.0 to 1.0
        """
        if not genre:
            return 0.5
        
        genre_lower = genre.lower()
        
        # Mainstream genres
        mainstream_genres = ['pop', 'rock', 'hip hop', 'r&b', 'country', 'dance']
        for mg in mainstream_genres:
            if mg in genre_lower:
                return 0.8
        
        # Semi-mainstream
        semi_mainstream = ['house', 'electronic', 'indie', 'alternative', 'soul', 'funk']
        for sg in semi_mainstream:
            if sg in genre_lower:
                return 0.6
        
        # Niche genres
        niche_genres = ['experimental', 'ambient', 'noise', 'drone', 'avant-garde']
        for ng in niche_genres:
            if ng in genre_lower:
                return 0.2
        
        # Underground electronic
        underground = ['techno', 'drum & bass', 'dubstep', 'breakcore', 'idm']
        for ug in underground:
            if ug in genre_lower:
                return 0.4
        
        # Default medium
        return 0.5
    
    def _era_relevance(self, metadata: Dict[str, Any]) -> float:
        """
        Calculate era/timing relevance.
        
        Args:
            metadata: Track metadata
            
        Returns:
            Era relevance score
        """
        year = metadata.get('year')
        if not year:
            return 0.5
        
        try:
            year = int(year)
        except (ValueError, TypeError):
            return 0.5
        
        # Classic eras with lasting impact
        classic_eras = [
            (1965, 1975, 0.8),  # Classic rock era
            (1975, 1985, 0.7),  # Disco/punk/new wave
            (1985, 1995, 0.6),  # MTV era
            (1995, 2005, 0.5),  # CD era
            (2005, 2015, 0.6),  # Digital transition
            (2015, 2025, 0.7),  # Streaming era
        ]
        
        for start, end, impact in classic_eras:
            if start <= year <= end:
                # Adjust for age (older classics gain nostalgic value)
                age_factor = (self.current_year - year) / 50  # Max 0.5 bonus for 50+ years
                age_factor = min(0.3, age_factor * 0.6)
                return min(1.0, impact + age_factor)
        
        # Very old (pre-1965) or very new
        if year < 1965:
            return 0.6  # Historical value
        elif year > self.current_year:
            return 0.5  # Future/unreleased
        
        return 0.5
    
    def _cultural_movement(self, metadata: Dict[str, Any]) -> float:
        """
        Check if track is part of cultural movement.
        
        Args:
            metadata: Track metadata
            
        Returns:
            Movement impact score
        """
        genre = metadata.get('genre', '').lower()
        year = metadata.get('year')
        
        if not year:
            return 0.5
        
        try:
            year = int(year)
        except (ValueError, TypeError):
            return 0.5
        
        # Check cultural movements
        for movement, (start, end, impact) in self.CULTURAL_MOVEMENTS.items():
            if movement in genre and start <= year <= end:
                # Peak impact in middle of movement
                movement_length = end - start
                years_in = year - start
                position = years_in / movement_length
                
                # Bell curve: peak in middle
                if position <= 0.5:
                    position_factor = position * 2
                else:
                    position_factor = 2 - (position * 2)
                
                return impact * (0.7 + position_factor * 0.3)
        
        return 0.5
    
    def _commercial_success(self, context: Dict[str, Any]) -> float:
        """
        Estimate commercial success from context.
        
        Args:
            context: Additional context (chart positions, sales, etc.)
            
        Returns:
            Commercial success score
        """
        score = 0.5
        
        # Chart position
        chart_position = context.get('chart_position')
        if chart_position:
            if chart_position <= 10:
                score = 0.9
            elif chart_position <= 40:
                score = 0.7
            elif chart_position <= 100:
                score = 0.6
        
        # Streaming numbers (if available)
        streams = context.get('streams', 0)
        if streams > 1_000_000_000:  # 1 billion+
            score = max(score, 0.95)
        elif streams > 100_000_000:  # 100 million+
            score = max(score, 0.8)
        elif streams > 10_000_000:  # 10 million+
            score = max(score, 0.6)
        
        # Awards/recognition
        if context.get('grammy_nominated'):
            score = max(score, 0.8)
        if context.get('grammy_winner'):
            score = max(score, 0.9)
        
        return score
    
    def get_cultural_profile(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get detailed cultural profile of track.
        
        Args:
            metadata: Track metadata
            
        Returns:
            Dictionary with cultural profile details
        """
        artist = metadata.get('artist', '')
        genre = metadata.get('genre', '')
        year = metadata.get('year')
        
        profile = {
            "artist_recognition": self._artist_popularity(artist),
            "genre_mainstream": self._genre_mainstream(genre),
            "era_relevance": self._era_relevance(metadata),
            "cultural_movement": self._cultural_movement(metadata),
            "overall_impact": self.analyze(metadata),
        }
        
        # Categorize impact level
        impact = profile["overall_impact"]
        if impact >= 0.8:
            profile["category"] = "iconic"
        elif impact >= 0.6:
            profile["category"] = "mainstream"
        elif impact >= 0.4:
            profile["category"] = "known"
        elif impact >= 0.2:
            profile["category"] = "underground"
        else:
            profile["category"] = "obscure"
        
        # Add era description
        if year:
            try:
                year_int = int(year)
                if year_int < 1970:
                    profile["era"] = "vintage"
                elif year_int < 1980:
                    profile["era"] = "classic"
                elif year_int < 1990:
                    profile["era"] = "80s"
                elif year_int < 2000:
                    profile["era"] = "90s"
                elif year_int < 2010:
                    profile["era"] = "2000s"
                elif year_int < 2020:
                    profile["era"] = "2010s"
                else:
                    profile["era"] = "current"
            except:
                profile["era"] = "unknown"
        
        return profile