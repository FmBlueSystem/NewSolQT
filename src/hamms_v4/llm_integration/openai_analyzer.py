"""
OpenAI Analyzer - OpenAI GPT Integration for HAMMS V4

Fallback analyzer using OpenAI GPT models for semantic analysis.
"""

import os
import json
import time
from typing import Dict, Optional, Any, List
from datetime import datetime
from utils.logger import setup_logger

logger = setup_logger(__name__)

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI SDK not installed. Install with: pip install openai")


class OpenAIAnalyzer:
    """
    OpenAI GPT integration for semantic music analysis.
    Serves as fallback when Claude is unavailable.
    """
    
    # Cost tracking (per 1K tokens)
    OPENAI_COSTS = {
        "gpt-4": {"input": 0.03, "output": 0.06},
        "gpt-4-turbo": {"input": 0.01, "output": 0.03},
        "gpt-3.5-turbo": {"input": 0.0005, "output": 0.0015},
        "gpt-3.5-turbo-16k": {"input": 0.003, "output": 0.004},
    }
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-3.5-turbo",  # Cost-effective default
        cache_manager: Optional[Any] = None,
        cost_monitor: Optional[Any] = None
    ):
        """
        Initialize OpenAI analyzer.
        
        Args:
            api_key: OpenAI API key. If not provided, looks for OPENAI_API_KEY env var
            model: GPT model to use (gpt-3.5-turbo recommended for cost)
            cache_manager: Optional cache manager for reducing API calls
            cost_monitor: Optional cost monitor for tracking expenses
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.cache_manager = cache_manager
        self.cost_monitor = cost_monitor
        
        if OPENAI_AVAILABLE and self.api_key:
            self.client = openai.OpenAI(api_key=self.api_key)
            self.enabled = True
            logger.info(f"OpenAI analyzer enabled with model: {model}")
        else:
            self.client = None
            self.enabled = False
            if not self.api_key:
                logger.warning("OpenAI API key not found. Set OPENAI_API_KEY environment variable.")
    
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
            logger.warning("OpenAI not enabled, returning neutral sentiment")
            return 0.0
        
        # Check cache first
        cache_key = f"openai_sentiment:{self._hash_input(lyrics[:500])}"
        if self.cache_manager:
            cached = self.cache_manager.get(cache_key)
            if cached is not None:
                logger.debug(f"Cache hit for OpenAI sentiment analysis")
                return cached
        
        try:
            # Build prompt
            prompt = self._build_sentiment_prompt(lyrics, metadata)
            
            # Make API call
            start_time = time.time()
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a music analysis expert. Respond only with a single number."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,  # Low temperature for consistency
                max_tokens=10,
                response_format={"type": "text"}
            )
            
            # Parse response
            result_text = response.choices[0].message.content.strip()
            
            # Extract numeric value
            try:
                sentiment = float(result_text)
                sentiment = max(-1.0, min(1.0, sentiment))  # Clamp to [-1, 1]
            except ValueError:
                logger.warning(f"Could not parse sentiment from: {result_text}")
                sentiment = 0.0
            
            # Track costs
            if self.cost_monitor:
                usage = response.usage
                cost = self._calculate_cost(usage.prompt_tokens, usage.completion_tokens)
                self.cost_monitor.track_request(
                    provider="openai",
                    model=self.model,
                    input_tokens=usage.prompt_tokens,
                    output_tokens=usage.completion_tokens,
                    cost=cost,
                    latency=time.time() - start_time
                )
            
            # Cache result
            if self.cache_manager:
                self.cache_manager.set(cache_key, sentiment, ttl=86400 * 7)  # 7 days
            
            return sentiment
            
        except Exception as e:
            logger.error(f"OpenAI sentiment analysis failed: {e}")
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
            logger.warning("OpenAI not enabled, returning default structure")
            return 0.5
        
        # Check cache
        cache_key = f"openai_structure:{self._hash_input(lyrics[:500])}"
        if self.cache_manager:
            cached = self.cache_manager.get(cache_key)
            if cached is not None:
                logger.debug(f"Cache hit for OpenAI structure analysis")
                return cached
        
        try:
            # Build prompt
            prompt = self._build_structure_prompt(lyrics, metadata)
            
            # Make API call
            start_time = time.time()
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a music structure analyst. Respond only with a single number between 0 and 1."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=10
            )
            
            # Parse response
            result_text = response.choices[0].message.content.strip()
            
            # Extract numeric value
            try:
                complexity = float(result_text)
                complexity = max(0.0, min(1.0, complexity))  # Clamp to [0, 1]
            except ValueError:
                logger.warning(f"Could not parse structure from: {result_text}")
                complexity = 0.5
            
            # Track costs
            if self.cost_monitor:
                usage = response.usage
                cost = self._calculate_cost(usage.prompt_tokens, usage.completion_tokens)
                self.cost_monitor.track_request(
                    provider="openai",
                    model=self.model,
                    input_tokens=usage.prompt_tokens,
                    output_tokens=usage.completion_tokens,
                    cost=cost,
                    latency=time.time() - start_time
                )
            
            # Cache result
            if self.cache_manager:
                self.cache_manager.set(cache_key, complexity, ttl=86400 * 7)
            
            return complexity
            
        except Exception as e:
            logger.error(f"OpenAI structure analysis failed: {e}")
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
            logger.warning("OpenAI not enabled, returning default cultural context")
            return 0.5
        
        # Build cache key from metadata
        cache_key = f"openai_cultural:{self._hash_metadata(metadata)}"
        if self.cache_manager:
            cached = self.cache_manager.get(cache_key)
            if cached is not None:
                logger.debug(f"Cache hit for OpenAI cultural analysis")
                return cached
        
        try:
            # Build prompt
            prompt = self._build_cultural_prompt(metadata)
            
            # Make API call
            start_time = time.time()
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a music cultural analyst. Respond only with a single number between 0 and 1."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=10
            )
            
            # Parse response
            result_text = response.choices[0].message.content.strip()
            
            # Extract numeric value
            try:
                impact = float(result_text)
                impact = max(0.0, min(1.0, impact))  # Clamp to [0, 1]
            except ValueError:
                logger.warning(f"Could not parse cultural impact from: {result_text}")
                impact = 0.5
            
            # Track costs
            if self.cost_monitor:
                usage = response.usage
                cost = self._calculate_cost(usage.prompt_tokens, usage.completion_tokens)
                self.cost_monitor.track_request(
                    provider="openai",
                    model=self.model,
                    input_tokens=usage.prompt_tokens,
                    output_tokens=usage.completion_tokens,
                    cost=cost,
                    latency=time.time() - start_time
                )
            
            # Cache result
            if self.cache_manager:
                self.cache_manager.set(cache_key, impact, ttl=86400 * 7)
            
            return impact
            
        except Exception as e:
            logger.error(f"OpenAI cultural analysis failed: {e}")
            return 0.5
    
    def _build_sentiment_prompt(self, lyrics: str, metadata: Dict[str, Any]) -> str:
        """Build prompt for sentiment analysis."""
        artist = metadata.get('artist', 'Unknown')
        title = metadata.get('title', 'Unknown')
        
        return f"""Analyze sentiment of lyrics from "{title}" by {artist}.

