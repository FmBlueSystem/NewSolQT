"""
Mood-based grouping strategy using AI analysis.
"""

import logging
from typing import List, Dict, Any
from collections import defaultdict
import numpy as np
from sklearn.cluster import KMeans

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class MoodGrouper(BaseGrouper):
    """Groups tracks by emotional mood using AI-analyzed mood vectors."""
    
    # Standard mood categories
    MOOD_CATEGORIES = {
        "energetic": ["happy", "excited", "upbeat", "euphoric", "party"],
        "calm": ["peaceful", "relaxed", "ambient", "meditative", "chill"],
        "melancholic": ["sad", "nostalgic", "reflective", "lonely", "blue"],
        "aggressive": ["angry", "intense", "powerful", "dark", "heavy"],
        "romantic": ["love", "sensual", "passionate", "intimate", "tender"],
        "uplifting": ["hopeful", "inspiring", "motivational", "triumphant", "positive"],
        "mysterious": ["enigmatic", "atmospheric", "ethereal", "dreamy", "surreal"],
        "groovy": ["funky", "danceable", "rhythmic", "bouncy", "swing"]
    }
    
    @property
    def description(self) -> str:
        return "Groups tracks by emotional mood and atmosphere using AI analysis"
    
    @property
    def requires_ai(self) -> bool:
        return True
    
    @property
    def performance_impact(self) -> str:
        return "high"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title", "mood", "mood_confidence"]
    
    def get_supported_options(self) -> Dict[str, Any]:
        return {
            "clustering_method": {
                "type": "string",
                "default": "kmeans",
                "options": ["kmeans", "category", "vector_similarity"]
            },
            "num_clusters": {
                "type": "integer",
                "default": 8,
                "min": 3,
                "max": 20
            },
            "min_confidence": {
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
        """
        Group tracks by mood.
        
        Args:
            tracks: List of track dictionaries with mood metadata
            options: Grouping options
            
        Returns:
            GroupingResult with mood-based groups
        """
        # Parse options
        method = options.get("clustering_method", "category")
        num_clusters = options.get("num_clusters", 8)
        min_confidence = options.get("min_confidence", 0.5)
        
        # Separate tracks with and without mood data
        tracks_with_mood, tracks_without = self.filter_tracks_with_metadata(
            tracks,
            ["mood", "mood_confidence"]
        )
        
        # Filter by confidence threshold
        confident_tracks = [
            t for t in tracks_with_mood
            if t.get("mood_confidence", 0) >= min_confidence
        ]
        
        low_confidence_tracks = [
            t for t in tracks_with_mood
            if t.get("mood_confidence", 0) < min_confidence
        ]
        
        groups = []
        
        # Apply grouping based on method
        if method == "category":
            groups = self._group_by_category(confident_tracks)
        elif method == "kmeans":
            groups = self._group_by_clustering(confident_tracks, num_clusters)
        elif method == "vector_similarity":
            groups = self._group_by_vector_similarity(confident_tracks)
        else:
            logger.warning(f"Unknown clustering method: {method}")
            groups = self._group_by_category(confident_tracks)
        
        # Add low confidence and unanalyzed tracks
        if low_confidence_tracks:
            groups.append(self.create_group(
                "low_confidence",
                "Uncertain Mood",
                low_confidence_tracks,
                "Tracks with low mood analysis confidence",
                {"reason": "low_confidence", "threshold": min_confidence}
            ))
        
        if tracks_without:
            groups.append(self.create_group(
                "unanalyzed",
                "Unanalyzed",
                tracks_without,
                "Tracks without mood analysis",
                {"reason": "missing_mood_data"}
            ))
        
        return GroupingResult(
            groups=groups,
            metadata={
                "method": method,
                "total_tracks": len(tracks),
                "analyzed_tracks": len(tracks_with_mood),
                "confident_tracks": len(confident_tracks),
                "grouping_options": options
            }
        )
    
    def _group_by_category(self, tracks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Group tracks by predefined mood categories."""
        mood_groups = defaultdict(list)
        
        for track in tracks:
            mood = track.get("mood", "").lower()
            
            # Find matching category
            category_found = False
            for category, keywords in self.MOOD_CATEGORIES.items():
                if any(keyword in mood for keyword in keywords):
                    mood_groups[category].append(track)
                    category_found = True
                    break
            
            # If no category matches, use the mood as-is
            if not category_found:
                mood_groups[mood or "other"].append(track)
        
        # Convert to group list
        groups = []
        for mood, mood_tracks in mood_groups.items():
            if mood_tracks:  # Only create non-empty groups
                display_name = mood.replace("_", " ").title()
                groups.append(self.create_group(
                    f"mood_{mood}",
                    display_name,
                    mood_tracks,
                    f"Tracks with {display_name.lower()} mood",
                    {"mood_type": mood, "track_count": len(mood_tracks)}
                ))
        
        # Sort by track count (largest groups first)
        groups.sort(key=lambda g: g["track_count"], reverse=True)
        
        return groups
    
    def _group_by_clustering(
        self,
        tracks: List[Dict[str, Any]],
        num_clusters: int
    ) -> List[Dict[str, Any]]:
        """Group tracks using K-means clustering on mood vectors."""
        # Extract mood vectors
        vectors = []
        valid_tracks = []
        
        for track in tracks:
            if "mood_vector" in track and track["mood_vector"]:
                vectors.append(track["mood_vector"])
                valid_tracks.append(track)
        
        if len(valid_tracks) < num_clusters:
            # Fall back to category grouping if not enough data
            logger.warning(
                f"Not enough tracks with mood vectors ({len(valid_tracks)}) "
                f"for {num_clusters} clusters"
            )
            return self._group_by_category(tracks)
        
        # Perform clustering
        try:
            X = np.array(vectors)
            kmeans = KMeans(n_clusters=min(num_clusters, len(valid_tracks)), random_state=42)
            labels = kmeans.fit_predict(X)
            
            # Group tracks by cluster
            clusters = defaultdict(list)
            for track, label in zip(valid_tracks, labels):
                clusters[int(label)].append(track)
            
            # Create groups with descriptive names
            groups = []
            cluster_moods = self._analyze_cluster_moods(clusters)
            
            for cluster_id, cluster_tracks in clusters.items():
                mood_desc = cluster_moods.get(cluster_id, f"Cluster {cluster_id + 1}")
                groups.append(self.create_group(
                    f"cluster_{cluster_id}",
                    mood_desc,
                    cluster_tracks,
                    f"Mood cluster: {mood_desc}",
                    {
                        "cluster_id": cluster_id,
                        "centroid": kmeans.cluster_centers_[cluster_id].tolist()
                    }
                ))
            
            return groups
            
        except Exception as e:
            logger.error(f"Clustering failed: {e}")
            return self._group_by_category(tracks)
    
    def _group_by_vector_similarity(
        self,
        tracks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Group tracks by similarity of mood vectors."""
        # This is a simplified version - could be enhanced with DBSCAN or hierarchical clustering
        return self._group_by_clustering(tracks, num_clusters=10)
    
    def _analyze_cluster_moods(
        self,
        clusters: Dict[int, List[Dict[str, Any]]]
    ) -> Dict[int, str]:
        """Analyze clusters to generate descriptive mood names."""
        cluster_moods = {}
        
        for cluster_id, cluster_tracks in clusters.items():
            # Collect all mood tags in cluster
            mood_counts = defaultdict(int)
            for track in cluster_tracks:
                mood = track.get("mood", "").lower()
                mood_counts[mood] += 1
            
            # Find dominant mood
            if mood_counts:
                dominant_mood = max(mood_counts, key=mood_counts.get)
                # Try to map to category
                for category, keywords in self.MOOD_CATEGORIES.items():
                    if any(keyword in dominant_mood for keyword in keywords):
                        cluster_moods[cluster_id] = category.replace("_", " ").title()
                        break
                else:
                    cluster_moods[cluster_id] = dominant_mood.title()
            else:
                cluster_moods[cluster_id] = f"Mood Group {cluster_id + 1}"
        
        return cluster_moods