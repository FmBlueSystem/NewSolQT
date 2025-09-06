"""
LLM Service for AI-powered metadata enrichment
Integrates with OpenAI GPT-4 for advanced analysis
"""

import asyncio
import json
from typing import Dict, Any, Optional, List
import logging
import hashlib

from src.api.core.config import settings
from src.api.core.redis_client import redis_manager, cache_result

logger = logging.getLogger(__name__)

# Only import OpenAI if LLM is enabled
if settings.LLM_ENABLED and settings.OPENAI_API_KEY:
    try:
        import openai
        openai.api_key = settings.OPENAI_API_KEY
        LLM_AVAILABLE = True
    except ImportError:
        logger.warning("OpenAI library not installed. LLM features disabled.")
        LLM_AVAILABLE = False
else:
    LLM_AVAILABLE = False


class LLMService:
    """Service for LLM-based music metadata enrichment"""
    
    def __init__(self):
        self.enabled = LLM_AVAILABLE
        self.model = settings.OPENAI_MODEL
        self.max_tokens = settings.OPENAI_MAX_TOKENS
        self.temperature = settings.OPENAI_TEMPERATURE
        
        # Prompts for different analysis types
        self.prompts = {
            "metadata_enrichment": """
                Analyze this music track metadata and provide enriched information:
                
                Track: {title}
                Artist: {artist}
                Genre: {genre}
                BPM: {bpm}
                Key: {key}
                Energy: {energy}
                
                Provide a JSON response with:
                1. sub_genres: List of specific sub-genres
                2. mood_tags: List of mood descriptors
                3. era: Musical era or time period
                4. similar_artists: List of 3-5 similar artists
                5. mixing_tips: Brief mixing recommendations
                6. cultural_context: Cultural or historical context
                7. emotional_profile: Emotional characteristics
                
                Format as valid JSON only, no additional text.
            """,
            
            "structure_analysis": """
                Analyze the structure of this electronic music track:
                
                Duration: {duration} seconds
                Genre: {genre}
                Energy Pattern: {energy_pattern}
                
                Identify the typical structure segments (intro, buildup, drop, breakdown, outro)
                with approximate timestamps and energy levels.
                
                Return as JSON with 'segments' array containing objects with:
                - type: segment type
                - start_time: seconds
                - end_time: seconds
                - energy_level: 0-1
                - description: brief description
            """,
            
            "compatibility_analysis": """
                Analyze mixing compatibility between these tracks:
                
                Track 1: {track1_info}
                Track 2: {track2_info}
                
                Compatibility Score: {compatibility_score}
                Key Distance: {harmonic_distance}
                BPM Difference: {bpm_diff}
                
                Provide mixing recommendations including:
                1. transition_strategy: Recommended approach
                2. eq_adjustments: EQ tips for smooth transition
                3. effects_suggestions: Effects to use
                4. cue_points: Where to start mixing
                5. potential_issues: Any challenges to watch for
                
                Return as JSON only.
            """
        }
    
    async def enrich_metadata(self, track_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enrich track metadata using LLM
        
        Args:
            track_data: Basic track metadata
            
        Returns:
            Dictionary with LLM-enriched metadata
        """
        if not self.enabled:
            return {"llm_enrichment": None}
        
        try:
            # Generate cache key
            cache_key = self._generate_cache_key("enrich", track_data)
            
            # Check cache
            if settings.LLM_CACHE_ENABLED:
                cached = await redis_manager.get(cache_key)
                if cached:
                    logger.debug(f"LLM cache hit for enrichment")
                    return {"llm_enrichment": cached}
            
            # Prepare prompt
            prompt = self.prompts["metadata_enrichment"].format(
                title=track_data.get("title", "Unknown"),
                artist=track_data.get("artist", "Unknown"),
                genre=track_data.get("genre", "Electronic"),
                bpm=track_data.get("vector", {}).get("bpm", 120),
                key=track_data.get("vector", {}).get("key", "C"),
                energy=track_data.get("vector", {}).get("energy", 0.5)
            )
            
            # Call OpenAI API
            response = await self._call_openai(prompt)
            
            if response:
                # Parse JSON response
                try:
                    enrichment = json.loads(response)
                    
                    # Cache result
                    if settings.LLM_CACHE_ENABLED:
                        await redis_manager.set(cache_key, enrichment, ttl=3600)
                    
                    return {"llm_enrichment": enrichment}
                    
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse LLM response as JSON: {response}")
                    return {"llm_enrichment": None}
            
            return {"llm_enrichment": None}
            
        except Exception as e:
            logger.error(f"LLM enrichment failed: {e}")
            return {"llm_enrichment": None}
    
    async def analyze_structure(self, track_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze track structure using LLM
        
        Args:
            track_data: Track metadata including duration and genre
            
        Returns:
            Dictionary with structure segments
        """
        if not self.enabled:
            # Return default structure
            return self._get_default_structure(track_data)
        
        try:
            # Prepare energy pattern description
            energy = track_data.get("vector", {}).get("energy", 0.5)
            energy_pattern = "high energy" if energy > 0.7 else "moderate energy" if energy > 0.4 else "low energy"
            
            prompt = self.prompts["structure_analysis"].format(
                duration=track_data.get("duration", 240),
                genre=track_data.get("genre", "Electronic"),
                energy_pattern=energy_pattern
            )
            
            response = await self._call_openai(prompt)
            
            if response:
                try:
                    structure_data = json.loads(response)
                    return structure_data
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse structure response: {response}")
            
        except Exception as e:
            logger.error(f"Structure analysis failed: {e}")
        
        return self._get_default_structure(track_data)
    
    async def analyze_compatibility(
        self,
        track1: Dict[str, Any],
        track2: Dict[str, Any],
        compatibility_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Get AI-powered mixing recommendations
        
        Args:
            track1: First track data
            track2: Second track data
            compatibility_data: Basic compatibility scores
            
        Returns:
            Dictionary with mixing recommendations
        """
        if not self.enabled:
            return {}
        
        try:
            # Prepare track info
            track1_info = f"{track1.get('artist', 'Unknown')} - {track1.get('title', 'Unknown')} ({track1.get('genre', 'Electronic')}, {track1.get('bpm', 120)} BPM, Key: {track1.get('key', 'C')})"
            track2_info = f"{track2.get('artist', 'Unknown')} - {track2.get('title', 'Unknown')} ({track2.get('genre', 'Electronic')}, {track2.get('bpm', 120)} BPM, Key: {track2.get('key', 'C')})"
            
            bpm_diff = abs(track1.get('bpm', 120) - track2.get('bpm', 120))
            
            prompt = self.prompts["compatibility_analysis"].format(
                track1_info=track1_info,
                track2_info=track2_info,
                compatibility_score=compatibility_data.get('compatibility_score', 0.5),
                harmonic_distance=compatibility_data.get('harmonic_distance', 0),
                bpm_diff=bpm_diff
            )
            
            response = await self._call_openai(prompt)
            
            if response:
                try:
                    recommendations = json.loads(response)
                    return {"ai_recommendations": recommendations}
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse compatibility response: {response}")
            
        except Exception as e:
            logger.error(f"Compatibility analysis failed: {e}")
        
        return {}
    
    async def _call_openai(self, prompt: str) -> Optional[str]:
        """
        Make API call to OpenAI
        
        Args:
            prompt: The prompt to send
            
        Returns:
            Response text or None if failed
        """
        if not LLM_AVAILABLE:
            return None
        
        try:
            # Set timeout for API call
            async def make_request():
                response = await asyncio.to_thread(
                    openai.ChatCompletion.create,
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a music analysis expert specializing in electronic music, DJing, and music production. Always respond with valid JSON only."},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=self.max_tokens,
                    temperature=self.temperature
                )
                return response.choices[0].message.content
            
            # Apply timeout
            response = await asyncio.wait_for(
                make_request(),
                timeout=settings.LLM_TIMEOUT_SECONDS
            )
            
            return response
            
        except asyncio.TimeoutError:
            logger.error(f"OpenAI API timeout after {settings.LLM_TIMEOUT_SECONDS} seconds")
            return None
        except Exception as e:
            logger.error(f"OpenAI API call failed: {e}")
            return None
    
    def _generate_cache_key(self, operation: str, data: Dict[str, Any]) -> str:
        """Generate cache key for LLM results"""
        # Create a stable hash of relevant data
        key_data = {
            "op": operation,
            "title": data.get("title"),
            "artist": data.get("artist"),
            "genre": data.get("genre"),
            "bpm": data.get("vector", {}).get("bpm"),
            "key": data.get("vector", {}).get("key")
        }
        
        key_string = json.dumps(key_data, sort_keys=True)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        
        return f"llm:{operation}:{key_hash}"
    
    def _get_default_structure(self, track_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get default track structure when LLM is unavailable"""
        duration = track_data.get("duration", 240)
        
        # Standard electronic music structure
        segments = []
        
        if duration >= 240:  # 4+ minutes
            segments = [
                {"type": "intro", "start_time": 0, "end_time": 30, "energy_level": 0.3},
                {"type": "buildup", "start_time": 30, "end_time": 60, "energy_level": 0.6},
                {"type": "drop", "start_time": 60, "end_time": 120, "energy_level": 0.9},
                {"type": "breakdown", "start_time": 120, "end_time": 180, "energy_level": 0.5},
                {"type": "drop", "start_time": 180, "end_time": 210, "energy_level": 0.85},
                {"type": "outro", "start_time": 210, "end_time": duration, "energy_level": 0.3}
            ]
        elif duration >= 180:  # 3+ minutes
            segments = [
                {"type": "intro", "start_time": 0, "end_time": 20, "energy_level": 0.3},
                {"type": "buildup", "start_time": 20, "end_time": 40, "energy_level": 0.6},
                {"type": "drop", "start_time": 40, "end_time": 100, "energy_level": 0.9},
                {"type": "breakdown", "start_time": 100, "end_time": 140, "energy_level": 0.5},
                {"type": "outro", "start_time": 140, "end_time": duration, "energy_level": 0.3}
            ]
        else:  # Shorter tracks
            segments = [
                {"type": "intro", "start_time": 0, "end_time": 15, "energy_level": 0.3},
                {"type": "main", "start_time": 15, "end_time": duration - 15, "energy_level": 0.7},
                {"type": "outro", "start_time": duration - 15, "end_time": duration, "energy_level": 0.3}
            ]
        
        return {"segments": segments}