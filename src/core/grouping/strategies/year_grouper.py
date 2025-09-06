"""
Year-based grouping strategy.
"""

import logging
from typing import List, Dict, Any
from collections import defaultdict
from datetime import datetime

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class YearGrouper(BaseGrouper):
    """Groups tracks by release year."""
    
    @property
    def description(self) -> str:
        return "Groups tracks by release year"
    
    @property
    def performance_impact(self) -> str:
        return "low"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title", "year"]
    
    def get_supported_options(self) -> Dict[str, Any]:
        return {
            "grouping_mode": {
                "type": "string",
                "default": "year",
                "options": ["year", "decade", "era", "range"]
            },
            "sort_order": {
                "type": "string",
                "default": "desc",
                "options": ["asc", "desc"]
            },
            "year_range": {
                "type": "integer",
                "default": 5,
                "min": 1,
                "max": 50,
                "description": "Years per group when using 'range' mode"
            }
        }
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """
        Group tracks by year.
        
        Args:
            tracks: List of track dictionaries with year metadata
            options: Grouping options
            
        Returns:
            GroupingResult with year-based groups
        """
        # Parse options
        mode = options.get("grouping_mode", "year")
        sort_order = options.get("sort_order", "desc")
        year_range = options.get("year_range", 5)
        
        # Separate tracks with and without year data
        tracks_with_year, tracks_without = self.filter_tracks_with_metadata(
            tracks,
            ["year"]
        )
        
        groups = []
        
        # Apply grouping based on mode
        if mode == "year":
            groups = self._group_by_year(tracks_with_year)
        elif mode == "decade":
            groups = self._group_by_decade(tracks_with_year)
        elif mode == "era":
            groups = self._group_by_era(tracks_with_year)
        elif mode == "range":
            groups = self._group_by_range(tracks_with_year, year_range)
        else:
            logger.warning(f"Unknown grouping mode: {mode}")
            groups = self._group_by_year(tracks_with_year)
        
        # Sort groups
        if sort_order == "asc":
            groups.sort(key=lambda g: g.get("metadata", {}).get("sort_key", 0))
        else:
            groups.sort(key=lambda g: g.get("metadata", {}).get("sort_key", 0), reverse=True)
        
        # Add tracks without year
        if tracks_without:
            groups.append(self.create_group(
                "unknown_year",
                "Unknown Year",
                tracks_without,
                "Tracks without year information",
                {"reason": "missing_year_data", "sort_key": -1}
            ))
        
        return GroupingResult(
            groups=groups,
            metadata={
                "mode": mode,
                "total_tracks": len(tracks),
                "tracks_with_year": len(tracks_with_year),
                "sort_order": sort_order,
                "grouping_options": options
            }
        )
    
    def _group_by_year(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group tracks by exact year."""
        year_groups = defaultdict(list)
        
        for track in tracks:
            year = self._extract_year(track)
            if year:
                year_groups[year].append(track)
        
        # Convert to group list
        groups = []
        for year, year_tracks in year_groups.items():
            groups.append(self.create_group(
                f"year_{year}",
                str(year),
                year_tracks,
                f"Released in {year}",
                {"year": year, "sort_key": year}
            ))
        
        return groups
    
    def _group_by_decade(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group tracks by decade."""
        decade_groups = defaultdict(list)
        
        for track in tracks:
            year = self._extract_year(track)
            if year:
                decade = (year // 10) * 10
                decade_groups[decade].append(track)
        
        # Convert to group list
        groups = []
        for decade, decade_tracks in decade_groups.items():
            groups.append(self.create_group(
                f"decade_{decade}s",
                f"{decade}s",
                decade_tracks,
                f"Released in the {decade}s",
                {"decade": decade, "sort_key": decade}
            ))
        
        return groups
    
    def _group_by_era(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group tracks by musical era."""
        era_definitions = [
            (1900, 1949, "Early 20th Century", "early_20th"),
            (1950, 1959, "1950s - Rock 'n' Roll Era", "50s_rock"),
            (1960, 1969, "1960s - British Invasion & Psychedelia", "60s_invasion"),
            (1970, 1979, "1970s - Disco & Punk", "70s_disco_punk"),
            (1980, 1989, "1980s - New Wave & Hip Hop", "80s_new_wave"),
            (1990, 1999, "1990s - Grunge & Electronic", "90s_grunge"),
            (2000, 2009, "2000s - Digital Revolution", "00s_digital"),
            (2010, 2019, "2010s - Streaming Era", "10s_streaming"),
            (2020, 2029, "2020s - Contemporary", "20s_contemporary"),
        ]
        
        era_groups = defaultdict(list)
        
        for track in tracks:
            year = self._extract_year(track)
            if year:
                for start, end, era_name, era_id in era_definitions:
                    if start <= year <= end:
                        era_groups[(era_id, era_name, start)].append(track)
                        break
                else:
                    # Track doesn't fit any era
                    if year < 1900:
                        era_groups[("pre_1900", "Pre-1900", 0)].append(track)
                    else:
                        era_groups[("future", "Future", 9999)].append(track)
        
        # Convert to group list
        groups = []
        for (era_id, era_name, sort_key), era_tracks in era_groups.items():
            groups.append(self.create_group(
                f"era_{era_id}",
                era_name,
                era_tracks,
                f"Music from {era_name}",
                {"era": era_id, "sort_key": sort_key}
            ))
        
        return groups
    
    def _group_by_range(
        self,
        tracks: List[Dict[str, Any]],
        year_range: int
    ) -> List[Dict[str, Any]]:
        """Group tracks by year ranges."""
        # Find min and max years
        years = []
        for track in tracks:
            year = self._extract_year(track)
            if year:
                years.append(year)
        
        if not years:
            return []
        
        min_year = min(years)
        max_year = max(years)
        
        # Create ranges
        range_groups = defaultdict(list)
        
        for track in tracks:
            year = self._extract_year(track)
            if year:
                # Calculate which range this year belongs to
                range_start = ((year - min_year) // year_range) * year_range + min_year
                range_end = min(range_start + year_range - 1, max_year)
                range_key = (range_start, range_end)
                range_groups[range_key].append(track)
        
        # Convert to group list
        groups = []
        for (start, end), range_tracks in range_groups.items():
            if start == end:
                name = str(start)
                desc = f"Released in {start}"
            else:
                name = f"{start}-{end}"
                desc = f"Released between {start} and {end}"
            
            groups.append(self.create_group(
                f"range_{start}_{end}",
                name,
                range_tracks,
                desc,
                {"start_year": start, "end_year": end, "sort_key": start}
            ))
        
        return groups
    
    def _extract_year(self, track: Dict[str, Any]) -> int:
        """Extract year from track metadata."""
        year = track.get("year")
        
        if year is None:
            return None
        
        # Handle different year formats
        if isinstance(year, int):
            return year
        
        if isinstance(year, str):
            # Try to extract year from string
            try:
                # Handle YYYY-MM-DD format
                if "-" in year:
                    return int(year.split("-")[0])
                # Handle plain year
                return int(year[:4])
            except (ValueError, IndexError):
                logger.warning(f"Could not parse year: {year}")
                return None
        
        return None