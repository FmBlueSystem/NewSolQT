"""
Seasonal/temporal grouping strategy.
"""

import logging
from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class SeasonalGrouper(BaseGrouper):
    """Groups tracks by seasonal themes and temporal associations."""
    
    SEASONAL_KEYWORDS = {
        "spring": {
            "keywords": ["spring", "bloom", "flower", "fresh", "new", "rebirth", "garden", "rain"],
            "months": [3, 4, 5],
            "mood": "fresh and energetic"
        },
        "summer": {
            "keywords": ["summer", "sun", "beach", "hot", "vacation", "party", "ocean", "sunshine"],
            "months": [6, 7, 8],
            "mood": "upbeat and vibrant"
        },
        "autumn": {
            "keywords": ["autumn", "fall", "leaves", "harvest", "golden", "october", "november"],
            "months": [9, 10, 11],
            "mood": "nostalgic and mellow"
        },
        "winter": {
            "keywords": ["winter", "snow", "cold", "christmas", "holiday", "december", "cozy", "fireplace"],
            "months": [12, 1, 2],
            "mood": "introspective and warm"
        }
    }
    
    @property
    def description(self) -> str:
        return "Groups tracks by seasonal themes and temporal associations"
    
    @property
    def performance_impact(self) -> str:
        return "medium"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title"]
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """Group tracks by seasonal themes."""
        seasonal_groups = defaultdict(list)
        unclassified = []
        
        for track in tracks:
            season = self._detect_season(track)
            if season:
                seasonal_groups[season].append(track)
            else:
                unclassified.append(track)
        
        groups = []
        season_order = ["spring", "summer", "autumn", "winter"]
        
        for season in season_order:
            if season in seasonal_groups:
                season_info = self.SEASONAL_KEYWORDS[season]
                groups.append(self.create_group(
                    f"season_{season}",
                    season.title(),
                    seasonal_groups[season],
                    f"{season.title()} vibes - {season_info['mood']}",
                    {"season": season, "mood": season_info["mood"]}
                ))
        
        if unclassified:
            groups.append(self.create_group(
                "year_round",
                "Year-Round",
                unclassified,
                "Tracks without specific seasonal association",
                {"reason": "no_seasonal_theme"}
            ))
        
        return GroupingResult(
            groups=groups,
            metadata={"total_tracks": len(tracks), "seasonal_tracks": len(tracks) - len(unclassified)}
        )
    
    def _detect_season(self, track: Dict[str, Any]) -> str:
        """Detect seasonal theme from track metadata."""
        # Check title and mood
        title = track.get("title", "").lower()
        mood = track.get("mood", "").lower()
        theme = track.get("lyrics_theme", "").lower() if track.get("lyrics_theme") else ""
        
        combined_text = f"{title} {mood} {theme}"
        
        # Check for seasonal keywords
        for season, info in self.SEASONAL_KEYWORDS.items():
            for keyword in info["keywords"]:
                if keyword in combined_text:
                    return season
        
        # Check release date if available
        if track.get("release_date"):
            try:
                date = datetime.fromisoformat(str(track["release_date"]))
                month = date.month
                for season, info in self.SEASONAL_KEYWORDS.items():
                    if month in info["months"]:
                        return season
            except:
                pass
        
        return None