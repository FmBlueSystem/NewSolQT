"""
HAMMS V4 Service Layer
Core business logic for music analysis and compatibility
"""

import asyncio
import time
from typing import Dict, List, Optional, Any, Tuple
import logging
from pathlib import Path
import numpy as np
import sqlite3
import json

from src.hamms_analyzer import HAMMSAnalyzer
from src.api.core.config import settings
from src.api.models.hamms_v4 import TransitionType

logger = logging.getLogger(__name__)


class HAMMSService:
    """Service layer for HAMMS V4 operations"""
    
    def __init__(self):
        self.analyzer = HAMMSAnalyzer()
        self._metrics = {
            'total_requests': 0,
            'total_errors': 0,
            'latencies': [],
            'start_time': time.time()
        }
    
    async def analyze_track(
        self,
        file_path: Optional[str] = None,
        file_id: Optional[int] = None,
        metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Perform HAMMS V4 analysis on a track
        
        Returns 15-dimensional vector with extended features
        """
        start_time = time.time()
        self._metrics['total_requests'] += 1
        
        try:
            # Prepare track data
            track_data = metadata or {}
            
            # If we have a file_id, fetch from database
            if file_id:
                db_data = await self._fetch_track_from_db(file_id)
                if db_data:
                    track_data.update(db_data)
            
            # If we have a file path, extract metadata
            if file_path and Path(file_path).exists():
                file_metadata = await self._extract_file_metadata(file_path)
                track_data.update(file_metadata)
            
            # Check for MixedInKey data
            if 'INITIALKEY' in track_data or 'BPM' in track_data:
                normalized_data = self.analyzer.normalize_mixedinkey_data(track_data)
                track_data.update(normalized_data)
                source = 'mixedinkey'
                confidence = 0.95
            else:
                source = 'calculated'
                confidence = 0.75
            
            # Calculate 12D vector (we'll extend to 15D)
            vector_12d = self.analyzer.calculate_extended_vector(track_data)
            
            # Extend to 15D with V4 features
            vector_15d = await self._extend_to_15d(vector_12d, track_data)
            
            # Build result
            result = {
                'vector': {
                    'bpm': track_data.get('bpm', 120),
                    'key': track_data.get('key', 'C'),
                    'energy': track_data.get('energy', 0.5),
                    'danceability': track_data.get('danceability', 0.5),
                    'valence': track_data.get('valence', 0.5),
                    'acousticness': track_data.get('acousticness', 0.3),
                    'instrumentalness': track_data.get('instrumentalness', 0.5),
                    'rhythmic_complexity': float(vector_12d[7]),
                    'spectral_centroid': float(vector_12d[8]),
                    'tempo_stability': float(vector_12d[9]),
                    'harmonic_complexity': float(vector_12d[10]),
                    'dynamic_range': float(vector_12d[11]),
                    'mood_vector': float(vector_15d[12]),
                    'cultural_index': float(vector_15d[13]),
                    'structural_coherence': float(vector_15d[14])
                },
                'vector_raw': vector_15d.tolist(),
                'title': track_data.get('title'),
                'artist': track_data.get('artist'),
                'album': track_data.get('album'),
                'genre': track_data.get('genre'),
                'year': track_data.get('year'),
                'duration': track_data.get('duration'),
                'source': source,
                'confidence': confidence
            }
            
            # Record latency
            latency = (time.time() - start_time) * 1000
            self._metrics['latencies'].append(latency)
            
            return result
            
        except Exception as e:
            self._metrics['total_errors'] += 1
            logger.error(f"Track analysis failed: {e}", exc_info=True)
            raise
    
    async def _extend_to_15d(
        self,
        vector_12d: np.ndarray,
        track_data: Dict
    ) -> np.ndarray:
        """Extend 12D vector to 15D with V4 features"""
        # Calculate mood vector based on valence and energy
        valence = track_data.get('valence', 0.5)
        energy = track_data.get('energy', 0.5)
        mood_vector = (valence * 0.6 + energy * 0.4)
        
        # Calculate cultural index based on genre
        genre = track_data.get('genre', '')
        cultural_index = self._calculate_cultural_index(genre)
        
        # Calculate structural coherence
        structural_coherence = 0.7  # Default, would be calculated from audio analysis
        
        # Extend vector
        vector_15d = np.concatenate([
            vector_12d,
            [mood_vector, cultural_index, structural_coherence]
        ])
        
        return vector_15d
    
    def _calculate_cultural_index(self, genre: str) -> float:
        """Calculate cultural index based on genre"""
        # Genre to cultural index mapping
        cultural_mapping = {
            'Afrobeat': 0.9,
            'Reggaeton': 0.85,
            'K-Pop': 0.9,
            'Latin': 0.8,
            'World': 0.95,
            'Jazz': 0.7,
            'Classical': 0.6,
            'Electronic': 0.4,
            'House': 0.5,
            'Techno': 0.45,
            'Hip Hop': 0.75,
            'R&B': 0.7,
            'Rock': 0.5,
            'Pop': 0.3
        }
        
        # Check for genre match
        genre_lower = genre.lower() if genre else ''
        for key, value in cultural_mapping.items():
            if key.lower() in genre_lower:
                return value
        
        return 0.5  # Default neutral value
    
    async def detect_structure(self, track_data: Dict) -> Dict[str, Any]:
        """Detect track structure segments"""
        # Placeholder for structure detection
        # In production, this would use audio analysis libraries
        return {
            'structure': [
                {
                    'type': 'intro',
                    'start_time': 0.0,
                    'end_time': 30.0,
                    'energy_level': 0.3,
                    'confidence': 0.8
                },
                {
                    'type': 'buildup',
                    'start_time': 30.0,
                    'end_time': 60.0,
                    'energy_level': 0.6,
                    'confidence': 0.75
                },
                {
                    'type': 'drop',
                    'start_time': 60.0,
                    'end_time': 120.0,
                    'energy_level': 0.9,
                    'confidence': 0.85
                },
                {
                    'type': 'breakdown',
                    'start_time': 120.0,
                    'end_time': 180.0,
                    'energy_level': 0.5,
                    'confidence': 0.7
                },
                {
                    'type': 'outro',
                    'start_time': 180.0,
                    'end_time': 240.0,
                    'energy_level': 0.3,
                    'confidence': 0.8
                }
            ],
            'transition_points': [30.0, 60.0, 120.0, 180.0]
        }
    
    async def analyze_cultural_context(self, track_data: Dict) -> Dict[str, Any]:
        """Analyze cultural context of track"""
        genre = track_data.get('genre', '')
        
        # Cultural context mapping
        cultural_contexts = {
            'Afrobeat': {
                'origin_region': 'West Africa',
                'cultural_movement': 'Afrofuturism',
                'era': '1970s-present',
                'subculture': ['African diaspora', 'World music'],
                'influences': ['Funk', 'Jazz', 'Traditional African']
            },
            'House': {
                'origin_region': 'Chicago',
                'cultural_movement': 'Underground dance',
                'era': '1980s-present',
                'subculture': ['Club culture', 'LGBTQ+'],
                'influences': ['Disco', 'Funk', 'Soul']
            },
            'Techno': {
                'origin_region': 'Detroit',
                'cultural_movement': 'Industrial futurism',
                'era': '1980s-present',
                'subculture': ['Rave culture', 'Underground'],
                'influences': ['Electro', 'Synthpop', 'Industrial']
            }
        }
        
        # Find matching context
        for key, context in cultural_contexts.items():
            if key.lower() in genre.lower():
                return {'cultural_context': context}
        
        # Default context
        return {
            'cultural_context': {
                'origin_region': 'Global',
                'cultural_movement': 'Contemporary',
                'era': '2000s-present',
                'subculture': [],
                'influences': []
            }
        }
    
    async def calculate_compatibility(
        self,
        track1_id: Optional[int] = None,
        track2_id: Optional[int] = None,
        track1_vector: Optional[List[float]] = None,
        track2_vector: Optional[List[float]] = None,
        track1_metadata: Optional[Dict] = None,
        track2_metadata: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Calculate compatibility between two tracks"""
        # Get track data
        if track1_id and track2_id:
            track1_data = await self._fetch_track_from_db(track1_id)
            track2_data = await self._fetch_track_from_db(track2_id)
        else:
            track1_data = track1_metadata or {}
            track2_data = track2_metadata or {}
        
        # Use provided vectors or calculate
        if track1_vector and track2_vector:
            v1 = np.array(track1_vector[:12])  # Use first 12D for compatibility
            v2 = np.array(track2_vector[:12])
        else:
            v1 = self.analyzer.calculate_extended_vector(track1_data)
            v2 = self.analyzer.calculate_extended_vector(track2_data)
        
        # Calculate base compatibility
        compatibility = self.analyzer.calculate_mix_compatibility(track1_data, track2_data)
        
        # Calculate V4 extended scores
        if len(track1_vector or []) >= 15 and len(track2_vector or []) >= 15:
            mood_score = 1 - abs(track1_vector[12] - track2_vector[12])
            cultural_score = 1 - abs(track1_vector[13] - track2_vector[13])
        else:
            mood_score = 0.7
            cultural_score = 0.7
        
        # Update compatibility with V4 scores
        compatibility.update({
            'mood_score': mood_score,
            'cultural_score': cultural_score,
            'mood_compatible': mood_score > 0.6,
            'rhythmic_score': compatibility['bpm_score'],
            'confidence': 0.85
        })
        
        return compatibility
    
    def get_transition_recommendations(
        self,
        harmonic_score: float,
        rhythmic_score: float,
        energy_score: float
    ) -> Dict[str, Any]:
        """Get transition recommendations based on compatibility scores"""
        # Determine transition type
        if harmonic_score > 0.8 and rhythmic_score > 0.8:
            transition_type = TransitionType.BLEND
            optimal = "Long blend (64 bars)"
            bars = 64
            curve = "smooth"
            effects = ["reverb tail", "delay"]
        elif harmonic_score > 0.7:
            transition_type = TransitionType.HARMONIC_MIX
            optimal = "Harmonic mix (32 bars)"
            bars = 32
            curve = "logarithmic"
            effects = ["filter sweep", "reverb"]
        elif rhythmic_score > 0.8:
            transition_type = TransitionType.TEMPO_MATCH
            optimal = "Beat match (16 bars)"
            bars = 16
            curve = "linear"
            effects = ["eq swap"]
        else:
            transition_type = TransitionType.CREATIVE
            optimal = "Creative transition (8 bars)"
            bars = 8
            curve = "sharp"
            effects = ["echo out", "filter", "gate"]
        
        # EQ recommendations
        eq_adjustments = {}
        if energy_score < 0.5:
            eq_adjustments = {
                "track1": "reduce highs",
                "track2": "boost lows gradually"
            }
        elif energy_score > 0.8:
            eq_adjustments = {
                "track1": "maintain full spectrum",
                "track2": "match eq curve"
            }
        
        return {
            'type': transition_type,
            'optimal': optimal,
            'bars': bars,
            'curve': curve,
            'effects': effects,
            'eq': eq_adjustments
        }
    
    async def generate_dj_set(
        self,
        duration_minutes: int,
        energy_curve: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate optimized DJ set"""
        # Use the analyzer's DJ set generation
        tracks = self.analyzer.create_dj_set(duration_minutes, energy_curve)
        
        # Convert to V4 format
        result_tracks = []
        for track in tracks:
            # Analyze each track for V4 vector
            analysis = await self.analyze_track(
                file_id=track.get('id'),
                metadata=track
            )
            result_tracks.append(analysis)
        
        # Generate transitions
        transitions = []
        for i in range(len(result_tracks) - 1):
            compat = await self.calculate_compatibility(
                track1_metadata=result_tracks[i],
                track2_metadata=result_tracks[i + 1]
            )
            recommendations = self.get_transition_recommendations(
                compat['harmonic_score'],
                compat['rhythmic_score'],
                compat['energy_score']
            )
            transitions.append(recommendations)
        
        return {
            'tracks': result_tracks,
            'transitions': transitions
        }
    
    async def search_tracks(
        self,
        query: Optional[str] = None,
        vector_similarity: Optional[List[float]] = None,
        filters: Optional[Dict] = None,
        limit: int = 50,
        offset: int = 0,
        sort_by: str = "relevance",
        sort_order: str = "desc"
    ) -> Dict[str, Any]:
        """Search tracks with various criteria"""
        # Build SQL query
        conn = self.analyzer.conn
        
        conditions = []
        params = []
        
        if query:
            conditions.append("(title LIKE ? OR artist LIKE ? OR album LIKE ?)")
            params.extend([f"%{query}%"] * 3)
        
        if filters:
            for key, value in filters.items():
                if key in ['genre', 'year', 'bpm', 'key']:
                    conditions.append(f"{key} = ?")
                    params.append(value)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        # Execute query
        cursor = conn.execute(
            f"""
            SELECT * FROM tracks 
            WHERE {where_clause}
            ORDER BY {sort_by} {sort_order}
            LIMIT ? OFFSET ?
            """,
            params + [limit, offset]
        )
        
        tracks = []
        for row in cursor.fetchall():
            track_data = dict(row)
            analysis = await self.analyze_track(
                file_id=track_data['id'],
                metadata=track_data
            )
            tracks.append(analysis)
        
        # If vector similarity search, filter by similarity
        if vector_similarity:
            target_vector = np.array(vector_similarity[:12])
            
            for track in tracks:
                track_vector = np.array(track['vector_raw'][:12])
                similarity = self.analyzer.calculate_similarity(target_vector, track_vector)
                track['similarity_score'] = similarity['overall']
            
            # Sort by similarity
            tracks.sort(key=lambda x: x.get('similarity_score', 0), reverse=True)
        
        # Count total results
        count_cursor = conn.execute(
            f"SELECT COUNT(*) FROM tracks WHERE {where_clause}",
            params
        )
        total = count_cursor.fetchone()[0]
        
        return {
            'tracks': tracks,
            'total': total
        }
    
    async def save_to_database(self, analysis_result: Dict):
        """Save analysis results to database"""
        try:
            track_id = analysis_result.get('track_id')
            if not track_id:
                return
            
            vector = analysis_result.get('vector_raw', [])
            metadata = {
                'tempo_stability': analysis_result['vector'].get('tempo_stability', 0.7),
                'harmonic_complexity': analysis_result['vector'].get('harmonic_complexity', 0.5),
                'dynamic_range': analysis_result['vector'].get('dynamic_range', 0.5),
                'genre_cluster': 0,
                'ml_confidence': analysis_result.get('confidence', 0.8)
            }
            
            # Save using analyzer
            self.analyzer.save_hamms_analysis(
                track_id,
                np.array(vector[:12]),  # Save 12D for compatibility
                metadata
            )
            
        except Exception as e:
            logger.error(f"Failed to save to database: {e}")
    
    async def get_system_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics"""
        uptime = time.time() - self._metrics['start_time']
        
        # Calculate latency percentiles
        latencies = sorted(self._metrics['latencies'][-1000:])  # Last 1000 requests
        if latencies:
            p50 = latencies[int(len(latencies) * 0.5)]
            p95 = latencies[int(len(latencies) * 0.95)]
            p99 = latencies[int(len(latencies) * 0.99)]
            avg_latency = np.mean(latencies)
        else:
            p50 = p95 = p99 = avg_latency = 0
        
        # Calculate RPS
        rps = self._metrics['total_requests'] / uptime if uptime > 0 else 0
        
        # Calculate error rate
        error_rate = (self._metrics['total_errors'] / self._metrics['total_requests'] 
                     if self._metrics['total_requests'] > 0 else 0)
        
        return {
            'rps': rps,
            'avg_latency': avg_latency,
            'p50_latency': p50,
            'p95_latency': p95,
            'p99_latency': p99,
            'queued_requests': 0,  # Would need queue implementation
            'error_rate': error_rate,
            'uptime': uptime
        }
    
    async def _fetch_track_from_db(self, track_id: int) -> Optional[Dict]:
        """Fetch track data from database"""
        try:
            cursor = self.analyzer.conn.execute(
                'SELECT * FROM tracks WHERE id = ?',
                (track_id,)
            )
            row = cursor.fetchone()
            return dict(row) if row else None
        except Exception as e:
            logger.error(f"Failed to fetch track {track_id}: {e}")
            return None
    
    async def _extract_file_metadata(self, file_path: str) -> Dict[str, Any]:
        """Extract metadata from audio file"""
        # Placeholder - would use mutagen or similar
        return {
            'file_path': file_path,
            'duration': 240.0  # Default 4 minutes
        }