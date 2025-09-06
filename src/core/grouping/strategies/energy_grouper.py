"""
Energy level-based grouping strategy.
"""

import logging
from typing import List, Dict, Any
from collections import defaultdict

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class EnergyGrouper(BaseGrouper):
    """Groups tracks by energy level and intensity."""
    
    # Energy level definitions
    ENERGY_LEVELS = {
        "very_low": {"range": (0, 0.2), "name": "Very Low Energy", "desc": "Calm, ambient, meditative"},
        "low": {"range": (0.2, 0.4), "name": "Low Energy", "desc": "Relaxed, chill, downtempo"},
        "medium": {"range": (0.4, 0.6), "name": "Medium Energy", "desc": "Moderate, balanced tempo"},
        "high": {"range": (0.6, 0.8), "name": "High Energy", "desc": "Upbeat, energetic, driving"},
        "very_high": {"range": (0.8, 1.0), "name": "Very High Energy", "desc": "Intense, powerful, explosive"}
    }
    
    @property
    def description(self) -> str:
        return "Groups tracks by energy level and intensity"
    
    @property
    def performance_impact(self) -> str:
        return "low"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title", "energy"]
    
    def get_supported_options(self) -> Dict[str, Any]:
        return {
            "num_levels": {
                "type": "integer",
                "default": 5,
                "min": 3,
                "max": 10,
                "description": "Number of energy levels"
            },
            "distribution": {
                "type": "string",
                "default": "equal",
                "options": ["equal", "logarithmic", "custom"]
            }
        }
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """Group tracks by energy level."""
        num_levels = options.get("num_levels", 5)
        distribution = options.get("distribution", "equal")
        
        tracks_with_energy, tracks_without = self.filter_tracks_with_metadata(
            tracks, ["energy"]
        )
        
        groups = []
        
        if num_levels == 5 and distribution == "equal":
            groups = self._group_by_standard_levels(tracks_with_energy)
        else:
            groups = self._group_by_custom_levels(tracks_with_energy, num_levels, distribution)
        
        if tracks_without:
            groups.append(self.create_group(
                "unknown_energy",
                "Unknown Energy",
                tracks_without,
                "Tracks without energy analysis",
                {"reason": "missing_energy_data"}
            ))
        
        return GroupingResult(
            groups=groups,
            metadata={
                "total_tracks": len(tracks),
                "analyzed_tracks": len(tracks_with_energy),
                "num_levels": num_levels
            }
        )
    
    def _group_by_standard_levels(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group using standard energy levels."""
        energy_groups = defaultdict(list)
        
        for track in tracks:
            energy = float(track.get("energy", 0))
            level_key = self._get_energy_level(energy)
            energy_groups[level_key].append(track)
        
        groups = []
        for level_key, level_tracks in energy_groups.items():
            if level_key in self.ENERGY_LEVELS:
                level_info = self.ENERGY_LEVELS[level_key]
                groups.append(self.create_group(
                    f"energy_{level_key}",
                    level_info["name"],
                    level_tracks,
                    level_info["desc"],
                    {"energy_level": level_key, "range": level_info["range"]}
                ))
        
        # Sort by energy level
        level_order = ["very_low", "low", "medium", "high", "very_high"]
        groups.sort(key=lambda g: level_order.index(g["metadata"].get("energy_level", "medium")))
        
        return groups
    
    def _group_by_custom_levels(
        self,
        tracks: List[Dict[str, Any]],
        num_levels: int,
        distribution: str
    ) -> List[Dict[str, Any]]:
        """Group using custom number of levels."""
        if distribution == "logarithmic":
            # Create logarithmic boundaries
            import numpy as np
            boundaries = np.logspace(-2, 0, num_levels + 1)
            boundaries = (boundaries - boundaries.min()) / (boundaries.max() - boundaries.min())
        else:
            # Equal distribution
            boundaries = [i / num_levels for i in range(num_levels + 1)]
        
        energy_groups = defaultdict(list)
        
        for track in tracks:
            energy = float(track.get("energy", 0))
            for i in range(len(boundaries) - 1):
                if boundaries[i] <= energy < boundaries[i + 1]:
                    energy_groups[i].append(track)
                    break
        
        groups = []
        for level, level_tracks in energy_groups.items():
            if level_tracks:
                start = boundaries[level]
                end = boundaries[level + 1]
                
                # Generate descriptive name
                if level == 0:
                    name = "Lowest Energy"
                elif level == num_levels - 1:
                    name = "Highest Energy"
                else:
                    name = f"Energy Level {level + 1}/{num_levels}"
                
                groups.append(self.create_group(
                    f"energy_level_{level}",
                    name,
                    level_tracks,
                    f"Energy range: {start:.2f} - {end:.2f}",
                    {"level": level, "range": (start, end)}
                ))
        
        return groups
    
    def _get_energy_level(self, energy: float) -> str:
        """Map energy value to standard level."""
        for level_key, level_info in self.ENERGY_LEVELS.items():
            min_val, max_val = level_info["range"]
            if min_val <= energy < max_val:
                return level_key
        return "medium"  # Default fallback