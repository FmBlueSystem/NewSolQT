"""
Musical Section Detection Module

Identifies intro, verse, chorus, and outro sections in audio tracks
for professional DJ-level mixing and transitions.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import librosa
import logging
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class SectionType(Enum):
    """Types of musical sections."""
    INTRO = "intro"
    VERSE1 = "verse1"
    CHORUS1 = "chorus1"
    VERSE2 = "verse2"
    CHORUS2 = "chorus2"
    BRIDGE = "bridge"
    OUTRO = "outro"
    BREAK = "break"
    DROP = "drop"
    BUILDUP = "buildup"


@dataclass
class MusicSection:
    """Represents a detected musical section."""
    section_type: SectionType
    start_time: float
    end_time: float
    start_beat: int
    end_beat: int
    confidence: float
    energy_level: float
    features: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def duration(self) -> float:
        """Get section duration in seconds."""
        return self.end_time - self.start_time
    
    @property
    def beat_count(self) -> int:
        """Get number of beats in section."""
        return self.end_beat - self.start_beat


class SectionDetector:
    """
    Advanced musical section detector using spectral analysis
    and machine learning techniques.
    """
    
    # Default section positions as percentage of track duration
    DEFAULT_SECTIONS = {
        SectionType.INTRO: (0.0, 0.15),
        SectionType.VERSE1: (0.15, 0.35),
        SectionType.CHORUS1: (0.35, 0.55),
        SectionType.VERSE2: (0.55, 0.70),
        SectionType.CHORUS2: (0.70, 0.85),
        SectionType.OUTRO: (0.85, 1.0)
    }
    
    # Genre-specific section patterns
    GENRE_PATTERNS = {
        'house': {
            SectionType.INTRO: (0.0, 0.20),
            SectionType.BUILDUP: (0.20, 0.35),
            SectionType.DROP: (0.35, 0.55),
            SectionType.BREAK: (0.55, 0.70),
            SectionType.DROP: (0.70, 0.85),
            SectionType.OUTRO: (0.85, 1.0)
        },
        'techno': {
            SectionType.INTRO: (0.0, 0.25),
            SectionType.BUILDUP: (0.25, 0.45),
            SectionType.DROP: (0.45, 0.65),
            SectionType.BREAK: (0.65, 0.75),
            SectionType.DROP: (0.75, 0.90),
            SectionType.OUTRO: (0.90, 1.0)
        },
        'pop': {
            SectionType.INTRO: (0.0, 0.10),
            SectionType.VERSE1: (0.10, 0.30),
            SectionType.CHORUS1: (0.30, 0.45),
            SectionType.VERSE2: (0.45, 0.60),
            SectionType.CHORUS2: (0.60, 0.75),
            SectionType.BRIDGE: (0.75, 0.85),
            SectionType.OUTRO: (0.85, 1.0)
        }
    }
    
    def __init__(self, sr: int = 44100, hop_length: int = 512):
        """
        Initialize section detector.
        
        Args:
            sr: Sample rate
            hop_length: Hop length for feature extraction
        """
        self.sr = sr
        self.hop_length = hop_length
        self.sections: List[MusicSection] = []
        
    def detect_sections(self, 
                       audio_file: str,
                       genre: Optional[str] = None) -> List[MusicSection]:
        """
        Detect musical sections in audio file.
        
        Args:
            audio_file: Path to audio file
            genre: Optional genre hint for better detection
            
        Returns:
            List of detected musical sections
        """
        try:
            # Load audio
            y, sr = librosa.load(audio_file, sr=self.sr)
            
            # Extract features
            features = self._extract_features(y)
            
            # Detect boundaries
            boundaries = self._detect_boundaries(features)
            
            # Classify sections
            sections = self._classify_sections(boundaries, features, genre)
            
            # Refine with beat tracking
            sections = self._refine_with_beats(sections, y)
            
            self.sections = sections
            return sections
            
        except Exception as e:
            logger.error(f"Error detecting sections: {e}")
            return []
    
    def _extract_features(self, y: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Extract audio features for section detection.
        
        Args:
            y: Audio signal
            
        Returns:
            Dictionary of extracted features
        """
        features = {}
        
        # Spectral centroid (brightness)
        features['spectral_centroid'] = librosa.feature.spectral_centroid(
            y=y, sr=self.sr, hop_length=self.hop_length
        )[0]
        
        # Spectral rolloff (frequency distribution)
        features['spectral_rolloff'] = librosa.feature.spectral_rolloff(
            y=y, sr=self.sr, hop_length=self.hop_length
        )[0]
        
        # Zero crossing rate (percussiveness)
        features['zcr'] = librosa.feature.zero_crossing_rate(
            y, frame_length=2048, hop_length=self.hop_length
        )[0]
        
        # RMS Energy
        features['rms'] = librosa.feature.rms(
            y=y, frame_length=2048, hop_length=self.hop_length
        )[0]
        
        # Chroma features (harmony)
        features['chroma'] = librosa.feature.chroma_stft(
            y=y, sr=self.sr, hop_length=self.hop_length
        )
        
        # Tempo and beats
        tempo, beats = librosa.beat.beat_track(
            y=y, sr=self.sr, hop_length=self.hop_length
        )
        features['tempo'] = tempo
        features['beats'] = beats
        
        # MFCC for timbre
        features['mfcc'] = librosa.feature.mfcc(
            y=y, sr=self.sr, n_mfcc=13, hop_length=self.hop_length
        )
        
        return features
    
    def _detect_boundaries(self, features: Dict[str, np.ndarray]) -> List[int]:
        """
        Detect section boundaries using spectral novelty.
        
        Args:
            features: Extracted audio features
            
        Returns:
            List of boundary frame indices
        """
        # Combine features for novelty detection
        feature_matrix = np.vstack([
            features['spectral_centroid'],
            features['spectral_rolloff'],
            features['zcr'],
            features['rms']
        ])
        
        # Compute self-similarity matrix
        similarity = librosa.segment.recurrence_matrix(
            feature_matrix,
            mode='affinity',
            metric='cosine'
        )
        
        # Detect boundaries using checkerboard kernel
        boundaries = librosa.segment.agglomerative(
            similarity, 
            k=8  # Expected number of sections
        )
        
        # Convert to frame indices
        boundary_frames = np.where(np.diff(boundaries) != 0)[0]
        
        return boundary_frames.tolist()
    
    def _classify_sections(self,
                          boundaries: List[int],
                          features: Dict[str, np.ndarray],
                          genre: Optional[str]) -> List[MusicSection]:
        """
        Classify detected boundaries into section types.
        
        Args:
            boundaries: Boundary frame indices
            features: Audio features
            genre: Optional genre hint
            
        Returns:
            List of classified sections
        """
        sections = []
        total_frames = len(features['rms'])
        
        # Get section pattern based on genre
        if genre and genre.lower() in self.GENRE_PATTERNS:
            pattern = self.GENRE_PATTERNS[genre.lower()]
        else:
            pattern = self.DEFAULT_SECTIONS
        
        # Add start and end boundaries
        boundaries = [0] + boundaries + [total_frames]
        
        for i in range(len(boundaries) - 1):
            start_frame = boundaries[i]
            end_frame = boundaries[i + 1]
            
            # Calculate position in track (0-1)
            start_pos = start_frame / total_frames
            end_pos = end_frame / total_frames
            
            # Find matching section type
            section_type = self._match_section_type(start_pos, end_pos, pattern)
            
            # Calculate timing
            start_time = librosa.frames_to_time(
                start_frame, sr=self.sr, hop_length=self.hop_length
            )
            end_time = librosa.frames_to_time(
                end_frame, sr=self.sr, hop_length=self.hop_length
            )
            
            # Calculate energy level
            energy = np.mean(features['rms'][start_frame:end_frame])
            
            # Calculate confidence based on feature consistency
            confidence = self._calculate_confidence(
                features, start_frame, end_frame
            )
            
            section = MusicSection(
                section_type=section_type,
                start_time=start_time,
                end_time=end_time,
                start_beat=0,  # Will be refined
                end_beat=0,    # Will be refined
                confidence=confidence,
                energy_level=float(energy),
                features={
                    'mean_centroid': float(np.mean(
                        features['spectral_centroid'][start_frame:end_frame]
                    )),
                    'mean_zcr': float(np.mean(
                        features['zcr'][start_frame:end_frame]
                    ))
                }
            )
            
            sections.append(section)
        
        return sections
    
    def _match_section_type(self,
                           start_pos: float,
                           end_pos: float,
                           pattern: Dict[SectionType, Tuple[float, float]]) -> SectionType:
        """
        Match position to section type based on pattern.
        
        Args:
            start_pos: Start position (0-1)
            end_pos: End position (0-1)
            pattern: Section pattern dictionary
            
        Returns:
            Matched section type
        """
        mid_pos = (start_pos + end_pos) / 2
        
        best_match = SectionType.VERSE1
        best_score = 0.0
        
        for section_type, (pattern_start, pattern_end) in pattern.items():
            # Calculate overlap score
            overlap = min(end_pos, pattern_end) - max(start_pos, pattern_start)
            if overlap > 0:
                score = overlap / (pattern_end - pattern_start)
                if score > best_score:
                    best_score = score
                    best_match = section_type
        
        return best_match
    
    def _calculate_confidence(self,
                             features: Dict[str, np.ndarray],
                             start_frame: int,
                             end_frame: int) -> float:
        """
        Calculate confidence score for section detection.
        
        Args:
            features: Audio features
            start_frame: Section start frame
            end_frame: Section end frame
            
        Returns:
            Confidence score (0-1)
        """
        # Calculate feature consistency within section
        section_rms = features['rms'][start_frame:end_frame]
        section_centroid = features['spectral_centroid'][start_frame:end_frame]
        
        # Lower variance means higher confidence
        rms_consistency = 1.0 / (1.0 + np.std(section_rms))
        centroid_consistency = 1.0 / (1.0 + np.std(section_centroid))
        
        # Average confidence
        confidence = (rms_consistency + centroid_consistency) / 2.0
        
        return min(max(confidence, 0.0), 1.0)
    
    def _refine_with_beats(self,
                          sections: List[MusicSection],
                          y: np.ndarray) -> List[MusicSection]:
        """
        Refine section boundaries to align with beats.
        
        Args:
            sections: Initial sections
            y: Audio signal
            
        Returns:
            Refined sections aligned to beats
        """
        # Get beat frames
        tempo, beats = librosa.beat.beat_track(
            y=y, sr=self.sr, hop_length=self.hop_length
        )
        
        beat_times = librosa.frames_to_time(
            beats, sr=self.sr, hop_length=self.hop_length
        )
        
        refined_sections = []
        
        for section in sections:
            # Find nearest beat to start and end
            start_beat_idx = np.argmin(np.abs(beat_times - section.start_time))
            end_beat_idx = np.argmin(np.abs(beat_times - section.end_time))
            
            # Ensure end is after start
            if end_beat_idx <= start_beat_idx:
                end_beat_idx = start_beat_idx + 1
            
            # Ensure we don't go out of bounds
            end_beat_idx = min(end_beat_idx, len(beat_times) - 1)
            
            refined_section = MusicSection(
                section_type=section.section_type,
                start_time=beat_times[start_beat_idx],
                end_time=beat_times[end_beat_idx],
                start_beat=start_beat_idx,
                end_beat=end_beat_idx,
                confidence=section.confidence,
                energy_level=section.energy_level,
                features=section.features
            )
            
            refined_sections.append(refined_section)
        
        return refined_sections
    
    def get_section_at_time(self, time: float) -> Optional[MusicSection]:
        """
        Get the section at a specific time.
        
        Args:
            time: Time in seconds
            
        Returns:
            Section at given time or None
        """
        for section in self.sections:
            if section.start_time <= time < section.end_time:
                return section
        return None
    
    def get_sections_by_type(self, section_type: SectionType) -> List[MusicSection]:
        """
        Get all sections of a specific type.
        
        Args:
            section_type: Type of section to retrieve
            
        Returns:
            List of sections matching the type
        """
        return [s for s in self.sections if s.section_type == section_type]
    
    def to_dict(self) -> List[Dict[str, Any]]:
        """
        Convert sections to dictionary format.
        
        Returns:
            List of section dictionaries
        """
        return [
            {
                'type': section.section_type.value,
                'start_time': section.start_time,
                'end_time': section.end_time,
                'duration': section.duration,
                'start_beat': section.start_beat,
                'end_beat': section.end_beat,
                'beat_count': section.beat_count,
                'confidence': section.confidence,
                'energy_level': section.energy_level,
                'features': section.features
            }
            for section in self.sections
        ]