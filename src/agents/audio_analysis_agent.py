"""
Audio Analysis Agent - Advanced audio processing and analysis
This agent handles all audio analysis tasks with improved algorithms
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
import numpy as np
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor

import librosa
import soundfile as sf
from scipy.signal import find_peaks
from scipy.fft import rfft, rfftfreq

logger = logging.getLogger(__name__)


@dataclass
class AudioFeatures:
    """Complete audio feature set"""
    bpm: float
    key: str
    energy: float
    danceability: float
    valence: float
    tempo_stability: float
    harmonic_complexity: float
    spectral_centroid: float
    spectral_rolloff: float
    zero_crossing_rate: float
    mfcc: np.ndarray
    chroma: np.ndarray
    onset_strength: np.ndarray
    beat_frames: np.ndarray
    segments: List[Tuple[float, float]]
    loudness: float
    dynamic_range: float


class AudioAnalysisAgent:
    """
    Advanced audio analysis agent with multiple analysis algorithms
    """
    
    def __init__(self, max_workers: int = 4):
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.cache = {}
        self.sample_rate = 22050
        self.hop_length = 512
        
    async def analyze_file(self, file_path: str) -> AudioFeatures:
        """
        Perform comprehensive audio analysis
        """
        path = Path(file_path)
        
        # Check cache first
        cache_key = f"{path.stem}_{path.stat().st_mtime}"
        if cache_key in self.cache:
            logger.info(f"Returning cached analysis for {path.name}")
            return self.cache[cache_key]
        
        try:
            # Load audio
            y, sr = await self._load_audio_async(file_path)
            
            # Run analyses in parallel
            tasks = [
                self._analyze_rhythm(y, sr),
                self._analyze_harmony(y, sr),
                self._analyze_timbre(y, sr),
                self._analyze_dynamics(y, sr),
                self._analyze_structure(y, sr),
            ]
            
            results = await asyncio.gather(*tasks)
            
            # Combine results
            features = self._combine_features(*results)
            
            # Cache results
            self.cache[cache_key] = features
            
            return features
            
        except Exception as e:
            logger.error(f"Error analyzing {file_path}: {e}")
            raise
    
    async def _load_audio_async(self, file_path: str) -> Tuple[np.ndarray, int]:
        """Load audio file asynchronously"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._load_audio,
            file_path
        )
    
    def _load_audio(self, file_path: str) -> Tuple[np.ndarray, int]:
        """Load audio file with librosa"""
        y, sr = librosa.load(file_path, sr=self.sample_rate, mono=True)
        return y, sr
    
    async def _analyze_rhythm(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze rhythmic features"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._rhythm_analysis,
            y, sr
        )
    
    def _rhythm_analysis(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract rhythm features"""
        # Tempo and beat tracking
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
        
        # Onset detection
        onset_env = librosa.onset.onset_strength(y=y, sr=sr)
        
        # Tempo stability
        tempo_stability = self._calculate_tempo_stability(onset_env, sr)
        
        # Danceability (based on tempo, beat strength, and regularity)
        danceability = self._calculate_danceability(tempo, beats, onset_env)
        
        return {
            'bpm': float(tempo),
            'beat_frames': beats,
            'onset_strength': onset_env,
            'tempo_stability': tempo_stability,
            'danceability': danceability
        }
    
    async def _analyze_harmony(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze harmonic features"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._harmony_analysis,
            y, sr
        )
    
    def _harmony_analysis(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract harmonic features"""
        # Chromagram
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
        
        # Key detection
        key = self._detect_key(chroma)
        
        # Harmonic complexity
        harmonic_complexity = self._calculate_harmonic_complexity(chroma)
        
        # Valence (musical positivity)
        valence = self._calculate_valence(chroma, key)
        
        return {
            'key': key,
            'chroma': chroma,
            'harmonic_complexity': harmonic_complexity,
            'valence': valence
        }
    
    async def _analyze_timbre(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze timbral features"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._timbre_analysis,
            y, sr
        )
    
    def _timbre_analysis(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract timbral features"""
        # MFCC
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
        
        # Spectral features
        spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
        spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
        
        # Zero crossing rate
        zcr = librosa.feature.zero_crossing_rate(y)[0]
        
        return {
            'mfcc': mfcc,
            'spectral_centroid': np.mean(spectral_centroid),
            'spectral_rolloff': np.mean(spectral_rolloff),
            'zero_crossing_rate': np.mean(zcr)
        }
    
    async def _analyze_dynamics(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze dynamic features"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._dynamics_analysis,
            y, sr
        )
    
    def _dynamics_analysis(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Extract dynamic features"""
        # RMS energy
        rms = librosa.feature.rms(y=y)[0]
        
        # Energy level (0-10 scale)
        energy = np.mean(rms) * 10
        energy = min(10, max(0, energy))
        
        # Loudness (LUFS approximation)
        loudness = self._calculate_loudness(y)
        
        # Dynamic range
        dynamic_range = self._calculate_dynamic_range(y)
        
        return {
            'energy': energy,
            'loudness': loudness,
            'dynamic_range': dynamic_range
        }
    
    async def _analyze_structure(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Analyze song structure"""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self.executor,
            self._structure_analysis,
            y, sr
        )
    
    def _structure_analysis(self, y: np.ndarray, sr: int) -> Dict[str, Any]:
        """Detect song segments"""
        # Segment boundaries
        boundaries = self._detect_segments(y, sr)
        
        # Convert to time segments
        segments = [(boundaries[i]/sr, boundaries[i+1]/sr) 
                   for i in range(len(boundaries)-1)]
        
        return {'segments': segments}
    
    def _calculate_tempo_stability(self, onset_env: np.ndarray, sr: int) -> float:
        """Calculate how stable the tempo is throughout the track"""
        # Analyze tempo variations in windows
        window_size = sr * 10  # 10-second windows
        hop_size = sr * 5      # 5-second hop
        
        tempos = []
        for i in range(0, len(onset_env) - window_size, hop_size):
            window = onset_env[i:i+window_size]
            tempo = librosa.beat.tempo(onset_envelope=window, sr=sr)[0]
            tempos.append(tempo)
        
        if len(tempos) > 1:
            stability = 1.0 - (np.std(tempos) / np.mean(tempos))
            return max(0, min(1, stability))
        return 1.0
    
    def _calculate_danceability(self, tempo: float, beats: np.ndarray, 
                               onset_env: np.ndarray) -> float:
        """Calculate danceability score"""
        # Factors: tempo range, beat regularity, onset strength
        
        # Ideal dance tempo range (110-140 BPM)
        tempo_score = 1.0 if 110 <= tempo <= 140 else 0.5
        
        # Beat regularity
        if len(beats) > 1:
            beat_intervals = np.diff(beats)
            beat_regularity = 1.0 - (np.std(beat_intervals) / np.mean(beat_intervals))
        else:
            beat_regularity = 0.5
        
        # Onset strength
        onset_score = np.mean(onset_env) / np.max(onset_env) if np.max(onset_env) > 0 else 0
        
        # Weighted average
        danceability = (tempo_score * 0.4 + beat_regularity * 0.4 + onset_score * 0.2)
        return max(0, min(1, danceability))
    
    def _detect_key(self, chroma: np.ndarray) -> str:
        """Detect musical key from chromagram"""
        # Krumhansl-Schmuckler key-finding algorithm
        key_templates = {
            'C': [1.0, 0.0, 0.5, 0.0, 0.7, 0.5, 0.0, 0.7, 0.0, 0.5, 0.0, 0.5],
            'C#': [0.5, 1.0, 0.0, 0.5, 0.0, 0.7, 0.5, 0.0, 0.7, 0.0, 0.5, 0.0],
            'D': [0.0, 0.5, 1.0, 0.0, 0.5, 0.0, 0.7, 0.5, 0.0, 0.7, 0.0, 0.5],
            'D#': [0.5, 0.0, 0.5, 1.0, 0.0, 0.5, 0.0, 0.7, 0.5, 0.0, 0.7, 0.0],
            'E': [0.0, 0.5, 0.0, 0.5, 1.0, 0.0, 0.5, 0.0, 0.7, 0.5, 0.0, 0.7],
            'F': [0.7, 0.0, 0.5, 0.0, 0.5, 1.0, 0.0, 0.5, 0.0, 0.7, 0.5, 0.0],
            'F#': [0.0, 0.7, 0.0, 0.5, 0.0, 0.5, 1.0, 0.0, 0.5, 0.0, 0.7, 0.5],
            'G': [0.5, 0.0, 0.7, 0.0, 0.5, 0.0, 0.5, 1.0, 0.0, 0.5, 0.0, 0.7],
            'G#': [0.7, 0.5, 0.0, 0.7, 0.0, 0.5, 0.0, 0.5, 1.0, 0.0, 0.5, 0.0],
            'A': [0.0, 0.7, 0.5, 0.0, 0.7, 0.0, 0.5, 0.0, 0.5, 1.0, 0.0, 0.5],
            'A#': [0.5, 0.0, 0.7, 0.5, 0.0, 0.7, 0.0, 0.5, 0.0, 0.5, 1.0, 0.0],
            'B': [0.0, 0.5, 0.0, 0.7, 0.5, 0.0, 0.7, 0.0, 0.5, 0.0, 0.5, 1.0],
        }
        
        chroma_mean = np.mean(chroma, axis=1)
        correlations = {}
        
        for key, template in key_templates.items():
            correlation = np.corrcoef(chroma_mean, template)[0, 1]
            correlations[key] = correlation
        
        # Best matching key
        best_key = max(correlations, key=correlations.get)
        
        # Check if minor (simplified)
        minor_correlation = np.corrcoef(chroma_mean, np.roll(chroma_mean, 3))[0, 1]
        if minor_correlation > correlations[best_key]:
            best_key += 'm'
        
        return best_key
    
    def _calculate_harmonic_complexity(self, chroma: np.ndarray) -> float:
        """Calculate harmonic complexity"""
        # Entropy of chroma distribution
        chroma_mean = np.mean(chroma, axis=1)
        chroma_norm = chroma_mean / np.sum(chroma_mean)
        entropy = -np.sum(chroma_norm * np.log2(chroma_norm + 1e-10))
        
        # Normalize to 0-1
        return entropy / np.log2(12)
    
    def _calculate_valence(self, chroma: np.ndarray, key: str) -> float:
        """Calculate musical valence (positivity)"""
        # Major keys generally more positive
        is_major = 'm' not in key
        base_valence = 0.6 if is_major else 0.4
        
        # Harmonic brightness
        brightness = np.mean(chroma[6:]) / np.mean(chroma[:6])
        
        valence = base_valence + (brightness - 1) * 0.2
        return max(0, min(1, valence))
    
    def _calculate_loudness(self, y: np.ndarray) -> float:
        """Calculate loudness (simplified LUFS)"""
        # RMS in dB
        rms = np.sqrt(np.mean(y**2))
        loudness_db = 20 * np.log10(rms + 1e-10)
        return loudness_db
    
    def _calculate_dynamic_range(self, y: np.ndarray) -> float:
        """Calculate dynamic range"""
        # Difference between peaks and average
        peaks = np.percentile(np.abs(y), 95)
        average = np.mean(np.abs(y))
        
        if average > 0:
            dynamic_range = 20 * np.log10(peaks / average)
            return dynamic_range
        return 0
    
    def _detect_segments(self, y: np.ndarray, sr: int) -> np.ndarray:
        """Detect song structure segments"""
        # Use spectral clustering for segmentation
        mfcc = librosa.feature.mfcc(y=y, sr=sr)
        
        # Self-similarity matrix
        similarity = librosa.segment.recurrence_matrix(mfcc, mode='affinity')
        
        # Detect boundaries
        boundaries = librosa.segment.agglomerative(mfcc, k=7)
        
        # Convert to samples
        boundaries = librosa.frames_to_samples(boundaries, hop_length=self.hop_length)
        
        return boundaries
    
    def _combine_features(self, *results) -> AudioFeatures:
        """Combine all analysis results into AudioFeatures"""
        rhythm, harmony, timbre, dynamics, structure = results
        
        return AudioFeatures(
            bpm=rhythm['bpm'],
            key=harmony['key'],
            energy=dynamics['energy'],
            danceability=rhythm['danceability'],
            valence=harmony['valence'],
            tempo_stability=rhythm['tempo_stability'],
            harmonic_complexity=harmony['harmonic_complexity'],
            spectral_centroid=timbre['spectral_centroid'],
            spectral_rolloff=timbre['spectral_rolloff'],
            zero_crossing_rate=timbre['zero_crossing_rate'],
            mfcc=timbre['mfcc'],
            chroma=harmony['chroma'],
            onset_strength=rhythm['onset_strength'],
            beat_frames=rhythm['beat_frames'],
            segments=structure['segments'],
            loudness=dynamics['loudness'],
            dynamic_range=dynamics['dynamic_range']
        )
    
    async def batch_analyze(self, file_paths: List[str], 
                           progress_callback=None) -> Dict[str, AudioFeatures]:
        """Analyze multiple files with progress reporting"""
        results = {}
        total = len(file_paths)
        
        for i, path in enumerate(file_paths):
            try:
                features = await self.analyze_file(path)
                results[path] = features
                
                if progress_callback:
                    progress_callback(i + 1, total, Path(path).name)
                    
            except Exception as e:
                logger.error(f"Failed to analyze {path}: {e}")
                results[path] = None
        
        return results
    
    def get_recommendations(self, features: AudioFeatures, 
                           library: List[AudioFeatures]) -> List[Tuple[str, float]]:
        """Get track recommendations based on audio features"""
        recommendations = []
        
        for track_path, track_features in library:
            if track_features:
                similarity = self._calculate_similarity(features, track_features)
                recommendations.append((track_path, similarity))
        
        # Sort by similarity
        recommendations.sort(key=lambda x: x[1], reverse=True)
        
        return recommendations[:10]  # Top 10 recommendations
    
    def _calculate_similarity(self, f1: AudioFeatures, f2: AudioFeatures) -> float:
        """Calculate similarity between two tracks"""
        # Weighted feature comparison
        bpm_diff = abs(f1.bpm - f2.bpm) / 200
        key_match = 1.0 if f1.key == f2.key else 0.5
        energy_diff = abs(f1.energy - f2.energy) / 10
        danceability_diff = abs(f1.danceability - f2.danceability)
        valence_diff = abs(f1.valence - f2.valence)
        
        similarity = (
            (1 - bpm_diff) * 0.3 +
            key_match * 0.2 +
            (1 - energy_diff) * 0.2 +
            (1 - danceability_diff) * 0.15 +
            (1 - valence_diff) * 0.15
        )
        
        return max(0, min(1, similarity))