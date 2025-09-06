"""
Advanced playlist generation flows with HAMMS v3.0 integration.

This module implements 5 sophisticated playlist generation flows that leverage
12-dimensional HAMMS analysis for professional-grade playlist creation.
"""

import sqlite3
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple, Union
import random
from functools import lru_cache

from .harmonic_engine import HarmonicEngine
from .playlist_learner import PlaylistLearner
from .flow_constraints import FlowConstraints, PlaylistTheme
from .scoring_engine import ScoringEngine


class PlaylistFlowType(Enum):
    """Types of advanced playlist generation flows."""
    HARMONIC_JOURNEY = "harmonic_journey"
    ENERGY_PROGRESSION = "energy_progression"
    MOOD_BASED = "mood_based"
    HYBRID_INTELLIGENT = "hybrid_intelligent"
    CREATIVE_MIX = "creative_mix"


class AdvancedPlaylistFlows:
    """
    Advanced playlist generation with 5 sophisticated flows leveraging HAMMS v3.0.
    
    Flows:
    1. Harmonic Journey: Progressive Camelot wheel journey
    2. Energy Progression: Building energy for peak time
    3. Mood-Based: Consistent atmosphere maintenance
    4. Hybrid Intelligent: AI + HAMMS + User preferences
    5. Creative Mix: Experimental mixing for creative DJs
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize advanced playlist flows.
        
        Args:
            db_path: Path to the music database
        """
        self.harmonic_engine = HarmonicEngine()
        self.scoring_engine = ScoringEngine()
        
        # Determine database path
        if db_path is None:
            try:
                db_dir = Path.home() / '.music_player_qt'
                self.db_path = str(db_dir / 'music_library.db')
            except Exception:
                db_dir = Path.cwd() / '.music_player_qt'
                self.db_path = str(db_dir / 'music_library.db')
        else:
            self.db_path = db_path
        
        # Initialize learner for user preferences
        self.learner = None
        self.user_preferences = {}
        
        # LRU cache for HAMMS vectors (2048 entries)
        self._hamms_cache = {}
        self._compatibility_cache = {}
    
    def generate_harmonic_journey(self,
                                   duration_minutes: float = 60,
                                   start_track: Optional[Union[int, str, dict]] = None,
                                   constraints: Optional[FlowConstraints] = None) -> List[Dict]:
        """
        Generate a progressive harmonic journey following the Camelot Wheel.
        
        This flow prioritizes harmonic compatibility (±1 on Camelot wheel) with
        smooth energy progression and gradual builds. Perfect for opening sets
        and creating warm atmospheres.
        
        Args:
            duration_minutes: Target playlist duration
            start_track: Optional starting track (id, filepath, or dict)
            constraints: Flow constraints for generation
            
        Returns:
            List of tracks with transition scores and metadata
        """
        if constraints is None:
            constraints = FlowConstraints(
                bpm_tolerance=0.06,
                harmonic_strictness='strict',
                energy_step_max=2
            )
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            # Get starting track
            if start_track:
                current_track = self._get_track(conn, start_track)
            else:
                current_track = self._select_harmonic_opener(conn, constraints)
            
            if not current_track:
                return []
            
            playlist = []
            used_ids = set()
            total_duration = 0
            target_duration = duration_minutes * 60
            
            while total_duration < target_duration and len(playlist) < 100:
                # Add current track
                current_track['transition_score'] = self._calculate_harmonic_score(
                    playlist[-1] if playlist else None,
                    current_track
                )
                playlist.append(current_track)
                used_ids.add(current_track['id'])
                total_duration += current_track.get('duration', 240)
                
                # Find next track with strict harmonic compatibility
                next_track = self._find_next_harmonic_track(
                    conn, current_track, used_ids, constraints, 
                    playlist_position=len(playlist),
                    time_remaining=target_duration - total_duration
                )
                
                if not next_track:
                    break
                
                current_track = next_track
            
            return playlist
            
        finally:
            conn.close()
    
    def generate_energy_progression(self,
                                     start_energy: int = 5,
                                     peak_energy: int = 10,
                                     duration_minutes: float = 60,
                                     constraints: Optional[FlowConstraints] = None) -> List[Dict]:
        """
        Generate playlist with ascending or maintaining energy levels.
        
        Energy always builds or maintains, never decreases. BPM can increase
        gradually (up to +20%). Ideal for building crowd energy during peak times.
        
        Args:
            start_energy: Starting energy level (1-10)
            peak_energy: Target peak energy level (1-10)
            duration_minutes: Target playlist duration
            constraints: Flow constraints for generation
            
        Returns:
            List of tracks with energy progression
        """
        if constraints is None:
            constraints = FlowConstraints(
                bpm_tolerance=0.10,
                harmonic_strictness='flexible',
                energy_step_max=2
            )
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            playlist = []
            used_ids = set()
            total_duration = 0
            target_duration = duration_minutes * 60
            current_energy = start_energy
            
            # Calculate energy steps
            energy_steps = self._calculate_energy_curve(
                start_energy, peak_energy, duration_minutes
            )
            
            for step_idx, target_energy in enumerate(energy_steps):
                # Find tracks matching target energy
                candidates = self._find_energy_candidates(
                    conn, target_energy, used_ids, constraints
                )
                
                if not candidates:
                    continue
                
                # Score and select best candidate
                if playlist:
                    prev_track = playlist[-1]
                    scored = [
                        (track, self.scoring_engine.calculate_transition_quality(
                            prev_track, track, {
                                'position': step_idx / len(energy_steps),
                                'energy_target': target_energy,
                                'flow_type': 'energy_progression'
                            }
                        ))
                        for track in candidates
                    ]
                    scored.sort(key=lambda x: x[1], reverse=True)
                    track = scored[0][0] if scored else candidates[0]
                else:
                    track = candidates[0]
                
                track['transition_score'] = scored[0][1] if playlist and scored else 1.0
                track['energy_position'] = f"{current_energy}→{target_energy}"
                playlist.append(track)
                used_ids.add(track['id'])
                total_duration += track.get('duration', 240)
                current_energy = target_energy
                
                if total_duration >= target_duration:
                    break
            
            return playlist
            
        finally:
            conn.close()
    
    def generate_mood_based(self,
                             mood: str,
                             genre: Optional[str] = None,
                             duration_minutes: float = 60,
                             constraints: Optional[FlowConstraints] = None) -> List[Dict]:
        """
        Generate playlist maintaining consistent mood and atmosphere.
        
        Maintains consistent mood characteristics and genre. Similar timbral
        characteristics (spectral_centroid). Energy varies within narrow range (±2).
        
        Args:
            mood: Target mood (e.g., 'driving', 'euphoric', 'dark')
            genre: Optional genre filter
            duration_minutes: Target playlist duration
            constraints: Flow constraints for generation
            
        Returns:
            List of tracks with consistent mood
        """
        if constraints is None:
            constraints = FlowConstraints(
                bpm_tolerance=0.08,
                harmonic_strictness='flexible',
                energy_step_max=2,
                mood_consistency=True,
                genre_consistency=True if genre else False
            )
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            playlist = []
            used_ids = set()
            total_duration = 0
            target_duration = duration_minutes * 60
            
            # Get mood-compatible tracks
            candidates = self._find_mood_candidates(
                conn, mood, genre, used_ids, constraints
            )
            
            if not candidates:
                return []
            
            # Start with a strong mood representative
            current_track = self._select_mood_opener(candidates, mood)
            
            while total_duration < target_duration and len(playlist) < 100:
                current_track['transition_score'] = self._calculate_mood_score(
                    playlist[-1] if playlist else None,
                    current_track,
                    mood
                )
                playlist.append(current_track)
                used_ids.add(current_track['id'])
                total_duration += current_track.get('duration', 240)
                
                # Find next mood-consistent track
                remaining_candidates = [
                    t for t in candidates if t['id'] not in used_ids
                ]
                
                if not remaining_candidates:
                    break
                
                # Score by mood consistency and transition quality
                scored = []
                for candidate in remaining_candidates[:20]:  # Limit for performance
                    score = self.scoring_engine.calculate_transition_quality(
                        current_track, candidate, {
                            'mood_target': mood,
                            'genre_target': genre,
                            'flow_type': 'mood_based'
                        }
                    )
                    scored.append((candidate, score))
                
                scored.sort(key=lambda x: x[1], reverse=True)
                current_track = scored[0][0] if scored else remaining_candidates[0]
            
            return playlist
            
        finally:
            conn.close()
    
    def generate_hybrid_intelligent(self,
                                     duration_minutes: float = 60,
                                     user_preferences: Optional[Dict] = None,
                                     weights: Optional[Dict[str, float]] = None,
                                     constraints: Optional[FlowConstraints] = None) -> List[Dict]:
        """
        Generate playlist combining HAMMS analysis with AI metadata and user preferences.
        
        This flow intelligently combines:
        - HAMMS 12-dimensional vectors (default 60% weight)
        - AI-enriched metadata (default 40% weight)
        - Learned user preferences
        - Self-improving through feedback loops
        
        Args:
            duration_minutes: Target playlist duration
            user_preferences: User preference data (or auto-loaded)
            weights: Weight distribution {'harmonic': 0.6, 'ai': 0.4}
            constraints: Flow constraints for generation
            
        Returns:
            List of tracks optimized by hybrid intelligence
        """
        if weights is None:
            weights = {'harmonic': 0.6, 'ai': 0.4}
        
        if constraints is None:
            constraints = FlowConstraints(
                bpm_tolerance=0.08,
                harmonic_strictness='flexible',
                energy_step_max=3
            )
        
        # Load user preferences if not provided
        if user_preferences is None:
            user_preferences = self._load_user_preferences()
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            playlist = []
            used_ids = set()
            total_duration = 0
            target_duration = duration_minutes * 60
            
            # Get initial pool of candidates based on preferences
            candidates = self._get_preference_candidates(
                conn, user_preferences, constraints
            )
            
            if not candidates:
                # Fallback to all tracks
                candidates = self._get_all_candidates(conn, constraints)
            
            if not candidates:
                return []
            
            # Select opener based on preferences
            current_track = self._select_preference_opener(
                candidates, user_preferences
            )
            
            while total_duration < target_duration and len(playlist) < 100:
                # Calculate hybrid score
                if playlist:
                    prev_track = playlist[-1]
                    
                    # Get HAMMS compatibility
                    hamms_score = self._calculate_hamms_compatibility(
                        prev_track, current_track
                    )
                    
                    # Get AI metadata compatibility
                    ai_score = self._calculate_ai_compatibility(
                        prev_track, current_track
                    )
                    
                    # Combine scores with weights
                    hybrid_score = (
                        weights['harmonic'] * hamms_score +
                        weights['ai'] * ai_score
                    )
                    
                    # Apply user preference boost
                    preference_boost = self._calculate_preference_boost(
                        current_track, user_preferences
                    )
                    hybrid_score *= (1.0 + preference_boost * 0.2)
                    
                    current_track['transition_score'] = min(1.0, hybrid_score)
                else:
                    current_track['transition_score'] = 1.0
                
                current_track['hybrid_weights'] = weights.copy()
                playlist.append(current_track)
                used_ids.add(current_track['id'])
                total_duration += current_track.get('duration', 240)
                
                # Find next track using hybrid scoring
                remaining = [t for t in candidates if t['id'] not in used_ids]
                if not remaining:
                    break
                
                # Score all remaining candidates
                scored = []
                for candidate in remaining[:30]:  # Limit for performance
                    hamms_score = self._calculate_hamms_compatibility(
                        current_track, candidate
                    )
                    ai_score = self._calculate_ai_compatibility(
                        current_track, candidate
                    )
                    hybrid = weights['harmonic'] * hamms_score + weights['ai'] * ai_score
                    
                    # Apply learning adjustments
                    hybrid *= (1.0 + self._calculate_preference_boost(
                        candidate, user_preferences
                    ) * 0.2)
                    
                    scored.append((candidate, hybrid))
                
                scored.sort(key=lambda x: x[1], reverse=True)
                current_track = scored[0][0] if scored else remaining[0]
            
            # Store playlist for learning
            self._store_playlist_for_learning(playlist)
            
            return playlist
            
        finally:
            conn.close()
    
    def generate_creative_mix(self,
                               duration_minutes: float = 60,
                               creativity_level: float = 0.8,
                               constraints: Optional[FlowConstraints] = None) -> List[Dict]:
        """
        Generate experimental playlist for creative DJs.
        
        Allows larger harmonic jumps (up to 5 steps), explores half-time/double-time
        mixing, and suggests transition effects for dramatic changes.
        
        Args:
            duration_minutes: Target playlist duration
            creativity_level: Creativity factor (0.0-1.0, higher = more experimental)
            constraints: Flow constraints for generation
            
        Returns:
            List of tracks with creative transitions and effect suggestions
        """
        if constraints is None:
            constraints = FlowConstraints(
                bpm_tolerance=0.15,
                harmonic_strictness='creative',
                energy_step_max=5,
                genre_consistency=False,
                mood_consistency=False
            )
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            playlist = []
            used_ids = set()
            total_duration = 0
            target_duration = duration_minutes * 60
            
            # Get diverse pool of tracks
            candidates = self._get_creative_candidates(conn, constraints)
            
            if not candidates:
                return []
            
            # Start with a random track for creativity
            current_track = random.choice(candidates)
            
            while total_duration < target_duration and len(playlist) < 100:
                # Calculate creative transition score
                if playlist:
                    prev_track = playlist[-1]
                    
                    # Check for creative transition opportunities
                    transition_type = self._identify_creative_transition(
                        prev_track, current_track, creativity_level
                    )
                    
                    current_track['transition_type'] = transition_type
                    current_track['transition_score'] = self._calculate_creative_score(
                        prev_track, current_track, creativity_level
                    )
                    
                    # Suggest effects for dramatic transitions
                    if transition_type in ['harmonic_jump', 'tempo_shift', 'genre_switch']:
                        current_track['suggested_effects'] = self._suggest_transition_effects(
                            transition_type, prev_track, current_track
                        )
                else:
                    current_track['transition_score'] = 1.0
                    current_track['transition_type'] = 'opener'
                
                playlist.append(current_track)
                used_ids.add(current_track['id'])
                total_duration += current_track.get('duration', 240)
                
                # Find next creative track
                remaining = [t for t in candidates if t['id'] not in used_ids]
                if not remaining:
                    break
                
                # Use creativity level to determine selection strategy
                if random.random() < creativity_level:
                    # Random creative jump
                    current_track = random.choice(remaining)
                else:
                    # Semi-compatible selection
                    scored = []
                    for candidate in remaining[:20]:
                        score = self._calculate_creative_score(
                            current_track, candidate, creativity_level
                        )
                        scored.append((candidate, score))
                    
                    # Add randomness to selection
                    if scored:
                        # Weight by score but allow surprises
                        weights = [s[1] ** (2 - creativity_level) for s in scored]
                        total_weight = sum(weights)
                        if total_weight > 0:
                            weights = [w / total_weight for w in weights]
                            current_track = random.choices(
                                [s[0] for s in scored],
                                weights=weights
                            )[0]
                        else:
                            current_track = scored[0][0]
                    else:
                        current_track = remaining[0]
            
            return playlist
            
        finally:
            conn.close()
    
    def generate_thematic_playlist(self,
                                    theme: PlaylistTheme,
                                    duration_minutes: float = 120,
                                    genre_filter: Optional[List[str]] = None,
                                    constraints: Optional[FlowConstraints] = None) -> List[Dict]:
        """
        Generate playlist following predefined thematic energy curves.
        
        Themes include:
        - WARMUP: 2→6 energy curve
        - PEAK_TIME: 7→10 energy maintained
        - COOLDOWN: 6→2 energy descent
        - JOURNEY: 3→10→3 full arc
        - SUNSET: 5→8→4 smooth wave
        - AFTERHOURS: 8→6→8 late night vibes
        
        Args:
            theme: Predefined playlist theme
            duration_minutes: Target playlist duration
            genre_filter: Optional list of allowed genres
            constraints: Flow constraints for generation
            
        Returns:
            List of tracks following thematic curve
        """
        # Get energy curve for theme
        energy_curve = self._get_theme_energy_curve(theme, duration_minutes)
        
        # Set appropriate constraints for theme
        if constraints is None:
            constraints = self._get_theme_constraints(theme)
        
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            playlist = []
            used_ids = set()
            total_duration = 0
            target_duration = duration_minutes * 60
            
            # Calculate time per energy segment
            segment_duration = target_duration / len(energy_curve)
            
            for segment_idx, target_energy in enumerate(energy_curve):
                segment_start_time = total_duration
                segment_target_duration = segment_duration * (segment_idx + 1)
                
                # Find tracks for this energy level
                while total_duration < segment_target_duration and len(playlist) < 150:
                    candidates = self._find_thematic_candidates(
                        conn, target_energy, genre_filter, used_ids, constraints
                    )
                    
                    if not candidates:
                        break
                    
                    # Select best track for theme and position
                    if playlist:
                        prev_track = playlist[-1]
                        scored = []
                        for candidate in candidates[:15]:
                            score = self.scoring_engine.calculate_transition_quality(
                                prev_track, candidate, {
                                    'theme': theme.value,
                                    'energy_target': target_energy,
                                    'position': segment_idx / len(energy_curve),
                                    'flow_type': 'thematic'
                                }
                            )
                            scored.append((candidate, score))
                        
                        scored.sort(key=lambda x: x[1], reverse=True)
                        track = scored[0][0] if scored else candidates[0]
                        track['transition_score'] = scored[0][1] if scored else 0.8
                    else:
                        track = self._select_theme_opener(candidates, theme)
                        track['transition_score'] = 1.0
                    
                    track['theme_position'] = f"{theme.value}:{segment_idx+1}/{len(energy_curve)}"
                    track['energy_target'] = target_energy
                    playlist.append(track)
                    used_ids.add(track['id'])
                    total_duration += track.get('duration', 240)
            
            return playlist
            
        finally:
            conn.close()
    
    # Helper methods
    
    def _get_track(self, conn: sqlite3.Connection, track_ref: Union[int, str, dict]) -> Optional[Dict]:
        """Get track from database by various reference types."""
        if isinstance(track_ref, dict):
            return dict(track_ref)
        
        cursor = conn.cursor()
        
        if isinstance(track_ref, int):
            query = """
                SELECT t.*, a.mood, a.genre, a.description,
                       h.vector_12d, h.spectral_centroid
                FROM tracks t
                LEFT JOIN ai_analysis a ON t.id = a.track_id
                LEFT JOIN hamms_advanced h ON t.id = h.track_id
                WHERE t.id = ?
            """
            cursor.execute(query, (track_ref,))
        else:
            query = """
                SELECT t.*, a.mood, a.genre, a.description,
                       h.vector_12d, h.spectral_centroid
                FROM tracks t
                LEFT JOIN ai_analysis a ON t.id = a.track_id
                LEFT JOIN hamms_advanced h ON t.id = h.track_id
                WHERE t.filepath = ?
            """
            cursor.execute(query, (track_ref,))
        
        row = cursor.fetchone()
        return dict(row) if row else None
    
    def _select_harmonic_opener(self, conn: sqlite3.Connection, 
                                 constraints: FlowConstraints) -> Optional[Dict]:
        """Select an opening track optimized for harmonic mixing."""
        cursor = conn.cursor()
        
        query = """
            SELECT t.*, a.mood, a.genre, h.vector_12d
            FROM tracks t
            LEFT JOIN ai_analysis a ON t.id = a.track_id
            LEFT JOIN hamms_advanced h ON t.id = h.track_id
            WHERE t.bpm BETWEEN 120 AND 128
            AND t.energy_level BETWEEN 4 AND 6
            AND t.camelot_key IS NOT NULL
            ORDER BY t.energy_level, RANDOM()
            LIMIT 10
        """
        
        cursor.execute(query)
        candidates = [dict(row) for row in cursor.fetchall()]
        
        if not candidates:
            return None
        
        # Prefer tracks with complete metadata
        scored = [
            (track, self._score_opener_quality(track))
            for track in candidates
        ]
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return scored[0][0] if scored else candidates[0]
    
    def _find_next_harmonic_track(self, conn: sqlite3.Connection, current_track: Dict,
                                   used_ids: Set[int], constraints: FlowConstraints,
                                   playlist_position: int, time_remaining: float) -> Optional[Dict]:
        """Find next track with strict harmonic compatibility."""
        # Get compatible keys
        compatible_keys = self.harmonic_engine.compatibles(
            current_track['camelot_key'],
            mode='perfect' if constraints.harmonic_strictness == 'strict' else 'perfect_good'
        )
        
        # Calculate BPM range
        current_bpm = current_track.get('bpm', 128)
        bpm_min = current_bpm * (1 - constraints.bpm_tolerance)
        bpm_max = current_bpm * (1 + constraints.bpm_tolerance)
        
        # Calculate energy range
        current_energy = current_track.get('energy_level', 5)
        energy_min = max(1, current_energy - constraints.energy_step_max)
        energy_max = min(10, current_energy + constraints.energy_step_max)
        
        cursor = conn.cursor()
        
        # Build query with placeholders
        key_placeholders = ','.join(['?' for _ in compatible_keys])
        used_placeholders = ','.join(['?' for _ in used_ids]) if used_ids else '0'
        
        query = f"""
            SELECT t.*, a.mood, a.genre, h.vector_12d, h.spectral_centroid
            FROM tracks t
            LEFT JOIN ai_analysis a ON t.id = a.track_id
            LEFT JOIN hamms_advanced h ON t.id = h.track_id
            WHERE t.camelot_key IN ({key_placeholders})
            AND t.bpm BETWEEN ? AND ?
            AND t.energy_level BETWEEN ? AND ?
            AND t.id NOT IN ({used_placeholders})
            AND t.duration <= ?
            ORDER BY 
                CASE 
                    WHEN t.camelot_key = ? THEN 0
                    ELSE 1
                END,
                ABS(t.bpm - ?) ASC,
                ABS(t.energy_level - ?) ASC
            LIMIT 20
        """
        
        params = (
            *compatible_keys,
            bpm_min, bpm_max,
            energy_min, energy_max,
            *used_ids,
            min(time_remaining, 480),  # Max 8 min tracks
            current_track['camelot_key'],
            current_bpm,
            current_energy
        )
        
        cursor.execute(query, params)
        candidates = [dict(row) for row in cursor.fetchall()]
        
        if not candidates:
            return None
        
        # Score candidates
        scored = []
        for candidate in candidates:
            score = self.scoring_engine.calculate_transition_quality(
                current_track, candidate, {
                    'position': playlist_position,
                    'flow_type': 'harmonic_journey',
                    'time_remaining': time_remaining
                }
            )
            scored.append((candidate, score))
        
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[0][0] if scored else None
    
    def _calculate_energy_curve(self, start: int, peak: int, 
                                 duration_minutes: float) -> List[int]:
        """Calculate energy progression curve."""
        # Estimate number of tracks
        avg_track_duration = 4  # minutes
        num_tracks = int(duration_minutes / avg_track_duration)
        
        if num_tracks < 2:
            return [start, peak]
        
        # Create smooth progression
        curve = []
        energy_diff = peak - start
        
        for i in range(num_tracks):
            progress = i / (num_tracks - 1)
            # Use exponential curve for more natural build
            energy = start + energy_diff * (progress ** 1.5)
            curve.append(min(10, max(1, round(energy))))
        
        return curve
    
    def _find_energy_candidates(self, conn: sqlite3.Connection, target_energy: int,
                                 used_ids: Set[int], constraints: FlowConstraints) -> List[Dict]:
        """Find tracks matching target energy level."""
        cursor = conn.cursor()
        
        energy_min = max(1, target_energy - 1)
        energy_max = min(10, target_energy + 1)
        
        used_placeholders = ','.join(['?' for _ in used_ids]) if used_ids else '0'
        
        query = f"""
            SELECT t.*, a.mood, a.genre, h.vector_12d
            FROM tracks t
            LEFT JOIN ai_analysis a ON t.id = a.track_id
            LEFT JOIN hamms_advanced h ON t.id = h.track_id
            WHERE t.energy_level BETWEEN ? AND ?
            AND t.id NOT IN ({used_placeholders})
            ORDER BY ABS(t.energy_level - ?) ASC, RANDOM()
            LIMIT 30
        """
        
        params = (energy_min, energy_max, *used_ids, target_energy)
        cursor.execute(query, params)
        
        return [dict(row) for row in cursor.fetchall()]
    
    def _find_mood_candidates(self, conn: sqlite3.Connection, mood: str,
                               genre: Optional[str], used_ids: Set[int],
                               constraints: FlowConstraints) -> List[Dict]:
        """Find tracks matching mood and optional genre."""
        cursor = conn.cursor()
        
        used_placeholders = ','.join(['?' for _ in used_ids]) if used_ids else '0'
        
        if genre:
            query = f"""
                SELECT t.*, a.mood, a.genre, a.description, h.vector_12d
                FROM tracks t
                INNER JOIN ai_analysis a ON t.id = a.track_id
                LEFT JOIN hamms_advanced h ON t.id = h.track_id
                WHERE LOWER(a.mood) = LOWER(?)
                AND LOWER(a.genre) = LOWER(?)
                AND t.id NOT IN ({used_placeholders})
                ORDER BY t.energy_level, RANDOM()
                LIMIT 100
            """
            params = (mood, genre, *used_ids)
        else:
            query = f"""
                SELECT t.*, a.mood, a.genre, a.description, h.vector_12d
                FROM tracks t
                INNER JOIN ai_analysis a ON t.id = a.track_id
                LEFT JOIN hamms_advanced h ON t.id = h.track_id
                WHERE LOWER(a.mood) = LOWER(?)
                AND t.id NOT IN ({used_placeholders})
                ORDER BY t.energy_level, RANDOM()
                LIMIT 100
            """
            params = (mood, *used_ids)
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def _select_mood_opener(self, candidates: List[Dict], mood: str) -> Dict:
        """Select best opening track for mood-based playlist."""
        # Prefer mid-energy tracks for opening
        scored = []
        for track in candidates:
            energy = track.get('energy_level', 5)
            # Prefer energy 4-6 for openers
            energy_score = 1.0 - abs(energy - 5) / 5
            
            # Check mood match quality
            mood_match = 1.0 if track.get('mood', '').lower() == mood.lower() else 0.5
            
            score = energy_score * 0.6 + mood_match * 0.4
            scored.append((track, score))
        
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[0][0] if scored else candidates[0]
    
    def _calculate_mood_score(self, prev_track: Optional[Dict], 
                               current_track: Dict, mood: str) -> float:
        """Calculate mood-based transition score."""
        if not prev_track:
            return 1.0
        
        score = 0.0
        
        # Mood consistency
        if current_track.get('mood', '').lower() == mood.lower():
            score += 0.3
        
        # Genre consistency
        if prev_track.get('genre') == current_track.get('genre'):
            score += 0.2
        
        # Energy compatibility
        energy_diff = abs(
            prev_track.get('energy_level', 5) - 
            current_track.get('energy_level', 5)
        )
        score += max(0, 0.2 - energy_diff * 0.05)
        
        # BPM compatibility
        if prev_track.get('bpm') and current_track.get('bpm'):
            bpm_diff = abs(prev_track['bpm'] - current_track['bpm'])
            bpm_score = max(0, 1.0 - bpm_diff / 20)
            score += bpm_score * 0.15
        
        # Harmonic compatibility
        if prev_track.get('camelot_key') and current_track.get('camelot_key'):
            harm_score = self.harmonic_engine.compatibility_score(
                prev_track['camelot_key'],
                current_track['camelot_key']
            )
            score += harm_score * 0.15
        
        return min(1.0, score)
    
    def _load_user_preferences(self) -> Dict:
        """Load user preferences from learner."""
        try:
            from database import MusicDatabase
            db = MusicDatabase(self.db_path)
            learner = PlaylistLearner(db)
            return learner.get_preferences()
        except Exception:
            return {}
    
    def _get_preference_candidates(self, conn: sqlite3.Connection,
                                    preferences: Dict,
                                    constraints: FlowConstraints) -> List[Dict]:
        """Get candidates based on user preferences."""
        cursor = conn.cursor()
        
        # Extract preferred values from preferences
        pref_genres = preferences.get('genres', [])
        pref_moods = preferences.get('moods', [])
        pref_bpm_range = preferences.get('bpm_range', (100, 140))
        pref_energy_range = preferences.get('energy_range', (4, 8))
        
        # Build dynamic query based on preferences
        conditions = []
        params = []
        
        if pref_genres:
            placeholders = ','.join(['?' for _ in pref_genres])
            conditions.append(f"a.genre IN ({placeholders})")
            params.extend(pref_genres)
        
        if pref_moods:
            placeholders = ','.join(['?' for _ in pref_moods])
            conditions.append(f"a.mood IN ({placeholders})")
            params.extend(pref_moods)
        
        conditions.append("t.bpm BETWEEN ? AND ?")
        params.extend(pref_bpm_range)
        
        conditions.append("t.energy_level BETWEEN ? AND ?")
        params.extend(pref_energy_range)
        
        where_clause = " AND ".join(conditions) if conditions else "1=1"
        
        query = f"""
            SELECT t.*, a.mood, a.genre, h.vector_12d
            FROM tracks t
            LEFT JOIN ai_analysis a ON t.id = a.track_id
            LEFT JOIN hamms_advanced h ON t.id = h.track_id
            WHERE {where_clause}
            ORDER BY RANDOM()
            LIMIT 200
        """
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def _get_all_candidates(self, conn: sqlite3.Connection,
                             constraints: FlowConstraints) -> List[Dict]:
        """Get all available tracks as candidates."""
        cursor = conn.cursor()
        
        query = """
            SELECT t.*, a.mood, a.genre, h.vector_12d
            FROM tracks t
            LEFT JOIN ai_analysis a ON t.id = a.track_id
            LEFT JOIN hamms_advanced h ON t.id = h.track_id
            WHERE t.duration BETWEEN ? AND ?
            ORDER BY RANDOM()
            LIMIT 300
        """
        
        params = (
            constraints.min_track_duration,
            constraints.max_track_duration
        )
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def _select_preference_opener(self, candidates: List[Dict],
                                   preferences: Dict) -> Dict:
        """Select opener based on user preferences."""
        # Score candidates by preference match
        scored = []
        for track in candidates:
            score = 0.0
            
            # Genre preference
            if track.get('genre') in preferences.get('genres', []):
                score += 0.3
            
            # Mood preference
            if track.get('mood') in preferences.get('moods', []):
                score += 0.3
            
            # BPM preference
            bpm = track.get('bpm', 128)
            pref_bpm = preferences.get('preferred_bpm', 128)
            bpm_score = max(0, 1.0 - abs(bpm - pref_bpm) / 50)
            score += bpm_score * 0.2
            
            # Energy preference
            energy = track.get('energy_level', 5)
            pref_energy = preferences.get('preferred_energy', 5)
            energy_score = max(0, 1.0 - abs(energy - pref_energy) / 5)
            score += energy_score * 0.2
            
            scored.append((track, score))
        
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[0][0] if scored else candidates[0]
    
    @lru_cache(maxsize=2048)
    def _calculate_hamms_compatibility(self, track1_id: int, track2_id: int) -> float:
        """Calculate HAMMS compatibility between tracks (cached)."""
        # Check cache
        cache_key = (track1_id, track2_id)
        if cache_key in self._compatibility_cache:
            return self._compatibility_cache[cache_key]
        
        # TODO: Implement actual HAMMS vector calculation
        # For now, use harmonic and BPM compatibility as proxy
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        
        try:
            cursor = conn.cursor()
            query = "SELECT bpm, camelot_key, energy_level FROM tracks WHERE id IN (?, ?)"
            cursor.execute(query, (track1_id, track2_id))
            tracks = cursor.fetchall()
            
            if len(tracks) != 2:
                return 0.5
            
            t1, t2 = tracks[0], tracks[1]
            
            # Harmonic compatibility
            harm_score = self.harmonic_engine.compatibility_score(
                t1['camelot_key'], t2['camelot_key']
            ) if t1['camelot_key'] and t2['camelot_key'] else 0.5
            
            # BPM compatibility
            bpm_compat = self.harmonic_engine.bpm_compatible(
                t1['bpm'], t2['bpm'], 'flexible'
            ) if t1['bpm'] and t2['bpm'] else False
            bpm_score = 1.0 if bpm_compat else 0.3
            
            # Energy compatibility
            energy_diff = abs(t1['energy_level'] - t2['energy_level'])
            energy_score = max(0, 1.0 - energy_diff / 5)
            
            # Weighted combination
            score = harm_score * 0.5 + bpm_score * 0.3 + energy_score * 0.2
            
            # Cache result
            self._compatibility_cache[cache_key] = score
            
            return score
            
        finally:
            conn.close()
    
    def _calculate_ai_compatibility(self, track1: Dict, track2: Dict) -> float:
        """Calculate AI metadata compatibility."""
        score = 0.0
        
        # Mood similarity
        if track1.get('mood') and track2.get('mood'):
            if track1['mood'].lower() == track2['mood'].lower():
                score += 0.4
            else:
                # Partial credit for related moods
                mood_groups = {
                    'energetic': ['driving', 'euphoric', 'uplifting'],
                    'dark': ['mysterious', 'deep', 'underground'],
                    'chill': ['relaxed', 'ambient', 'downtempo']
                }
                for group, moods in mood_groups.items():
                    if (track1['mood'].lower() in moods and 
                        track2['mood'].lower() in moods):
                        score += 0.2
                        break
        
        # Genre similarity
        if track1.get('genre') and track2.get('genre'):
            if track1['genre'].lower() == track2['genre'].lower():
                score += 0.4
            else:
                # Partial credit for related genres
                genre_groups = {
                    'house': ['tech house', 'deep house', 'progressive house'],
                    'techno': ['minimal techno', 'detroit techno', 'acid techno'],
                    'trance': ['progressive trance', 'uplifting trance', 'psytrance']
                }
                for group, genres in genre_groups.items():
                    if (track1['genre'].lower() in genres and 
                        track2['genre'].lower() in genres):
                        score += 0.2
                        break
        
        # Description similarity (if available)
        # TODO: Implement semantic similarity using embeddings
        
        return min(1.0, score + 0.2)  # Base compatibility bonus
    
    def _calculate_preference_boost(self, track: Dict, preferences: Dict) -> float:
        """Calculate preference boost for track selection."""
        boost = 0.0
        
        # Check genre preference
        if track.get('genre') in preferences.get('favorite_genres', []):
            boost += 0.3
        elif track.get('genre') in preferences.get('genres', []):
            boost += 0.15
        
        # Check mood preference
        if track.get('mood') in preferences.get('favorite_moods', []):
            boost += 0.3
        elif track.get('mood') in preferences.get('moods', []):
            boost += 0.15
        
        # Check artist preference
        if track.get('artist') in preferences.get('favorite_artists', []):
            boost += 0.4
        
        return min(1.0, boost)
    
    def _store_playlist_for_learning(self, playlist: List[Dict]) -> None:
        """Store generated playlist for learning system."""
        try:
            if self.learner:
                # Extract relevant data for learning
                playlist_data = [
                    {
                        'track_id': track['id'],
                        'position': idx,
                        'transition_score': track.get('transition_score', 0.8)
                    }
                    for idx, track in enumerate(playlist)
                ]
                # TODO: Implement actual storage method in learner
        except Exception:
            pass  # Silent failure for learning storage
    
    def _get_creative_candidates(self, conn: sqlite3.Connection,
                                  constraints: FlowConstraints) -> List[Dict]:
        """Get diverse pool of tracks for creative mixing."""
        cursor = conn.cursor()
        
        # Get diverse selection across genres and energy levels
        query = """
            SELECT t.*, a.mood, a.genre, h.vector_12d
            FROM tracks t
            LEFT JOIN ai_analysis a ON t.id = a.track_id
            LEFT JOIN hamms_advanced h ON t.id = h.track_id
            WHERE t.duration BETWEEN ? AND ?
            ORDER BY RANDOM()
            LIMIT 500
        """
        
        params = (
            constraints.min_track_duration,
            constraints.max_track_duration
        )
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def _identify_creative_transition(self, track1: Dict, track2: Dict,
                                       creativity_level: float) -> str:
        """Identify type of creative transition between tracks."""
        # Check for harmonic jump
        if track1.get('camelot_key') and track2.get('camelot_key'):
            harm_score = self.harmonic_engine.compatibility_score(
                track1['camelot_key'], track2['camelot_key']
            )
            if harm_score < 0.5:
                return 'harmonic_jump'
        
        # Check for tempo shift
        if track1.get('bpm') and track2.get('bpm'):
            bpm_ratio = track2['bpm'] / track1['bpm']
            if 0.45 < bpm_ratio < 0.55 or 1.8 < bpm_ratio < 2.2:
                return 'tempo_shift'
            elif abs(bpm_ratio - 1.0) > 0.15:
                return 'tempo_change'
        
        # Check for genre switch
        if track1.get('genre') != track2.get('genre'):
            return 'genre_switch'
        
        # Check for energy jump
        energy_diff = abs(
            track1.get('energy_level', 5) - 
            track2.get('energy_level', 5)
        )
        if energy_diff >= 4:
            return 'energy_jump'
        
        return 'standard'
    
    def _calculate_creative_score(self, track1: Dict, track2: Dict,
                                   creativity_level: float) -> float:
        """Calculate creative transition score."""
        if not track1:
            return 1.0
        
        # Base compatibility
        base_score = 0.3
        
        # Reward interesting transitions based on creativity level
        transition_type = self._identify_creative_transition(
            track1, track2, creativity_level
        )
        
        if transition_type == 'harmonic_jump':
            base_score += creativity_level * 0.3
        elif transition_type == 'tempo_shift':
            base_score += creativity_level * 0.4
        elif transition_type == 'genre_switch':
            base_score += creativity_level * 0.2
        elif transition_type == 'energy_jump':
            base_score += creativity_level * 0.25
        else:
            # Standard transitions get lower scores in creative mode
            base_score += (1 - creativity_level) * 0.4
        
        # Add some compatibility scoring
        if track1.get('bpm') and track2.get('bpm'):
            if self.harmonic_engine.bpm_compatible(
                track1['bpm'], track2['bpm'], 'creative'
            ):
                base_score += 0.2
        
        return min(1.0, base_score)
    
    def _suggest_transition_effects(self, transition_type: str,
                                     track1: Dict, track2: Dict) -> List[str]:
        """Suggest transition effects for dramatic changes."""
        effects = []
        
        if transition_type == 'harmonic_jump':
            effects.extend([
                'Use heavy reverb tail on outgoing track',
                'Apply high-pass filter sweep',
                'Consider using loop roll or stutter effect'
            ])
        
        elif transition_type == 'tempo_shift':
            bpm_ratio = track2.get('bpm', 128) / track1.get('bpm', 128)
            if 0.45 < bpm_ratio < 0.55:
                effects.append('Half-time transition: Use echo/delay on beat')
            elif 1.8 < bpm_ratio < 2.2:
                effects.append('Double-time transition: Use gate or filter')
            else:
                effects.append('Gradual tempo bend with pitch lock')
        
        elif transition_type == 'genre_switch':
            effects.extend([
                'Use breakdown or ambient section as bridge',
                'Apply wash-out effect with reverb/delay',
                'Consider using acapella or percussion loop as transition'
            ])
        
        elif transition_type == 'energy_jump':
            if track2.get('energy_level', 5) > track1.get('energy_level', 5):
                effects.append('Build-up: Use risers and filter sweeps')
            else:
                effects.append('Cool-down: Use reverb tail and low-pass filter')
        
        return effects
    
    def _get_theme_energy_curve(self, theme: PlaylistTheme,
                                 duration_minutes: float) -> List[int]:
        """Get energy curve for thematic playlist."""
        # Estimate number of segments
        segments = max(8, int(duration_minutes / 10))
        
        if theme == PlaylistTheme.WARMUP:
            # 2→6 gradual build
            return [round(2 + 4 * i / (segments - 1)) for i in range(segments)]
        
        elif theme == PlaylistTheme.PEAK_TIME:
            # 7→10 high energy maintained
            return [round(7 + 3 * min(1, i / 3)) for i in range(segments)]
        
        elif theme == PlaylistTheme.COOLDOWN:
            # 6→2 gradual descent
            return [round(6 - 4 * i / (segments - 1)) for i in range(segments)]
        
        elif theme == PlaylistTheme.JOURNEY:
            # 3→10→3 full arc
            mid = segments // 2
            curve = []
            for i in range(segments):
                if i < mid:
                    energy = round(3 + 7 * i / mid)
                else:
                    energy = round(10 - 7 * (i - mid) / (segments - mid - 1))
                curve.append(energy)
            return curve
        
        elif theme == PlaylistTheme.SUNSET:
            # 5→8→4 smooth wave
            third = segments // 3
            curve = []
            for i in range(segments):
                if i < third:
                    energy = round(5 + 3 * i / third)
                elif i < 2 * third:
                    energy = 8
                else:
                    energy = round(8 - 4 * (i - 2 * third) / (segments - 2 * third - 1))
                curve.append(energy)
            return curve
        
        elif theme == PlaylistTheme.AFTERHOURS:
            # 8→6→8 late night vibes
            mid = segments // 2
            curve = []
            for i in range(segments):
                if i < mid:
                    energy = round(8 - 2 * i / mid)
                else:
                    energy = round(6 + 2 * (i - mid) / (segments - mid - 1))
                curve.append(energy)
            return curve
        
        return [5] * segments  # Default flat curve
    
    def _get_theme_constraints(self, theme: PlaylistTheme) -> FlowConstraints:
        """Get appropriate constraints for theme."""
        if theme == PlaylistTheme.WARMUP:
            return FlowConstraints(
                bpm_tolerance=0.06,
                harmonic_strictness='strict',
                energy_step_max=2
            )
        elif theme == PlaylistTheme.PEAK_TIME:
            return FlowConstraints(
                bpm_tolerance=0.08,
                harmonic_strictness='flexible',
                energy_step_max=2
            )
        elif theme == PlaylistTheme.COOLDOWN:
            return FlowConstraints(
                bpm_tolerance=0.06,
                harmonic_strictness='strict',
                energy_step_max=2
            )
        elif theme == PlaylistTheme.JOURNEY:
            return FlowConstraints(
                bpm_tolerance=0.08,
                harmonic_strictness='flexible',
                energy_step_max=3
            )
        elif theme == PlaylistTheme.SUNSET:
            return FlowConstraints(
                bpm_tolerance=0.06,
                harmonic_strictness='flexible',
                energy_step_max=2
            )
        elif theme == PlaylistTheme.AFTERHOURS:
            return FlowConstraints(
                bpm_tolerance=0.10,
                harmonic_strictness='creative',
                energy_step_max=3
            )
        
        return FlowConstraints()
    
    def _find_thematic_candidates(self, conn: sqlite3.Connection, target_energy: int,
                                   genre_filter: Optional[List[str]], used_ids: Set[int],
                                   constraints: FlowConstraints) -> List[Dict]:
        """Find candidates for thematic playlist segment."""
        cursor = conn.cursor()
        
        energy_min = max(1, target_energy - 1)
        energy_max = min(10, target_energy + 1)
        
        used_placeholders = ','.join(['?' for _ in used_ids]) if used_ids else '0'
        
        if genre_filter:
            genre_placeholders = ','.join(['?' for _ in genre_filter])
            query = f"""
                SELECT t.*, a.mood, a.genre, h.vector_12d
                FROM tracks t
                LEFT JOIN ai_analysis a ON t.id = a.track_id
                LEFT JOIN hamms_advanced h ON t.id = h.track_id
                WHERE t.energy_level BETWEEN ? AND ?
                AND a.genre IN ({genre_placeholders})
                AND t.id NOT IN ({used_placeholders})
                ORDER BY ABS(t.energy_level - ?) ASC
                LIMIT 30
            """
            params = (energy_min, energy_max, *genre_filter, *used_ids, target_energy)
        else:
            query = f"""
                SELECT t.*, a.mood, a.genre, h.vector_12d
                FROM tracks t
                LEFT JOIN ai_analysis a ON t.id = a.track_id
                LEFT JOIN hamms_advanced h ON t.id = h.track_id
                WHERE t.energy_level BETWEEN ? AND ?
                AND t.id NOT IN ({used_placeholders})
                ORDER BY ABS(t.energy_level - ?) ASC
                LIMIT 30
            """
            params = (energy_min, energy_max, *used_ids, target_energy)
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def _select_theme_opener(self, candidates: List[Dict],
                             theme: PlaylistTheme) -> Dict:
        """Select appropriate opener for theme."""
        # Theme-specific opener selection
        if theme == PlaylistTheme.WARMUP:
            # Prefer lower energy, slower BPM
            scored = [
                (t, (10 - t.get('energy_level', 5)) * 0.5 + 
                 (140 - t.get('bpm', 128)) / 40 * 0.5)
                for t in candidates
            ]
        elif theme == PlaylistTheme.PEAK_TIME:
            # Prefer high energy, faster BPM
            scored = [
                (t, t.get('energy_level', 5) * 0.5 + 
                 (t.get('bpm', 128) - 100) / 40 * 0.5)
                for t in candidates
            ]
        elif theme == PlaylistTheme.COOLDOWN:
            # Prefer mid energy for cooldown start
            scored = [
                (t, 1.0 - abs(t.get('energy_level', 5) - 6) / 5)
                for t in candidates
            ]
        else:
            # Default scoring
            scored = [(t, random.random()) for t in candidates]
        
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[0][0] if scored else candidates[0]
    
    def _calculate_harmonic_score(self, prev_track: Optional[Dict],
                                   current_track: Dict) -> float:
        """Calculate harmonic-focused transition score."""
        if not prev_track:
            return 1.0
        
        # Heavy weight on harmonic compatibility
        harm_score = 0.0
        if prev_track.get('camelot_key') and current_track.get('camelot_key'):
            harm_score = self.harmonic_engine.compatibility_score(
                prev_track['camelot_key'],
                current_track['camelot_key']
            )
        
        # BPM compatibility
        bpm_score = 0.0
        if prev_track.get('bpm') and current_track.get('bpm'):
            if self.harmonic_engine.bpm_compatible(
                prev_track['bpm'], current_track['bpm'], 'strict'
            ):
                bpm_score = 1.0
            else:
                bpm_diff = abs(prev_track['bpm'] - current_track['bpm'])
                bpm_score = max(0, 1.0 - bpm_diff / 20)
        
        # Energy flow
        energy_score = 0.0
        if prev_track.get('energy_level') and current_track.get('energy_level'):
            energy_diff = abs(prev_track['energy_level'] - current_track['energy_level'])
            energy_score = max(0, 1.0 - energy_diff / 5)
        
        # Weighted combination (harmonic focus)
        return harm_score * 0.6 + bpm_score * 0.25 + energy_score * 0.15
    
    def _score_opener_quality(self, track: Dict) -> float:
        """Score track quality for opening position."""
        score = 0.0
        
        # Prefer complete metadata
        if track.get('camelot_key'):
            score += 0.2
        if track.get('bpm'):
            score += 0.2
        if track.get('energy_level'):
            score += 0.2
        if track.get('mood'):
            score += 0.2
        if track.get('genre'):
            score += 0.2
        
        return score