Lyrics excerpt:
{lyrics[:1000]}

Rate sentiment from -1.0 (very negative) to 1.0 (very positive).
Consider emotional tone, energy, and message.

Respond with ONLY a number (e.g., 0.65)"""
    
    def _build_structure_prompt(self, lyrics: str, metadata: Dict[str, Any]) -> str:
        """Build prompt for structure analysis."""
        genre = metadata.get('genre', 'Unknown')
        
        return f"""Analyze structural complexity of {genre} song lyrics.

Lyrics excerpt:
{lyrics[:1000]}

Rate complexity from 0.0 (very simple) to 1.0 (very complex).
Consider verse/chorus patterns, repetition, and narrative structure.

Respond with ONLY a number (e.g., 0.45)"""
    
    def _build_cultural_prompt(self, metadata: Dict[str, Any]) -> str:
        """Build prompt for cultural context analysis."""
        artist = metadata.get('artist', 'Unknown')
        title = metadata.get('title', 'Unknown')
        genre = metadata.get('genre', 'Unknown')
        year = metadata.get('year', 'Unknown')
        
        return f"""Rate cultural impact of:
Artist: {artist}
Title: {title}
Genre: {genre}
Year: {year}

Rate from 0.0 (underground/niche) to 1.0 (mainstream/iconic).

Respond with ONLY a number (e.g., 0.75)"""
    
    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate API call cost."""
        if self.model not in self.OPENAI_COSTS:
            # Default to GPT-3.5 costs if model not found
            costs = self.OPENAI_COSTS["gpt-3.5-turbo"]
        else:
            costs = self.OPENAI_COSTS[self.model]
        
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