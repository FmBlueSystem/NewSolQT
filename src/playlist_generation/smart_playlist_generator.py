"""
Smart Playlist Generator using AI and Audio Analysis
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import numpy as np
from datetime import datetime
import json
import random

logger = logging.getLogger(__name__)


class PlaylistMood(Enum):
    """Playlist mood categories"""
    ENERGETIC = "energetic"
    RELAXING = "relaxing"
    HAPPY = "happy"
    MELANCHOLIC = "melancholic"
    FOCUSED = "focused"
    PARTY = "party"
    ROMANTIC = "romantic"
    WORKOUT = "workout"
    SLEEP = "sleep"
    CUSTOM = "custom"


class PlaylistTransition(Enum):
    """Transition types between tracks"""
    SMOOTH = "smooth"      # Gradual BPM/energy changes
    DYNAMIC = "dynamic"    # Varied transitions
    HARMONIC = "harmonic"  # Key-compatible transitions
    ENERGY_BUILD = "build" # Increasing energy
    ENERGY_DROP = "drop"   # Decreasing energy


@dataclass
class PlaylistCriteria:
    """Criteria for playlist generation"""
    mood: PlaylistMood
    duration_minutes: int
    transition_type: PlaylistTransition
    bpm_range: Optional[Tuple[float, float]] = None
    key_preferences: Optional[List[str]] = None
    energy_range: Optional[Tuple[float, float]] = None
    include_artists: Optional[List[str]] = None
    exclude_artists: Optional[List[str]] = None
    genre_weights: Optional[Dict[str, float]] = None
    avoid_repeats_minutes: int = 30


@dataclass
class TrackTransition:
    """Information about transition between tracks"""
    from_track: Dict[str, Any]
    to_track: Dict[str, Any]
    compatibility_score: float
    transition_type: str
    crossfade_seconds: float
    eq_adjustment: Optional[Dict[str, float]] = None


class SmartPlaylistGenerator:
    """
    Intelligent playlist generation using audio features and AI
    """
    
    # Key compatibility matrix (Camelot Wheel)
    KEY_COMPATIBILITY = {
        '1A': ['12A', '1A', '2A', '1B'],  # A♭ minor
        '1B': ['12B', '1B', '2B', '1A'],  # B major
        '2A': ['1A', '2A', '3A', '2B'],   # E♭ minor
        '2B': ['1B', '2B', '3B', '2A'],   # F♯ major
        '3A': ['2A', '3A', '4A', '3B'],   # B♭ minor
        '3B': ['2B', '3B', '4B', '3A'],   # D♭ major
        '4A': ['3A', '4A', '5A', '4B'],   # F minor
        '4B': ['3B', '4B', '5B', '4A'],   # A♭ major
        '5A': ['4A', '5A', '6A', '5B'],   # C minor
        '5B': ['4B', '5B', '6B', '5A'],   # E♭ major
        '6A': ['5A', '6A', '7A', '6B'],   # G minor
        '6B': ['5B', '6B', '7B', '6A'],   # B♭ major
        '7A': ['6A', '7A', '8A', '7B'],   # D minor
        '7B': ['6B', '7B', '8B', '7A'],   # F major
        '8A': ['7A', '8A', '9A', '8B'],   # A minor
        '8B': ['7B', '8B', '9B', '8A'],   # C major
        '9A': ['8A', '9A', '10A', '9B'],  # E minor
        '9B': ['8B', '9B', '10B', '9A'],  # G major
        '10A': ['9A', '10A', '11A', '10B'], # B minor
        '10B': ['9B', '10B', '11B', '10A'], # D major
        '11A': ['10A', '11A', '12A', '11B'], # F♯ minor
        '11B': ['10B', '11B', '12B', '11A'], # A major
        '12A': ['11A', '12A', '1A', '12B'],  # D♭ minor
        '12B': ['11B', '12B', '1B', '12A'],  # E major
    }
    
    # Mood profiles
    MOOD_PROFILES = {
        PlaylistMood.ENERGETIC: {
            'bpm_range': (120, 150),
            'energy_range': (0.7, 1.0),
            'valence_range': (0.6, 1.0),
            'danceability_min': 0.7
        },
        PlaylistMood.RELAXING: {
            'bpm_range': (60, 100),
            'energy_range': (0.0, 0.4),
            'valence_range': (0.3, 0.7),
            'danceability_max': 0.5
        },
        PlaylistMood.HAPPY: {
            'bpm_range': (100, 140),
            'energy_range': (0.5, 0.9),
            'valence_range': (0.7, 1.0),
            'danceability_min': 0.6
        },
        PlaylistMood.MELANCHOLIC: {
            'bpm_range': (70, 110),
            'energy_range': (0.2, 0.6),
            'valence_range': (0.0, 0.4),
            'danceability_max': 0.6
        },
        PlaylistMood.FOCUSED: {
            'bpm_range': (90, 120),
            'energy_range': (0.3, 0.6),
            'valence_range': (0.4, 0.6),
            'tempo_stability_min': 0.8
        },
        PlaylistMood.PARTY: {
            'bpm_range': (120, 140),
            'energy_range': (0.8, 1.0),
            'valence_range': (0.7, 1.0),
            'danceability_min': 0.8
        },
        PlaylistMood.ROMANTIC: {
            'bpm_range': (60, 100),
            'energy_range': (0.2, 0.5),
            'valence_range': (0.5, 0.8),
            'harmonic_complexity_min': 0.6
        },
        PlaylistMood.WORKOUT: {
            'bpm_range': (130, 160),
            'energy_range': (0.8, 1.0),
            'valence_range': (0.5, 1.0),
            'tempo_stability_min': 0.9
        },
        PlaylistMood.SLEEP: {
            'bpm_range': (50, 80),
            'energy_range': (0.0, 0.2),
            'valence_range': (0.3, 0.6),
            'dynamic_range_max': 10
        }
    }
    
    def __init__(self, tracks_database: List[Dict[str, Any]]):
        """
        Initialize with tracks database
        
        Args:
            tracks_database: List of track dictionaries with audio features
        """
        self.tracks_database = tracks_database
        self.recent_tracks = []
        self.user_preferences = {}
        
    def generate_playlist(self, criteria: PlaylistCriteria, 
                         start_track: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Generate intelligent playlist based on criteria
        
        Args:
            criteria: Playlist generation criteria
            start_track: Optional starting track
            
        Returns:
            List of tracks in playlist order
        """
        playlist = []
        available_tracks = self._filter_initial_tracks(criteria)
        
        if not available_tracks:
            logger.warning("No tracks match the criteria")
            return []
        
        # Select starting track
        if start_track and start_track in available_tracks:
            current_track = start_track
        else:
            current_track = self._select_starting_track(available_tracks, criteria)
        
        playlist.append(current_track)
        available_tracks.remove(current_track)
        
        # Build playlist
        target_duration = criteria.duration_minutes * 60
        current_duration = current_track.get('duration', 180)
        
        while current_duration < target_duration and available_tracks:
            next_track = self._select_next_track(
                current_track, available_tracks, criteria, playlist
            )
            
            if not next_track:
                break
            
            playlist.append(next_track)
            available_tracks.remove(next_track)
            current_duration += next_track.get('duration', 180)
            current_track = next_track
        
        # Apply finishing touches
        playlist = self._optimize_playlist_flow(playlist, criteria)
        
        return playlist
    
    def _filter_initial_tracks(self, criteria: PlaylistCriteria) -> List[Dict[str, Any]]:
        """Filter tracks based on initial criteria"""
        filtered = []
        
        # Get mood profile
        mood_profile = self.MOOD_PROFILES.get(criteria.mood, {})
        
        for track in self.tracks_database:
            # Check BPM range
            if criteria.bpm_range:
                bpm = track.get('bpm', 0)
                if not (criteria.bpm_range[0] <= bpm <= criteria.bpm_range[1]):
                    continue
            elif mood_profile.get('bpm_range'):
                bpm = track.get('bpm', 0)
                bpm_range = mood_profile['bpm_range']
                if not (bpm_range[0] <= bpm <= bpm_range[1]):
                    continue
            
            # Check energy range
            if criteria.energy_range:
                energy = track.get('energy', 0)
                if not (criteria.energy_range[0] <= energy <= criteria.energy_range[1]):
                    continue
            elif mood_profile.get('energy_range'):
                energy = track.get('energy', 0)
                energy_range = mood_profile['energy_range']
                if not (energy_range[0] <= energy <= energy_range[1]):
                    continue
            
            # Check artist filters
            artist = track.get('artist', '')
            if criteria.include_artists and artist not in criteria.include_artists:
                continue
            if criteria.exclude_artists and artist in criteria.exclude_artists:
                continue
            
            # Check mood-specific criteria
            if mood_profile.get('valence_range'):
                valence = track.get('valence', 0.5)
                valence_range = mood_profile['valence_range']
                if not (valence_range[0] <= valence <= valence_range[1]):
                    continue
            
            if mood_profile.get('danceability_min'):
                if track.get('danceability', 0) < mood_profile['danceability_min']:
                    continue
            
            if mood_profile.get('danceability_max'):
                if track.get('danceability', 1) > mood_profile['danceability_max']:
                    continue
            
            filtered.append(track)
        
        return filtered
    
    def _select_starting_track(self, tracks: List[Dict[str, Any]], 
                              criteria: PlaylistCriteria) -> Dict[str, Any]:
        """Select optimal starting track"""
        # Score tracks for starting position
        scores = []
        
        for track in tracks:
            score = 0
            
            # Prefer popular tracks to start
            score += track.get('popularity', 0) / 100
            
            # Match mood energy
            if criteria.mood == PlaylistMood.ENERGETIC:
                score += track.get('energy', 0)
            elif criteria.mood == PlaylistMood.RELAXING:
                score += 1 - track.get('energy', 1)
            
            # Prefer tracks with stable tempo
            score += track.get('tempo_stability', 0.5)
            
            scores.append((track, score))
        
        # Select from top candidates with some randomness
        scores.sort(key=lambda x: x[1], reverse=True)
        top_candidates = scores[:min(5, len(scores))]
        
        return random.choice(top_candidates)[0]
    
    def _select_next_track(self, current_track: Dict[str, Any],
                          available_tracks: List[Dict[str, Any]],
                          criteria: PlaylistCriteria,
                          playlist: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Select next track based on transition criteria"""
        if not available_tracks:
            return None
        
        # Calculate compatibility scores
        scores = []
        
        for track in available_tracks:
            score = self._calculate_transition_score(
                current_track, track, criteria, playlist
            )
            scores.append((track, score))
        
        # Sort by score
        scores.sort(key=lambda x: x[1], reverse=True)
        
        # Select from top candidates with weighted randomness
        top_n = min(5, len(scores))
        weights = [score[1] for score in scores[:top_n]]
        
        if sum(weights) > 0:
            weights = [w / sum(weights) for w in weights]
            selected_idx = np.random.choice(top_n, p=weights)
            return scores[selected_idx][0]
        
        return scores[0][0] if scores else None
    
    def _calculate_transition_score(self, from_track: Dict[str, Any],
                                   to_track: Dict[str, Any],
                                   criteria: PlaylistCriteria,
                                   playlist: List[Dict[str, Any]]) -> float:
        """Calculate transition compatibility score"""
        score = 0
        
        # BPM compatibility
        bpm_diff = abs(from_track.get('bpm', 120) - to_track.get('bpm', 120))
        
        if criteria.transition_type == PlaylistTransition.SMOOTH:
            # Prefer small BPM changes
            score += max(0, 1 - bpm_diff / 20)
        elif criteria.transition_type == PlaylistTransition.DYNAMIC:
            # Allow varied BPM changes
            if 5 < bpm_diff < 30:
                score += 0.5
        
        # Key compatibility
        from_key = from_track.get('key', '1A')
        to_key = to_track.get('key', '1A')
        
        if criteria.transition_type == PlaylistTransition.HARMONIC:
            # Check Camelot wheel compatibility
            if to_key in self.KEY_COMPATIBILITY.get(from_key, []):
                score += 1.0
            else:
                score -= 0.5
        
        # Energy flow
        energy_diff = to_track.get('energy', 0.5) - from_track.get('energy', 0.5)
        
        if criteria.transition_type == PlaylistTransition.ENERGY_BUILD:
            # Prefer increasing energy
            if energy_diff > 0:
                score += energy_diff
        elif criteria.transition_type == PlaylistTransition.ENERGY_DROP:
            # Prefer decreasing energy
            if energy_diff < 0:
                score += abs(energy_diff)
        elif criteria.transition_type == PlaylistTransition.SMOOTH:
            # Prefer similar energy
            score += max(0, 1 - abs(energy_diff))
        
        # Avoid repetition
        artist_from = from_track.get('artist', '')
        artist_to = to_track.get('artist', '')
        
        # Penalize same artist in sequence
        if artist_from == artist_to:
            score -= 0.3
        
        # Check recent tracks in playlist
        recent_window = min(criteria.avoid_repeats_minutes // 3, len(playlist))
        recent_artists = [t.get('artist', '') for t in playlist[-recent_window:]]
        
        if artist_to in recent_artists:
            score -= 0.2
        
        # Genre continuity
        genre_from = from_track.get('genre', '')
        genre_to = to_track.get('genre', '')
        
        if genre_from == genre_to:
            score += 0.2
        
        # Mood consistency
        valence_diff = abs(to_track.get('valence', 0.5) - from_track.get('valence', 0.5))
        score += max(0, 0.3 - valence_diff)
        
        return max(0, score)
    
    def _optimize_playlist_flow(self, playlist: List[Dict[str, Any]],
                               criteria: PlaylistCriteria) -> List[Dict[str, Any]]:
        """Optimize playlist flow and transitions"""
        if len(playlist) < 3:
            return playlist
        
        # Smooth energy curve if needed
        if criteria.transition_type == PlaylistTransition.SMOOTH:
            # Apply moving average to energy levels
            for i in range(1, len(playlist) - 1):
                prev_energy = playlist[i-1].get('energy', 0.5)
                curr_energy = playlist[i].get('energy', 0.5)
                next_energy = playlist[i+1].get('energy', 0.5)
                
                # Check for energy spikes
                if abs(curr_energy - prev_energy) > 0.5 and abs(curr_energy - next_energy) > 0.5:
                    # Try to find better placement
                    better_position = self._find_better_position(playlist, i)
                    if better_position != i:
                        playlist.insert(better_position, playlist.pop(i))
        
        return playlist
    
    def _find_better_position(self, playlist: List[Dict[str, Any]], 
                             track_index: int) -> int:
        """Find better position for track in playlist"""
        track = playlist[track_index]
        best_position = track_index
        best_score = 0
        
        for i in range(len(playlist)):
            if i == track_index:
                continue
            
            # Calculate score for this position
            score = 0
            
            if i > 0:
                prev_track = playlist[i-1]
                energy_diff = abs(track.get('energy', 0.5) - prev_track.get('energy', 0.5))
                score -= energy_diff
            
            if i < len(playlist) - 1:
                next_track = playlist[i]
                energy_diff = abs(track.get('energy', 0.5) - next_track.get('energy', 0.5))
                score -= energy_diff
            
            if score > best_score:
                best_score = score
                best_position = i
        
        return best_position
    
    def calculate_transitions(self, playlist: List[Dict[str, Any]]) -> List[TrackTransition]:
        """Calculate optimal transitions between tracks"""
        transitions = []
        
        for i in range(len(playlist) - 1):
            from_track = playlist[i]
            to_track = playlist[i + 1]
            
            # Calculate crossfade duration
            bpm_diff = abs(from_track.get('bpm', 120) - to_track.get('bpm', 120))
            
            if bpm_diff < 5:
                crossfade = 8  # Long crossfade for similar BPMs
            elif bpm_diff < 15:
                crossfade = 4  # Medium crossfade
            else:
                crossfade = 2  # Quick transition for different BPMs
            
            # Calculate compatibility
            compatibility = self._calculate_transition_score(
                from_track, to_track, 
                PlaylistCriteria(PlaylistMood.CUSTOM, 0, PlaylistTransition.SMOOTH),
                playlist
            )
            
            # Determine transition type
            energy_diff = to_track.get('energy', 0.5) - from_track.get('energy', 0.5)
            
            if abs(energy_diff) < 0.2:
                transition_type = "smooth"
            elif energy_diff > 0:
                transition_type = "build"
            else:
                transition_type = "drop"
            
            # EQ adjustments for smooth transition
            eq_adjustment = None
            if abs(energy_diff) > 0.3:
                eq_adjustment = {
                    'low': -3 if energy_diff < 0 else 3,
                    'mid': 0,
                    'high': -2 if energy_diff < 0 else 2
                }
            
            transition = TrackTransition(
                from_track=from_track,
                to_track=to_track,
                compatibility_score=compatibility,
                transition_type=transition_type,
                crossfade_seconds=crossfade,
                eq_adjustment=eq_adjustment
            )
            
            transitions.append(transition)
        
        return transitions
    
    def save_playlist(self, playlist: List[Dict[str, Any]], 
                     name: str, output_path: str):
        """Save playlist to file"""
        playlist_data = {
            'name': name,
            'created': datetime.now().isoformat(),
            'track_count': len(playlist),
            'total_duration': sum(t.get('duration', 0) for t in playlist),
            'tracks': [
                {
                    'title': t.get('title', 'Unknown'),
                    'artist': t.get('artist', 'Unknown'),
                    'album': t.get('album', 'Unknown'),
                    'bpm': t.get('bpm', 0),
                    'key': t.get('key', ''),
                    'energy': t.get('energy', 0),
                    'file_path': t.get('file_path', '')
                }
                for t in playlist
            ],
            'transitions': [
                {
                    'from': f"{t.from_track.get('title')} - {t.from_track.get('artist')}",
                    'to': f"{t.to_track.get('title')} - {t.to_track.get('artist')}",
                    'compatibility': t.compatibility_score,
                    'type': t.transition_type,
                    'crossfade': t.crossfade_seconds
                }
                for t in self.calculate_transitions(playlist)
            ]
        }
        
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(playlist_data, f, indent=2, ensure_ascii=False)
            logger.info(f"Playlist saved to {output_path}")
        except OSError as e:
            logger.error(f"Failed to save playlist to {output_path}: {e}")
            raise
