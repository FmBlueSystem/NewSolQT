"""
Claude Analyzer - Anthropic Claude Integration for HAMMS V4

Provides semantic analysis using Claude AI for advanced music understanding.
"""

import os
import json
import time
from typing import Dict, Optional, Any, List
from datetime import datetime
from utils.logger import setup_logger

logger = setup_logger(__name__)

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False
    logger.warning("Anthropic SDK not installed. Install with: pip install anthropic")


class ClaudeAnalyzer:
    """
    Claude AI integration for semantic music analysis.
    Provides dimensions 13-15 for HAMMS V4.
    """
    
    # Cost tracking (per 1K tokens)
    CLAUDE_COSTS = {
        "claude-3-opus-20240229": {"input": 0.015, "output": 0.075},
        "claude-3-sonnet-20240229": {"input": 0.003, "output": 0.015},
        "claude-3-haiku-20240307": {"input": 0.00025, "output": 0.00125},
        "claude-2.1": {"input": 0.008, "output": 0.024},
    }
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-3-haiku-20240307",  # Use Haiku for cost efficiency
        cache_manager: Optional[Any] = None,
        cost_monitor: Optional[Any] = None
    ):
        """
        Initialize Claude analyzer.
        
        Args:
            api_key: Anthropic API key. If not provided, looks for ANTHROPIC_API_KEY env var
            model: Claude model to use (haiku recommended for cost)
            cache_manager: Optional cache manager for reducing API calls
            cost_monitor: Optional cost monitor for tracking expenses
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model
        self.cache_manager = cache_manager
        self.cost_monitor = cost_monitor
        
        if ANTHROPIC_AVAILABLE and self.api_key:
            self.client = anthropic.Anthropic(api_key=self.api_key)
            self.enabled = True
            logger.info(f"Claude analyzer enabled with model: {model}")
        else:
            self.client = None
            self.enabled = False
            if not self.api_key:
                logger.warning("Anthropic API key not found. Set ANTHROPIC_API_KEY environment variable.")
    
    def analyze_sentiment(self, lyrics: str, metadata: Dict[str, Any]) -> float:
        """
        Analyze lyrical sentiment (dimension 13).
        
        Args:
            lyrics: Song lyrics text
            metadata: Track metadata for context
            
        Returns:
            Sentiment score from -1.0 (negative) to 1.0 (positive)
        """
        if not self.enabled:
            logger.warning("Claude not enabled, returning neutral sentiment")
            return 0.0
        
        # Check cache first
        cache_key = f"sentiment:{self._hash_input(lyrics[:500])}"
        if self.cache_manager:
            cached = self.cache_manager.get(cache_key)
            if cached is not None:
                logger.debug(f"Cache hit for sentiment analysis")
                return cached
        
        try:
            # Build prompt
            prompt = self._build_sentiment_prompt(lyrics, metadata)
            
            # Make API call
            start_time = time.time()
            response = self.client.messages.create(
                model=self.model,
                max_tokens=100,
                temperature=0.1,  # Low temperature for consistency
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            # Parse response
            result_text = response.content[0].text.strip()
            
            # Extract numeric value
            try:
                # Look for number in response
                import re
                numbers = re.findall(r'-?\d+\.?\d*', result_text)
                if numbers:
                    sentiment = float(numbers[0])
                    sentiment = max(-1.0, min(1.0, sentiment))  # Clamp to [-1, 1]
                else:
                    sentiment = 0.0
            except (ValueError, IndexError):
                logger.warning(f"Could not parse sentiment from: {result_text}")
                sentiment = 0.0
            
            # Track costs
            if self.cost_monitor:
                input_tokens = response.usage.input_tokens
                output_tokens = response.usage.output_tokens
                cost = self._calculate_cost(input_tokens, output_tokens)
                self.cost_monitor.track_request(
                    provider="claude",
                    model=self.model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost=cost,
                    latency=time.time() - start_time
                )
            
            # Cache result
            if self.cache_manager:
                self.cache_manager.set(cache_key, sentiment, ttl=86400 * 7)  # 7 days
            
            return sentiment
            
        except Exception as e:
            logger.error(f"Claude sentiment analysis failed: {e}")
            return 0.0
    
    def analyze_structure(self, lyrics: str, metadata: Dict[str, Any]) -> float:
        """
        Analyze structural complexity (dimension 14).
        
        Args:
            lyrics: Song lyrics text
            metadata: Track metadata for context
            
        Returns:
            Structure complexity score from 0.0 (simple) to 1.0 (complex)
        """
        if not self.enabled:
            logger.warning("Claude not enabled, returning default structure")
            return 0.5
        
        # Check cache
        cache_key = f"structure:{self._hash_input(lyrics[:500])}"
        if self.cache_manager:
            cached = self.cache_manager.get(cache_key)
            if cached is not None:
                logger.debug(f"Cache hit for structure analysis")
                return cached
        
        try:
            # Build prompt
            prompt = self._build_structure_prompt(lyrics, metadata)
            
            # Make API call
            start_time = time.time()
            response = self.client.messages.create(
                model=self.model,
                max_tokens=100,
                temperature=0.1,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            # Parse response
            result_text = response.content[0].text.strip()
            
            # Extract numeric value
            try:
                import re
                numbers = re.findall(r'\d+\.?\d*', result_text)
                if numbers:
                    complexity = float(numbers[0])
                    complexity = max(0.0, min(1.0, complexity))  # Clamp to [0, 1]
                else:
                    complexity = 0.5
            except (ValueError, IndexError):
                logger.warning(f"Could not parse structure from: {result_text}")
                complexity = 0.5
            
            # Track costs
            if self.cost_monitor:
                input_tokens = response.usage.input_tokens
                output_tokens = response.usage.output_tokens
                cost = self._calculate_cost(input_tokens, output_tokens)
                self.cost_monitor.track_request(
                    provider="claude",
                    model=self.model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost=cost,
                    latency=time.time() - start_time
                )
            
            # Cache result
            if self.cache_manager:
                self.cache_manager.set(cache_key, complexity, ttl=86400 * 7)
            
            return complexity
            
        except Exception as e:
            logger.error(f"Claude structure analysis failed: {e}")
            return 0.5
    
    def analyze_cultural_context(self, metadata: Dict[str, Any]) -> float:
        """
        Analyze cultural relevance/impact (dimension 15).
        
        Args:
            metadata: Track metadata including artist, year, genre
            
        Returns:
            Cultural impact score from 0.0 (niche) to 1.0 (mainstream)
        """
        if not self.enabled:
            logger.warning("Claude not enabled, returning default cultural context")
            return 0.5
        
        # Build cache key from metadata
        cache_key = f"cultural:{self._hash_metadata(metadata)}"
        if self.cache_manager:
            cached = self.cache_manager.get(cache_key)
            if cached is not None:
                logger.debug(f"Cache hit for cultural analysis")
                return cached
        
        try:
            # Build prompt
            prompt = self._build_cultural_prompt(metadata)
            
            # Make API call
            start_time = time.time()
            response = self.client.messages.create(
                model=self.model,
                max_tokens=100,
                temperature=0.1,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            # Parse response
            result_text = response.content[0].text.strip()
            
            # Extract numeric value
            try:
                import re
                numbers = re.findall(r'\d+\.?\d*', result_text)
                if numbers:
                    impact = float(numbers[0])
                    impact = max(0.0, min(1.0, impact))  # Clamp to [0, 1]
                else:
                    impact = 0.5
            except (ValueError, IndexError):
                logger.warning(f"Could not parse cultural impact from: {result_text}")
                impact = 0.5
            
            # Track costs
            if self.cost_monitor:
                input_tokens = response.usage.input_tokens
                output_tokens = response.usage.output_tokens
                cost = self._calculate_cost(input_tokens, output_tokens)
                self.cost_monitor.track_request(
                    provider="claude",
                    model=self.model,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    cost=cost,
                    latency=time.time() - start_time
                )
            
            # Cache result
            if self.cache_manager:
                self.cache_manager.set(cache_key, impact, ttl=86400 * 7)
            
            return impact
            
        except Exception as e:
            logger.error(f"Claude cultural analysis failed: {e}")
            return 0.5
    
    def _build_sentiment_prompt(self, lyrics: str, metadata: Dict[str, Any]) -> str:
        """Build prompt for sentiment analysis."""
        artist = metadata.get('artist', 'Unknown')
        title = metadata.get('title', 'Unknown')
        
        return f"""Analyze the sentiment of these lyrics from "{title}" by {artist}.

