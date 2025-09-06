"""
Acoustic properties-based grouping strategy.
"""

import logging
from typing import List, Dict, Any
from collections import defaultdict

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class AcousticPropertiesGrouper(BaseGrouper):
    """Groups tracks by acoustic properties like instrumentalness, speechiness, etc."""
    
    @property
    def description(self) -> str:
        return "Groups tracks by acoustic properties and characteristics"
    
    @property
    def performance_impact(self) -> str:
        return "medium"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title"]
    
    def get_supported_options(self) -> Dict[str, Any]:
        return {
            "property_type": {
                "type": "string",
                "default": "combined",
                "options": ["instrumentalness", "speechiness", "acousticness", "liveness", "combined"]
            },
            "threshold": {
                "type": "float",
                "default": 0.5,
                "min": 0.0,
                "max": 1.0
            }
        }
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """Group tracks by acoustic properties."""
        property_type = options.get("property_type", "combined")
        threshold = options.get("threshold", 0.5)
        
        if property_type == "combined":
            groups = self._group_by_combined_properties(tracks, threshold)
        else:
            groups = self._group_by_single_property(tracks, property_type, threshold)
        
        return GroupingResult(
            groups=groups,
            metadata={
                "property_type": property_type,
                "threshold": threshold,
                "total_tracks": len(tracks)
            }
        )
    
    def _group_by_combined_properties(
        self,
        tracks: List[Dict[str, Any]],
        threshold: float
    ) -> List[Dict[str, Any]]:
        """Group by combination of acoustic properties."""
        groups_dict = {
            "instrumental": [],
            "vocal": [],
            "spoken": [],
            "acoustic": [],
            "electronic": [],
            "live": [],
            "studio": [],
            "unclassified": []
        }
        
        for track in tracks:
            instrumentalness = track.get("instrumentalness", 0)
            speechiness = track.get("speechiness", 0)
            acousticness = track.get("acousticness", 0)
            liveness = track.get("liveness", 0)
            
            # Classify based on properties
            if instrumentalness > threshold:
                groups_dict["instrumental"].append(track)
            elif speechiness > threshold:
                groups_dict["spoken"].append(track)
            elif acousticness > threshold:
                groups_dict["acoustic"].append(track)
            elif liveness > threshold:
                groups_dict["live"].append(track)
            elif acousticness < 0.3:  # Low acousticness suggests electronic
                groups_dict["electronic"].append(track)
            elif instrumentalness < 0.3:  # Low instrumentalness suggests vocal
                groups_dict["vocal"].append(track)
            else:
                groups_dict["unclassified"].append(track)
        
        # Convert to group list
        groups = []
        group_info = {
            "instrumental": ("Instrumental", "Tracks without vocals"),
            "vocal": ("Vocal Focus", "Tracks with prominent vocals"),
            "spoken": ("Spoken Word", "Tracks with speech/podcast content"),
            "acoustic": ("Acoustic", "Acoustic instrument recordings"),
            "electronic": ("Electronic", "Electronic/synthesized music"),
            "live": ("Live Recordings", "Live performance recordings"),
            "studio": ("Studio", "Studio recordings"),
            "unclassified": ("Mixed Properties", "Tracks with mixed acoustic properties")
        }
        
        for key, tracks_list in groups_dict.items():
            if tracks_list:
                name, desc = group_info[key]
                groups.append(self.create_group(
                    f"acoustic_{key}",
                    name,
                    tracks_list,
                    desc,
                    {"property": key, "track_count": len(tracks_list)}
                ))
        
        return groups
    
    def _group_by_single_property(
        self,
        tracks: List[Dict[str, Any]],
        property_name: str,
        threshold: float
    ) -> List[Dict[str, Any]]:
        """Group by a single acoustic property."""
        high_group = []
        low_group = []
        missing_group = []
        
        for track in tracks:
            if property_name in track:
                value = track[property_name]
                if value > threshold:
                    high_group.append(track)
                else:
                    low_group.append(track)
            else:
                missing_group.append(track)
        
        groups = []
        
        if high_group:
            groups.append(self.create_group(
                f"{property_name}_high",
                f"High {property_name.title()}",
                high_group,
                f"Tracks with high {property_name} (>{threshold})",
                {"property": property_name, "level": "high", "threshold": threshold}
            ))
        
        if low_group:
            groups.append(self.create_group(
                f"{property_name}_low",
                f"Low {property_name.title()}",
                low_group,
                f"Tracks with low {property_name} (<={threshold})",
                {"property": property_name, "level": "low", "threshold": threshold}
            ))
        
        if missing_group:
            groups.append(self.create_group(
                f"{property_name}_unknown",
                f"Unknown {property_name.title()}",
                missing_group,
                f"Tracks without {property_name} data",
                {"property": property_name, "reason": "missing_data"}
            ))
        
        return groups