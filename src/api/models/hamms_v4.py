"""
HAMMS V4 Data Models
15-dimensional vector analysis with extended features
"""

from typing import List, Dict, Optional, Any
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, validator
import numpy as np


class TransitionType(str, Enum):
    """Types of transitions between tracks"""
    BLEND = "blend"
    HARMONIC_MIX = "harmonic_mix"
    TEMPO_MATCH = "tempo_match"
    CREATIVE = "creative"
    EFFECT = "effect"
    CUT = "cut"
    LOOP_ROLL = "loop_roll"
    FILTER_SWEEP = "filter_sweep"


class EnergyCurve(str, Enum):
    """Energy progression patterns"""
    ASCENDING = "ascending"
    DESCENDING = "descending"
    PEAK = "peak"
    WAVE = "wave"
    PLATEAU = "plateau"
    CUSTOM = "custom"


class CulturalContext(BaseModel):
    """Cultural and regional context for a track"""
    origin_region: Optional[str] = Field(None, description="Geographic origin")
    cultural_movement: Optional[str] = Field(None, description="Associated cultural movement")
    era: Optional[str] = Field(None, description="Musical era or period")
    subculture: Optional[List[str]] = Field(default_factory=list, description="Associated subcultures")
    influences: Optional[List[str]] = Field(default_factory=list, description="Cultural influences")


class StructureSegment(BaseModel):
    """Track structure segment"""
    type: str = Field(..., description="Segment type (intro, verse, chorus, etc.)")
    start_time: float = Field(..., description="Start time in seconds")
    end_time: float = Field(..., description="End time in seconds")
    energy_level: float = Field(..., ge=0, le=1, description="Energy level 0-1")
    confidence: float = Field(..., ge=0, le=1, description="Detection confidence")


class HAMMSV4Vector(BaseModel):
    """
    15-dimensional HAMMS V4 vector
    Extended from 12D with cultural, structural, and mood dimensions
    """
    # Core harmonic dimensions (0-6)
    bpm: float = Field(..., ge=30, le=300, description="Beats per minute")
    key: str = Field(..., description="Musical key (standard or Camelot)")
    energy: float = Field(..., ge=0, le=1, description="Energy level 0-1")
    danceability: float = Field(..., ge=0, le=1, description="Danceability score 0-1")
    valence: float = Field(..., ge=0, le=1, description="Musical positivity 0-1")
    acousticness: float = Field(..., ge=0, le=1, description="Acoustic confidence 0-1")
    instrumentalness: float = Field(..., ge=0, le=1, description="Instrumental confidence 0-1")
    
    # Extended rhythmic dimensions (7-11)
    rhythmic_complexity: float = Field(..., ge=0, le=1, description="Rhythmic pattern complexity")
    spectral_centroid: float = Field(..., ge=0, le=1, description="Spectral brightness")
    tempo_stability: float = Field(..., ge=0, le=1, description="Tempo consistency")
    harmonic_complexity: float = Field(..., ge=0, le=1, description="Harmonic sophistication")
    dynamic_range: float = Field(..., ge=0, le=1, description="Dynamic variation")
    
    # V4 new dimensions (12-14)
    mood_vector: float = Field(..., ge=0, le=1, description="Mood characteristics")
    cultural_index: float = Field(..., ge=0, le=1, description="Cultural context score")
    structural_coherence: float = Field(..., ge=0, le=1, description="Structural consistency")
    
    @validator('key')
    def validate_key(cls, v):
        """Validate musical key format"""
        valid_keys = [
            'C', 'C#', 'Db', 'D', 'D#', 'Eb', 'E', 'F', 'F#', 'Gb', 'G', 'G#', 'Ab', 'A', 'A#', 'Bb', 'B',
            'Am', 'A#m', 'Bbm', 'Bm', 'Cm', 'C#m', 'Dbm', 'Dm', 'D#m', 'Ebm', 'Em', 'Fm', 'F#m', 'Gbm', 'Gm', 'G#m', 'Abm'
        ]
        # Also accept Camelot notation
        camelot_pattern = r'^([1-9]|1[0-2])[AB]$'
        
        if v in valid_keys:
            return v
        elif re.match(camelot_pattern, v.upper()):
            return v.upper()
        else:
            raise ValueError(f"Invalid key: {v}")
    
    def to_numpy(self) -> np.ndarray:
        """Convert to numpy array for calculations"""
        # Normalize key to numeric value
        from src.hamms_analyzer import HAMMSAnalyzer
        analyzer = HAMMSAnalyzer()
        key_numeric = analyzer.camelot_to_numeric(self.key)
        
        return np.array([
            (self.bpm - 60) / 140,  # Normalize BPM to 0-1
            key_numeric,
            self.energy,
            self.danceability,
            self.valence,
            self.acousticness,
            self.instrumentalness,
            self.rhythmic_complexity,
            self.spectral_centroid,
            self.tempo_stability,
            self.harmonic_complexity,
            self.dynamic_range,
            self.mood_vector,
            self.cultural_index,
            self.structural_coherence
        ])


class TrackAnalysisRequest(BaseModel):
    """Request model for track analysis"""
    file_path: Optional[str] = Field(None, description="Path to audio file")
    file_id: Optional[int] = Field(None, description="Database track ID")
    audio_data: Optional[bytes] = Field(None, description="Raw audio data")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Track metadata")
    include_llm_enrichment: bool = Field(True, description="Include LLM enrichment")
    include_structure: bool = Field(True, description="Detect track structure")
    include_cultural: bool = Field(True, description="Analyze cultural context")
    force_recalculate: bool = Field(False, description="Force recalculation ignoring cache")


