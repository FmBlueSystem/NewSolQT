"""
Mix Point Finder Module

Identifies optimal mixing points for professional DJ transitions.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import logging
from dataclasses import dataclass
from enum import Enum

from .section_detector import SectionDetector, SectionType, MusicSection
from .beat_tracker import BeatTracker, BeatInfo
from .energy_analyzer import EnergyCurve, EnergyProfile

logger = logging.getLogger(__name__)


class MixType(Enum):
    """Types of DJ mix transitions."""
    SMOOTH_FADE = "smooth_fade"      # Gradual crossfade
    BEAT_MATCH = "beat_match"        # Beat-matched transition
    DROP_MIX = "drop_mix"            # Mix at drop point
    HARMONIC_MIX = "harmonic_mix"    # Key-compatible mix
    CUT_MIX = "cut_mix"              # Quick cut transition
    LOOP_MIX = "loop_mix"            # Loop-based transition
    FILTER_MIX = "filter_mix"        # Filter sweep transition


@dataclass
class MixPoint:
    """Represents an optimal mix point."""
    time: float
    beat_number: int
    mix_type: MixType
    quality_score: float  # 0-1, higher is better
    section_type: Optional[SectionType]
    energy_level: float
    recommendations: List[str]
    metadata: Dict[str, Any]
    
    @property
    def is_high_quality(self) -> bool:
        """Check if this is a high-quality mix point."""
        return self.quality_score > 0.7


@dataclass
class TransitionPlan:
    """Complete transition plan between two tracks."""
    track_a_out: MixPoint
    track_b_in: MixPoint
    transition_type: MixType
    duration_seconds: float
    compatibility_score: float
    steps: List[str]


class MixPointFinder:
    """
    Advanced system for finding optimal DJ mix points.
    """
    
    # Mix point preferences
    PREFERRED_MIX_POINTS = {
        'intro': (0.0, 0.2),      # First 20% for incoming
        'outro': (0.8, 1.0),      # Last 20% for outgoing
        'breakdown': (0.4, 0.6),  # Middle for breakdowns
        'drop': (0.3, 0.7)        # Drop zones
    }
    
    def __init__(self):
        """Initialize mix point finder."""
        self.section_detector = SectionDetector()
        self.beat_tracker = BeatTracker()
        self.energy_analyzer = EnergyCurve()
        self.mix_points: List[MixPoint] = []
        
    def find_mix_points(self, 
                       audio_file: str,
                       genre: Optional[str] = None) -> List[MixPoint]:
        """
        Find all optimal mix points in a track.
        
        Args:
            audio_file: Path to audio file
            genre: Optional genre for better detection
            
        Returns:
            List of mix points sorted by quality
        """
        try:
            # Analyze structure
            sections = self.section_detector.detect_sections(audio_file, genre)
            
            # Track beats
            beats, tempo_segments = self.beat_tracker.track_beats(audio_file)
            
            # Analyze energy
            energy_data = self.energy_analyzer.analyze(audio_file)
            
            # Find mix points
            mix_points = []
            
            # Find intro mix points
            intro_points = self._find_intro_mix_points(sections, beats, energy_data)
            mix_points.extend(intro_points)
            
            # Find outro mix points
            outro_points = self._find_outro_mix_points(sections, beats, energy_data)
            mix_points.extend(outro_points)
            
            # Find breakdown/buildup points
            transition_points = self._find_transition_points(sections, beats, energy_data)
            mix_points.extend(transition_points)
            
            # Find drop points
            drop_points = self._find_drop_points(sections, beats, energy_data)
            mix_points.extend(drop_points)
            
            # Sort by quality score
            mix_points.sort(key=lambda x: x.quality_score, reverse=True)
            
            self.mix_points = mix_points
            return mix_points
            
        except Exception as e:
            logger.error(f"Error finding mix points: {e}")
            return []
    
    def _find_intro_mix_points(self,
                              sections: List[MusicSection],
                              beats: List[BeatInfo],
                              energy_data: Dict[str, Any]) -> List[MixPoint]:
        """
        Find mix points suitable for mixing into a track.
        
        Args:
            sections: Musical sections
            beats: Beat information
            energy_data: Energy analysis data
            
        Returns:
            List of intro mix points
        """
        mix_points = []
        
        # Find intro sections
        intro_sections = [
            s for s in sections 
            if s.section_type in [SectionType.INTRO, SectionType.VERSE1]
            and s.start_time < 60.0  # Within first minute
        ]
        
        for section in intro_sections:
            # Find beats in this section
            section_beats = [
                b for b in beats
                if section.start_time <= b.time <= section.end_time
            ]
            
            if not section_beats:
                continue
            
            # Prefer downbeats
            downbeats = [b for b in section_beats if b.is_downbeat]
            if downbeats:
                # Take first few downbeats
                for beat in downbeats[:3]:
                    quality = self._calculate_mix_quality(
                        beat, section, energy_data, 'intro'
                    )
                    
                    mix_point = MixPoint(
                        time=beat.time,
                        beat_number=beat.beat_number,
                        mix_type=MixType.BEAT_MATCH,
                        quality_score=quality,
                        section_type=section.section_type,
                        energy_level=section.energy_level,
                        recommendations=[
                            "Start with low EQ on incoming track",
                            "Gradually increase volume over 16-32 bars",
                            "Match tempo before mixing"
                        ],
                        metadata={
                            'bar_number': beat.bar_number,
                            'is_downbeat': True,
                            'section_confidence': section.confidence
                        }
                    )
                    
                    mix_points.append(mix_point)
        
        return mix_points
    
    def _find_outro_mix_points(self,
                              sections: List[MusicSection],
                              beats: List[BeatInfo],
                              energy_data: Dict[str, Any]) -> List[MixPoint]:
        """
        Find mix points suitable for mixing out of a track.
        
        Args:
            sections: Musical sections
            beats: Beat information
            energy_data: Energy analysis data
            
        Returns:
            List of outro mix points
        """
        mix_points = []
        
        # Find outro sections
        if beats:
            track_duration = beats[-1].time
            outro_sections = [
                s for s in sections
                if s.section_type in [SectionType.OUTRO, SectionType.VERSE2]
                and s.end_time > track_duration - 60.0  # Within last minute
            ]
            
            for section in outro_sections:
                section_beats = [
                    b for b in beats
                    if section.start_time <= b.time <= section.end_time
                ]
                
                if not section_beats:
                    continue
                
                # Prefer earlier beats in outro for smoother transition
                for beat in section_beats[:8:2]:  # Every other beat, first 8
                    quality = self._calculate_mix_quality(
                        beat, section, energy_data, 'outro'
                    )
                    
                    mix_point = MixPoint(
                        time=beat.time,
                        beat_number=beat.beat_number,
                        mix_type=MixType.SMOOTH_FADE,
                        quality_score=quality,
                        section_type=section.section_type,
                        energy_level=section.energy_level,
                        recommendations=[
                            "Begin fadeout of outgoing track",
                            "Use low-pass filter to remove highs",
                            "Transition bass frequencies last"
                        ],
                        metadata={
                            'bars_remaining': (beats[-1].beat_number - beat.beat_number) // 4,
                            'section_confidence': section.confidence
                        }
                    )
                    
                    mix_points.append(mix_point)
        
        return mix_points
    
    def _find_transition_points(self,
                               sections: List[MusicSection],
                               beats: List[BeatInfo],
                               energy_data: Dict[str, Any]) -> List[MixPoint]:
        """
        Find breakdown and buildup transition points.
        
        Args:
            sections: Musical sections
            beats: Beat information
            energy_data: Energy analysis data
            
        Returns:
            List of transition mix points
        """
        mix_points = []
        
        # Look for energy valleys and buildups
        if 'segments' in energy_data:
            for segment in energy_data['segments']:
                profile = segment.get('profile', '')
                
                if profile in ['valley', 'breakdown']:
                    # Good for smooth transitions
                    time = segment['start_time']
                    beat = self._find_nearest_beat(time, beats)
                    
                    if beat:
                        section = self._find_section_at_time(time, sections)
                        
                        mix_point = MixPoint(
                            time=beat.time,
                            beat_number=beat.beat_number,
                            mix_type=MixType.FILTER_MIX,
                            quality_score=0.8,
                            section_type=section.section_type if section else None,
                            energy_level=segment['average_energy'],
                            recommendations=[
                                "Use filter sweep for smooth transition",
                                "Layer tracks during breakdown",
                                "Prepare for energy change"
                            ],
                            metadata={
                                'energy_profile': profile,
                                'segment_duration': segment['duration']
                            }
                        )
                        
                        mix_points.append(mix_point)
                
                elif profile == 'buildup':
                    # Good for building energy
                    time = segment['start_time']
                    beat = self._find_nearest_beat(time, beats)
                    
                    if beat:
                        section = self._find_section_at_time(time, sections)
                        
                        mix_point = MixPoint(
                            time=beat.time,
                            beat_number=beat.beat_number,
                            mix_type=MixType.DROP_MIX,
                            quality_score=0.85,
                            section_type=section.section_type if section else None,
                            energy_level=segment['average_energy'],
                            recommendations=[
                                "Build tension with both tracks",
                                "Prepare for drop mix",
                                "Use effects to enhance buildup"
                            ],
                            metadata={
                                'energy_profile': profile,
                                'peak_energy': segment['peak_energy']
                            }
                        )
                        
                        mix_points.append(mix_point)
        
        return mix_points
    
    def _find_drop_points(self,
                         sections: List[MusicSection],
                         beats: List[BeatInfo],
                         energy_data: Dict[str, Any]) -> List[MixPoint]:
        """
        Find drop points for high-energy transitions.
        
        Args:
            sections: Musical sections
            beats: Beat information
            energy_data: Energy analysis data
            
        Returns:
            List of drop mix points
        """
        mix_points = []
        
        # Find chorus and drop sections
        drop_sections = [
            s for s in sections
            if s.section_type in [SectionType.CHORUS1, SectionType.CHORUS2, 
                                 SectionType.DROP]
        ]
        
        for section in drop_sections:
            # Get first downbeat of section
            section_beats = [
                b for b in beats
                if section.start_time <= b.time <= section.start_time + 4.0
                and b.is_downbeat
            ]
            
            if section_beats:
                beat = section_beats[0]
                
                quality = self._calculate_mix_quality(
                    beat, section, energy_data, 'drop'
                )
                
                mix_point = MixPoint(
                    time=beat.time,
                    beat_number=beat.beat_number,
                    mix_type=MixType.DROP_MIX,
                    quality_score=quality,
                    section_type=section.section_type,
                    energy_level=section.energy_level,
                    recommendations=[
                        "Cut or quick fade at drop point",
                        "Ensure perfect beat alignment",
                        "Match energy levels before drop"
                    ],
                    metadata={
                        'is_drop': True,
                        'section_energy': section.energy_level,
                        'section_confidence': section.confidence
                    }
                )
                
                mix_points.append(mix_point)
        
        return mix_points
    
    def _calculate_mix_quality(self,
                              beat: BeatInfo,
                              section: MusicSection,
                              energy_data: Dict[str, Any],
                              mix_context: str) -> float:
        """
        Calculate quality score for a mix point.
        
        Args:
            beat: Beat information
            section: Section information
            energy_data: Energy analysis
            mix_context: Context ('intro', 'outro', 'drop', etc.)
            
        Returns:
            Quality score (0-1)
        """
        score = 0.5  # Base score
        
        # Beat quality factors
        if beat.is_downbeat:
            score += 0.15
        
        if beat.strength > 0.5:
            score += 0.1
        
        # Section quality factors
        score += section.confidence * 0.2
        
        # Energy factors
        if mix_context == 'intro' and section.energy_level < 0.4:
            score += 0.2  # Low energy good for intro
        elif mix_context == 'outro' and section.energy_level < 0.5:
            score += 0.15  # Lower energy good for outro
        elif mix_context == 'drop' and section.energy_level > 0.7:
            score += 0.2  # High energy good for drops
        
        # Position factors
        track_position = beat.time / (beat.time + 60.0)  # Rough position
        
        if mix_context == 'intro' and track_position < 0.2:
            score += 0.1
        elif mix_context == 'outro' and track_position > 0.8:
            score += 0.1
        
        return min(max(score, 0.0), 1.0)
    
    def _find_nearest_beat(self,
                          time: float,
                          beats: List[BeatInfo]) -> Optional[BeatInfo]:
        """
        Find nearest beat to a given time.
        
        Args:
            time: Time in seconds
            beats: List of beats
            
        Returns:
            Nearest beat or None
        """
        if not beats:
            return None
        
        distances = [abs(b.time - time) for b in beats]
        nearest_idx = np.argmin(distances)
        
        return beats[nearest_idx]
    
    def _find_section_at_time(self,
                             time: float,
                             sections: List[MusicSection]) -> Optional[MusicSection]:
        """
        Find section at a given time.
        
        Args:
            time: Time in seconds
            sections: List of sections
            
        Returns:
            Section at time or None
        """
        for section in sections:
            if section.start_time <= time <= section.end_time:
                return section
        return None
    
    def create_transition_plan(self,
                              track_a_file: str,
                              track_b_file: str,
                              transition_duration: float = 32.0) -> Optional[TransitionPlan]:
        """
        Create optimal transition plan between two tracks.
        
        Args:
            track_a_file: Outgoing track
            track_b_file: Incoming track
            transition_duration: Desired transition duration in seconds
            
        Returns:
            Transition plan or None
        """
        try:
            # Find mix points for both tracks
            track_a_points = self.find_mix_points(track_a_file)
            track_b_points = self.find_mix_points(track_b_file)
            
            # Filter suitable points
            outro_points = [p for p in track_a_points if 'outro' in str(p.metadata)]
            intro_points = [p for p in track_b_points if 'intro' in str(p.metadata)]
            
            if not outro_points or not intro_points:
                return None
            
            # Find best combination
            best_score = 0.0
            best_plan = None
            
            for outro in outro_points[:3]:  # Check top 3 outro points
                for intro in intro_points[:3]:  # Check top 3 intro points
                    # Calculate compatibility
                    compatibility = (outro.quality_score + intro.quality_score) / 2
                    
                    # Check energy compatibility
                    energy_diff = abs(outro.energy_level - intro.energy_level)
                    if energy_diff < 0.3:
                        compatibility += 0.2
                    
                    if compatibility > best_score:
                        best_score = compatibility
                        
                        # Determine transition type
                        if energy_diff < 0.2:
                            transition_type = MixType.SMOOTH_FADE
                        elif outro.energy_level < 0.3 and intro.energy_level < 0.3:
                            transition_type = MixType.BEAT_MATCH
                        else:
                            transition_type = MixType.FILTER_MIX
                        
                        # Create plan
                        best_plan = TransitionPlan(
                            track_a_out=outro,
                            track_b_in=intro,
                            transition_type=transition_type,
                            duration_seconds=transition_duration,
                            compatibility_score=compatibility,
                            steps=[
                                f"Start transition at {outro.time:.1f}s in track A",
                                f"Begin introducing track B at {intro.time:.1f}s",
                                f"Use {transition_type.value} technique",
                                f"Complete transition over {transition_duration:.0f} seconds",
                                "Adjust EQ to prevent frequency clashing",
                                "Monitor levels to maintain consistent volume"
                            ]
                        )
            
            return best_plan
            
        except Exception as e:
            logger.error(f"Error creating transition plan: {e}")
            return None
    
    def to_dict(self) -> List[Dict[str, Any]]:
        """
        Convert mix points to dictionary format.
        
        Returns:
            List of mix point dictionaries
        """
        return [
            {
                'time': point.time,
                'beat_number': point.beat_number,
                'mix_type': point.mix_type.value,
                'quality_score': point.quality_score,
                'section_type': point.section_type.value if point.section_type else None,
                'energy_level': point.energy_level,
                'is_high_quality': point.is_high_quality,
                'recommendations': point.recommendations,
                'metadata': point.metadata
            }
            for point in self.mix_points
        ]