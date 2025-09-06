"""
Genre-based grouping strategy.
"""

import logging
from typing import List, Dict, Any, Set
from collections import defaultdict
import re

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class GenreGrouper(BaseGrouper):
    """Groups tracks by musical genre and subgenre."""
    
    # Genre hierarchy for intelligent grouping
    GENRE_HIERARCHY = {
        "Electronic": {
            "subgenres": ["House", "Techno", "Trance", "Dubstep", "Drum & Bass", 
                         "Ambient", "IDM", "Breakbeat", "Garage", "Hardstyle"],
            "keywords": ["edm", "electronica", "dance", "club", "rave"]
        },
        "Rock": {
            "subgenres": ["Alternative", "Indie", "Punk", "Metal", "Classic Rock",
                         "Progressive", "Psychedelic", "Hard Rock", "Grunge", "Post-Rock"],
            "keywords": ["guitar", "band", "rock n roll"]
        },
        "Hip Hop": {
            "subgenres": ["Rap", "Trap", "Boom Bap", "Conscious", "Gangsta",
                         "Alternative Hip Hop", "Cloud Rap", "Drill", "Grime"],
            "keywords": ["hip-hop", "hiphop", "urban", "beats"]
        },
        "Pop": {
            "subgenres": ["Synth Pop", "Indie Pop", "Dream Pop", "K-Pop", "J-Pop",
                         "Electropop", "Dance Pop", "Bubblegum", "Art Pop"],
            "keywords": ["popular", "mainstream", "chart", "top 40"]
        },
        "R&B/Soul": {
            "subgenres": ["Contemporary R&B", "Neo Soul", "Funk", "Motown",
                         "Classic Soul", "Gospel", "Quiet Storm"],
            "keywords": ["rhythm and blues", "rnb", "soul", "groove"]
        },
        "Jazz": {
            "subgenres": ["Bebop", "Smooth Jazz", "Fusion", "Free Jazz", "Cool Jazz",
                         "Swing", "Latin Jazz", "Modal Jazz", "Hard Bop"],
            "keywords": ["jazzy", "improvisation", "brass", "saxophone"]
        },
        "Classical": {
            "subgenres": ["Baroque", "Romantic", "Contemporary Classical", "Opera",
                         "Chamber Music", "Symphony", "Minimalist", "Neoclassical"],
            "keywords": ["orchestra", "composer", "philharmonic", "concerto"]
        },
        "Country": {
            "subgenres": ["Outlaw Country", "Alt-Country", "Bluegrass", "Honky Tonk",
                         "Country Pop", "Nashville Sound", "Western"],
            "keywords": ["western", "cowboy", "nashville", "americana"]
        },
        "Latin": {
            "subgenres": ["Reggaeton", "Salsa", "Bachata", "Merengue", "Cumbia",
                         "Latin Pop", "Bossa Nova", "Tango", "Mariachi"],
            "keywords": ["spanish", "latino", "tropical", "caribbean"]
        },
        "World": {
            "subgenres": ["African", "Middle Eastern", "Asian", "Celtic", "Folk",
                         "Traditional", "Ethnic", "Indigenous"],
            "keywords": ["global", "international", "traditional", "cultural"]
        }
    }
    
    @property
    def description(self) -> str:
        return "Groups tracks by musical genre and subgenre categories"
    
    @property
    def performance_impact(self) -> str:
        return "low"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title", "genre"]
    
    def get_supported_options(self) -> Dict[str, Any]:
        return {
            "grouping_level": {
                "type": "string",
                "default": "main",
                "options": ["main", "sub", "detailed", "hybrid"]
            },
            "merge_similar": {
                "type": "boolean",
                "default": True,
                "description": "Merge similar genres together"
            },
            "min_group_size": {
                "type": "integer",
                "default": 3,
                "min": 1,
                "max": 50
            }
        }
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """
        Group tracks by genre.
        
        Args:
            tracks: List of track dictionaries with genre metadata
            options: Grouping options
            
        Returns:
            GroupingResult with genre-based groups
        """
        # Parse options
        level = options.get("grouping_level", "main")
        merge_similar = options.get("merge_similar", True)
        min_size = options.get("min_group_size", 3)
        
        # Separate tracks with and without genre data
        tracks_with_genre, tracks_without = self.filter_tracks_with_metadata(
            tracks,
            ["genre"]
        )
        
        groups = []
        
        # Apply grouping based on level
        if level == "main":
            groups = self._group_by_main_genre(tracks_with_genre, merge_similar)
        elif level == "sub":
            groups = self._group_by_subgenre(tracks_with_genre)
        elif level == "detailed":
            groups = self._group_by_detailed_genre(tracks_with_genre)
        elif level == "hybrid":
            groups = self._group_hybrid(tracks_with_genre)
        else:
            logger.warning(f"Unknown grouping level: {level}")
            groups = self._group_by_main_genre(tracks_with_genre, merge_similar)
        
        # Filter small groups if configured
        if min_size > 1:
            groups, small_group_tracks = self._filter_small_groups(groups, min_size)
            if small_group_tracks:
                groups.append(self.create_group(
                    "misc_genres",
                    "Miscellaneous Genres",
                    small_group_tracks,
                    "Various genres with few tracks",
                    {"reason": "below_min_size", "min_size": min_size}
                ))
        
        # Add tracks without genre
        if tracks_without:
            groups.append(self.create_group(
                "unknown_genre",
                "Unknown Genre",
                tracks_without,
                "Tracks without genre information",
                {"reason": "missing_genre_data"}
            ))
        
        # Sort groups by track count
        groups.sort(key=lambda g: g["track_count"], reverse=True)
        
        return GroupingResult(
            groups=groups,
            metadata={
                "level": level,
                "total_tracks": len(tracks),
                "tracks_with_genre": len(tracks_with_genre),
                "merge_similar": merge_similar,
                "grouping_options": options
            }
        )
    
    def _group_by_main_genre(
        self,
        tracks: List[Dict[str, Any]],
        merge_similar: bool
    ) -> List[Dict[str, Any]]:
        """Group tracks by main genre categories."""
        genre_groups = defaultdict(list)
        
        for track in tracks:
            genre = self._normalize_genre(track.get("genre", ""))
            main_genre = self._map_to_main_genre(genre) if merge_similar else genre
            
            if main_genre:
                genre_groups[main_genre].append(track)
        
        # Convert to group list
        groups = []
        for genre, genre_tracks in genre_groups.items():
            groups.append(self.create_group(
                f"genre_{self._sanitize_id(genre)}",
                genre,
                genre_tracks,
                f"{genre} music",
                {"genre": genre, "level": "main"}
            ))
        
        return groups
    
    def _group_by_subgenre(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group tracks by subgenre."""
        subgenre_groups = defaultdict(list)
        
        for track in tracks:
            genre = self._normalize_genre(track.get("genre", ""))
            subgenres = self._extract_subgenres(genre)
            
            if subgenres:
                # Use primary subgenre for grouping
                primary = subgenres[0]
                subgenre_groups[primary].append(track)
            else:
                # Fall back to main genre
                main_genre = self._map_to_main_genre(genre)
                if main_genre:
                    subgenre_groups[main_genre].append(track)
        
        # Convert to group list
        groups = []
        for subgenre, subgenre_tracks in subgenre_groups.items():
            groups.append(self.create_group(
                f"subgenre_{self._sanitize_id(subgenre)}",
                subgenre,
                subgenre_tracks,
                f"{subgenre} tracks",
                {"subgenre": subgenre, "level": "sub"}
            ))
        
        return groups
    
    def _group_by_detailed_genre(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group tracks by exact genre string (detailed)."""
        genre_groups = defaultdict(list)
        
        for track in tracks:
            genre = track.get("genre", "").strip()
            if genre:
                genre_groups[genre].append(track)
        
        # Convert to group list
        groups = []
        for genre, genre_tracks in genre_groups.items():
            groups.append(self.create_group(
                f"detailed_{self._sanitize_id(genre)}",
                genre,
                genre_tracks,
                f"Genre: {genre}",
                {"genre": genre, "level": "detailed"}
            ))
        
        return groups
    
    def _group_hybrid(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create hybrid grouping with main genres and popular subgenres."""
        # First group by main genre
        main_groups = defaultdict(list)
        
        for track in tracks:
            genre = self._normalize_genre(track.get("genre", ""))
            main_genre = self._map_to_main_genre(genre)
            
            if main_genre:
                main_groups[main_genre].append(track)
        
        # Process each main group
        groups = []
        for main_genre, main_tracks in main_groups.items():
            # If group is large, try to split into subgenres
            if len(main_tracks) > 20:
                subgenre_groups = defaultdict(list)
                remaining = []
                
                for track in main_tracks:
                    genre = self._normalize_genre(track.get("genre", ""))
                    subgenres = self._extract_subgenres(genre)
                    
                    if subgenres:
                        subgenre_groups[subgenres[0]].append(track)
                    else:
                        remaining.append(track)
                
                # Add subgenre groups
                for subgenre, sub_tracks in subgenre_groups.items():
                    if len(sub_tracks) >= 3:  # Min size for subgenre
                        groups.append(self.create_group(
                            f"hybrid_{self._sanitize_id(main_genre)}_{self._sanitize_id(subgenre)}",
                            f"{main_genre} - {subgenre}",
                            sub_tracks,
                            f"{subgenre} within {main_genre}",
                            {"main_genre": main_genre, "subgenre": subgenre, "level": "hybrid"}
                        ))
                    else:
                        remaining.extend(sub_tracks)
                
                # Add remaining as main genre
                if remaining:
                    groups.append(self.create_group(
                        f"hybrid_{self._sanitize_id(main_genre)}_general",
                        f"{main_genre} (General)",
                        remaining,
                        f"General {main_genre} tracks",
                        {"main_genre": main_genre, "level": "hybrid"}
                    ))
            else:
                # Keep as single group
                groups.append(self.create_group(
                    f"hybrid_{self._sanitize_id(main_genre)}",
                    main_genre,
                    main_tracks,
                    f"{main_genre} music",
                    {"main_genre": main_genre, "level": "hybrid"}
                ))
        
        return groups
    
    def _normalize_genre(self, genre: str) -> str:
        """Normalize genre string for comparison."""
        if not genre:
            return ""
        
        # Convert to lowercase and remove extra spaces
        genre = " ".join(genre.lower().split())
        
        # Remove common separators
        genre = genre.replace("/", " ").replace("-", " ").replace("_", " ")
        
        return genre.strip()
    
    def _map_to_main_genre(self, genre: str) -> str:
        """Map a genre string to a main genre category."""
        genre_lower = genre.lower()
        
        for main_genre, info in self.GENRE_HIERARCHY.items():
            # Check subgenres
            for subgenre in info["subgenres"]:
                if subgenre.lower() in genre_lower:
                    return main_genre
            
            # Check keywords
            for keyword in info["keywords"]:
                if keyword in genre_lower:
                    return main_genre
            
            # Check main genre name
            if main_genre.lower() in genre_lower:
                return main_genre
        
        # No match found, return original
        return genre.title() if genre else "Other"
    
    def _extract_subgenres(self, genre: str) -> List[str]:
        """Extract subgenres from a genre string."""
        subgenres = []
        genre_lower = genre.lower()
        
        for main_genre, info in self.GENRE_HIERARCHY.items():
            for subgenre in info["subgenres"]:
                if subgenre.lower() in genre_lower:
                    subgenres.append(subgenre)
        
        return subgenres
    
    def _sanitize_id(self, text: str) -> str:
        """Sanitize text for use as an ID."""
        # Remove special characters and replace spaces
        sanitized = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        sanitized = sanitized.replace(" ", "_").lower()
        return sanitized[:50]  # Limit length
    
    def _filter_small_groups(
        self,
        groups: List[Dict[str, Any]],
        min_size: int
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Filter out groups smaller than min_size."""
        large_groups = []
        small_tracks = []
        
        for group in groups:
            if group["track_count"] >= min_size:
                large_groups.append(group)
            else:
                small_tracks.extend(group["tracks"])
        
        return large_groups, small_tracks