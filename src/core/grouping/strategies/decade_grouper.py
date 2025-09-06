"""
Decade-based grouping strategy (simplified from year_grouper).
"""

from .year_grouper import YearGrouper
from .base_grouper import GroupingResult
from typing import List, Dict, Any


class DecadeGrouper(YearGrouper):
    """Groups tracks by decade."""
    
    @property
    def description(self) -> str:
        return "Groups tracks by decade of release"
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """Group tracks by decade."""
        # Force decade mode in year grouper
        options["grouping_mode"] = "decade"
        return super().group(tracks, options)