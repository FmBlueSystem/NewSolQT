"""Complete metadata enrichment using OpenAI for deep musical analysis post-HAMMS."""

import os
import json
import sqlite3
from typing import Dict, Optional, Any, List, Tuple
from pathlib import Path
from datetime import datetime
import re
from utils.logger import setup_logger

logger = setup_logger(__name__)

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    logger.warning("OpenAI not installed. Install with: pip install openai")


class MetadataEnrichmentOpenAI:
    """
    Complete metadata enrichment using OpenAI GPT-4 for comprehensive music analysis.
    This runs AFTER HAMMS analysis to add contextual and semantic information.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4"):
        """
        Initialize the enrichment system.
        
        Args:
            api_key: OpenAI API key. If not provided, looks for OPENAI_API_KEY env var
            model: Model to use (gpt-4, gpt-3.5-turbo, etc.)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        
        if not OPENAI_AVAILABLE:
            raise ImportError("OpenAI library is required. Install with: pip install openai")
        
        if not self.api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or pass api_key parameter.")
        
        self.client = openai.OpenAI(api_key=self.api_key)
        self.enabled = True
        logger.info(f"OpenAI enrichment enabled with model: {model}")
    
    def enrich_track(self, track_data: Dict[str, Any], hamms_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enrich a single track with comprehensive metadata using OpenAI.
        
        Args:
            track_data: Basic track metadata (title, artist, album, etc.)
            hamms_data: HAMMS analysis results (BPM, key, energy, etc.)
            
        Returns:
            Enriched metadata dictionary
        """
        if not self.enabled:
            raise RuntimeError("OpenAI enrichment is not enabled. Check API key configuration.")
        
        try:
            # Prepare comprehensive prompt
            prompt = self._build_enrichment_prompt(track_data, hamms_data)
            
            # Make API call
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system", 
                        "content": """You are a historically-accurate music analyst, DJ, and musicologist. 
CRITICAL: Respect genre chronology and enforce temporal validation. Provide only valid JSON, no prose."""
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,  # Low temperature for consistency
                max_tokens=2000
            )
            
            # Parse response
            result_text = response.choices[0].message.content.strip()
            
            # Try to extract and parse JSON from response
            enriched_data = None
            
            # First try: Look for JSON block
            json_match = re.search(r'\{.*\}', result_text, re.DOTALL)
            if json_match:
                try:
                    # Clean up common JSON errors
                    json_str = json_match.group()
                    # Remove trailing commas before closing braces/brackets
                    json_str = re.sub(r',\s*([}\]])', r'\1', json_str)
                    # Fix true/false literals
                    json_str = re.sub(r'\btrue\b', 'true', json_str, flags=re.IGNORECASE)
                    json_str = re.sub(r'\bfalse\b', 'false', json_str, flags=re.IGNORECASE)
                    # Fix null literals
                    json_str = re.sub(r'\bnull\b', 'null', json_str, flags=re.IGNORECASE)
                    # Remove comments
                    json_str = re.sub(r'//.*?\n', '', json_str)
                    # Fix unquoted keys (basic approach)
                    json_str = re.sub(r'(\w+):', r'"\1":', json_str)
                    # Fix already quoted keys to avoid double quotes
                    json_str = re.sub(r'""(\w+)"":', r'"\1":', json_str)
                    enriched_data = json.loads(json_str)
                except json.JSONDecodeError as e:
                    logger.warning(f"Failed to parse JSON response: {e}")
                    logger.debug(f"Problematic JSON: {json_str[:200]}...")
            
            # Fallback: Try parsing the whole response
            if not enriched_data:
                try:
                    enriched_data = json.loads(result_text)
                except json.JSONDecodeError as e:
                    # Try one more time with aggressive cleaning
                    try:
                        # Extract just the JSON object, ignoring everything else
                        clean_json = re.sub(r'^[^{]*', '', result_text)
                        clean_json = re.sub(r'}[^}]*$', '}', clean_json)
                        # Remove any remaining problematic characters
                        clean_json = clean_json.replace('\n', ' ').replace('\r', '')
                        enriched_data = json.loads(clean_json)
                    except:
                        # If all parsing attempts fail, raise an error (no fallback)
                        logger.error(f"Failed to parse OpenAI response as JSON: {e}")
                        logger.error(f"Response was: {result_text[:500]}...")
                        raise ValueError(f"OpenAI returned invalid JSON response: {e}")
            
            # Add metadata about the enrichment
            enriched_data["enrichment_metadata"] = {
                "method": "openai",
                "model": self.model,
                "timestamp": datetime.now().isoformat(),
                "version": "2.0"
            }
            
            return enriched_data
            
        except Exception as e:
            logger.error(f"OpenAI enrichment failed: {e}")
            raise  # Re-raise the exception, no fallback
    
    def _build_enrichment_prompt(self, track_data: Dict[str, Any], hamms_data: Dict[str, Any]) -> str:
        """Build temporally strict prompt for historically-accurate genre classification."""
        
        # Extract key information
        title = track_data.get("title", "Unknown")
        artist = track_data.get("artist", "Unknown")
        album = track_data.get("album", "")
        year = track_data.get("year", "")
        duration = track_data.get("duration", 0)
        
        # HAMMS data
        bpm = hamms_data.get("bpm", 0)
        key = hamms_data.get("key", "")
        energy = hamms_data.get("energy_level", 0)
        # Compute Camelot from key when possible
        camelot = ""
        try:
            from utils.music_keys import to_camelot
            if key:
                camelot = to_camelot(key) or ""
            elif track_data.get('initial_key'):
                camelot = to_camelot(track_data.get('initial_key')) or ""
            elif track_data.get('camelot_key'):
                camelot = track_data.get('camelot_key')
        except Exception:
            camelot = track_data.get('camelot_key', "")
        
        # Find lyrics if available
        lyrics_snippet = self._get_lyrics_snippet(track_data.get("file_path", ""))
        
        # Build GENRE_TIMELINE header
        genre_timeline = {
            "Jazz": 1920, "Blues": 1920, "Soul": 1950, "R&B": 1940, "Rock": 1950, "Pop": 1950, "Funk": 1965, "Disco": 1973,
            "Electronic": 1970, "Synthpop": 1978, "New Wave": 1978, "Post-disco": 1980, "Boogie": 1980, "Hip-Hop": 1979, "Electro": 1982,
            "House": 1985, "Acid House": 1987, "Techno": 1988, "Deep House": 1988,
            "Trance": 1990, "Hardcore": 1991, "Jungle": 1993, "Drum & Bass": 1995, "UK Garage": 1995, "Tech House": 1996, "Progressive House": 1992, "Trip-Hop": 1991,
            "Dubstep": 2000, "Grime": 2002, "Electro House": 2004, "Progressive Trance": 2000, "Minimal Techno": 2000, "Reggaeton": 1990,
            "Trap": 2012, "Future Bass": 2013, "Future House": 2013, "Tropical House": 2014, "Slap House": 2019, "Phonk": 2018
        }

        # Compose prompt per user's temporal validation spec
        prompt = f"""
SYSTEM
You are a historically-accurate music analyst. CRITICAL: Respect genre chronology.

GENRE_TIMELINE - Strict temporal availability (first year usable):
{json.dumps(genre_timeline, ensure_ascii=False)}

TEMPORAL VALIDATION RULES:
1. NEVER assign a genre that didn't exist when the track was produced
2. If year < genre_origin_year, that genre is INVALID
3. For tracks from 1970-1984: NO House, NO Techno, NO Trance
4. For tracks from 1985-1989: House OK, but NO Trance, NO Drum & Bass
5. For tracks pre-2000: NO Dubstep, NO Trap, NO Future genres

Genre Timeline Reference:
- Pre-1985: Disco, Funk, Soul, R&B, Rock, Pop, New Wave, Synthpop, Electronic
- 1985-1989: + House (Chicago), Acid House, early Techno (Detroit)
- 1990-1999: + Trance, Jungle, Drum & Bass, UK Garage, Tech House
- 2000-2009: + Dubstep, Electro House, Minimal Techno, Grime
- 2010-2019: + Trap, Future Bass, Future House, Tropical House
- 2020+: All modern variants available

Historical Context Examples:
- 1979 track with 4/4 beat, 120 BPM → "Disco" NOT "House"
- 1983 electronic track → "Synthpop" or "Electro" NOT "Techno"
- 1987 Chicago track → "House" or "Acid House" OK
- 1994 breakbeat track → "Jungle" NOT "Drum & Bass" (too early)

When analyzing:
Year: {year} ← This determines available genres!

If track year is 1985 and sounds like House → classify as "Disco" or "Post-disco"
If track year is 1975 and electronic → classify as "Electronic" or "Experimental"

USER
Analyze: {title} - {artist}
YEAR: {year} ← CRITICAL for classification
BPM: {bpm} | Key: {key} | Camelot: {camelot} | Energy: {energy}/10

Return historically-accurate classification considering the year {year}:
{{
  "classification": {{
    "primary_genre": "MUST exist in year {year}",
    "subgenre": "period-appropriate style",
    "era_context": "accurate to {year}",
    "confidence": 0.00-1.00
  }},
  "temporal_validation": {{
    "year_analyzed": {year},
    "genres_available_in_this_year": ["list valid genres for {year}"],
    "classification_rationale": "why this genre fits the era"
  }}
}}
"""
        
        return prompt
    
    
    def _get_lyrics_snippet(self, file_path: str, max_lines: int = 8) -> Optional[str]:
        """Get a snippet of lyrics from associated .lrc file if available."""
        if not file_path:
            return None
        
        audio_path = Path(file_path)
        lrc_path = audio_path.with_suffix('.lrc')
        
        if lrc_path.exists():
            try:
                with open(lrc_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    # Clean LRC timestamps and get first few lines
                    clean_lines = []
                    for line in lines[:max_lines * 2]:  # Read more to account for timestamps
                        cleaned = re.sub(r'\[\d+:\d+\.\d+\]', '', line).strip()
                        if cleaned and not cleaned.startswith('['):
                            clean_lines.append(cleaned)
                        if len(clean_lines) >= max_lines:
                            break
                    return '\n'.join(clean_lines)
            except Exception as e:
                logger.debug(f"Could not read lyrics: {e}")
        
        return None
    
    
    def batch_enrich(self, db_path: str, limit: Optional[int] = None) -> int:
        """
        Enrich multiple tracks from database that don't have AI analysis yet.
        
        Args:
            db_path: Path to the music database
            limit: Maximum number of tracks to process
            
        Returns:
            Number of tracks enriched
        """
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            # Find tracks that need enrichment (have HAMMS but no AI analysis)
            query = """
                SELECT t.*, h.bpm, h.initial_key, h.energy_level
                FROM tracks t
                LEFT JOIN hamms_advanced h ON t.id = h.track_id
                LEFT JOIN ai_analysis a ON t.id = a.track_id
                WHERE h.track_id IS NOT NULL AND a.track_id IS NULL
            """
            if limit:
                query += f" LIMIT {limit}"
            
            tracks = cursor.execute(query).fetchall()
            enriched_count = 0
            
            for track in tracks:
                try:
                    # Prepare track data
                    track_data = dict(track)
                    hamms_data = {
                        "bpm": track["bpm"],
                        "key": track["initial_key"],
                        "energy_level": track["energy_level"]
                    }
                    
                    # Enrich with OpenAI
                    enriched = self.enrich_track(track_data, hamms_data)
                    
                    # Store in ai_analysis table
                    self._store_enrichment(conn, track["id"], enriched)
                    enriched_count += 1
                    
                    logger.info(f"Enriched track {track['id']}: {track['title']}")
                    
                except Exception as e:
                    logger.error(f"Failed to enrich track {track['id']}: {e}")
                    continue
            
            conn.commit()
            return enriched_count
            
        finally:
            conn.close()
    
    def _store_enrichment(self, conn: sqlite3.Connection, track_id: int, enriched_data: Dict[str, Any]):
        """Store enriched data in the ai_analysis table."""
        
        # Extract and format data for storage with normalization
        def _norm_genre(g: Any, sub: Any = None) -> Optional[str]:
            if not g:
                return None
            s = g
            if isinstance(s, dict):
                s = s.get('primary') or s.get('genre') or s.get('name')
            if not s:
                return None
            s = str(s).strip()
            m = s.lower()
            mapping = {
                'pop disco': 'Disco',
                'disco pop': 'Disco',
                'dance pop': 'Dance',
                'rnb': 'R&B',
                'rhythm and blues': 'R&B',
                'softrock': 'Soft Rock',
                'soft rock': 'Soft Rock',
            }
            # If subgenre signals disco family, choose Boogie for mid-tempo, else Disco
            try:
                sub_s = None
                if isinstance(sub, dict):
                    sub_s = sub.get('subgenre') or sub.get('secondary')
                elif isinstance(sub, str):
                    sub_s = sub
                if sub_s:
                    sm = str(sub_s).lower()
                    if 'boogie' in sm:
                        return 'Boogie'
                    if 'post-disco' in sm or 'disco' in sm:
                        return 'Disco'
                # Also force Disco if primary contains those cues
                if 'boogie' in m:
                    return 'Boogie'
                if 'post-disco' in m:
                    return 'Disco'
            except Exception:
                pass
            return mapping.get(m, s)

        def _norm_sub(g: Any) -> Optional[str]:
            if isinstance(g, dict):
                val = g.get('subgenre') or g.get('secondary')
            else:
                val = None
            if not val:
                return None
            val = str(val).strip()
            m = val.lower()
            mapping = {
                'pop disco': 'Disco',
                'disco pop': 'Disco',
                'dance pop': 'Dance',
            }
            return mapping.get(m, val)

        # Support both the comprehensive schema and the temporal 'classification' schema
        if 'classification' in enriched_data and isinstance(enriched_data['classification'], dict):
            cls = enriched_data['classification']
            # Build a pseudo-genre dict from classification
            genre_data = {
                'primary': cls.get('primary_genre'),
                'subgenre': cls.get('subgenre')
            }
            # Also inject era into a context-like dict
            context_data = { 'era': cls.get('era_context') }
            mood_data = {}
            use_cases = {}
            lyrics_data = {}
        else:
            genre_data = enriched_data.get("genre", {})
            mood_data = enriched_data.get("mood_analysis", {})
            context_data = enriched_data.get("context", {})
            use_cases = enriched_data.get("use_cases", {})
            lyrics_data = enriched_data.get("lyrics_analysis", {})
        
        cursor = conn.cursor()
        # Optional temporal validation block
        temporal_json = None
        try:
            if 'temporal_validation' in enriched_data:
                temporal_json = json.dumps(enriched_data.get('temporal_validation', {}))
        except Exception:
            temporal_json = None

        # HAMMS validator (compute our own validation summary)
        hamms_validation = None
        try:
            from ai_analysis.hamms_validator import validate_hamms_genre_compatibility
            hamms_validation = validate_hamms_genre_compatibility(
                {
                    'bpm': hamms_data.get('bpm') if 'hamms_data' in locals() else None,
                    'energy_level': hamms_data.get('energy_level') if 'hamms_data' in locals() else None,
                },
                enriched_data
            )
        except Exception:
            hamms_validation = None

        cursor.execute("""
            INSERT OR REPLACE INTO ai_analysis (
                track_id, genre, subgenre, mood, 
                language, explicit, era, tags,
                context_tags, quality_metrics, ai_version,
                analysis_date, temporal_validation, hamms_validation
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            track_id,
            _norm_genre(genre_data, genre_data),
            _norm_sub(genre_data),
            mood_data.get("primary_mood"),
            lyrics_data.get("language"),
            1 if lyrics_data.get("explicit_content") else 0,
            context_data.get("era"),
            json.dumps(enriched_data.get("tags", [])),
            json.dumps(use_cases),
            json.dumps(enriched_data.get("quality_score", {})),
            enriched_data.get("enrichment_metadata", {}).get("version", "2.0"),
            datetime.now().isoformat(),
            temporal_json,
            json.dumps(hamms_validation) if hamms_validation is not None else None
        ))
