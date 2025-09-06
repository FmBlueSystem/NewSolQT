"""
HAMMS V4 - Dimension 13: Lyrical Sentiment Analysis
Analyzes emotional sentiment from lyrics and musical characteristics.
Range: -1.0 (negative) to 1.0 (positive)
"""

import numpy as np
from typing import Dict, Optional, List
import logging
import re

logger = logging.getLogger(__name__)


class LyricalSentimentAnalyzer:
    """
    Analyzes lyrical sentiment for HAMMS Dimension 13.
    
    This dimension captures the emotional tone of a track through:
    - Lyrical content analysis (when available)
    - Musical mode and harmony
    - Tempo and energy relationships
    - Genre-specific sentiment patterns
    """
    
    def __init__(self):
        """Initialize sentiment analyzer with lexicons and patterns."""
        # Sentiment lexicons for common music themes
        self.positive_indicators = {
            'love', 'happy', 'joy', 'celebrate', 'dance', 'party', 'sunshine',
            'beautiful', 'wonderful', 'amazing', 'dream', 'heaven', 'perfect',
            'smile', 'laugh', 'fun', 'bright', 'light', 'hope', 'free', 'alive'
        }
        
        self.negative_indicators = {
            'sad', 'cry', 'pain', 'hurt', 'broken', 'lost', 'alone', 'dark',
            'tears', 'goodbye', 'miss', 'wrong', 'bad', 'hate', 'angry', 'fear',
            'death', 'die', 'hell', 'nightmare', 'sorrow', 'grief', 'despair'
        }
        
        # Musical key sentiment associations (major/minor bias)
        self.key_sentiments = {
            'C': 0.3, 'G': 0.4, 'D': 0.35, 'A': 0.3, 'E': 0.25,
            'B': 0.2, 'F#': 0.15, 'Gb': 0.15, 'Db': 0.1, 'Ab': 0.05,
            'Eb': 0.0, 'Bb': -0.05, 'F': -0.1,
            'Am': -0.2, 'Em': -0.25, 'Bm': -0.3, 'F#m': -0.35,
            'C#m': -0.4, 'G#m': -0.35, 'Ebm': -0.3, 'Bbm': -0.25,
            'Fm': -0.2, 'Cm': -0.15, 'Gm': -0.1, 'Dm': -0.05
        }
        
        # Genre sentiment baselines
        self.genre_baselines = {
            'happy hardcore': 0.8,
            'uplifting': 0.7,
            'gospel': 0.6,
            'party': 0.65,
            'pop': 0.3,
            'dance': 0.4,
            'trance': 0.2,
            'house': 0.3,
            'rock': 0.0,
            'blues': -0.3,
            'emo': -0.5,
            'doom': -0.6,
            'dark': -0.5,
            'melancholic': -0.4,
            'sad': -0.6
        }
    
    def analyze(self, track_data: Dict) -> float:
        """
        Analyze sentiment from track data.
        
        Args:
            track_data: Dictionary containing track metadata
            
        Returns:
            Sentiment value from -1.0 to 1.0
        """
        try:
            sentiment_components = []
            weights = []
            
            # 1. Analyze lyrics if available
            if 'lyrics' in track_data:
                lyric_sentiment = self._analyze_lyrics(track_data['lyrics'])
                sentiment_components.append(lyric_sentiment)
                weights.append(3.0)  # Highest weight for actual lyrics
            
            # 2. Analyze title sentiment
            if 'title' in track_data:
                title_sentiment = self._analyze_text(track_data['title'])
                sentiment_components.append(title_sentiment)
                weights.append(1.5)
            
            # 3. Musical characteristics
            musical_sentiment = self._analyze_musical_features(track_data)
            if musical_sentiment is not None:
                sentiment_components.append(musical_sentiment)
                weights.append(2.0)
            
            # 4. Genre baseline
            if 'genre' in track_data:
                genre_sentiment = self._get_genre_sentiment(track_data['genre'])
                sentiment_components.append(genre_sentiment)
                weights.append(1.0)
            
            # 5. Energy-valence relationship
            if 'valence' in track_data:
                # Valence directly correlates with sentiment
                valence_sentiment = (track_data['valence'] * 2) - 1
                sentiment_components.append(valence_sentiment)
                weights.append(2.5)
            
            # Calculate weighted average
            if sentiment_components:
                weighted_sum = sum(s * w for s, w in zip(sentiment_components, weights))
                total_weight = sum(weights)
                final_sentiment = weighted_sum / total_weight
            else:
                # Default to neutral if no data available
                final_sentiment = 0.0
            
            return np.clip(final_sentiment, -1.0, 1.0)
            
        except Exception as e:
            logger.error(f"Error analyzing sentiment: {e}")
            return 0.0  # Neutral on error
    
    def _analyze_lyrics(self, lyrics: str) -> float:
        """Analyze sentiment from lyrical content."""
        if not lyrics:
            return 0.0
        
        lyrics_lower = lyrics.lower()
        words = re.findall(r'\b\w+\b', lyrics_lower)
        
        if not words:
            return 0.0
        
        positive_count = sum(1 for word in words if word in self.positive_indicators)
        negative_count = sum(1 for word in words if word in self.negative_indicators)
        
        # Calculate sentiment ratio
        total_sentiment_words = positive_count + negative_count
        if total_sentiment_words == 0:
            return 0.0
        
        sentiment = (positive_count - negative_count) / total_sentiment_words
        
        # Scale based on density of sentiment words
        sentiment_density = min(total_sentiment_words / len(words), 0.3)
        sentiment *= (1 + sentiment_density)
        
        return np.clip(sentiment, -1.0, 1.0)
    
    def _analyze_text(self, text: str) -> float:
        """Analyze sentiment from short text (title, artist, etc.)."""
        if not text:
            return 0.0
        
        text_lower = text.lower()
        
        # Check for sentiment indicators
        positive_score = sum(1 for word in self.positive_indicators 
                           if word in text_lower)
        negative_score = sum(1 for word in self.negative_indicators 
                           if word in text_lower)
        
        if positive_score == 0 and negative_score == 0:
            return 0.0
        
        # Simple ratio, but capped to avoid extreme values from short text
        sentiment = (positive_score - negative_score) / (positive_score + negative_score)
        return np.clip(sentiment * 0.5, -0.5, 0.5)  # Limit influence
    
    def _analyze_musical_features(self, track_data: Dict) -> Optional[float]:
        """Analyze sentiment from musical characteristics."""
        sentiment_factors = []
        
        # Key sentiment
        if 'key' in track_data:
            key = track_data['key']
            if key in self.key_sentiments:
                sentiment_factors.append(self.key_sentiments[key])
        
        # Mode (major/minor)
        if 'mode' in track_data:
            mode_sentiment = 0.25 if track_data['mode'] == 1 else -0.25
            sentiment_factors.append(mode_sentiment)
        
        # Tempo-energy relationship
        if 'bpm' in track_data and 'energy' in track_data:
            bpm = track_data['bpm']
            energy = track_data['energy']
            
            # Fast + high energy = positive
            # Slow + low energy = negative
            # Mismatched = neutral/complex
            if bpm > 120 and energy > 0.7:
                sentiment_factors.append(0.3)
            elif bpm < 100 and energy < 0.4:
                sentiment_factors.append(-0.3)
            elif abs((bpm - 100) / 100 - energy) > 0.5:
                sentiment_factors.append(0.0)  # Complex/ambiguous
        
        # Acousticness (tends toward melancholic)
        if 'acousticness' in track_data:
            acoustic_sentiment = -0.1 * track_data['acousticness']
            sentiment_factors.append(acoustic_sentiment)
        
        if sentiment_factors:
            return np.mean(sentiment_factors)
        return None
    
    def _get_genre_sentiment(self, genre: str) -> float:
        """Get baseline sentiment for genre."""
        if not genre:
            return 0.0
        
        genre_lower = genre.lower()
        
        # Check for genre keywords
        for genre_key, sentiment in self.genre_baselines.items():
            if genre_key in genre_lower:
                return sentiment
        
        return 0.0  # Neutral for unknown genres
    
    def get_sentiment_description(self, value: float) -> str:
        """
        Get human-readable description of sentiment value.
        
        Args:
            value: Sentiment value from -1.0 to 1.0
            
        Returns:
            Description string
        """
        if value >= 0.7:
            return "Very Positive"
        elif value >= 0.3:
            return "Positive"
        elif value >= -0.3:
            return "Neutral"
        elif value >= -0.7:
            return "Negative"
        else:
            return "Very Negative"
    
    def calculate_sentiment_compatibility(self, sentiment1: float, sentiment2: float) -> float:
        """
        Calculate compatibility between two sentiment values.
        
        Args:
            sentiment1: First track sentiment
            sentiment2: Second track sentiment
            
        Returns:
            Compatibility score from 0.0 to 1.0
        """
        # Similar sentiments are more compatible
        difference = abs(sentiment1 - sentiment2)
        
        # Maximum difference is 2.0 (from -1 to 1)
        # Convert to compatibility score
        compatibility = 1.0 - (difference / 2.0)
        
        # Boost compatibility for both positive or both negative
        if (sentiment1 > 0 and sentiment2 > 0) or (sentiment1 < 0 and sentiment2 < 0):
            compatibility = min(1.0, compatibility * 1.1)
        
        return compatibility