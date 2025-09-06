"""
Contextual scoring engine for advanced playlist generation.

This module provides sophisticated scoring algorithms that consider context,
position, history, and learned preferences when evaluating track transitions.
"""

import math
from typing import Dict, List, Optional, Tuple, Any
from functools import lru_cache
from dataclasses import dataclass


@dataclass
class TransitionContext:
    """Context information for transition scoring."""
    position: float  # Position in playlist (0.0 to 1.0)
    energy_target: Optional[int] = None
    mood_target: Optional[str] = None
    genre_target: Optional[str] = None
    flow_type: Optional[str] = None
    theme: Optional[str] = None
    time_remaining: Optional[float] = None
    playlist_history: Optional[List[Dict]] = None
    user_preferences: Optional[Dict] = None


class ScoringEngine:
    """
    Advanced scoring engine for playlist generation.
    
    Evaluates track transitions considering multiple factors:
    - Position in set (opening/peak/closing)
    - Previously played tracks
    - Target energy curves
    - Learned user preferences
    - Time remaining in playlist
    - Flow-specific requirements
    """
    
    def __init__(self):
        """Initialize the scoring engine."""
        # Cache for expensive calculations
        self._score_cache = {}
        self._feature_cache = {}
        
        # Scoring weights (can be adjusted)
        self.weights = {
            'harmonic': 0.25,
            'bpm': 0.20,
            'energy': 0.20,
            'mood': 0.15,
            'genre': 0.10,
            'novelty': 0.05,
            'position': 0.05
        }
        
        # Flow-specific weight adjustments
        self.flow_weights = {
            'harmonic_journey': {
                'harmonic': 0.40,
                'bpm': 0.25,
                'energy': 0.15,
                'mood': 0.10,
                'genre': 0.05,
                'novelty': 0.03,
                'position': 0.02
            },
            'energy_progression': {
                'harmonic': 0.15,
                'bpm': 0.20,
                'energy': 0.35,
                'mood': 0.15,
                'genre': 0.10,
                'novelty': 0.03,
                'position': 0.02
            },
            'mood_based': {
                'harmonic': 0.15,
                'bpm': 0.15,
                'energy': 0.15,
                'mood': 0.30,
                'genre': 0.20,
                'novelty': 0.03,
                'position': 0.02
            },
            'hybrid_intelligent': {
                'harmonic': 0.20,
                'bpm': 0.18,
                'energy': 0.18,
                'mood': 0.18,
                'genre': 0.15,
                'novelty': 0.06,
                'position': 0.05
            },
            'creative_mix': {
                'harmonic': 0.10,
                'bpm': 0.15,
                'energy': 0.20,
                'mood': 0.10,
                'genre': 0.10,
                'novelty': 0.25,
                'position': 0.10
            }
        }
    
    def calculate_transition_quality(self,
                                      from_track: Optional[Dict],
                                      to_track: Dict,
                                      context: Optional[Dict] = None) -> float:
        """
        Calculate context-aware transition quality score.
        
        Args:
            from_track: Previous track (None for opener)
            to_track: Next track to transition to
            context: Context dictionary with position, flow_type, etc.
            
        Returns:
            Score from 0.0 to 1.0 representing transition quality
        """
        if not from_track:
            return self._score_opener(to_track, context)
        
        # Parse context
        ctx = self._parse_context(context)
        
        # Get appropriate weights for flow type
        weights = self._get_flow_weights(ctx.flow_type)
        
        # Calculate individual component scores
        scores = {
            'harmonic': self._score_harmonic_compatibility(from_track, to_track),
            'bpm': self._score_bpm_compatibility(from_track, to_track, ctx),
            'energy': self._score_energy_flow(from_track, to_track, ctx),
            'mood': self._score_mood_consistency(from_track, to_track, ctx),
            'genre': self._score_genre_compatibility(from_track, to_track, ctx),
            'novelty': self._score_novelty(to_track, ctx),
            'position': self._score_position_appropriateness(to_track, ctx)
        }
        
        # Apply flow-specific adjustments
        scores = self._apply_flow_adjustments(scores, ctx)
        
        # Calculate weighted sum
        total_score = sum(scores[key] * weights[key] for key in scores)
        
        # Apply context modifiers
        total_score = self._apply_context_modifiers(total_score, from_track, to_track, ctx)
        
        # Ensure score is in valid range
        return max(0.0, min(1.0, total_score))
    
    def calculate_batch_scores(self,
                                from_track: Dict,
                                candidates: List[Dict],
                                context: Optional[Dict] = None) -> List[Tuple[Dict, float]]:
        """
        Calculate scores for multiple candidate tracks efficiently.
        
        Args:
            from_track: Current track
            candidates: List of candidate tracks
            context: Transition context
            
        Returns:
            List of (track, score) tuples sorted by score
        """
        scored = []
        
        for candidate in candidates:
            score = self.calculate_transition_quality(from_track, candidate, context)
            scored.append((candidate, score))
        
        # Sort by score descending
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return scored
    
    def _parse_context(self, context: Optional[Dict]) -> TransitionContext:
        """Parse context dictionary into TransitionContext object."""
        if not context:
            return TransitionContext(position=0.5)
        
        return TransitionContext(
            position=context.get('position', 0.5),
            energy_target=context.get('energy_target'),
            mood_target=context.get('mood_target'),
            genre_target=context.get('genre_target'),
            flow_type=context.get('flow_type'),
            theme=context.get('theme'),
            time_remaining=context.get('time_remaining'),
            playlist_history=context.get('playlist_history'),
            user_preferences=context.get('user_preferences')
        )
    
    def _get_flow_weights(self, flow_type: Optional[str]) -> Dict[str, float]:
        """Get scoring weights for specific flow type."""
        if flow_type and flow_type in self.flow_weights:
            return self.flow_weights[flow_type]
        return self.weights
    
    def _score_opener(self, track: Dict, context: Optional[Dict]) -> float:
        """Score track as playlist opener."""
        score = 0.0
        
        # Prefer mid-energy for openers (4-6)
        energy = track.get('energy_level', 5)
        if 4 <= energy <= 6:
            score += 0.3
        elif 3 <= energy <= 7:
            score += 0.2
        else:
            score += 0.1
        
        # Prefer moderate BPM (120-130)
        bpm = track.get('bpm', 128)
        if 120 <= bpm <= 130:
            score += 0.3
        elif 115 <= bpm <= 135:
            score += 0.2
        else:
            score += 0.1
        
        # Bonus for complete metadata
        if track.get('camelot_key'):
            score += 0.1
        if track.get('mood'):
            score += 0.1
        if track.get('genre'):
            score += 0.1
        
        # Check context requirements
        if context:
            ctx = self._parse_context(context)
            
            # Match energy target if specified
            if ctx.energy_target:
                energy_diff = abs(energy - ctx.energy_target)
                score += max(0, 0.1 - energy_diff * 0.02)
            
            # Match mood target if specified
            if ctx.mood_target and track.get('mood'):
                if track['mood'].lower() == ctx.mood_target.lower():
                    score += 0.2
        
        return min(1.0, score)
    
    def _score_harmonic_compatibility(self, from_track: Dict, to_track: Dict) -> float:
        """Score harmonic compatibility between tracks."""
        key1 = from_track.get('camelot_key')
        key2 = to_track.get('camelot_key')
        
        if not key1 or not key2:
            return 0.5  # Neutral score if keys missing
        
        # Calculate Camelot distance
        distance = self._calculate_camelot_distance(key1, key2)
        
        if distance == 0:
            return 1.0  # Same key
        elif distance == 1:
            return 0.9  # Adjacent on wheel
        elif distance == 2:
            return 0.8  # Two steps away
        elif distance == 3:
            return 0.6  # Three steps
        elif distance == 4:
            return 0.4  # Four steps
        elif distance == 5:
            return 0.2  # Five steps
        else:
            return 0.1  # Opposite side of wheel
    
    def _score_bpm_compatibility(self, from_track: Dict, to_track: Dict,
                                  ctx: TransitionContext) -> float:
        """Score BPM compatibility with context awareness."""
        bpm1 = from_track.get('bpm')
        bpm2 = to_track.get('bpm')
        
        if not bpm1 or not bpm2:
            return 0.5  # Neutral score if BPM missing
        
        # Calculate percentage difference
        diff_percent = abs(bpm1 - bpm2) / bpm1 * 100
        
        # Base scoring
        if diff_percent <= 3:
            base_score = 1.0
        elif diff_percent <= 6:
            base_score = 0.9
        elif diff_percent <= 10:
            base_score = 0.7
        elif diff_percent <= 15:
            base_score = 0.5
        else:
            base_score = 0.3
        
        # Check for half-time/double-time compatibility
        half_ratio = bpm2 / (bpm1 / 2)
        double_ratio = bpm2 / (bpm1 * 2)
        
        if 0.97 <= half_ratio <= 1.03:
            base_score = max(base_score, 0.8)  # Half-time compatible
        elif 0.97 <= double_ratio <= 1.03:
            base_score = max(base_score, 0.8)  # Double-time compatible
        
        # Adjust for position in set
        if ctx.position < 0.3:
            # Early in set, prefer stable BPM
            if diff_percent <= 3:
                base_score *= 1.1
        elif ctx.position > 0.7:
            # Late in set, allow more variation
            base_score *= 1.05
        
        # Adjust for flow type
        if ctx.flow_type == 'creative_mix':
            # More lenient for creative flows
            base_score = min(1.0, base_score * 1.2)
        elif ctx.flow_type == 'harmonic_journey':
            # Stricter for harmonic flows
            if diff_percent > 6:
                base_score *= 0.8
        
        return min(1.0, base_score)
    
    def _score_energy_flow(self, from_track: Dict, to_track: Dict,
                            ctx: TransitionContext) -> float:
        """Score energy progression with context."""
        energy1 = from_track.get('energy_level', 5)
        energy2 = to_track.get('energy_level', 5)
        
        energy_diff = energy2 - energy1
        
        # Base scoring on energy difference
        if abs(energy_diff) == 0:
            base_score = 0.9  # Same energy
        elif abs(energy_diff) == 1:
            base_score = 0.85  # Small step
        elif abs(energy_diff) == 2:
            base_score = 0.7  # Medium step
        elif abs(energy_diff) == 3:
            base_score = 0.5  # Large step
        else:
            base_score = 0.3  # Very large jump
        
        # Adjust for target energy
        if ctx.energy_target is not None:
            target_diff = abs(energy2 - ctx.energy_target)
            if target_diff == 0:
                base_score *= 1.3
            elif target_diff == 1:
                base_score *= 1.1
            elif target_diff >= 3:
                base_score *= 0.7
        
        # Adjust for flow type
        if ctx.flow_type == 'energy_progression':
            # Reward ascending energy
            if energy_diff > 0:
                base_score *= 1.2
            elif energy_diff < 0:
                base_score *= 0.6  # Penalize energy drops
        elif ctx.flow_type == 'cooldown':
            # Reward descending energy
            if energy_diff < 0:
                base_score *= 1.2
            elif energy_diff > 0:
                base_score *= 0.6  # Penalize energy increases
        
        # Position-based adjustments
        if ctx.position < 0.2:
            # Early: prefer stable or slight increase
            if 0 <= energy_diff <= 1:
                base_score *= 1.1
        elif ctx.position > 0.8:
            # Late: prefer stable or slight decrease
            if -1 <= energy_diff <= 0:
                base_score *= 1.1
        elif 0.4 <= ctx.position <= 0.6:
            # Peak time: maintain high energy
            if energy2 >= 7:
                base_score *= 1.15
        
        return min(1.0, base_score)
    
    def _score_mood_consistency(self, from_track: Dict, to_track: Dict,
                                 ctx: TransitionContext) -> float:
        """Score mood compatibility and consistency."""
        mood1 = from_track.get('mood', '').lower()
        mood2 = to_track.get('mood', '').lower()
        
        if not mood1 or not mood2:
            return 0.5  # Neutral if mood missing
        
        # Direct match
        if mood1 == mood2:
            base_score = 1.0
        else:
            # Check mood compatibility groups
            base_score = self._get_mood_compatibility(mood1, mood2)
        
        # Adjust for target mood
        if ctx.mood_target:
            if mood2.lower() == ctx.mood_target.lower():
                base_score = min(1.0, base_score * 1.3)
            else:
                # Check if compatible with target
                compat = self._get_mood_compatibility(mood2, ctx.mood_target)
                base_score *= (0.7 + compat * 0.3)
        
        # Flow-specific adjustments
        if ctx.flow_type == 'mood_based':
            # Strict mood consistency
            if mood1 != mood2:
                base_score *= 0.6
        elif ctx.flow_type == 'creative_mix':
            # Allow mood variation
            base_score = min(1.0, base_score * 1.1)
        
        return base_score
    
    def _score_genre_compatibility(self, from_track: Dict, to_track: Dict,
                                    ctx: TransitionContext) -> float:
        """Score genre compatibility."""
        genre1 = from_track.get('genre', '').lower()
        genre2 = to_track.get('genre', '').lower()
        
        if not genre1 or not genre2:
            return 0.5  # Neutral if genre missing
        
        # Direct match
        if genre1 == genre2:
            base_score = 1.0
        else:
            # Check genre compatibility
            base_score = self._get_genre_compatibility(genre1, genre2)
        
        # Adjust for target genre
        if ctx.genre_target:
            if genre2.lower() == ctx.genre_target.lower():
                base_score = min(1.0, base_score * 1.3)
        
        # Flow-specific adjustments
        if ctx.flow_type == 'creative_mix':
            # Genre mixing encouraged
            if genre1 != genre2:
                base_score = min(1.0, base_score * 1.2)
        
        return base_score
    
    def _score_novelty(self, track: Dict, ctx: TransitionContext) -> float:
        """Score track novelty to avoid repetition."""
        base_score = 0.8  # Default novelty score
        
        if not ctx.playlist_history:
            return base_score
        
        # Check artist repetition
        artist = track.get('artist', '').lower()
        if artist:
            artist_count = sum(1 for t in ctx.playlist_history 
                               if t.get('artist', '').lower() == artist)
            if artist_count > 0:
                base_score *= (0.5 ** artist_count)  # Exponential penalty
        
        # Check genre diversity
        genre = track.get('genre', '').lower()
        if genre and len(ctx.playlist_history) > 3:
            recent_genres = [t.get('genre', '').lower() 
                             for t in ctx.playlist_history[-3:]]
            if genre in recent_genres:
                base_score *= 0.8
        
        # Check energy diversity
        energy = track.get('energy_level')
        if energy and len(ctx.playlist_history) > 2:
            recent_energies = [t.get('energy_level') 
                               for t in ctx.playlist_history[-2:]]
            if all(e == energy for e in recent_energies if e):
                base_score *= 0.9  # Slight penalty for energy monotony
        
        # Flow-specific adjustments
        if ctx.flow_type == 'creative_mix':
            # Novelty is important for creative flows
            base_score = min(1.0, base_score * 1.2)
        
        return base_score
    
    def _score_position_appropriateness(self, track: Dict, ctx: TransitionContext) -> float:
        """Score track appropriateness for playlist position."""
        energy = track.get('energy_level', 5)
        bpm = track.get('bpm', 128)
        
        # Position-based scoring
        if ctx.position < 0.2:
            # Opening phase
            if 4 <= energy <= 6 and 120 <= bpm <= 130:
                return 1.0
            elif 3 <= energy <= 7 and 115 <= bpm <= 135:
                return 0.8
            else:
                return 0.6
        
        elif 0.2 <= ctx.position < 0.4:
            # Build-up phase
            if 5 <= energy <= 7 and 125 <= bpm <= 135:
                return 1.0
            else:
                return 0.7
        
        elif 0.4 <= ctx.position < 0.7:
            # Peak phase
            if energy >= 7 and bpm >= 128:
                return 1.0
            elif energy >= 6:
                return 0.8
            else:
                return 0.6
        
        elif 0.7 <= ctx.position < 0.9:
            # Cool-down phase
            if 4 <= energy <= 7 and 120 <= bpm <= 132:
                return 1.0
            else:
                return 0.7
        
        else:
            # Closing phase
            if 3 <= energy <= 5 and 118 <= bpm <= 128:
                return 1.0
            elif energy <= 6:
                return 0.8
            else:
                return 0.6
    
    def _apply_flow_adjustments(self, scores: Dict[str, float],
                                 ctx: TransitionContext) -> Dict[str, float]:
        """Apply flow-specific score adjustments."""
        adjusted = scores.copy()
        
        if ctx.flow_type == 'harmonic_journey':
            # Boost harmonic score importance
            adjusted['harmonic'] = min(1.0, adjusted['harmonic'] * 1.2)
            
        elif ctx.flow_type == 'energy_progression':
            # Boost energy score importance
            adjusted['energy'] = min(1.0, adjusted['energy'] * 1.2)
            
        elif ctx.flow_type == 'mood_based':
            # Boost mood and genre scores
            adjusted['mood'] = min(1.0, adjusted['mood'] * 1.15)
            adjusted['genre'] = min(1.0, adjusted['genre'] * 1.1)
            
        elif ctx.flow_type == 'creative_mix':
            # Boost novelty and reduce compatibility requirements
            adjusted['novelty'] = min(1.0, adjusted['novelty'] * 1.3)
            adjusted['harmonic'] = adjusted['harmonic'] * 0.8
            
        elif ctx.flow_type == 'hybrid_intelligent':
            # Balanced adjustments based on preferences
            if ctx.user_preferences:
                # Adjust based on learned preferences
                if ctx.user_preferences.get('prefers_harmonic_mixing'):
                    adjusted['harmonic'] *= 1.15
                if ctx.user_preferences.get('prefers_energy_consistency'):
                    adjusted['energy'] *= 1.1
        
        return adjusted
    
    def _apply_context_modifiers(self, base_score: float, from_track: Dict,
                                  to_track: Dict, ctx: TransitionContext) -> float:
        """Apply final context-based modifiers to score."""
        modified_score = base_score
        
        # Time remaining modifier
        if ctx.time_remaining is not None:
            track_duration = to_track.get('duration', 240)
            if track_duration > ctx.time_remaining * 1.2:
                # Track too long for remaining time
                modified_score *= 0.7
            elif track_duration > ctx.time_remaining:
                # Track slightly too long
                modified_score *= 0.9
        
        # Theme-specific modifiers
        if ctx.theme:
            if ctx.theme == 'warmup' and to_track.get('energy_level', 5) > 7:
                modified_score *= 0.7  # Too energetic for warmup
            elif ctx.theme == 'peak_time' and to_track.get('energy_level', 5) < 6:
                modified_score *= 0.7  # Too low energy for peak
            elif ctx.theme == 'cooldown' and to_track.get('energy_level', 5) > 6:
                modified_score *= 0.8  # Too energetic for cooldown
        
        # User preference boost
        if ctx.user_preferences:
            # Check if track matches preferences
            pref_boost = self._calculate_preference_match(to_track, ctx.user_preferences)
            modified_score *= (1.0 + pref_boost * 0.2)
        
        # Ensure valid range
        return max(0.0, min(1.0, modified_score))
    
    def _calculate_camelot_distance(self, key1: str, key2: str) -> int:
        """Calculate distance between two Camelot keys."""
        # Parse keys
        try:
            num1 = int(key1[:-1])
            letter1 = key1[-1]
            num2 = int(key2[:-1])
            letter2 = key2[-1]
        except (ValueError, IndexError):
            return 6  # Max distance for invalid keys
        
        # Calculate numerical distance on wheel
        num_dist = abs(num1 - num2)
        if num_dist > 6:
            num_dist = 12 - num_dist
        
        # Add penalty for different letters (major/minor)
        if letter1 != letter2:
            # Relative keys (same number, different letter) are close
            if num_dist == 0:
                return 1
            else:
                num_dist += 1
        
        return num_dist
    
    def _get_mood_compatibility(self, mood1: str, mood2: str) -> float:
        """Get compatibility score between two moods."""
        mood_groups = {
            'energetic': ['driving', 'euphoric', 'uplifting', 'energetic', 'powerful'],
            'dark': ['dark', 'mysterious', 'deep', 'underground', 'intense'],
            'chill': ['relaxed', 'ambient', 'downtempo', 'chill', 'smooth'],
            'emotional': ['emotional', 'melancholic', 'nostalgic', 'dreamy'],
            'groove': ['groovy', 'funky', 'rhythmic', 'bouncy'],
            'aggressive': ['aggressive', 'hard', 'industrial', 'raw']
        }
        
        mood1_lower = mood1.lower()
        mood2_lower = mood2.lower()
        
        # Same mood
        if mood1_lower == mood2_lower:
            return 1.0
        
        # Check if in same group
        for group, moods in mood_groups.items():
            if mood1_lower in moods and mood2_lower in moods:
                return 0.8
        
        # Check related groups
        related_groups = {
            'energetic': ['groove', 'aggressive'],
            'dark': ['aggressive', 'emotional'],
            'chill': ['emotional'],
            'emotional': ['dark', 'chill'],
            'groove': ['energetic'],
            'aggressive': ['energetic', 'dark']
        }
        
        mood1_groups = [g for g, moods in mood_groups.items() if mood1_lower in moods]
        mood2_groups = [g for g, moods in mood_groups.items() if mood2_lower in moods]
        
        for g1 in mood1_groups:
            for g2 in mood2_groups:
                if g2 in related_groups.get(g1, []):
                    return 0.5
        
        # No direct relationship
        return 0.3
    
    def _get_genre_compatibility(self, genre1: str, genre2: str) -> float:
        """Get compatibility score between two genres."""
        genre_groups = {
            'house': ['house', 'tech house', 'deep house', 'progressive house', 
                      'future house', 'electro house'],
            'techno': ['techno', 'minimal techno', 'detroit techno', 'acid techno',
                       'industrial techno', 'melodic techno'],
            'trance': ['trance', 'progressive trance', 'uplifting trance', 'psytrance',
                       'vocal trance', 'tech trance'],
            'dnb': ['drum and bass', 'liquid dnb', 'neurofunk', 'jump up'],
            'dubstep': ['dubstep', 'brostep', 'future garage', 'riddim'],
            'experimental': ['experimental', 'idm', 'glitch', 'ambient']
        }
        
        genre1_lower = genre1.lower()
        genre2_lower = genre2.lower()
        
        # Same genre
        if genre1_lower == genre2_lower:
            return 1.0
        
        # Check if in same group
        for group, genres in genre_groups.items():
            if any(g in genre1_lower for g in genres) and any(g in genre2_lower for g in genres):
                return 0.85
        
        # Check related genres
        if ('house' in genre1_lower and 'techno' in genre2_lower) or \
           ('techno' in genre1_lower and 'house' in genre2_lower):
            return 0.7
        
        if ('trance' in genre1_lower and 'progressive' in genre2_lower) or \
           ('progressive' in genre1_lower and 'trance' in genre2_lower):
            return 0.6
        
        # Different genres
        return 0.4
    
    def _calculate_preference_match(self, track: Dict, preferences: Dict) -> float:
        """Calculate how well a track matches user preferences."""
        match_score = 0.0
        
        # Genre preference
        if track.get('genre'):
            if track['genre'] in preferences.get('favorite_genres', []):
                match_score += 0.4
            elif track['genre'] in preferences.get('liked_genres', []):
                match_score += 0.2
        
        # Mood preference
        if track.get('mood'):
            if track['mood'] in preferences.get('favorite_moods', []):
                match_score += 0.3
            elif track['mood'] in preferences.get('liked_moods', []):
                match_score += 0.15
        
        # Artist preference
        if track.get('artist'):
            if track['artist'] in preferences.get('favorite_artists', []):
                match_score += 0.3
            elif track['artist'] in preferences.get('liked_artists', []):
                match_score += 0.15
        
        # BPM preference
        if track.get('bpm') and 'preferred_bpm_range' in preferences:
            bpm_min, bpm_max = preferences['preferred_bpm_range']
            if bpm_min <= track['bpm'] <= bpm_max:
                match_score += 0.1
        
        # Energy preference
        if track.get('energy_level') and 'preferred_energy_range' in preferences:
            energy_min, energy_max = preferences['preferred_energy_range']
            if energy_min <= track['energy_level'] <= energy_max:
                match_score += 0.1
        
        return min(1.0, match_score)
    
    def explain_score(self, from_track: Dict, to_track: Dict,
                       context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Explain the scoring breakdown for debugging and transparency.
        
        Args:
            from_track: Previous track
            to_track: Next track
            context: Transition context
            
        Returns:
            Dictionary with score breakdown and explanation
        """
        ctx = self._parse_context(context)
        weights = self._get_flow_weights(ctx.flow_type)
        
        # Calculate individual scores
        scores = {
            'harmonic': self._score_harmonic_compatibility(from_track, to_track),
            'bpm': self._score_bpm_compatibility(from_track, to_track, ctx),
            'energy': self._score_energy_flow(from_track, to_track, ctx),
            'mood': self._score_mood_consistency(from_track, to_track, ctx),
            'genre': self._score_genre_compatibility(from_track, to_track, ctx),
            'novelty': self._score_novelty(to_track, ctx),
            'position': self._score_position_appropriateness(to_track, ctx)
        }
        
        # Apply adjustments
        adjusted_scores = self._apply_flow_adjustments(scores, ctx)
        
        # Calculate weighted contributions
        contributions = {
            key: adjusted_scores[key] * weights[key]
            for key in adjusted_scores
        }
        
        total_score = sum(contributions.values())
        final_score = self._apply_context_modifiers(total_score, from_track, to_track, ctx)
        
        # Generate explanation
        explanation = {
            'final_score': final_score,
            'base_score': total_score,
            'component_scores': scores,
            'adjusted_scores': adjusted_scores,
            'weights': weights,
            'contributions': contributions,
            'flow_type': ctx.flow_type,
            'position': ctx.position,
            'modifiers_applied': abs(final_score - total_score) > 0.01,
            'top_factors': sorted(contributions.items(), key=lambda x: x[1], reverse=True)[:3]
        }
        
        return explanation