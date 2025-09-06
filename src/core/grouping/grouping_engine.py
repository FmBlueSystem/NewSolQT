"""
Core grouping engine for intelligent music organization.

This module implements the main engine that orchestrates different grouping
strategies and manages the grouping pipeline.
"""

import logging
from typing import List, Dict, Any, Optional, Type
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import json
import hashlib

from .strategies.base_grouper import BaseGrouper, GroupingResult
from .cache_manager import CacheManager

logger = logging.getLogger(__name__)


class GroupingType(Enum):
    """Available grouping strategies."""
    MOOD = "mood"
    YEAR = "year"
    GENRE = "genre"
    LYRICS_THEME = "lyrics_theme"
    ENERGY = "energy"
    TEMPO = "tempo"
    KEY = "key"
    DECADE = "decade"
    SEASONAL = "seasonal"
    ACOUSTIC_PROPERTIES = "acoustic_properties"


@dataclass
class GroupingConfig:
    """Configuration for grouping operations."""
    max_items: int = 10000
    min_group_size: int = 3
    max_groups: int = 50
    cache_enabled: bool = True
    cache_ttl: int = 3600
    include_uncategorized: bool = True
    confidence_threshold: float = 0.7


class GroupingEngine:
    """
    Main engine for intelligent music grouping.
    
    Orchestrates different grouping strategies and manages caching,
    performance optimization, and graceful degradation.
    """
    
    def __init__(self, config: Optional[GroupingConfig] = None):
        """
        Initialize the grouping engine.
        
        Args:
            config: Optional configuration object
        """
        self.config = config or GroupingConfig()
        self.cache_manager = CacheManager(
            ttl=self.config.cache_ttl,
            enabled=self.config.cache_enabled
        )
        self._strategies: Dict[GroupingType, BaseGrouper] = {}
        self._initialize_strategies()
        
    def _initialize_strategies(self) -> None:
        """Load and initialize all available grouping strategies."""
        # Lazy import to avoid circular dependencies
        from .strategies.mood_grouper import MoodGrouper
        from .strategies.year_grouper import YearGrouper
        from .strategies.genre_grouper import GenreGrouper
        from .strategies.lyrics_theme_grouper import LyricsThemeGrouper
        from .strategies.energy_grouper import EnergyGrouper
        from .strategies.tempo_grouper import TempoGrouper
        from .strategies.key_grouper import KeyGrouper
        from .strategies.decade_grouper import DecadeGrouper
        from .strategies.seasonal_grouper import SeasonalGrouper
        from .strategies.acoustic_grouper import AcousticPropertiesGrouper
        
        self._strategies = {
            GroupingType.MOOD: MoodGrouper(self.config),
            GroupingType.YEAR: YearGrouper(self.config),
            GroupingType.GENRE: GenreGrouper(self.config),
            GroupingType.LYRICS_THEME: LyricsThemeGrouper(self.config),
            GroupingType.ENERGY: EnergyGrouper(self.config),
            GroupingType.TEMPO: TempoGrouper(self.config),
            GroupingType.KEY: KeyGrouper(self.config),
            GroupingType.DECADE: DecadeGrouper(self.config),
            GroupingType.SEASONAL: SeasonalGrouper(self.config),
            GroupingType.ACOUSTIC_PROPERTIES: AcousticPropertiesGrouper(self.config),
        }
        
        logger.info(f"Initialized {len(self._strategies)} grouping strategies")
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        grouping_type: GroupingType,
        options: Optional[Dict[str, Any]] = None
    ) -> GroupingResult:
        """
        Group tracks using the specified strategy.
        
        Args:
            tracks: List of track dictionaries with metadata
            grouping_type: Type of grouping to apply
            options: Optional strategy-specific options
            
        Returns:
            GroupingResult object containing grouped tracks
        """
        # Validate input
        if not tracks:
            return GroupingResult(groups=[], metadata={
                "error": "No tracks provided",
                "timestamp": datetime.now().isoformat()
            })
        
        if len(tracks) > self.config.max_items:
            logger.warning(
                f"Track count ({len(tracks)}) exceeds max_items "
                f"({self.config.max_items}), truncating"
            )
            tracks = tracks[:self.config.max_items]
        
        # Generate cache key
        cache_key = self._generate_cache_key(tracks, grouping_type, options)
        
        # Check cache
        if self.config.cache_enabled:
            cached_result = self.cache_manager.get(cache_key)
            if cached_result:
                logger.debug(f"Cache hit for {grouping_type.value}")
                return cached_result
        
        # Get strategy
        strategy = self._strategies.get(grouping_type)
        if not strategy:
            raise ValueError(f"Unknown grouping type: {grouping_type}")
        
        # Execute grouping
        logger.info(
            f"Executing {grouping_type.value} grouping on {len(tracks)} tracks"
        )
        
        try:
            result = strategy.group(tracks, options or {})
            
            # Post-process results
            result = self._post_process_result(result)
            
            # Cache result
            if self.config.cache_enabled:
                self.cache_manager.set(cache_key, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Grouping failed: {e}")
            # Return degraded result
            return self._create_fallback_result(tracks, grouping_type, str(e))
    
    def group_multi(
        self,
        tracks: List[Dict[str, Any]],
        grouping_types: List[GroupingType],
        options: Optional[Dict[GroupingType, Dict[str, Any]]] = None
    ) -> Dict[GroupingType, GroupingResult]:
        """
        Apply multiple grouping strategies to the same track set.
        
        Args:
            tracks: List of track dictionaries
            grouping_types: List of grouping types to apply
            options: Optional per-strategy options
            
        Returns:
            Dictionary mapping grouping type to results
        """
        results = {}
        options = options or {}
        
        for grouping_type in grouping_types:
            try:
                results[grouping_type] = self.group(
                    tracks,
                    grouping_type,
                    options.get(grouping_type, {})
                )
            except Exception as e:
                logger.error(f"Failed to apply {grouping_type.value}: {e}")
                results[grouping_type] = self._create_fallback_result(
                    tracks, grouping_type, str(e)
                )
        
        return results
    
    def get_available_strategies(self) -> List[Dict[str, Any]]:
        """
        Get information about available grouping strategies.
        
        Returns:
            List of strategy information dictionaries
        """
        strategies = []
        for grouping_type, strategy in self._strategies.items():
            strategies.append({
                "type": grouping_type.value,
                "name": strategy.name,
                "description": strategy.description,
                "requires_ai": strategy.requires_ai,
                "performance_impact": strategy.performance_impact,
                "supported_options": strategy.get_supported_options()
            })
        return strategies
    
    def _generate_cache_key(
        self,
        tracks: List[Dict[str, Any]],
        grouping_type: GroupingType,
        options: Optional[Dict[str, Any]]
    ) -> str:
        """Generate a unique cache key for the grouping operation."""
        # Create a hash of track IDs and relevant metadata
        track_ids = sorted([str(t.get("id", "")) for t in tracks])
        key_data = {
            "track_ids": track_ids[:100],  # Limit for performance
            "count": len(tracks),
            "type": grouping_type.value,
            "options": options or {}
        }
        
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_str.encode()).hexdigest()
    
    def _post_process_result(self, result: GroupingResult) -> GroupingResult:
        """Apply post-processing to grouping results."""
        # Filter out small groups if configured
        if self.config.min_group_size > 1:
            filtered_groups = []
            uncategorized_tracks = []
            
            for group in result.groups:
                if len(group["tracks"]) >= self.config.min_group_size:
                    filtered_groups.append(group)
                else:
                    uncategorized_tracks.extend(group["tracks"])
            
            # Add uncategorized group if needed
            if uncategorized_tracks and self.config.include_uncategorized:
                filtered_groups.append({
                    "id": "uncategorized",
                    "name": "Uncategorized",
                    "description": "Tracks that don't fit other groups",
                    "tracks": uncategorized_tracks,
                    "metadata": {"reason": "below_min_group_size"}
                })
            
            result.groups = filtered_groups
        
        # Limit number of groups
        if len(result.groups) > self.config.max_groups:
            # Sort by track count and keep top groups
            result.groups.sort(key=lambda g: len(g["tracks"]), reverse=True)
            result.groups = result.groups[:self.config.max_groups]
        
        # Add summary statistics
        result.metadata["statistics"] = {
            "total_groups": len(result.groups),
            "total_tracks": sum(len(g["tracks"]) for g in result.groups),
            "avg_group_size": (
                sum(len(g["tracks"]) for g in result.groups) / len(result.groups)
                if result.groups else 0
            )
        }
        
        return result
    
    def _create_fallback_result(
        self,
        tracks: List[Dict[str, Any]],
        grouping_type: GroupingType,
        error: str
    ) -> GroupingResult:
        """Create a fallback result when grouping fails."""
        return GroupingResult(
            groups=[{
                "id": "all",
                "name": "All Tracks",
                "description": f"Fallback group due to {grouping_type.value} failure",
                "tracks": tracks,
                "metadata": {
                    "fallback": True,
                    "error": error,
                    "grouping_type": grouping_type.value
                }
            }],
            metadata={
                "error": error,
                "fallback": True,
                "timestamp": datetime.now().isoformat()
            }
        )
    
    def clear_cache(self, grouping_type: Optional[GroupingType] = None) -> None:
        """
        Clear cached results.
        
        Args:
            grouping_type: Optional specific type to clear, or all if None
        """
        if grouping_type:
            # Clear specific pattern
            pattern = f"*{grouping_type.value}*"
            self.cache_manager.clear_pattern(pattern)
        else:
            self.cache_manager.clear_all()
        
        logger.info(f"Cleared cache for {grouping_type.value if grouping_type else 'all'}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get engine statistics and performance metrics."""
        return {
            "strategies_loaded": len(self._strategies),
            "cache_stats": self.cache_manager.get_stats(),
            "config": {
                "max_items": self.config.max_items,
                "max_groups": self.config.max_groups,
                "cache_enabled": self.config.cache_enabled
            }
        }