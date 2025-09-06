"""
Base class for all grouping strategies.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class GroupingResult:
    """Result of a grouping operation."""
    groups: List[Dict[str, Any]]
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        """Add timestamp if not present."""
        if "timestamp" not in self.metadata:
            self.metadata["timestamp"] = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "groups": self.groups,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GroupingResult":
        """Create from dictionary representation."""
        return cls(
            groups=data.get("groups", []),
            metadata=data.get("metadata", {})
        )


class BaseGrouper(ABC):
    """
    Abstract base class for grouping strategies.
    
    All grouping strategies must inherit from this class and implement
    the group method.
    """
    
    def __init__(self, config: Any):
        """
        Initialize the grouper.
        
        Args:
            config: GroupingConfig object
        """
        self.config = config
        self._name = self.__class__.__name__.replace("Grouper", "")
        
    @property
    def name(self) -> str:
        """Human-readable name of the strategy."""
        return self._name
    
    @property
    def description(self) -> str:
        """Description of what this strategy does."""
        return f"Groups tracks by {self.name.lower()}"
    
    @property
    def requires_ai(self) -> bool:
        """Whether this strategy requires AI analysis."""
        return False
    
    @property
    def performance_impact(self) -> str:
        """Expected performance impact: low, medium, or high."""
        return "medium"
    
    @abstractmethod
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """
        Group tracks according to the strategy.
        
        Args:
            tracks: List of track dictionaries with metadata
            options: Strategy-specific options
            
        Returns:
            GroupingResult containing grouped tracks
        """
        pass
    
    def get_supported_options(self) -> Dict[str, Any]:
        """
        Get supported options for this strategy.
        
        Returns:
            Dictionary describing supported options
        """
        return {}
    
    def validate_tracks(self, tracks: List[Dict[str, Any]]) -> bool:
        """
        Validate that tracks have required metadata.
        
        Args:
            tracks: List of track dictionaries
            
        Returns:
            True if tracks are valid, False otherwise
        """
        if not tracks:
            return False
        
        required_fields = self.get_required_fields()
        for track in tracks:
            for field in required_fields:
                if field not in track or track[field] is None:
                    logger.warning(
                        f"Track {track.get('id', 'unknown')} missing required "
                        f"field: {field}"
                    )
                    return False
        
        return True
    
    def get_required_fields(self) -> List[str]:
        """
        Get list of required metadata fields.
        
        Returns:
            List of field names that must be present in track metadata
        """
        return ["id", "title"]
    
    def create_group(
        self,
        group_id: str,
        name: str,
        tracks: List[Dict[str, Any]],
        description: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a standardized group dictionary.
        
        Args:
            group_id: Unique identifier for the group
            name: Display name for the group
            tracks: List of tracks in the group
            description: Optional description
            metadata: Optional additional metadata
            
        Returns:
            Standardized group dictionary
        """
        return {
            "id": group_id,
            "name": name,
            "description": description or f"Group: {name}",
            "tracks": tracks,
            "metadata": metadata or {},
            "track_count": len(tracks),
            "created_at": datetime.now().isoformat()
        }
    
    def filter_tracks_with_metadata(
        self,
        tracks: List[Dict[str, Any]],
        required_fields: List[str]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Filter tracks into those with and without required metadata.
        
        Args:
            tracks: List of all tracks
            required_fields: Fields that must be present
            
        Returns:
            Tuple of (tracks_with_metadata, tracks_without_metadata)
        """
        with_metadata = []
        without_metadata = []
        
        for track in tracks:
            has_all_fields = all(
                field in track and track[field] is not None
                for field in required_fields
            )
            
            if has_all_fields:
                with_metadata.append(track)
            else:
                without_metadata.append(track)
        
        return with_metadata, without_metadata