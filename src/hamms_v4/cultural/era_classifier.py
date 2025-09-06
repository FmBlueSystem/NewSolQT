"""
Musical Era Classifier for HAMMS V4
Identifies the musical period and temporal context of tracks
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class MusicalEra:
    """Represents a detected musical era/period"""
    decade: str
    confidence: float
    year_range: Tuple[int, int]
    characteristics: List[str]
    production_markers: List[str]
    cultural_context: str


class EraClassifier:
    """
    Advanced musical era classification system
    Analyzes production techniques, sonic characteristics, and stylistic elements
    """
    
    # Comprehensive musical era database with production and sonic markers
    MUSICAL_ERAS = {
        '1950s': {
            'years': (1950, 1959),
            'genres': {'swing', 'early_rock', 'doo_wop', 'rhythm_blues', 'bebop', 'cool_jazz'},
            'production': {
                'recording': 'mono',
                'dynamics': 'limited_compression',
                'frequency_range': (80, 8000),  # Hz
                'tape_saturation': True,
                'reverb_type': 'chamber'
            },
            'characteristics': [
                'tube_warmth', 'analog_tape', 'live_recording', 'minimal_overdubs',
                'natural_room_sound', 'vintage_microphones'
            ],
            'instruments': ['upright_bass', 'acoustic_drums', 'horn_section', 'piano'],
            'cultural_markers': ['post_war_optimism', 'birth_of_rock', 'jazz_golden_age']
        },
        '1960s': {
            'years': (1960, 1969),
            'genres': {'rock', 'motown', 'folk_rock', 'psychedelic', 'soul', 'british_invasion'},
            'production': {
                'recording': 'stereo_emerging',
                'dynamics': 'moderate_compression',
                'frequency_range': (60, 12000),
                'effects': ['spring_reverb', 'tape_delay', 'fuzz'],
                'multitrack': '4-track'
            },
            'characteristics': [
                'wall_of_sound', 'backbeat', 'vocal_harmonies', 'guitar_driven',
                'experimental_studio', 'psychedelic_effects'
            ],
            'instruments': ['electric_guitar', 'hammond_organ', 'mellotron', 'sitar'],
            'cultural_markers': ['counterculture', 'civil_rights', 'british_invasion', 'woodstock']
        },
        '1970s': {
            'years': (1970, 1979),
            'genres': {'disco', 'funk', 'punk', 'prog_rock', 'heavy_metal', 'new_wave'},
            'production': {
                'recording': 'multitrack_24',
                'dynamics': 'increased_compression',
                'frequency_range': (40, 15000),
                'effects': ['phaser', 'flanger', 'chorus', 'plate_reverb'],
                'synthesis': 'analog_synths'
            },
            'characteristics': [
                'lush_production', 'extended_solos', 'concept_albums', 'disco_strings',
                'punk_rawness', 'prog_complexity'
            ],
            'instruments': ['moog_synthesizer', 'fender_rhodes', 'talk_box', 'wah_pedal'],
            'cultural_markers': ['disco_era', 'punk_rebellion', 'stadium_rock', 'oil_crisis']
        },
        '1980s': {
            'years': (1980, 1989),
            'genres': {'new_wave', 'synthpop', 'hair_metal', 'hip_hop', 'house', 'post_punk'},
            'production': {
                'recording': 'digital_emerging',
                'dynamics': 'gated_reverb',
                'frequency_range': (30, 18000),
                'effects': ['digital_reverb', 'gated_drums', 'chorus', 'digital_delay'],
                'synthesis': 'digital_synths',
                'drum_machines': True
            },
            'characteristics': [
                'big_drums', 'synth_heavy', 'power_ballads', 'mtv_ready', 'sampling',
                'drum_machines', 'dx7_piano'
            ],
            'instruments': ['linn_drum', 'roland_808', 'yamaha_dx7', 'fairlight_cmi'],
            'cultural_markers': ['mtv_launch', 'cold_war', 'excess_culture', 'digital_revolution']
        },
        '1990s': {
            'years': (1990, 1999),
            'genres': {'grunge', 'hip_hop', 'britpop', 'rave', 'nu_metal', 'trip_hop', 'gangsta_rap'},
            'production': {
                'recording': 'digital_standard',
                'dynamics': 'loudness_war_begins',
                'frequency_range': (20, 20000),
                'effects': ['auto_tune_early', 'bit_crushing', 'vinyl_simulation'],
                'sampling': 'widespread',
                'daw': 'emerging'
            },
            'characteristics': [
                'alternative_rock', 'lo_fi_aesthetic', 'turntablism', 'wall_of_guitars',
                'trip_hop_atmosphere', 'rave_culture'
            ],
            'instruments': ['akai_mpc', 'roland_909', 'turntables', 'seven_string_guitar'],
            'cultural_markers': ['internet_age', 'gen_x', 'seattle_sound', 'electronic_revolution']
        },
        '2000s': {
            'years': (2000, 2009),
            'genres': {'nu_metal', 'emo', 'crunk', 'dubstep', 'indie_rock', 'electro_house', 'ringtone_rap'},
            'production': {
                'recording': 'fully_digital',
                'dynamics': 'loudness_war_peak',
                'frequency_range': (20, 20000),
                'effects': ['auto_tune_heavy', 'side_chain', 'bit_crushing', 'glitch'],
                'plugins': 'vst_revolution',
                'streaming': 'emerging'
            },
            'characteristics': [
                'brick_wall_limiting', 'auto_tuned_vocals', 'myspace_bands', 'blog_house',
                'southern_trap', 'screamo'
            ],
            'instruments': ['software_synths', 'midi_controllers', 'laptop_production'],
            'cultural_markers': ['social_media', 'ipod_era', 'file_sharing', 'reality_tv']
        },
        '2010s': {
            'years': (2010, 2019),
            'genres': {'edm', 'trap', 'indie_folk', 'k_pop', 'mumble_rap', 'future_bass', 'bedroom_pop'},
            'production': {
                'recording': 'home_studio',
                'dynamics': 'streaming_optimized',
                'frequency_range': (20, 20000),
                'effects': ['vocal_chops', 'future_garage', 'trap_rolls'],
                'mastering': 'loudness_normalization',
                'distribution': 'streaming_dominant'
            },
            'characteristics': [
                'drop_culture', 'trap_hi_hats', 'indie_aesthetic', 'k_pop_production',
                'soundcloud_rap', 'spotify_playlists'
            ],
            'instruments': ['ableton_push', 'serum_synth', 'splice_samples', 'autotune_standard'],
            'cultural_markers': ['streaming_era', 'edm_festivals', 'viral_culture', 'smartphone_age']
        },
        '2020s': {
            'years': (2020, 2029),
            'genres': {'hyperpop', 'drill', 'afrobeats', 'bedroom_pop', 'phonk', 'rage', 'pluggnb'},
            'production': {
                'recording': 'bedroom_diy',
                'dynamics': 'platform_specific',
                'frequency_range': (20, 20000),
                'effects': ['ai_mastering', 'tiktok_optimization', 'spatial_audio'],
                'ai_tools': True,
                'format': 'dolby_atmos'
            },
            'characteristics': [
                'tiktok_ready', 'genre_fluid', 'nostalgia_mining', 'ai_assisted',
                'micro_genres', 'playlist_culture'
            ],
            'instruments': ['ai_generators', 'mobile_daws', 'virtual_instruments'],
            'cultural_markers': ['pandemic_era', 'tiktok_dominance', 'ai_revolution', 'metaverse']
        }
    }
    
    def __init__(self):
        """Initialize the era classifier"""
        self.current_year = datetime.now().year
        
    def classify_era(
        self,
        audio_features: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None
    ) -> MusicalEra:
        """
        Classify the musical era of a track
        
        Args:
            audio_features: Extracted audio features
            metadata: Optional metadata (release year, genre, etc.)
            
        Returns:
            Detected musical era with confidence score
        """
        # If we have explicit year metadata, use it as strong signal
        if metadata and 'year' in metadata:
            try:
                year = int(metadata['year'])
                if 1950 <= year <= self.current_year:
                    return self._classify_by_year(year, audio_features)
            except (ValueError, TypeError):
                pass
        
        # Otherwise, analyze production characteristics
        era_scores = {}
        
        for decade, characteristics in self.MUSICAL_ERAS.items():
            score = self._calculate_era_score(audio_features, characteristics, metadata)
            era_scores[decade] = score
        
        # Find best matching era
        best_era = max(era_scores, key=era_scores.get)
        confidence = era_scores[best_era]
        
        return self._create_era_result(best_era, confidence, audio_features)
    
    def _classify_by_year(
        self,
        year: int,
        audio_features: Dict[str, Any]
    ) -> MusicalEra:
        """Classify based on known year with production verification"""
        # Find the decade
        decade = f"{(year // 10) * 10}s"
        
        if decade not in self.MUSICAL_ERAS:
            # Handle pre-1950s or future
            if year < 1950:
                decade = '1950s'
            else:
                decade = '2020s'
        
        era_data = self.MUSICAL_ERAS[decade]
        
        # Verify production matches the era
        production_score = self._verify_production_era(audio_features, era_data['production'])
        
        # High confidence if year is known and production matches
        confidence = 0.9 if production_score > 0.6 else 0.7
        
        return self._create_era_result(decade, confidence, audio_features)
    
    def _calculate_era_score(
        self,
        audio_features: Dict[str, Any],
        era_characteristics: Dict[str, Any],
        metadata: Optional[Dict[str, Any]]
    ) -> float:
        """Calculate matching score for a specific era"""
        scores = []
        weights = []
        
        # Production characteristics (most important)
        if 'production_features' in audio_features:
            prod_score = self._match_production(
                audio_features['production_features'],
                era_characteristics['production']
            )
            scores.append(prod_score)
            weights.append(0.35)
        
        # Genre matching
        if metadata and 'genre' in metadata:
            genre_score = self._match_era_genre(
                metadata['genre'],
                era_characteristics['genres']
            )
            scores.append(genre_score)
            weights.append(0.25)
        
        # Sonic characteristics
        if 'spectral_features' in audio_features:
            sonic_score = self._match_sonic_characteristics(
                audio_features['spectral_features'],
                era_characteristics
            )
            scores.append(sonic_score)
            weights.append(0.2)
        
        # Instrumentation
        if 'instrument_detection' in audio_features:
            instrument_score = self._match_era_instruments(
                audio_features['instrument_detection'],
                era_characteristics.get('instruments', [])
            )
            scores.append(instrument_score)
            weights.append(0.2)
        
        if not scores:
            return 0.0
        
        # Weighted average
        total_weight = sum(weights)
        weighted_score = sum(s * w for s, w in zip(scores, weights)) / total_weight
        
        return weighted_score
    
    def _match_production(
        self,
        production_features: Dict[str, Any],
        era_production: Dict[str, Any]
    ) -> float:
        """Match production characteristics with era-specific markers"""
        score = 0.0
        count = 0
        
        # Dynamic range matching
        if 'dynamics' in production_features and 'dynamics' in era_production:
            if self._match_dynamics(production_features['dynamics'], era_production['dynamics']):
                score += 1.0
            count += 1
        
        # Frequency range analysis
        if 'frequency_range' in production_features and 'frequency_range' in era_production:
            freq_score = self._match_frequency_range(
                production_features['frequency_range'],
                era_production['frequency_range']
            )
            score += freq_score
            count += 1
        
        # Recording format detection
        if 'channel_config' in production_features and 'recording' in era_production:
            if self._match_recording_format(
                production_features['channel_config'],
                era_production['recording']
            ):
                score += 0.8
            count += 1
        
        # Effects and processing
        if 'detected_effects' in production_features and 'effects' in era_production:
            effect_score = self._match_effects(
                production_features['detected_effects'],
                era_production['effects']
            )
            score += effect_score
            count += 1
        
        return score / count if count > 0 else 0.0
    
    def _match_dynamics(self, detected: str, expected: str) -> bool:
        """Match dynamic characteristics"""
        dynamics_map = {
            'limited_compression': ['low', 'minimal', 'natural'],
            'moderate_compression': ['moderate', 'balanced'],
            'increased_compression': ['high', 'compressed'],
            'gated_reverb': ['gated', 'punchy'],
            'loudness_war_begins': ['loud', 'compressed'],
            'loudness_war_peak': ['brickwall', 'hypercompressed'],
            'streaming_optimized': ['normalized', 'integrated'],
            'platform_specific': ['optimized', 'adaptive']
        }
        
        if expected in dynamics_map:
            return any(keyword in detected.lower() for keyword in dynamics_map[expected])
        
        return False
    
    def _match_frequency_range(
        self,
        detected_range: Tuple[float, float],
        expected_range: Tuple[float, float]
    ) -> float:
        """Match frequency range characteristics"""
        detected_low, detected_high = detected_range
        expected_low, expected_high = expected_range
        
        # Calculate overlap percentage
        overlap_low = max(detected_low, expected_low)
        overlap_high = min(detected_high, expected_high)
        
        if overlap_high <= overlap_low:
            return 0.0
        
        overlap = overlap_high - overlap_low
        expected_span = expected_high - expected_low
        
        return min(1.0, overlap / expected_span)
    
    def _match_recording_format(self, detected: str, expected: str) -> bool:
        """Match recording format characteristics"""
        format_map = {
            'mono': ['mono', '1.0'],
            'stereo_emerging': ['stereo', 'early_stereo'],
            'multitrack_24': ['multitrack', '24_track'],
            'digital_emerging': ['digital', 'early_digital'],
            'digital_standard': ['digital', 'dat'],
            'fully_digital': ['digital', 'hd'],
            'home_studio': ['bedroom', 'home'],
            'bedroom_diy': ['diy', 'bedroom', 'lofi']
        }
        
        if expected in format_map:
            return any(keyword in detected.lower() for keyword in format_map[expected])
        
        return False
    
    def _match_effects(
        self,
        detected_effects: List[str],
        era_effects: List[str]
    ) -> float:
        """Match audio effects with era-specific processing"""
        if not era_effects:
            return 0.5  # Neutral if no specific effects expected
        
        matches = sum(1 for effect in era_effects if effect in detected_effects)
        return matches / len(era_effects)
    
    def _match_era_genre(self, detected_genre: str, era_genres: set) -> float:
        """Match genre with era-specific genres"""
        detected_lower = detected_genre.lower()
        
        # Direct match
        if detected_lower in era_genres:
            return 1.0
        
        # Partial match
        for genre in era_genres:
            if genre in detected_lower or detected_lower in genre:
                return 0.7
        
        # Genre family matching
        genre_families = {
            'rock': ['rock', 'metal', 'punk', 'grunge', 'indie'],
            'electronic': ['house', 'techno', 'edm', 'dubstep', 'trap'],
            'hip_hop': ['hip_hop', 'rap', 'trap', 'crunk'],
            'pop': ['pop', 'synthpop', 'k_pop', 'j_pop']
        }
        
        for family, members in genre_families.items():
            if any(m in detected_lower for m in members):
                if any(g in era_genres for g in members):
                    return 0.5
        
        return 0.0
    
    def _match_sonic_characteristics(
        self,
        spectral_features: Dict[str, Any],
        era_data: Dict[str, Any]
    ) -> float:
        """Match sonic/spectral characteristics with era"""
        score = 0.0
        count = 0
        
        # Check for era-specific characteristics
        if 'characteristics' in era_data:
            for characteristic in era_data['characteristics']:
                if self._has_sonic_characteristic(spectral_features, characteristic):
                    score += 1.0
                count += 1
        
        return score / count if count > 0 else 0.0
    
    def _has_sonic_characteristic(
        self,
        spectral_features: Dict[str, Any],
        characteristic: str
    ) -> bool:
        """Check if spectral features match a specific characteristic"""
        # Simplified characteristic detection
        characteristic_map = {
            'tube_warmth': lambda f: f.get('harmonic_distortion', 0) > 0.02,
            'analog_tape': lambda f: f.get('tape_saturation', 0) > 0.3,
            'wall_of_sound': lambda f: f.get('density', 0) > 0.7,
            'big_drums': lambda f: f.get('drum_prominence', 0) > 0.6,
            'lo_fi_aesthetic': lambda f: f.get('noise_floor', 0) > 0.1,
            'brick_wall_limiting': lambda f: f.get('peak_to_rms', 0) < 6,
            'tiktok_ready': lambda f: f.get('loudness_lufs', -20) > -14
        }
        
        if characteristic in characteristic_map:
            return characteristic_map[characteristic](spectral_features)
        
        return False
    
    def _match_era_instruments(
        self,
        detected_instruments: List[str],
        era_instruments: List[str]
    ) -> float:
        """Match detected instruments with era-specific instruments"""
        if not era_instruments:
            return 0.5
        
        matches = sum(1 for inst in era_instruments if inst in detected_instruments)
        return matches / len(era_instruments)
    
    def _verify_production_era(
        self,
        audio_features: Dict[str, Any],
        production_specs: Dict[str, Any]
    ) -> float:
        """Verify if production matches the claimed era"""
        if 'production_features' not in audio_features:
            return 0.5
        
        return self._match_production(
            audio_features['production_features'],
            production_specs
        )
    
    def _create_era_result(
        self,
        decade: str,
        confidence: float,
        audio_features: Dict[str, Any]
    ) -> MusicalEra:
        """Create a MusicalEra result object"""
        era_data = self.MUSICAL_ERAS[decade]
        
        # Extract detected characteristics
        detected_chars = []
        if 'production_features' in audio_features:
            prod_features = audio_features['production_features']
            if prod_features.get('analog_warmth', 0) > 0.5:
                detected_chars.append('analog_warmth')
            if prod_features.get('digital_clarity', 0) > 0.5:
                detected_chars.append('digital_production')
        
        # Extract production markers
        production_markers = []
        if 'detected_effects' in audio_features.get('production_features', {}):
            production_markers = audio_features['production_features']['detected_effects']
        
        # Generate cultural context
        cultural_context = self._generate_cultural_context(decade, era_data)
        
        return MusicalEra(
            decade=decade,
            confidence=confidence,
            year_range=era_data['years'],
            characteristics=detected_chars + list(era_data.get('characteristics', []))[:3],
            production_markers=production_markers,
            cultural_context=cultural_context
        )
    
    def _generate_cultural_context(self, decade: str, era_data: Dict[str, Any]) -> str:
        """Generate descriptive cultural context for the era"""
        markers = era_data.get('cultural_markers', [])
        
        if not markers:
            return f"Music from the {decade}"
        
        context_templates = {
            '1950s': "Post-war era marked by {}, featuring {}",
            '1960s': "Revolutionary period of {} and {}, defined by {}",
            '1970s': "Era of {} and {}, characterized by {}",
            '1980s': "Digital revolution with {}, {} culture, and {}",
            '1990s': "Alternative culture of {} and {}, birth of {}",
            '2000s': "Digital age of {} and {}, dominated by {}",
            '2010s': "Streaming era with {} and {}, shaped by {}",
            '2020s': "Post-pandemic {} era, defined by {} and {}"
        }
        
        template = context_templates.get(decade, "Musical period featuring {}, {}, and {}")
        
        # Format with available markers
        marker_str = markers[:3] if len(markers) >= 3 else markers + ['musical innovation'] * (3 - len(markers))
        
        return template.format(*[m.replace('_', ' ') for m in marker_str])
    
    def get_temporal_context(self, era: MusicalEra) -> Dict[str, Any]:
        """Get detailed temporal context for the detected era"""
        return {
            'decade': era.decade,
            'year_range': era.year_range,
            'confidence': era.confidence,
            'is_contemporary': era.decade == '2020s',
            'is_vintage': era.year_range[1] < 1980,
            'is_classic': 1960 <= era.year_range[0] <= 1990,
            'production_era': self._get_production_era(era.decade),
            'cultural_significance': era.cultural_context,
            'key_characteristics': era.characteristics[:5]
        }
    
    def _get_production_era(self, decade: str) -> str:
        """Categorize production era"""
        production_eras = {
            '1950s': 'analog_mono',
            '1960s': 'analog_multitrack',
            '1970s': 'analog_golden_age',
            '1980s': 'digital_emergence',
            '1990s': 'digital_transition',
            '2000s': 'digital_loudness',
            '2010s': 'streaming_optimized',
            '2020s': 'ai_assisted'
        }
        
        return production_eras.get(decade, 'unknown')