class TrackAnalysisResponse(BaseModel):
    """Response model for track analysis"""
    track_id: Optional[int] = Field(None, description="Database track ID")
    file_path: Optional[str] = Field(None, description="Audio file path")
    
    # HAMMS V4 Vector
    vector: HAMMSV4Vector = Field(..., description="15-dimensional HAMMS vector")
    vector_raw: List[float] = Field(..., description="Raw vector values")
    
    # Extended metadata
    title: Optional[str] = None
    artist: Optional[str] = None
    album: Optional[str] = None
    genre: Optional[str] = None
    year: Optional[int] = None
    duration: Optional[float] = Field(None, description="Duration in seconds")
    
    # Structure analysis
    structure: Optional[List[StructureSegment]] = Field(None, description="Track structure segments")
    transition_points: Optional[List[float]] = Field(None, description="Optimal transition timestamps")
    
    # Cultural context
    cultural_context: Optional[CulturalContext] = None
    
    # LLM enrichment
    llm_enrichment: Optional[Dict[str, Any]] = Field(None, description="LLM-generated metadata")
    
    # Analysis metadata
    analysis_version: str = Field("4.0", description="HAMMS version")
    confidence: float = Field(..., ge=0, le=1, description="Overall analysis confidence")
    source: str = Field(..., description="Analysis source (calculated, mixedinkey, etc.)")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_time_ms: Optional[float] = None


class MixCompatibilityRequest(BaseModel):
    """Request model for mix compatibility analysis"""
    track1_id: Optional[int] = None
    track2_id: Optional[int] = None
    track1_vector: Optional[List[float]] = None
    track2_vector: Optional[List[float]] = None
    track1_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    track2_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    compatibility_threshold: float = Field(0.5, ge=0, le=1)


class MixCompatibilityResponse(BaseModel):
    """Response model for mix compatibility"""
    compatibility_score: float = Field(..., ge=0, le=1, description="Overall compatibility 0-1")
    
    # Detailed scores
    harmonic_score: float = Field(..., ge=0, le=1)
    rhythmic_score: float = Field(..., ge=0, le=1)
    energy_score: float = Field(..., ge=0, le=1)
    mood_score: float = Field(..., ge=0, le=1)
    cultural_score: float = Field(..., ge=0, le=1)
    
    # Compatibility flags
    bpm_compatible: bool
    key_compatible: bool
    energy_compatible: bool
    mood_compatible: bool
    
    # Mix recommendations
    transition_type: TransitionType
    optimal_transition: str
    transition_bars: int = Field(..., description="Recommended transition length in bars")
    crossfader_curve: str = Field(..., description="Recommended crossfader curve")
    
    # Effects recommendations
    recommended_effects: List[str] = Field(default_factory=list)
    eq_adjustments: Dict[str, str] = Field(default_factory=dict)
    
    # Rating
    rating: str = Field(..., description="Human-readable rating")
    confidence: float = Field(..., ge=0, le=1)


class BatchAnalysisRequest(BaseModel):
    """Request model for batch track analysis"""
    tracks: List[TrackAnalysisRequest]
    parallel_processing: bool = Field(True, description="Process tracks in parallel")
    max_concurrent: int = Field(10, ge=1, le=50, description="Max concurrent analyses")


class BatchAnalysisResponse(BaseModel):
    """Response model for batch analysis"""
    results: List[TrackAnalysisResponse]
    total_tracks: int
    successful: int
    failed: int
    processing_time_ms: float
    errors: Optional[List[Dict[str, str]]] = Field(default_factory=list)


class DJSetRequest(BaseModel):
    """Request model for DJ set generation"""
    duration_minutes: int = Field(..., ge=10, le=480, description="Set duration in minutes")
    energy_curve: EnergyCurve = Field(EnergyCurve.WAVE, description="Energy progression")
    starting_track_id: Optional[int] = None
    ending_track_id: Optional[int] = None
    genre_filter: Optional[List[str]] = None
    bpm_range: Optional[tuple[float, float]] = None
    key_filter: Optional[List[str]] = None
    exclude_tracks: Optional[List[int]] = Field(default_factory=list)
    max_tracks: int = Field(50, ge=5, le=200)
    
    @validator('bpm_range')
    def validate_bpm_range(cls, v):
        if v and (v[0] >= v[1] or v[0] < 30 or v[1] > 300):
            raise ValueError("Invalid BPM range")
        return v


class DJSetResponse(BaseModel):
    """Response model for DJ set generation"""
    tracks: List[TrackAnalysisResponse]
    total_duration_minutes: float
    energy_progression: List[float]
    average_compatibility: float
    transitions: List[Dict[str, Any]]
    set_rating: str
    visualization_data: Optional[Dict[str, Any]] = None


class SearchRequest(BaseModel):
    """Request model for track search"""
    query: Optional[str] = Field(None, description="Text search query")
    vector_similarity: Optional[List[float]] = Field(None, description="Find similar vectors")
    filters: Optional[Dict[str, Any]] = Field(default_factory=dict)
    limit: int = Field(50, ge=1, le=500)
    offset: int = Field(0, ge=0)
    sort_by: Optional[str] = Field("relevance", description="Sort field")
    sort_order: str = Field("desc", pattern="^(asc|desc)$")


class SearchResponse(BaseModel):
    """Response model for track search"""
    results: List[TrackAnalysisResponse]
    total_results: int
    limit: int
    offset: int
    query_time_ms: float


class SystemMetrics(BaseModel):
    """System performance metrics"""
    requests_per_second: float
    average_latency_ms: float
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    cache_hit_rate: float
    active_connections: int
    queued_requests: int
    error_rate: float
    uptime_seconds: float