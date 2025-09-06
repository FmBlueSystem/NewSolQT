"""
Lyrics theme-based grouping strategy using AI analysis.
"""

import logging
from typing import List, Dict, Any, Set
from collections import defaultdict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans

from .base_grouper import BaseGrouper, GroupingResult

logger = logging.getLogger(__name__)


class LyricsThemeGrouper(BaseGrouper):
    """Groups tracks by lyrical themes and content using AI analysis."""
    
    # Common lyrical themes
    THEME_CATEGORIES = {
        "Love & Romance": {
            "keywords": ["love", "heart", "kiss", "romance", "relationship", "passion",
                        "desire", "crush", "soulmate", "forever", "together"],
            "subtopics": ["breakup", "new love", "unrequited", "long distance", "marriage"]
        },
        "Party & Celebration": {
            "keywords": ["party", "dance", "club", "celebrate", "fun", "night", "drink",
                        "wild", "crazy", "weekend", "good time"],
            "subtopics": ["nightlife", "birthday", "summer party", "festival"]
        },
        "Introspection & Growth": {
            "keywords": ["self", "mind", "think", "feel", "grow", "change", "learn",
                        "reflection", "journey", "discover", "understand"],
            "subtopics": ["self-discovery", "mental health", "meditation", "wisdom"]
        },
        "Social Commentary": {
            "keywords": ["society", "world", "people", "system", "justice", "politics",
                        "change", "revolution", "freedom", "rights", "truth"],
            "subtopics": ["protest", "inequality", "environment", "war & peace"]
        },
        "Nostalgia & Memory": {
            "keywords": ["remember", "memory", "past", "yesterday", "time", "childhood",
                        "miss", "old", "nostalgic", "reminisce", "back then"],
            "subtopics": ["childhood", "lost love", "good old days", "regret"]
        },
        "Struggle & Triumph": {
            "keywords": ["fight", "struggle", "overcome", "strong", "survive", "win",
                        "champion", "rise", "battle", "victory", "persevere"],
            "subtopics": ["personal struggle", "success story", "motivation", "resilience"]
        },
        "Nature & Spirituality": {
            "keywords": ["nature", "earth", "sky", "spirit", "soul", "divine", "universe",
                        "peace", "harmony", "energy", "cosmic", "sacred"],
            "subtopics": ["environmental", "religious", "cosmic", "meditation"]
        },
        "Urban Life": {
            "keywords": ["city", "street", "urban", "concrete", "hustle", "grind",
                        "neighborhood", "block", "metro", "downtown"],
            "subtopics": ["street life", "city struggles", "urban romance", "gentrification"]
        },
        "Dreams & Fantasy": {
            "keywords": ["dream", "imagine", "fantasy", "magic", "wonder", "surreal",
                        "escape", "illusion", "vision", "mystical"],
            "subtopics": ["escapism", "imagination", "surrealism", "fairy tale"]
        },
        "Loss & Grief": {
            "keywords": ["loss", "grief", "gone", "miss", "tears", "pain", "goodbye",
                        "mourn", "death", "sorrow", "heartbreak"],
            "subtopics": ["death", "breakup", "separation", "mourning"]
        }
    }
    
    @property
    def description(self) -> str:
        return "Groups tracks by lyrical themes and content using AI analysis"
    
    @property
    def requires_ai(self) -> bool:
        return True
    
    @property
    def performance_impact(self) -> str:
        return "high"
    
    def get_required_fields(self) -> List[str]:
        return ["id", "title", "lyrics_theme"]
    
    def get_supported_options(self) -> Dict[str, Any]:
        return {
            "analysis_method": {
                "type": "string",
                "default": "theme_category",
                "options": ["theme_category", "keyword_clustering", "semantic_similarity", "topic_modeling"]
            },
            "num_themes": {
                "type": "integer",
                "default": 10,
                "min": 3,
                "max": 20,
                "description": "Number of theme clusters when using clustering methods"
            },
            "min_confidence": {
                "type": "float",
                "default": 0.6,
                "min": 0.0,
                "max": 1.0
            },
            "include_subtopics": {
                "type": "boolean",
                "default": False,
                "description": "Include subtopic analysis for more granular grouping"
            }
        }
    
    def group(
        self,
        tracks: List[Dict[str, Any]],
        options: Dict[str, Any]
    ) -> GroupingResult:
        """
        Group tracks by lyrical themes.
        
        Args:
            tracks: List of track dictionaries with lyrics theme metadata
            options: Grouping options
            
        Returns:
            GroupingResult with theme-based groups
        """
        # Parse options
        method = options.get("analysis_method", "theme_category")
        num_themes = options.get("num_themes", 10)
        min_confidence = options.get("min_confidence", 0.6)
        include_subtopics = options.get("include_subtopics", False)
        
        # Separate tracks with and without theme data
        tracks_with_theme, tracks_without = self.filter_tracks_with_metadata(
            tracks,
            ["lyrics_theme"]
        )
        
        # Additional filtering for tracks with lyrics
        tracks_with_lyrics = []
        instrumental_tracks = []
        
        for track in tracks_with_theme:
            if track.get("has_lyrics", True) and track.get("lyrics_theme"):
                tracks_with_lyrics.append(track)
            else:
                instrumental_tracks.append(track)
        
        groups = []
        
        # Apply grouping based on method
        if method == "theme_category":
            groups = self._group_by_theme_category(
                tracks_with_lyrics, min_confidence, include_subtopics
            )
        elif method == "keyword_clustering":
            groups = self._group_by_keyword_clustering(tracks_with_lyrics, num_themes)
        elif method == "semantic_similarity":
            groups = self._group_by_semantic_similarity(tracks_with_lyrics, num_themes)
        elif method == "topic_modeling":
            groups = self._group_by_topic_modeling(tracks_with_lyrics, num_themes)
        else:
            logger.warning(f"Unknown analysis method: {method}")
            groups = self._group_by_theme_category(
                tracks_with_lyrics, min_confidence, include_subtopics
            )
        
        # Add instrumental tracks
        if instrumental_tracks:
            groups.append(self.create_group(
                "instrumental",
                "Instrumental",
                instrumental_tracks,
                "Tracks without lyrics or instrumental pieces",
                {"reason": "no_lyrics"}
            ))
        
        # Add unanalyzed tracks
        if tracks_without:
            groups.append(self.create_group(
                "unanalyzed_theme",
                "Unanalyzed",
                tracks_without,
                "Tracks without lyrical theme analysis",
                {"reason": "missing_theme_data"}
            ))
        
        # Sort groups by track count
        groups.sort(key=lambda g: g["track_count"], reverse=True)
        
        return GroupingResult(
            groups=groups,
            metadata={
                "method": method,
                "total_tracks": len(tracks),
                "tracks_with_lyrics": len(tracks_with_lyrics),
                "instrumental_tracks": len(instrumental_tracks),
                "grouping_options": options
            }
        )
    
    def _group_by_theme_category(
        self,
        tracks: List[Dict[str, Any]],
        min_confidence: float,
        include_subtopics: bool
    ) -> List[Dict[str, Any]]:
        """Group tracks by predefined theme categories."""
        theme_groups = defaultdict(list)
        low_confidence = []
        
        for track in tracks:
            theme_data = track.get("lyrics_theme", {})
            
            if isinstance(theme_data, str):
                # Simple string theme
                theme = theme_data
                confidence = 1.0
            elif isinstance(theme_data, dict):
                # Structured theme data
                theme = theme_data.get("primary_theme", "")
                confidence = theme_data.get("confidence", 0)
                subtopics = theme_data.get("subtopics", [])
            else:
                continue
            
            if confidence < min_confidence:
                low_confidence.append(track)
                continue
            
            # Map to category
            category = self._map_to_theme_category(theme)
            
            if include_subtopics and isinstance(theme_data, dict) and subtopics:
                # Create more specific grouping with subtopic
                primary_subtopic = subtopics[0] if subtopics else ""
                group_key = f"{category}:{primary_subtopic}" if primary_subtopic else category
            else:
                group_key = category
            
            theme_groups[group_key].append(track)
        
        # Convert to group list
        groups = []
        for theme_key, theme_tracks in theme_groups.items():
            if ":" in theme_key and include_subtopics:
                category, subtopic = theme_key.split(":", 1)
                name = f"{category} - {subtopic.title()}"
                desc = f"Tracks about {subtopic.lower()} within {category.lower()}"
            else:
                name = theme_key
                desc = f"Tracks with {theme_key.lower()} themes"
            
            groups.append(self.create_group(
                f"theme_{self._sanitize_id(theme_key)}",
                name,
                theme_tracks,
                desc,
                {"theme": theme_key, "method": "category"}
            ))
        
        # Add low confidence group if needed
        if low_confidence:
            groups.append(self.create_group(
                "low_confidence_theme",
                "Uncertain Theme",
                low_confidence,
                "Tracks with low theme confidence",
                {"reason": "low_confidence", "threshold": min_confidence}
            ))
        
        return groups
    
    def _group_by_keyword_clustering(
        self,
        tracks: List[Dict[str, Any]],
        num_clusters: int
    ) -> List[Dict[str, Any]]:
        """Group tracks using keyword clustering on theme descriptions."""
        # Extract theme descriptions
        texts = []
        valid_tracks = []
        
        for track in tracks:
            theme_data = track.get("lyrics_theme", {})
            
            if isinstance(theme_data, str):
                text = theme_data
            elif isinstance(theme_data, dict):
                # Combine theme and keywords
                text = " ".join([
                    theme_data.get("primary_theme", ""),
                    " ".join(theme_data.get("keywords", [])),
                    " ".join(theme_data.get("subtopics", []))
                ])
            else:
                continue
            
            if text.strip():
                texts.append(text)
                valid_tracks.append(track)
        
        if len(valid_tracks) < num_clusters:
            # Fall back to category grouping
            return self._group_by_theme_category(tracks, 0.5, False)
        
        try:
            # Vectorize texts
            vectorizer = TfidfVectorizer(max_features=100, stop_words='english')
            X = vectorizer.fit_transform(texts)
            
            # Perform clustering
            kmeans = KMeans(n_clusters=min(num_clusters, len(valid_tracks)), random_state=42)
            labels = kmeans.fit_predict(X)
            
            # Group tracks by cluster
            clusters = defaultdict(list)
            for track, label in zip(valid_tracks, labels):
                clusters[int(label)].append(track)
            
            # Get feature names for naming clusters
            feature_names = vectorizer.get_feature_names_out()
            
            # Create groups with descriptive names
            groups = []
            for cluster_id, cluster_tracks in clusters.items():
                # Find top keywords for this cluster
                cluster_texts = [texts[i] for i, l in enumerate(labels) if l == cluster_id]
                cluster_vector = vectorizer.transform(cluster_texts).mean(axis=0).A[0]
                top_indices = cluster_vector.argsort()[-3:][::-1]
                top_keywords = [feature_names[i] for i in top_indices if cluster_vector[i] > 0]
                
                if top_keywords:
                    name = " & ".join(top_keywords[:2]).title()
                else:
                    name = f"Theme Cluster {cluster_id + 1}"
                
                groups.append(self.create_group(
                    f"keyword_cluster_{cluster_id}",
                    name,
                    cluster_tracks,
                    f"Tracks with similar lyrical themes: {', '.join(top_keywords)}",
                    {"cluster_id": cluster_id, "keywords": top_keywords}
                ))
            
            return groups
            
        except Exception as e:
            logger.error(f"Keyword clustering failed: {e}")
            return self._group_by_theme_category(tracks, 0.5, False)
    
    def _group_by_semantic_similarity(
        self,
        tracks: List[Dict[str, Any]],
        num_groups: int
    ) -> List[Dict[str, Any]]:
        """Group tracks by semantic similarity of themes."""
        # This would ideally use embeddings from a language model
        # For now, falling back to keyword clustering
        return self._group_by_keyword_clustering(tracks, num_groups)
    
    def _group_by_topic_modeling(
        self,
        tracks: List[Dict[str, Any]],
        num_topics: int
    ) -> List[Dict[str, Any]]:
        """Group tracks using topic modeling (LDA-style)."""
        # Simplified version using keyword clustering
        # Full implementation would use Latent Dirichlet Allocation
        return self._group_by_keyword_clustering(tracks, num_topics)
    
    def _map_to_theme_category(self, theme: str) -> str:
        """Map a theme string to a predefined category."""
        theme_lower = theme.lower()
        
        # Score each category based on keyword matches
        category_scores = {}
        
        for category, info in self.THEME_CATEGORIES.items():
            score = 0
            for keyword in info["keywords"]:
                if keyword in theme_lower:
                    score += 1
            
            if score > 0:
                category_scores[category] = score
        
        # Return highest scoring category
        if category_scores:
            return max(category_scores, key=category_scores.get)
        
        # No match found
        return "Other Themes"
    
    def _sanitize_id(self, text: str) -> str:
        """Sanitize text for use as an ID."""
        import re
        sanitized = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        sanitized = sanitized.replace(" ", "_").lower()
        return sanitized[:50]