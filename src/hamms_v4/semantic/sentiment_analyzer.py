"""
Sentiment Analyzer for HAMMS V4

Analyzes lyrical sentiment (dimension 13) using LLM and fallback heuristics.
"""

import re
from typing import Dict, Any, Optional, List
from utils.logger import setup_logger

logger = setup_logger(__name__)


class SentimentAnalyzer:
    """
    Sentiment analysis for music tracks.
    Provides dimension 13 of HAMMS V4 vector.
    """
    
    # Sentiment keywords for heuristic fallback
    POSITIVE_KEYWORDS = [
        'love', 'happy', 'joy', 'bright', 'beautiful', 'wonderful',
        'amazing', 'perfect', 'dream', 'paradise', 'heaven', 'smile',
        'dance', 'celebrate', 'freedom', 'alive', 'sunshine', 'light'
    ]
    
    NEGATIVE_KEYWORDS = [
        'sad', 'pain', 'hurt', 'cry', 'tears', 'broken', 'lost',
        'dark', 'alone', 'lonely', 'fear', 'hate', 'anger', 'death',
        'goodbye', 'sorrow', 'regret', 'shame', 'cold', 'empty'
    ]
    
    ENERGY_KEYWORDS = [
        'dance', 'move', 'jump', 'party', 'beat', 'rhythm', 'groove',
        'shake', 'bounce', 'pump', 'fire', 'burn', 'explode', 'wild'
    ]
    
    def __init__(
        self,
        llm_analyzer: Optional[Any] = None,
        use_fallback: bool = True
    ):
        """
        Initialize sentiment analyzer.
        
        Args:
            llm_analyzer: LLM analyzer instance (Claude or OpenAI)
            use_fallback: Use heuristic fallback when LLM unavailable
        """
        self.llm_analyzer = llm_analyzer
        self.use_fallback = use_fallback
    
    def analyze(
        self,
        lyrics: Optional[str],
        metadata: Dict[str, Any]
    ) -> float:
        """
        Analyze sentiment of track.
        
        Args:
            lyrics: Song lyrics text
            metadata: Track metadata
            
        Returns:
            Sentiment score from -1.0 to 1.0
        """
        # Try LLM analysis first
        if self.llm_analyzer and lyrics:
            try:
                sentiment = self.llm_analyzer.analyze_sentiment(lyrics, metadata)
                logger.debug(f"LLM sentiment analysis: {sentiment:.2f}")
                return sentiment
            except Exception as e:
                logger.warning(f"LLM sentiment analysis failed: {e}")
        
        # Fallback to heuristic analysis
        if self.use_fallback:
            if lyrics:
                return self._heuristic_sentiment(lyrics, metadata)
            else:
                return self._metadata_sentiment(metadata)
        
        # Default neutral
        return 0.0
    
    def _heuristic_sentiment(self, lyrics: str, metadata: Dict[str, Any]) -> float:
        """
        Calculate sentiment using keyword-based heuristics.
        
        Args:
            lyrics: Song lyrics
            metadata: Track metadata
            
        Returns:
            Sentiment score from -1.0 to 1.0
        """
        # Normalize lyrics
        lyrics_lower = lyrics.lower()
        words = re.findall(r'\b\w+\b', lyrics_lower)
        
        if not words:
            return 0.0
        
        # Count sentiment keywords
        positive_count = sum(1 for word in words if word in self.POSITIVE_KEYWORDS)
        negative_count = sum(1 for word in words if word in self.NEGATIVE_KEYWORDS)
        energy_count = sum(1 for word in words if word in self.ENERGY_KEYWORDS)
        
        # Calculate base sentiment
        total_sentiment_words = positive_count + negative_count
        if total_sentiment_words == 0:
            base_sentiment = 0.0
        else:
            base_sentiment = (positive_count - negative_count) / total_sentiment_words
        
        # Adjust for energy (high energy slightly positive)
        energy_factor = min(energy_count / len(words), 0.1) * 2  # Max 0.2 boost
        
        # Combine with metadata factors
        valence = metadata.get('valence', 0.5)
        energy = metadata.get('energy', 0.5)
        if energy > 1:
            energy = energy / 10.0
        
        # Weight: 50% lyrics, 30% valence, 20% energy
        final_sentiment = (
            base_sentiment * 0.5 +
            (valence - 0.5) * 2 * 0.3 +  # Convert valence to [-1, 1]
            (energy - 0.5) * 0.4 +  # Energy contributes less
            energy_factor
        )
        
        return max(-1.0, min(1.0, final_sentiment))
    
    def _metadata_sentiment(self, metadata: Dict[str, Any]) -> float:
        """
        Estimate sentiment from metadata when lyrics unavailable.
        
        Args:
            metadata: Track metadata
            
        Returns:
            Sentiment score from -1.0 to 1.0
        """
        # Use valence as primary indicator
        valence = metadata.get('valence', 0.5)
        
        # Use energy as modifier
        energy = metadata.get('energy', 0.5)
        if energy > 1:
            energy = energy / 10.0
        
        # Genre-based adjustments
        genre = metadata.get('genre', '').lower()
        genre_sentiment = 0.0
        
        if any(g in genre for g in ['ambient', 'classical', 'jazz']):
            genre_sentiment = 0.1  # Slightly positive
        elif any(g in genre for g in ['metal', 'punk', 'industrial']):
            genre_sentiment = -0.1  # Slightly negative
        elif any(g in genre for g in ['house', 'disco', 'funk']):
            genre_sentiment = 0.2  # More positive
        
        # Key-based adjustments (major vs minor)
        key = metadata.get('key', '')
        key_sentiment = 0.0
        if key:
            # Major keys slightly more positive
            is_major = key[-1] != 'm' and 'min' not in key.lower()
            key_sentiment = 0.1 if is_major else -0.1
        
        # Combine factors
        sentiment = (
            (valence - 0.5) * 2 * 0.6 +  # 60% weight on valence
            (energy - 0.5) * 0.2 +  # 20% weight on energy
            genre_sentiment * 0.1 +  # 10% genre
            key_sentiment * 0.1  # 10% key
        )
        
        return max(-1.0, min(1.0, sentiment))
    
    def get_sentiment_category(self, sentiment_score: float) -> str:
        """
        Convert sentiment score to category.
        
        Args:
            sentiment_score: Sentiment value from -1.0 to 1.0
            
        Returns:
            Category name
        """
        if sentiment_score < -0.6:
            return "very_negative"
        elif sentiment_score < -0.2:
            return "negative"
        elif sentiment_score < 0.2:
            return "neutral"
        elif sentiment_score < 0.6:
            return "positive"
        else:
            return "very_positive"
    
    def analyze_emotional_arc(self, lyrics: str) -> List[float]:
        """
        Analyze emotional arc throughout the song.
        
        Args:
            lyrics: Full song lyrics
            
        Returns:
            List of sentiment scores for each section
        """
        if not lyrics:
            return [0.0]
        
        # Split into sections (verses, choruses, etc.)
        sections = self._split_into_sections(lyrics)
        
        arc = []
        for section in sections:
            if self.llm_analyzer:
                try:
                    # Use LLM for section analysis
                    sentiment = self.llm_analyzer.analyze_sentiment(
                        section,
                        {"section": True}
                    )
                except:
                    # Fallback to heuristic
                    sentiment = self._heuristic_sentiment(section, {})
            else:
                sentiment = self._heuristic_sentiment(section, {})
            
            arc.append(sentiment)
        
        return arc if arc else [0.0]
    
    def _split_into_sections(self, lyrics: str) -> List[str]:
        """
        Split lyrics into sections for arc analysis.
        
        Args:
            lyrics: Full lyrics text
            
        Returns:
            List of section texts
        """
        # Look for section markers
        section_markers = [
            r'\[.*?\]',  # [Verse], [Chorus], etc.
            r'\n\n+',  # Double line breaks
            r'Verse \d+|Chorus|Bridge|Outro|Intro'  # Text markers
        ]
        
        sections = []
        current_section = []
        
        for line in lyrics.split('\n'):
            # Check if this is a section marker
            is_marker = any(re.match(pattern, line.strip()) for pattern in section_markers)
            
            if is_marker and current_section:
                # Save current section
                sections.append('\n'.join(current_section))
                current_section = []
            elif not is_marker:
                current_section.append(line)
        
        # Add last section
        if current_section:
            sections.append('\n'.join(current_section))
        
        # If no sections found, split by paragraph
        if not sections:
            sections = [s.strip() for s in lyrics.split('\n\n') if s.strip()]
        
        # If still no sections, treat as single section
        if not sections:
            sections = [lyrics]
        
        return sections