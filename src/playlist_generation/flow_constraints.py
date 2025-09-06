"""
Flow constraints and theme definitions for advanced playlist generation.

This module defines constraints, themes, and configuration parameters
for controlling playlist generation behavior.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Dict, Any


class PlaylistTheme(Enum):
    """Predefined playlist themes with energy curves."""
    WARMUP = "warmup"           # 2→6 energy curve
    PEAK_TIME = "peak_time"     # 7→10 energy maintained
    COOLDOWN = "cooldown"       # 6→2 energy descent
    JOURNEY = "journey"         # 3→10→3 full arc
    SUNSET = "sunset"           # 5→8→4 smooth wave
    AFTERHOURS = "afterhours"   # 8→6→8 late night vibes
    CUSTOM = "custom"           # User-defined curve


class HarmonicStrictness(Enum):
    """Levels of harmonic compatibility strictness."""
    STRICT = "strict"           # ±1 on Camelot wheel only
    FLEXIBLE = "flexible"       # ±2 on Camelot wheel
    CREATIVE = "creative"       # Up to ±5, allows dramatic jumps
    EXPERIMENTAL = "experimental"  # No restrictions


class TransitionType(Enum):
    """Types of track transitions."""
    STANDARD = "standard"       # Normal beatmatch transition
    HARMONIC_JUMP = "harmonic_jump"  # Large key change
    TEMPO_SHIFT = "tempo_shift"      # Half-time or double-time
    GENRE_SWITCH = "genre_switch"    # Cross-genre transition
    ENERGY_JUMP = "energy_jump"      # Large energy change
    CREATIVE = "creative"             # Experimental transition


@dataclass
class FlowConstraints:
    """
    Constraints for playlist generation flows.
    
    These constraints control how tracks are selected and ordered
    in the playlist generation process.
    """
    
    # BPM constraints
    bpm_tolerance: float = 0.06           # ±6% default BPM tolerance
    bpm_min: Optional[float] = None       # Minimum BPM allowed
    bpm_max: Optional[float] = None       # Maximum BPM allowed
    allow_half_double_time: bool = False  # Allow half/double time mixing
    
    # Harmonic constraints
    harmonic_strictness: str = 'flexible'  # Camelot wheel strictness
    max_key_distance: int = 2              # Maximum Camelot distance
    require_harmonic_compatibility: bool = True  # Enforce harmonic rules
    
    # Energy constraints
    energy_step_max: int = 2              # Maximum energy level jump
    energy_min: Optional[int] = None      # Minimum energy level (1-10)
    energy_max: Optional[int] = None      # Maximum energy level (1-10)
    energy_direction: Optional[str] = None  # 'ascending', 'descending', 'maintain'
    
    # Genre and mood constraints
    genre_consistency: bool = True        # Maintain genre consistency
    mood_consistency: bool = True         # Maintain mood consistency
    allowed_genres: Optional[List[str]] = None    # Whitelist of genres
    blocked_genres: Optional[List[str]] = None    # Blacklist of genres
    allowed_moods: Optional[List[str]] = None     # Whitelist of moods
    blocked_moods: Optional[List[str]] = None     # Blacklist of moods
    
    # Track selection constraints
    allow_repeats: bool = False          # Allow artist repeats
    min_track_duration: int = 180        # Minimum track duration (seconds)
    max_track_duration: int = 480        # Maximum track duration (seconds)
    prefer_analyzed: bool = True         # Prefer tracks with full analysis
    require_camelot_key: bool = False    # Require Camelot key data
    require_ai_metadata: bool = False    # Require AI-enriched metadata
    
    # Playlist structure constraints
    max_tracks: int = 100                # Maximum number of tracks
    min_tracks: int = 5                  # Minimum number of tracks
    target_duration: Optional[float] = None  # Target duration in minutes
    duration_tolerance: float = 0.1      # ±10% duration tolerance
    
    # Advanced constraints
    diversity_weight: float = 0.5        # Weight for track diversity (0-1)
    novelty_weight: float = 0.5          # Weight for novelty (0-1)
    user_preference_weight: float = 0.7  # Weight for user preferences (0-1)
    
    # Creative mode settings
    creativity_level: float = 0.0        # 0-1, higher = more experimental
    allow_dramatic_transitions: bool = False  # Allow dramatic changes
    suggest_transition_effects: bool = False  # Suggest DJ effects
    
    # Performance constraints
    max_candidates_per_position: int = 50    # Max tracks to evaluate
    use_caching: bool = True                 # Use score caching
    parallel_scoring: bool = False           # Use parallel processing
    
    def validate(self) -> List[str]:
        """
        Validate constraint values and return list of issues.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        # Validate BPM tolerance
        if not 0 <= self.bpm_tolerance <= 1:
            errors.append(f"BPM tolerance must be between 0 and 1, got {self.bpm_tolerance}")
        
        # Validate BPM range
        if self.bpm_min and self.bpm_max:
            if self.bpm_min >= self.bpm_max:
                errors.append(f"BPM min ({self.bpm_min}) must be less than max ({self.bpm_max})")
        
        # Validate harmonic strictness
        valid_strictness = ['strict', 'flexible', 'creative', 'experimental']
        if self.harmonic_strictness not in valid_strictness:
            errors.append(f"Invalid harmonic strictness: {self.harmonic_strictness}")
        
        # Validate energy levels
        if self.energy_min is not None:
            if not 1 <= self.energy_min <= 10:
                errors.append(f"Energy min must be 1-10, got {self.energy_min}")
        
        if self.energy_max is not None:
            if not 1 <= self.energy_max <= 10:
                errors.append(f"Energy max must be 1-10, got {self.energy_max}")
        
        if self.energy_min and self.energy_max:
            if self.energy_min > self.energy_max:
                errors.append(f"Energy min ({self.energy_min}) must be <= max ({self.energy_max})")
        
        # Validate energy step
        if not 0 <= self.energy_step_max <= 9:
            errors.append(f"Energy step max must be 0-9, got {self.energy_step_max}")
        
        # Validate durations
        if self.min_track_duration >= self.max_track_duration:
            errors.append("Min track duration must be less than max")
        
        # Validate track counts
        if self.min_tracks >= self.max_tracks:
            errors.append("Min tracks must be less than max tracks")
        
        # Validate weights
        for weight_name in ['diversity_weight', 'novelty_weight', 
                             'user_preference_weight', 'creativity_level']:
            weight_value = getattr(self, weight_name)
            if not 0 <= weight_value <= 1:
                errors.append(f"{weight_name} must be between 0 and 1, got {weight_value}")
        
        return errors
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert constraints to dictionary."""
        return {
            'bpm_tolerance': self.bpm_tolerance,
            'bpm_min': self.bpm_min,
            'bpm_max': self.bpm_max,
            'allow_half_double_time': self.allow_half_double_time,
            'harmonic_strictness': self.harmonic_strictness,
            'max_key_distance': self.max_key_distance,
            'require_harmonic_compatibility': self.require_harmonic_compatibility,
            'energy_step_max': self.energy_step_max,
            'energy_min': self.energy_min,
            'energy_max': self.energy_max,
            'energy_direction': self.energy_direction,
            'genre_consistency': self.genre_consistency,
            'mood_consistency': self.mood_consistency,
            'allowed_genres': self.allowed_genres,
            'blocked_genres': self.blocked_genres,
            'allowed_moods': self.allowed_moods,
            'blocked_moods': self.blocked_moods,
            'allow_repeats': self.allow_repeats,
            'min_track_duration': self.min_track_duration,
            'max_track_duration': self.max_track_duration,
            'prefer_analyzed': self.prefer_analyzed,
            'require_camelot_key': self.require_camelot_key,
            'require_ai_metadata': self.require_ai_metadata,
            'max_tracks': self.max_tracks,
            'min_tracks': self.min_tracks,
            'target_duration': self.target_duration,
            'duration_tolerance': self.duration_tolerance,
            'diversity_weight': self.diversity_weight,
            'novelty_weight': self.novelty_weight,
            'user_preference_weight': self.user_preference_weight,
            'creativity_level': self.creativity_level,
            'allow_dramatic_transitions': self.allow_dramatic_transitions,
            'suggest_transition_effects': self.suggest_transition_effects,
            'max_candidates_per_position': self.max_candidates_per_position,
            'use_caching': self.use_caching,
            'parallel_scoring': self.parallel_scoring
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FlowConstraints':
        """Create FlowConstraints from dictionary."""
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
    
    @classmethod
    def for_flow_type(cls, flow_type: str) -> 'FlowConstraints':
        """
        Get recommended constraints for a specific flow type.
        
        Args:
            flow_type: Type of playlist flow
            
        Returns:
            FlowConstraints configured for the flow type
        """
        if flow_type == 'harmonic_journey':
            return cls(
                bpm_tolerance=0.06,
                harmonic_strictness='strict',
                energy_step_max=2,
                require_camelot_key=True,
                genre_consistency=True,
                mood_consistency=True
            )
        
        elif flow_type == 'energy_progression':
            return cls(
                bpm_tolerance=0.10,
                harmonic_strictness='flexible',
                energy_step_max=2,
                energy_direction='ascending',
                genre_consistency=False,
                mood_consistency=False
            )
        
        elif flow_type == 'mood_based':
            return cls(
                bpm_tolerance=0.08,
                harmonic_strictness='flexible',
                energy_step_max=2,
                genre_consistency=True,
                mood_consistency=True,
                require_ai_metadata=True
            )
        
        elif flow_type == 'hybrid_intelligent':
            return cls(
                bpm_tolerance=0.08,
                harmonic_strictness='flexible',
                energy_step_max=3,
                user_preference_weight=0.8,
                diversity_weight=0.7,
                prefer_analyzed=True
            )
        
        elif flow_type == 'creative_mix':
            return cls(
                bpm_tolerance=0.15,
                harmonic_strictness='creative',
                energy_step_max=5,
                genre_consistency=False,
                mood_consistency=False,
                creativity_level=0.8,
                allow_dramatic_transitions=True,
                suggest_transition_effects=True,
                allow_half_double_time=True
            )
        
        else:
            return cls()  # Default constraints
    
    @classmethod
    def for_theme(cls, theme: PlaylistTheme) -> 'FlowConstraints':
        """
        Get recommended constraints for a playlist theme.
        
        Args:
            theme: Playlist theme
            
        Returns:
            FlowConstraints configured for the theme
        """
        if theme == PlaylistTheme.WARMUP:
            return cls(
                bpm_tolerance=0.06,
                harmonic_strictness='strict',
                energy_step_max=2,
                energy_min=2,
                energy_max=6,
                energy_direction='ascending'
            )
        
        elif theme == PlaylistTheme.PEAK_TIME:
            return cls(
                bpm_tolerance=0.08,
                harmonic_strictness='flexible',
                energy_step_max=2,
                energy_min=7,
                energy_max=10,
                energy_direction='maintain'
            )
        
        elif theme == PlaylistTheme.COOLDOWN:
            return cls(
                bpm_tolerance=0.06,
                harmonic_strictness='strict',
                energy_step_max=2,
                energy_min=2,
                energy_max=6,
                energy_direction='descending'
            )
        
        elif theme == PlaylistTheme.JOURNEY:
            return cls(
                bpm_tolerance=0.08,
                harmonic_strictness='flexible',
                energy_step_max=3,
                energy_min=3,
                energy_max=10
            )
        
        elif theme == PlaylistTheme.SUNSET:
            return cls(
                bpm_tolerance=0.06,
                harmonic_strictness='flexible',
                energy_step_max=2,
                energy_min=4,
                energy_max=8
            )
        
        elif theme == PlaylistTheme.AFTERHOURS:
            return cls(
                bpm_tolerance=0.10,
                harmonic_strictness='creative',
                energy_step_max=3,
                energy_min=6,
                energy_max=8,
                creativity_level=0.3
            )
        
        else:
            return cls()  # Default constraints


@dataclass
class TransitionEffect:
    """Suggested transition effect for creative mixing."""
    effect_type: str                    # Type of effect
    description: str                    # Effect description
    parameters: Dict[str, Any] = field(default_factory=dict)  # Effect parameters
    timing: str = "during"              # When to apply: before, during, after
    duration: float = 8.0               # Effect duration in beats


class TransitionEffectLibrary:
    """Library of transition effects for different scenarios."""
    
    @staticmethod
    def get_harmonic_jump_effects() -> List[TransitionEffect]:
        """Get effects for harmonic jump transitions."""
        return [
            TransitionEffect(
                effect_type="reverb_tail",
                description="Use heavy reverb tail on outgoing track",
                parameters={"wet": 0.7, "decay": 4.0},
                timing="before"
            ),
            TransitionEffect(
                effect_type="high_pass_sweep",
                description="Apply high-pass filter sweep",
                parameters={"start_freq": 20, "end_freq": 5000},
                timing="during"
            ),
            TransitionEffect(
                effect_type="loop_roll",
                description="Use loop roll or stutter effect",
                parameters={"loop_length": "1/8", "stutter": True},
                timing="before",
                duration=4.0
            )
        ]
    
    @staticmethod
    def get_tempo_shift_effects(bpm_ratio: float) -> List[TransitionEffect]:
        """Get effects for tempo shift transitions."""
        effects = []
        
        if 0.45 < bpm_ratio < 0.55:
            # Half-time transition
            effects.append(TransitionEffect(
                effect_type="echo",
                description="Half-time transition: Use echo/delay on beat",
                parameters={"delay_time": "1/2", "feedback": 0.4},
                timing="during"
            ))
        elif 1.8 < bpm_ratio < 2.2:
            # Double-time transition
            effects.append(TransitionEffect(
                effect_type="gate",
                description="Double-time transition: Use gate or filter",
                parameters={"gate_time": "1/16", "threshold": -20},
                timing="during"
            ))
        else:
            # Gradual tempo change
            effects.append(TransitionEffect(
                effect_type="tempo_bend",
                description="Gradual tempo bend with pitch lock",
                parameters={"pitch_lock": True, "bend_duration": 16},
                timing="during",
                duration=16.0
            ))
        
        return effects
    
    @staticmethod
    def get_genre_switch_effects() -> List[TransitionEffect]:
        """Get effects for genre switch transitions."""
        return [
            TransitionEffect(
                effect_type="breakdown",
                description="Use breakdown or ambient section as bridge",
                parameters={"filter_cutoff": 1000, "remove_drums": True},
                timing="during",
                duration=16.0
            ),
            TransitionEffect(
                effect_type="washout",
                description="Apply wash-out effect with reverb/delay",
                parameters={"reverb": 0.8, "delay": "1/4", "feedback": 0.6},
                timing="before",
                duration=8.0
            ),
            TransitionEffect(
                effect_type="acapella_loop",
                description="Use acapella or percussion loop as transition",
                parameters={"loop_type": "vocal", "duration": 8},
                timing="during"
            )
        ]
    
    @staticmethod
    def get_energy_jump_effects(energy_change: int) -> List[TransitionEffect]:
        """Get effects for energy jump transitions."""
        effects = []
        
        if energy_change > 0:
            # Energy increasing
            effects.append(TransitionEffect(
                effect_type="buildup",
                description="Build-up: Use risers and filter sweeps",
                parameters={"riser": True, "filter_sweep": "low_to_high"},
                timing="before",
                duration=8.0
            ))
        else:
            # Energy decreasing
            effects.append(TransitionEffect(
                effect_type="cooldown",
                description="Cool-down: Use reverb tail and low-pass filter",
                parameters={"reverb_tail": 2.0, "low_pass": 2000},
                timing="during"
            ))
        
        return effects


@dataclass
class EnergyCurve:
    """Custom energy curve definition for playlists."""
    points: List[int]                   # Energy levels at each point
    durations: Optional[List[float]] = None  # Duration for each segment
    smoothing: float = 0.5              # Smoothing factor (0-1)
    
    def get_energy_at_position(self, position: float) -> int:
        """
        Get target energy level at playlist position.
        
        Args:
            position: Position in playlist (0.0 to 1.0)
            
        Returns:
            Target energy level (1-10)
        """
        if not self.points:
            return 5  # Default middle energy
        
        if len(self.points) == 1:
            return self.points[0]
        
        # Calculate which segment we're in
        segment_count = len(self.points) - 1
        segment_position = position * segment_count
        segment_index = int(segment_position)
        segment_fraction = segment_position - segment_index
        
        # Handle edge case
        if segment_index >= segment_count:
            return self.points[-1]
        
        # Interpolate between points
        start_energy = self.points[segment_index]
        end_energy = self.points[segment_index + 1]
        
        # Apply smoothing
        if self.smoothing > 0:
            # Smooth the transition using a sigmoid curve
            import math
            x = (segment_fraction - 0.5) * 10 * (1 - self.smoothing)
            segment_fraction = 1 / (1 + math.exp(-x))
        
        energy = start_energy + (end_energy - start_energy) * segment_fraction
        
        return max(1, min(10, round(energy)))
    
    @classmethod
    def from_theme(cls, theme: PlaylistTheme, duration_minutes: float) -> 'EnergyCurve':
        """
        Create energy curve from predefined theme.
        
        Args:
            theme: Playlist theme
            duration_minutes: Total playlist duration
            
        Returns:
            EnergyCurve for the theme
        """
        segments = max(8, int(duration_minutes / 10))
        
        if theme == PlaylistTheme.WARMUP:
            # 2→6 gradual build
            points = [round(2 + 4 * i / (segments - 1)) for i in range(segments)]
            return cls(points=points, smoothing=0.7)
        
        elif theme == PlaylistTheme.PEAK_TIME:
            # 7→10 high energy maintained
            points = [round(7 + 3 * min(1, i / 3)) for i in range(segments)]
            return cls(points=points, smoothing=0.3)
        
        elif theme == PlaylistTheme.COOLDOWN:
            # 6→2 gradual descent
            points = [round(6 - 4 * i / (segments - 1)) for i in range(segments)]
            return cls(points=points, smoothing=0.7)
        
        elif theme == PlaylistTheme.JOURNEY:
            # 3→10→3 full arc
            mid = segments // 2
            points = []
            for i in range(segments):
                if i < mid:
                    energy = round(3 + 7 * i / mid)
                else:
                    energy = round(10 - 7 * (i - mid) / (segments - mid - 1))
                points.append(energy)
            return cls(points=points, smoothing=0.5)
        
        elif theme == PlaylistTheme.SUNSET:
            # 5→8→4 smooth wave
            third = segments // 3
            points = []
            for i in range(segments):
                if i < third:
                    energy = round(5 + 3 * i / third)
                elif i < 2 * third:
                    energy = 8
                else:
                    energy = round(8 - 4 * (i - 2 * third) / (segments - 2 * third - 1))
                points.append(energy)
            return cls(points=points, smoothing=0.6)
        
        elif theme == PlaylistTheme.AFTERHOURS:
            # 8→6→8 late night vibes
            mid = segments // 2
            points = []
            for i in range(segments):
                if i < mid:
                    energy = round(8 - 2 * i / mid)
                else:
                    energy = round(6 + 2 * (i - mid) / (segments - mid - 1))
                points.append(energy)
            return cls(points=points, smoothing=0.4)
        
        else:
            # Default flat curve
            return cls(points=[5] * segments, smoothing=0.0)