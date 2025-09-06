"""
Musical key-based grouping strategy.
"""

import logging
from typing import List, Dict, Any
from collections import defaultdict

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class KeyGrouper(BaseGrouper):
    """Groups tracks by musical key for harmonic mixing."""
    
    # Camelot Wheel for harmonic mixing
    CAMELOT_WHEEL = {
        "C": "8B", "Am": "8A",
        "G": "9B", "Em": "9A",
        "D": "10B", "Bm": "10A",
        "A": "11B", "F#m": "11A",
        "E": "12B", "C#m": "12A",
        "B": "1B", "G#m": "1A",
        "F#": "2B", "D#m": "2A",
        "Db": "3B", "Bbm": "3A",
        "Ab": "4B", "Fm": "4A",
        "Eb": "5B", "Cm": "5A",
        "Bb": "6B", "Gm": "6A",
        "F": "7B", "Dm": "7A"
    }
    
    @property
    def description(self) -> str:
        return "Groups tracks by musical key for harmonic mixing"
    
    @property
    def performance_impact(self) -> str:
        return "low"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title", "key"]
    
    def get_supported_options(self) -> Dict[str, Any]:
        return {
            "grouping_mode": {
                "type": "string",
                "default": "key",
                "options": ["key", "camelot", "harmonic_compatible"]
            }
        }
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """Group tracks by musical key."""
        mode = options.get("grouping_mode", "key")
        
        tracks_with_key, tracks_without = self.filter_tracks_with_metadata(
            tracks, ["key"]
        )
        
        groups = []
        
        if mode == "key":
            groups = self._group_by_key(tracks_with_key)
        elif mode == "camelot":
            groups = self._group_by_camelot(tracks_with_key)
        elif mode == "harmonic_compatible":
            groups = self._group_by_harmonic_compatibility(tracks_with_key)
        
        if tracks_without:
            groups.append(self.create_group(
                "unknown_key",
                "Unknown Key",
                tracks_without,
                "Tracks without key information",
                {"reason": "missing_key_data"}
            ))
        
        return GroupingResult(
            groups=groups,
            metadata={
                "mode": mode,
                "total_tracks": len(tracks),
                "analyzed_tracks": len(tracks_with_key)
            }
        )
    
    def _group_by_key(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group by musical key."""
        key_groups = defaultdict(list)
        
        for track in tracks:
            key = track.get("key", "").strip()
            if key:
                key_groups[key].append(track)
        
        groups = []
        for key, key_tracks in key_groups.items():
            groups.append(self.create_group(
                f"key_{self._sanitize_key(key)}",
                f"Key: {key}",
                key_tracks,
                f"Tracks in {key}",
                {"key": key}
            ))
        
        return groups
    
    def _group_by_camelot(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group by Camelot wheel position."""
        camelot_groups = defaultdict(list)
        
        for track in tracks:
            key = track.get("key", "").strip()
            camelot = self.CAMELOT_WHEEL.get(key, key)
            if camelot:
                camelot_groups[camelot].append(track)
        
        groups = []
        for camelot, camelot_tracks in camelot_groups.items():
            groups.append(self.create_group(
                f"camelot_{camelot}",
                f"Camelot {camelot}",
                camelot_tracks,
                f"Tracks in Camelot position {camelot}",
                {"camelot": camelot}
            ))
        
        # Sort by Camelot number
        groups.sort(key=lambda g: (
            int(g["metadata"]["camelot"][:-1]) if g["metadata"].get("camelot", "")[:-1].isdigit() else 999,
            g["metadata"].get("camelot", "")[-1]
        ))
        
        return groups
    
    def _group_by_harmonic_compatibility(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group tracks that mix well together harmonically."""
        # This is a simplified version - would need more complex logic for full implementation
        return self._group_by_camelot(tracks)
    
    def _sanitize_key(self, key: str) -> str:
        """Sanitize key for use as ID."""
        return key.replace("#", "sharp").replace("b", "flat").replace(" ", "_").lower()