Lyrics:
{lyrics[:1500]}  # Limit to first 1500 chars to save tokens

Return ONLY a single number between -1.0 (very negative) and 1.0 (very positive).
Consider: emotional tone, energy, message, and overall mood.
Examples: -1.0 = deeply sad/angry, 0.0 = neutral, 1.0 = joyful/uplifting

Response format: Just the number (e.g., 0.65)"""
    
    def _build_structure_prompt(self, lyrics: str, metadata: Dict[str, Any]) -> str:
        """Build prompt for structure analysis."""
        genre = metadata.get('genre', 'Unknown')
        
        return f"""Analyze the structural complexity of these {genre} song lyrics.

Lyrics:
{lyrics[:1500]}

Rate the structural complexity from 0.0 (very simple) to 1.0 (very complex).
Consider: verse/chorus patterns, repetition, lyrical depth, narrative structure.
Examples: 0.0 = single repeated phrase, 0.5 = standard pop structure, 1.0 = progressive/experimental

Response format: Just the number (e.g., 0.45)"""
    
    def _build_cultural_prompt(self, metadata: Dict[str, Any]) -> str:
        """Build prompt for cultural context analysis."""
        artist = metadata.get('artist', 'Unknown')
        title = metadata.get('title', 'Unknown')
        genre = metadata.get('genre', 'Unknown')
        year = metadata.get('year', 'Unknown')
        
        return f"""Rate the cultural impact/relevance of this track:

Artist: {artist}
Title: {title}
Genre: {genre}
Year: {year}

Rate from 0.0 (underground/niche) to 1.0 (mainstream/iconic).
Consider: artist popularity, chart success, cultural influence, genre mainstream appeal.
Examples: 0.0 = obscure underground, 0.5 = known in genre, 1.0 = universally recognized

Response format: Just the number (e.g., 0.75)"""
    
    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate API call cost."""
        if self.model not in self.CLAUDE_COSTS:
            return 0.0
        
        costs = self.CLAUDE_COSTS[self.model]
        input_cost = (input_tokens / 1000) * costs["input"]
        output_cost = (output_tokens / 1000) * costs["output"]
        
        return input_cost + output_cost
    
    def _hash_input(self, text: str) -> str:
        """Create hash for cache key."""
        import hashlib
        return hashlib.md5(text.encode()).hexdigest()
    
    def _hash_metadata(self, metadata: Dict[str, Any]) -> str:
        """Create hash from metadata for cache key."""
        key_parts = [
            str(metadata.get('artist', '')),
            str(metadata.get('title', '')),
            str(metadata.get('genre', '')),
            str(metadata.get('year', ''))
        ]
        return self._hash_input('|'.join(key_parts))