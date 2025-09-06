#!/usr/bin/env python3
"""
Metadata extractor for audio files
Extracts metadata and artwork from audio files
"""

import os
from pathlib import Path
from io import BytesIO
from PyQt6.QtGui import QPixmap, QImage
from PyQt6.QtCore import QByteArray, QBuffer, QIODevice, Qt
from utils.logger import setup_logger
logger = setup_logger(__name__)
import base64


class MetadataExtractor:
    """Extract metadata and artwork from audio files"""
    
    # --------- Lightweight scanning and basic extraction (no writes) ---------
    
    @staticmethod
    def list_audio_files(paths, recursive: bool = True):
        """Yield audio file paths under the given path(s).
        Uses SUPPORTED_AUDIO_EXTS when available; otherwise common defaults.
        """
        try:
            from utils.constants import SUPPORTED_AUDIO_EXTS
            exts = set(SUPPORTED_AUDIO_EXTS)
        except Exception:
            exts = {'.mp3', '.flac', '.m4a', '.mp4', '.wav', '.aiff', '.aif', '.ogg'}
        if isinstance(paths, (str, Path)):
            paths = [paths]
        for p in paths:
            p = Path(p)
            if not p.exists():
                continue
            if p.is_file():
                if p.suffix.lower() in exts:
                    yield str(p)
                continue
            # Directory
            if recursive:
                it = p.rglob('*')
            else:
                it = p.glob('*')
            for f in it:
                if f.is_file() and f.suffix.lower() in exts:
                    yield str(f)

    @staticmethod
    def compute_file_hash(file_path: str, method: str = 'sha1', chunk_size: int = 1024 * 1024) -> str:
        """Compute a reproducible hash from the file contents for duplicate detection.
        Reads the file in chunks (never loads entire file into memory).
        """
        import hashlib
        h = hashlib.sha1() if method.lower() == 'sha1' else hashlib.md5()
        with open(file_path, 'rb') as fh:
            while True:
                chunk = fh.read(chunk_size)
                if not chunk:
                    break
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def extract_basic_metadata(file_path: str, with_fingerprint: bool = False) -> dict:
        """Minimal, read‑only metadata for import pipelines.
        Returns a small dict without modifying files:
        {title, artist, album, year, duration, filepath[, file_hash][, audio_fingerprint]}
        """
        # Start with defaults
        basic = {
            'title': None,
            'artist': None,
            'album': None,
            'year': None,
            'duration': None,
            'filepath': file_path,
        }
        try:
            from mutagen import File as MFile
            af = MFile(file_path)
            if af is not None:
                # Title/Artist/Album
                basic['title'] = MetadataExtractor._get_tag(af, ['TIT2', 'Title', '\xa9nam'])
                basic['artist'] = MetadataExtractor._get_tag(af, ['TPE1', 'Artist', '\xa9ART'])
                basic['album'] = MetadataExtractor._get_tag(af, ['TALB', 'Album', '\xa9alb'])
                # Year/Date
                yr = MetadataExtractor._get_tag(af, ['TDRC', 'Date', '\xa9day'])
                if yr:
                    try:
                        basic['year'] = int(str(yr)[:4])
                    except Exception:
                        basic['year'] = None
                # Duration
                if hasattr(af, 'info') and hasattr(af.info, 'length'):
                    basic['duration'] = float(af.info.length)
        except Exception:
            # Keep minimal if mutagen fails; do not raise here (import step may continue to validation)
            pass
        # Optional hashes/fingerprints
        if with_fingerprint:
            try:
                basic['file_hash'] = MetadataExtractor.compute_file_hash(file_path)
            except Exception:
                basic['file_hash'] = None
            # Try audio fingerprint if available (non-fatal)
            try:
                from ai_analysis.audio_fingerprint import AudioFingerprint
                fp = AudioFingerprint().identify_file(file_path)
                # store a short summary only
                basic['audio_fingerprint'] = {
                    'duration': fp.get('duration'),
                    'md5': fp.get('md5') or fp.get('acoustid'),
                    'confidence': fp.get('confidence')
                }
            except Exception:
                pass
        return basic
    
    @staticmethod
    def extract_metadata(file_path, with_pixmap: bool = True):
        """
        Extract metadata from audio file
        Returns dict with metadata including artwork
        """
        metadata = {
            'file_path': file_path,
            'title': None,
            'artist': None,
            'album': None,
            'album_artist': None,
            'genre': None,
            'year': None,
            'release_date': None,
            'track_number': None,
            'duration': None,
            'bitrate': None,
            'sample_rate': None,
            'file_size': os.path.getsize(file_path),
            'artwork_data': None,
            'artwork_pixmap': None
        }
        
        # Require mutagen for metadata extraction
        try:
            from mutagen import File
            from mutagen.id3 import ID3, APIC
            from mutagen.mp4 import MP4
            from mutagen.flac import FLAC
        except ImportError:
            raise ImportError("mutagen is required for metadata extraction. Please install it.")

        try:
            audio_file = File(file_path)
            if audio_file is not None:
                # Extract common metadata
                metadata['title'] = MetadataExtractor._get_tag(audio_file, ['TIT2', 'Title', '\xa9nam'])
                metadata['artist'] = MetadataExtractor._get_tag(audio_file, ['TPE1', 'Artist', '\xa9ART'])
                metadata['album'] = MetadataExtractor._get_tag(audio_file, ['TALB', 'Album', '\xa9alb'])
                metadata['album_artist'] = MetadataExtractor._get_tag(audio_file, ['TPE2', 'AlbumArtist', 'aART'])
                # Genre across containers (ID3, MP4, Vorbis/FLAC). Include common alternates like STYLE
                metadata['genre'] = MetadataExtractor._get_tag(
                    audio_file,
                    [
                        'TCON',          # ID3
                        'Genre',         # Generic/titlecase
                        'GENRE', 'genre',# Vorbis/FLAC variations
                        '\xa9gen',       # MP4 iTunes atom
                        'STYLE', 'Style' # Some rippers/taggers use STYLE
                    ]
                )

                # Normalize/complete genre (handle MP4 'gnre' numeric codes and ID3 numeric styles)
                metadata['genre'] = MetadataExtractor._normalize_genre(metadata.get('genre'), audio_file, file_path)
                
                # Extract COMMENT field (often contains key and energy from MixedInKey)
                comment = MetadataExtractor._get_tag(audio_file, ['COMM', 'Comment', 'COMMENT', '\xa9cmt'])
                if comment:
                    metadata['comment'] = str(comment)
                    # Try to parse key and energy from comment (e.g., "12A - Energy 4")
                    import re
                    key_pattern = r'([0-9]{1,2}[AB])'
                    energy_pattern = r'Energy\s+([0-9]{1,2})'
                    
                    key_match = re.search(key_pattern, str(comment))
                    if key_match:
                        metadata['comment_key'] = key_match.group(1)
                    
                    energy_match = re.search(energy_pattern, str(comment), re.IGNORECASE)
                    if energy_match:
                        metadata['comment_energy'] = int(energy_match.group(1))
                
                # Extract date/year (preserve full date if present)
                year = MetadataExtractor._get_tag(audio_file, ['TDRC', 'Date', '\xa9day'])
                if year:
                    metadata['release_date'] = str(year)
                    try:
                        metadata['year'] = int(str(year)[:4])
                    except:
                        pass
                
                # Extract track number
                track = MetadataExtractor._get_tag(audio_file, ['TRCK', 'TrackNumber', 'trkn'])
                if track:
                    try:
                        if isinstance(track, tuple):
                            metadata['track_number'] = track[0]
                        else:
                            metadata['track_number'] = int(str(track).split('/')[0])
                    except:
                        pass
                
                # Extract audio properties
                if hasattr(audio_file.info, 'length'):
                    metadata['duration'] = audio_file.info.length
                if hasattr(audio_file.info, 'bitrate'):
                    metadata['bitrate'] = audio_file.info.bitrate
                if hasattr(audio_file.info, 'sample_rate'):
                    metadata['sample_rate'] = audio_file.info.sample_rate

                # Extract MixedInKey fields when available
                try:
                    if hasattr(audio_file, 'keys'):
                        keys_method = audio_file.keys
                        if callable(keys_method):
                            keys_iter = list(keys_method())
                        else:
                            keys_iter = []
                    else:
                        keys_iter = []
                except Exception:
                    keys_iter = []
                upper_map = {str(k).upper(): k for k in keys_iter}

                # BPM (precise)
                for k in ['BPM', 'TBPM']:
                    if k in upper_map:
                        val = audio_file[upper_map[k]]
                        val = val.text[0] if hasattr(val, 'text') else (val[0] if isinstance(val, list) else val)
                        try:
                            metadata['BPM'] = float(str(val))
                        except Exception:
                            pass
                        break

                # INITIALKEY / KEY
                for k in ['INITIALKEY', 'TKEY', 'KEY']:
                    if k in upper_map:
                        val = audio_file[upper_map[k]]
                        val = val.text[0] if hasattr(val, 'text') else (val[0] if isinstance(val, list) else val)
                        metadata['INITIALKEY'] = str(val)
                        break

                # ENERGYLEVEL (1-10) / ENERGY
                for k in ['ENERGYLEVEL', 'ENERGY']:
                    if k in upper_map:
                        val = audio_file[upper_map[k]]
                        val = val.text[0] if hasattr(val, 'text') else (val[0] if isinstance(val, list) else val)
                        try:
                            metadata['ENERGYLEVEL'] = int(str(val))
                        except Exception:
                            pass
                        break

                # ISRC (ID3 TSRC, Vorbis/FLAC ISRC, MP4 iTunes freeform)
                isrc = None
                # Direct common tags first
                for k in ['TSRC', 'ISRC']:
                    if k in upper_map:
                        val = audio_file[upper_map[k]]
                        val = val.text[0] if hasattr(val, 'text') else (val[0] if isinstance(val, list) else val)
                        isrc = str(val)
                        break
                if not isrc:
                    # Search any key containing 'ISRC' (MP4 freeform often uses ----:com.apple.iTunes:ISRC)
                    try:
                        for raw_k in keys_iter:
                            kstr = str(raw_k)
                            if 'isrc' in kstr.lower():
                                val = audio_file[raw_k]
                                if isinstance(val, list) and val and isinstance(val[0], (bytes, bytearray)):
                                    try:
                                        isrc = val[0].decode('utf-8', errors='ignore').strip()
                                    except Exception:
                                        isrc = None
                                else:
                                    # generic coercion
                                    v = getattr(val, 'text', None)
                                    if v and isinstance(v, list) and v:
                                        isrc = str(v[0])
                                    else:
                                        isrc = str(val)
                                if isrc:
                                    break
                    except Exception:
                        pass
                if isrc:
                    metadata['isrc'] = isrc.strip()

                # Extract artwork (embedded first)
                artwork_data = MetadataExtractor._extract_artwork(audio_file, file_path)
                if artwork_data:
                    metadata['artwork_data'] = artwork_data
                    # Convert to QPixmap for display (UI thread only)
                    if with_pixmap:
                        metadata['artwork_pixmap'] = MetadataExtractor._bytes_to_pixmap(artwork_data)
                else:
                    # No external/bundled artwork fallbacks in strict mode
                    pass
        
        except ImportError:
            # Already handled above
            raise
        except Exception as e:
            logger.error(f"Error extracting metadata: {e}", exc_info=True)
            raise
        
        # Set defaults
        # No title/artist fallbacks — leave as None to force visibility of missing tags
        
        return metadata

    # Common ID3v1/MP4 genre code mapping (subset; extend as needed)
    _ID3_V1_GENRES = {
        1: 'Blues', 2: 'Classic Rock', 3: 'Country', 4: 'Dance', 5: 'Disco',
        6: 'Funk', 7: 'Grunge', 8: 'Hip-Hop', 9: 'Jazz', 10: 'Metal',
        11: 'New Age', 12: 'Oldies', 13: 'Other', 14: 'Pop', 15: 'R&B',
        16: 'Rap', 17: 'Reggae', 18: 'Rock', 19: 'Techno', 20: 'Industrial',
        21: 'Alternative', 22: 'Ska', 23: 'Death Metal', 24: 'Pranks', 25: 'Soundtrack',
        26: 'Euro-Techno', 27: 'Ambient', 28: 'Trip-Hop', 29: 'Vocal', 30: 'Jazz+Funk',
        31: 'Fusion', 32: 'Trance', 33: 'Classical', 34: 'Instrumental', 35: 'Acid',
        36: 'House', 37: 'Game', 38: 'Sound Clip', 39: 'Gospel', 40: 'Noise',
        41: 'AlternRock', 42: 'Bass', 43: 'Soul', 44: 'Punk', 45: 'Space',
        46: 'Meditative', 47: 'Instrumental Pop', 48: 'Instrumental Rock', 49: 'Ethnic', 50: 'Gothic',
        51: 'Darkwave', 52: 'Techno-Industrial', 53: 'Electronic', 54: 'Pop-Folk', 55: 'Eurodance',
        56: 'Dream', 57: 'Southern Rock', 58: 'Comedy', 59: 'Cult', 60: 'Gangsta',
        61: 'Top 40', 62: 'Christian Rap', 63: 'Pop/Funk', 64: 'Jungle', 65: 'Native American',
        66: 'Cabaret', 67: 'New Wave', 68: 'Psychadelic', 69: 'Rave', 70: 'Showtunes',
        71: 'Trailer', 72: 'Lo-Fi', 73: 'Tribal', 74: 'Acid Punk', 75: 'Acid Jazz',
        76: 'Polka', 77: 'Retro', 78: 'Musical', 79: 'Rock & Roll', 80: 'Hard Rock'
    }

    @staticmethod
    def _normalize_genre(genre_value, audio_file, file_path: str):
        """Normalize/derive genre from various tag formats.

        - MP4/M4A: 'gnre' numeric code -> human-readable.
        - ID3 TCON: handles values like '(17)' or '17'.
        """
        try:
            import re
            # If we already have a clear text genre, try to clean numeric encodings
            if genre_value:
                g = str(genre_value).strip()
                m = re.fullmatch(r"\((\d+)\)", g) or re.fullmatch(r"(\d+)", g)
                if m:
                    try:
                        code = int(m.group(1))
                        return MetadataExtractor._ID3_V1_GENRES.get(code, g)
                    except Exception:
                        return g
                return g

            # No genre yet — try MP4 'gnre' numeric code
            if file_path.lower().endswith(('.m4a', '.mp4')):
                try:
                    raw = audio_file.get('gnre') if hasattr(audio_file, 'get') else None
                    if isinstance(raw, list) and raw:
                        code = raw[0]
                        if isinstance(code, (int,)):
                            return MetadataExtractor._ID3_V1_GENRES.get(code)
                except Exception:
                    pass
            return None
        except Exception:
            return genre_value
    
    @staticmethod
    def _get_tag(audio_file, tag_names):
        """Get tag value from audio file trying multiple tag names"""
        try:
            if hasattr(audio_file, 'keys'):
                keys_method = audio_file.keys
                if callable(keys_method):
                    keys_iter = list(keys_method())
                else:
                    keys_iter = []
            else:
                keys_iter = []
        except Exception:
            keys_iter = []
        key_map_lower = {str(k).lower(): k for k in keys_iter}
        for tag in tag_names:
            try:
                # Exact match first
                if tag in audio_file:
                    value = audio_file[tag]
                else:
                    # Case-insensitive lookup
                    lk = key_map_lower.get(str(tag).lower())
                    value = audio_file[lk] if lk and lk in audio_file else None
            except (ValueError, TypeError):
                # Some tags may not be valid for certain file types
                value = None
            if value:
                # Handle different tag value types
                if hasattr(value, 'text'):
                    return str(value.text[0]) if value.text else None
                elif isinstance(value, list) and len(value) > 0:
                    return str(value[0])
                else:
                    return str(value)
        return None
    
    @staticmethod
    def _extract_artwork(audio_file, file_path):
        """Extract artwork from audio file"""
        try:
            from mutagen.id3 import ID3, APIC
            from mutagen.mp4 import MP4
            from mutagen.flac import FLAC
            
            # MP3 files
            if file_path.lower().endswith('.mp3'):
                if 'APIC:' in audio_file:
                    return bytes(audio_file['APIC:'].data)
                try:
                    if hasattr(audio_file, 'keys') and callable(audio_file.keys):
                        for key in audio_file.keys():
                            if key.startswith('APIC'):
                                return bytes(audio_file[key].data)
                except Exception:
                    pass
            
            # MP4/M4A files
            elif file_path.lower().endswith(('.m4a', '.mp4')):
                if 'covr' in audio_file:
                    covers = audio_file['covr']
                    if covers:
                        return bytes(covers[0])
            
            # FLAC files
            elif file_path.lower().endswith('.flac'):
                if audio_file.pictures:
                    return bytes(audio_file.pictures[0].data)
            
            # OGG Vorbis
            elif file_path.lower().endswith('.ogg'):
                if 'metadata_block_picture' in audio_file:
                    import base64
                    from mutagen.flac import Picture
                    data = base64.b64decode(audio_file['metadata_block_picture'][0])
                    picture = Picture(data)
                    return bytes(picture.data)
        
        except Exception as e:
            print(f"Error extracting artwork: {e}")
        
        return None

    @staticmethod
    def _find_external_artwork(file_path: str):
        """Look for common artwork files next to the audio file.
        Returns image bytes or None.
        """
        try:
            p = Path(file_path)
            if not p.exists():
                return None
            exts = ['.jpg', '.jpeg', '.png', '.webp']
            names = [
                'cover', 'folder', 'album', 'front', 'artwork', 'art',
                p.stem, f"{p.stem}.cover", f"{p.stem}-cover"
            ]
            # Case-insensitive match by name without extension
            for f in p.parent.iterdir():
                if not f.is_file():
                    continue
                if f.suffix.lower() not in exts:
                    continue
                base = f.stem.lower()
                if base in [n.lower() for n in names]:
                    with open(f, 'rb') as fh:
                        return fh.read()
            return None
        except Exception:
            return None

    

    @staticmethod
    def extract_embedded_artwork(file_path: str):
        """Extract embedded artwork bytes only (no external/fallback).
        Returns bytes or None if not present.
        """
        try:
            from mutagen import File as MFile
            af = MFile(file_path)
            if af is None:
                return None
            return MetadataExtractor._extract_artwork(af, file_path)
        except Exception:
            return None
    
    @staticmethod
    def _bytes_to_pixmap(image_data):
        """Convert image bytes to QPixmap"""
        try:
            image = QImage()
            image.loadFromData(image_data)
            if not image.isNull():
                return QPixmap.fromImage(image)
        except Exception as e:
            print(f"Error converting image to pixmap: {e}")
        return None

    @staticmethod
    def downscale_pixmap(pixmap: QPixmap, max_size: int = 600) -> QPixmap:
        """Downscale a QPixmap preserving aspect ratio to max dimension."""
        try:
            if pixmap is None or pixmap.isNull():
                return pixmap
            w, h = pixmap.width(), pixmap.height()
            if max(w, h) <= max_size:
                return pixmap
            if w >= h:
                new_w = max_size
                new_h = int(h * (max_size / w))
            else:
                new_h = max_size
                new_w = int(w * (max_size / h))
            return pixmap.scaled(new_w, new_h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        except Exception:
            return pixmap
    
    @staticmethod
    def generate_default_artwork(title, artist):
        """Generate a default artwork with gradient and text"""
        from PyQt6.QtGui import QPainter, QLinearGradient, QColor, QFont
        from PyQt6.QtCore import Qt, QRect
        import random
        
        # Create pixmap
        pixmap = QPixmap(300, 300)
        
        # Create painter
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Generate random gradient colors
        colors = [
            (QColor(139, 69, 255), QColor(254, 100, 165)),  # Purple to Pink
            (QColor(32, 156, 255), QColor(104, 224, 207)),  # Blue to Teal
            (QColor(255, 95, 109), QColor(255, 195, 113)),  # Red to Orange
            (QColor(162, 155, 254), QColor(135, 206, 235)), # Lavender to Sky
            (QColor(255, 154, 0), QColor(255, 206, 84)),    # Orange to Yellow
            (QColor(237, 117, 23), QColor(245, 47, 87)),    # Orange to Pink
        ]
        
        color1, color2 = random.choice(colors)
        
        # Create gradient
        gradient = QLinearGradient(0, 0, 300, 300)
        gradient.setColorAt(0, color1)
        gradient.setColorAt(1, color2)
        
        # Fill background
        painter.fillRect(pixmap.rect(), gradient)
        
        # Add semi-transparent overlay
        painter.fillRect(pixmap.rect(), QColor(0, 0, 0, 60))
        
        # Draw text
        painter.setPen(QColor(255, 255, 255))
        
        # Title
        font = QFont("Arial", 18, QFont.Weight.Bold)
        painter.setFont(font)
        title_rect = QRect(20, 180, 260, 60)
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, title[:30])
        
        # Artist
        font = QFont("Arial", 14)
        painter.setFont(font)
        artist_rect = QRect(20, 240, 260, 40)
        painter.drawText(artist_rect, Qt.AlignmentFlag.AlignCenter, artist[:30])
        
        painter.end()
        
        return pixmap
