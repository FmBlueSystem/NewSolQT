"""
Integration module between grouping system and AI analysis.

Provides seamless connection between the smart grouping engine
and existing AI analysis capabilities.
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np

from ...ai_analysis.mood_analyzer import MoodAnalyzer
from ...ai_analysis.lyrics_analyzer_openai import LyricsAnalyzerOpenAI
from ...ai_analysis.metadata_enrichment_openai import MetadataEnrichmentOpenAI
from ...ai_analysis.genre_classifier_advanced import GenreClassifierAdvanced
from ...ai_analysis.features import AudioFeatureExtractor

logger = logging.getLogger(__name__)


class GroupingAIIntegration:
    """
    Integrates AI analysis with the grouping system.
    
    Ensures tracks have necessary metadata for intelligent grouping
    by leveraging existing AI analysis capabilities.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize AI integration.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        
        # Initialize AI analyzers
        self._init_analyzers()
        
        # Thread pool for parallel processing
        self.executor = ThreadPoolExecutor(
            max_workers=self.config.get("max_workers", 4)
        )
    
    def _init_analyzers(self):
        """Initialize AI analyzer instances."""
        try:
            self.mood_analyzer = MoodAnalyzer()
            logger.info("Initialized mood analyzer")
        except Exception as e:
            logger.warning(f"Could not initialize mood analyzer: {e}")
            self.mood_analyzer = None
        
        try:
            self.lyrics_analyzer = LyricsAnalyzerOpenAI()
            logger.info("Initialized lyrics analyzer")
        except Exception as e:
            logger.warning(f"Could not initialize lyrics analyzer: {e}")
            self.lyrics_analyzer = None
        
        try:
            self.metadata_enricher = MetadataEnrichmentOpenAI()
            logger.info("Initialized metadata enricher")
        except Exception as e:
            logger.warning(f"Could not initialize metadata enricher: {e}")
            self.metadata_enricher = None
        
        try:
            self.genre_classifier = GenreClassifierAdvanced()
            logger.info("Initialized genre classifier")
        except Exception as e:
            logger.warning(f"Could not initialize genre classifier: {e}")
            self.genre_classifier = None
        
        try:
            self.feature_extractor = AudioFeatureExtractor()
            logger.info("Initialized feature extractor")
        except Exception as e:
            logger.warning(f"Could not initialize feature extractor: {e}")
            self.feature_extractor = None
    
    def prepare_tracks_for_grouping(
        self,
        tracks: List[Dict[str, Any]],
        required_fields: List[str],
        analyze_missing: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Prepare tracks for grouping by ensuring required metadata.
        
        Args:
            tracks: List of track dictionaries
            required_fields: Fields required for grouping
            analyze_missing: Whether to analyze tracks with missing data
            
        Returns:
            List of tracks with enriched metadata
        """
        if not analyze_missing:
            return tracks
        
        # Identify tracks needing analysis
        tracks_needing_analysis = []
        for track in tracks:
            missing_fields = [
                f for f in required_fields
                if f not in track or track[f] is None
            ]
            
            if missing_fields:
                track["_missing_fields"] = missing_fields
                tracks_needing_analysis.append(track)
        
        if not tracks_needing_analysis:
            logger.info("All tracks have required metadata")
            return tracks
        
        logger.info(
            f"Analyzing {len(tracks_needing_analysis)} tracks "
            f"missing required fields"
        )
        
        # Analyze tracks in parallel
        enriched_tracks = self._analyze_tracks_parallel(tracks_needing_analysis)
        
        # Merge enriched data back
        track_map = {t.get("id"): t for t in tracks}
        for enriched in enriched_tracks:
            if enriched.get("id") in track_map:
                track_map[enriched["id"]].update(enriched)
        
        return tracks
    
    def _analyze_tracks_parallel(
        self,
        tracks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Analyze multiple tracks in parallel."""
        futures = []
        
        for track in tracks:
            future = self.executor.submit(self._analyze_single_track, track)
            futures.append((future, track))
        
        enriched = []
        for future, original_track in futures:
            try:
                result = future.result(timeout=30)
                enriched.append(result)
            except Exception as e:
                logger.error(f"Failed to analyze track {original_track.get('id')}: {e}")
                enriched.append(original_track)
        
        return enriched
    
    def _analyze_single_track(self, track: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze a single track to fill missing metadata."""
        enriched = track.copy()
        missing = track.get("_missing_fields", [])
        
        # Mood analysis
        if "mood" in missing or "mood_vector" in missing:
            mood_data = self._analyze_mood(track)
            if mood_data:
                enriched.update(mood_data)
        
        # Lyrics theme analysis
        if "lyrics_theme" in missing:
            theme_data = self._analyze_lyrics_theme(track)
            if theme_data:
                enriched.update(theme_data)
        
        # Genre classification
        if "genre" in missing and self.genre_classifier:
            genre = self._classify_genre(track)
            if genre:
                enriched["genre"] = genre
        
        # Audio features
        if any(f in missing for f in ["energy", "acousticness", "instrumentalness",
                                       "speechiness", "liveness", "valence"]):
            features = self._extract_audio_features(track)
            if features:
                enriched.update(features)
        
        # Mark as AI analyzed
        enriched["ai_analyzed"] = True
        enriched["ai_analysis_date"] = self._get_timestamp()
        
        # Remove temporary field
        enriched.pop("_missing_fields", None)
        
        return enriched
    
    def _analyze_mood(self, track: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze track mood."""
        if not self.mood_analyzer:
            return None
        
        try:
            # Use audio file if available
            if "file_path" in track:
                result = self.mood_analyzer.analyze_file(track["file_path"])
            else:
                # Fallback to metadata-based analysis
                result = self.mood_analyzer.analyze_metadata(track)
            
            if result:
                return {
                    "mood": result.get("primary_mood", "unknown"),
                    "mood_vector": result.get("mood_vector", []),
                    "mood_confidence": result.get("confidence", 0.5)
                }
        except Exception as e:
            logger.error(f"Mood analysis failed: {e}")
        
        return None
    
    def _analyze_lyrics_theme(self, track: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze lyrics theme."""
        if not self.lyrics_analyzer:
            return None
        
        try:
            # Need lyrics or title/artist for analysis
            if "lyrics" in track:
                result = self.lyrics_analyzer.analyze_lyrics(track["lyrics"])
            elif "title" in track and "artist" in track:
                # Try to fetch lyrics or analyze based on title
                result = self.lyrics_analyzer.analyze_by_metadata(
                    track["title"],
                    track.get("artist", "")
                )
            else:
                return None
            
            if result:
                return {
                    "lyrics_theme": result.get("primary_theme", "unknown"),
                    "theme_keywords": result.get("keywords", []),
                    "theme_confidence": result.get("confidence", 0.5)
                }
        except Exception as e:
            logger.error(f"Lyrics analysis failed: {e}")
        
        return None
    
    def _classify_genre(self, track: Dict[str, Any]) -> Optional[str]:
        """Classify track genre."""
        try:
            if "file_path" in track:
                genre = self.genre_classifier.classify_file(track["file_path"])
                return genre
            elif "audio_features" in track:
                genre = self.genre_classifier.classify_features(track["audio_features"])
                return genre
        except Exception as e:
            logger.error(f"Genre classification failed: {e}")
        
        return None
    
    def _extract_audio_features(self, track: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract audio features."""
        if not self.feature_extractor or "file_path" not in track:
            return None
        
        try:
            features = self.feature_extractor.extract(track["file_path"])
            return {
                "energy": features.get("energy", 0.5),
                "acousticness": features.get("acousticness", 0.5),
                "instrumentalness": features.get("instrumentalness", 0.0),
                "speechiness": features.get("speechiness", 0.0),
                "liveness": features.get("liveness", 0.0),
                "valence": features.get("valence", 0.5),
                "danceability": features.get("danceability", 0.5)
            }
        except Exception as e:
            logger.error(f"Feature extraction failed: {e}")
        
        return None
    
    def enrich_with_openai(
        self,
        tracks: List[Dict[str, Any]],
        batch_size: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Enrich tracks using OpenAI API for advanced analysis.
        
        Args:
            tracks: List of tracks to enrich
            batch_size: Number of tracks to process in each API call
            
        Returns:
            List of enriched tracks
        """
        if not self.metadata_enricher:
            logger.warning("OpenAI enrichment not available")
            return tracks
        
        enriched = []
        
        for i in range(0, len(tracks), batch_size):
            batch = tracks[i:i + batch_size]
            
            try:
                # Prepare batch for API
                batch_data = [
                    {
                        "title": t.get("title", "Unknown"),
                        "artist": t.get("artist", "Unknown"),
                        "genre": t.get("genre", ""),
                        "year": t.get("year", "")
                    }
                    for t in batch
                ]
                
                # Get enrichment from OpenAI
                results = self.metadata_enricher.enrich_batch(batch_data)
                
                # Merge enrichment with original tracks
                for track, enrichment in zip(batch, results):
                    enriched_track = track.copy()
                    enriched_track.update(enrichment)
                    enriched.append(enriched_track)
                    
            except Exception as e:
                logger.error(f"OpenAI enrichment failed for batch: {e}")
                enriched.extend(batch)
        
        return enriched
    
    def calculate_similarity_scores(
        self,
        tracks: List[Dict[str, Any]],
        feature_types: List[str] = ["mood", "genre", "audio"]
    ) -> np.ndarray:
        """
        Calculate similarity matrix between tracks.
        
        Args:
            tracks: List of tracks
            feature_types: Types of features to use for similarity
            
        Returns:
            Similarity matrix as numpy array
        """
        n = len(tracks)
        similarity_matrix = np.zeros((n, n))
        
        for i in range(n):
            for j in range(i, n):
                score = self._calculate_track_similarity(
                    tracks[i],
                    tracks[j],
                    feature_types
                )
                similarity_matrix[i, j] = score
                similarity_matrix[j, i] = score
        
        return similarity_matrix
    
    def _calculate_track_similarity(
        self,
        track1: Dict[str, Any],
        track2: Dict[str, Any],
        feature_types: List[str]
    ) -> float:
        """Calculate similarity between two tracks."""
        scores = []
        
        # Mood similarity
        if "mood" in feature_types:
            if "mood_vector" in track1 and "mood_vector" in track2:
                v1 = np.array(track1["mood_vector"])
                v2 = np.array(track2["mood_vector"])
                if len(v1) == len(v2):
                    score = 1 - np.linalg.norm(v1 - v2) / np.sqrt(2)
                    scores.append(score)
        
        # Genre similarity
        if "genre" in feature_types:
            if track1.get("genre") == track2.get("genre"):
                scores.append(1.0)
            else:
                scores.append(0.0)
        
        # Audio feature similarity
        if "audio" in feature_types:
            audio_features = ["energy", "acousticness", "valence", "danceability"]
            feature_scores = []
            
            for feature in audio_features:
                if feature in track1 and feature in track2:
                    diff = abs(track1[feature] - track2[feature])
                    feature_scores.append(1 - diff)
            
            if feature_scores:
                scores.append(np.mean(feature_scores))
        
        return np.mean(scores) if scores else 0.0
    
    def _get_timestamp(self) -> str:
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def shutdown(self):
        """Shutdown the integration and cleanup resources."""
        self.executor.shutdown(wait=True)
        logger.info("AI integration shutdown complete")