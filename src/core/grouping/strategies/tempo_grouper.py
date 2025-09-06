"""
Tempo/BPM-based grouping strategy.
"""

import logging
from typing import List, Dict, Any
from collections import defaultdict

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class TempoGrouper(BaseGrouper):
    """Groups tracks by tempo/BPM ranges."""
    
    # Standard tempo ranges for different music styles
    TEMPO_RANGES = {
        "very_slow": {"range": (0, 70), "name": "Very Slow", "desc": "Ballads, ambient"},
        "slow": {"range": (70, 90), "name": "Slow", "desc": "Slow jams, downtempo"},
        "moderate": {"range": (90, 110), "name": "Moderate", "desc": "Mid-tempo grooves"},
        "upbeat": {"range": (110, 130), "name": "Upbeat", "desc": "Dance, pop"},
        "fast": {"range": (130, 150), "name": "Fast", "desc": "House, techno"},
        "very_fast": {"range": (150, 200), "name": "Very Fast", "desc": "Drum & bass, hardcore"},
        "extreme": {"range": (200, 999), "name": "Extreme", "desc": "Speedcore, experimental"}
    }
    
    @property
    def description(self) -> str:
        return "Groups tracks by tempo/BPM ranges"
    
    @property
    def performance_impact(self) -> str:
        return "low"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title", "bpm"]
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """Group tracks by tempo."""
        tracks_with_bpm, tracks_without = self.filter_tracks_with_metadata(
            tracks, ["bpm"]
        )
        
        tempo_groups = defaultdict(list)
        
        for track in tracks_with_bpm:
            bpm = float(track.get("bpm", 0))
            if bpm > 0:
                tempo_key = self._get_tempo_range(bpm)
                tempo_groups[tempo_key].append(track)
        
        groups = []
        for tempo_key, tempo_tracks in tempo_groups.items():
            if tempo_key in self.TEMPO_RANGES:
                range_info = self.TEMPO_RANGES[tempo_key]
                groups.append(self.create_group(
                    f"tempo_{tempo_key}",
                    range_info["name"],
                    tempo_tracks,
                    f"{range_info['desc']} ({range_info['range'][0]}-{range_info['range'][1]} BPM)",
                    {"tempo_range": tempo_key, "bpm_range": range_info["range"]}
                ))
        
        if tracks_without:
            groups.append(self.create_group(
                "unknown_tempo",
                "Unknown Tempo",
                tracks_without,
                "Tracks without BPM information",
                {"reason": "missing_bpm_data"}
            ))
        
        # Sort by BPM range
        tempo_order = ["very_slow", "slow", "moderate", "upbeat", "fast", "very_fast", "extreme"]
        groups.sort(key=lambda g: tempo_order.index(g["metadata"].get("tempo_range", "moderate"))
                    if g["metadata"].get("tempo_range") in tempo_order else 999)
        
        return GroupingResult(
            groups=groups,
            metadata={"total_tracks": len(tracks), "analyzed_tracks": len(tracks_with_bpm)}
        )
    
    def _get_tempo_range(self, bpm: float) -> str:
        """Map BPM to tempo range."""
        for range_key, range_info in self.TEMPO_RANGES.items():
            min_bpm, max_bpm = range_info["range"]
            if min_bpm <= bpm < max_bpm:
                return range_key
        return "moderate"