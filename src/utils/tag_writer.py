"""
Tag writer module for updating audio file metadata tags.
Writes genre, subgenre, and mood directly to audio files.
Supports MP3 (ID3), FLAC (Vorbis), and M4A/MP4 (MP4) formats.
"""

import os
import logging
from typing import Optional, Dict, Any
from pathlib import Path

# Setup logger
logger = logging.getLogger(__name__)

try:
    import mutagen
    from mutagen.mp3 import MP3
    from mutagen.flac import FLAC
    from mutagen.mp4 import MP4, MP4FreeForm
    from mutagen.id3 import ID3, TCON, TXXX, TIT2, TPE1, TALB
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False
    logger.warning("Mutagen not installed. Install with: pip install mutagen")


class TagWriter:
    """
    Writes metadata tags to audio files.
    Always overwrites genre tag, preserves MixedInKey fields.
    """
    
    def __init__(self):
        """Initialize the tag writer."""
        if not MUTAGEN_AVAILABLE:
            raise ImportError("Mutagen library is required for tag writing. Install with: pip install mutagen")
        
        self.logger = logger
    
    def write_tags(self, file_path: str, metadata: Dict[str, Any]) -> bool:
        """
        Write metadata tags to an audio file.
        
        Args:
            file_path: Path to the audio file
            metadata: Dictionary containing tags to write:
                - genre: Primary genre (required, overwrites existing)
                - subgenre: Subgenre (optional)
                - mood: Mood description (optional)
                - title: Track title (optional, only written if missing)
                - artist: Artist name (optional, only written if missing)
                - album: Album name (optional, only written if missing)
        
        Returns:
            True if tags were successfully written, False otherwise
        """
        if not os.path.exists(file_path):
            self.logger.error(f"File not found: {file_path}")
            return False
        
        try:
            # Determine file type and call appropriate handler
            file_ext = Path(file_path).suffix.lower()
            
            if file_ext == '.mp3':
                return self._write_mp3_tags(file_path, metadata)
            elif file_ext == '.flac':
                return self._write_flac_tags(file_path, metadata)
            elif file_ext in ['.m4a', '.mp4', '.m4b', '.m4p']:
                return self._write_mp4_tags(file_path, metadata)
            else:
                self.logger.warning(f"Unsupported file format: {file_ext}")
                return False
                
        except PermissionError:
            self.logger.error(f"Permission denied: Cannot write to {file_path}")
            return False
        except Exception as e:
            self.logger.error(f"Failed to write tags to {file_path}: {e}")
            return False
    
    def _write_mp3_tags(self, file_path: str, metadata: Dict[str, Any]) -> bool:
        """Write tags to MP3 file using ID3."""
        try:
            audio = MP3(file_path)
            
            # Initialize ID3 tags if not present
            if audio.tags is None:
                audio.add_tags()
            
            # Always write genre (TCON frame)
            if 'genre' in metadata and metadata['genre']:
                audio.tags['TCON'] = TCON(encoding=3, text=metadata['genre'])
            
            # Write subgenre as TXXX frame
            if 'subgenre' in metadata and metadata['subgenre']:
                audio.tags['TXXX:SUBGENRE'] = TXXX(
                    encoding=3, 
                    desc='SUBGENRE', 
                    text=metadata['subgenre']
                )
            
            # Write mood as TXXX frame
            if 'mood' in metadata and metadata['mood']:
                audio.tags['TXXX:MOOD'] = TXXX(
                    encoding=3,
                    desc='MOOD',
                    text=metadata['mood']
                )
            
            # Write basic tags only if they don't exist
            if 'title' in metadata and metadata['title'] and 'TIT2' not in audio.tags:
                audio.tags['TIT2'] = TIT2(encoding=3, text=metadata['title'])
            
            if 'artist' in metadata and metadata['artist'] and 'TPE1' not in audio.tags:
                audio.tags['TPE1'] = TPE1(encoding=3, text=metadata['artist'])
            
            if 'album' in metadata and metadata['album'] and 'TALB' not in audio.tags:
                audio.tags['TALB'] = TALB(encoding=3, text=metadata['album'])
            
            # Save tags
            audio.save()
            self.logger.info(f"Successfully wrote tags to MP3: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to write MP3 tags: {e}")
            return False
    
    def _write_flac_tags(self, file_path: str, metadata: Dict[str, Any]) -> bool:
        """Write tags to FLAC file using Vorbis comments."""
        try:
            audio = FLAC(file_path)
            
            # Always write genre
            if 'genre' in metadata and metadata['genre']:
                audio['GENRE'] = metadata['genre']
            
            # Write subgenre
            if 'subgenre' in metadata and metadata['subgenre']:
                audio['SUBGENRE'] = metadata['subgenre']
            
            # Write mood
            if 'mood' in metadata and metadata['mood']:
                audio['MOOD'] = metadata['mood']
            
            # Write basic tags only if they don't exist
            if 'title' in metadata and metadata['title'] and 'TITLE' not in audio:
                audio['TITLE'] = metadata['title']
            
            if 'artist' in metadata and metadata['artist'] and 'ARTIST' not in audio:
                audio['ARTIST'] = metadata['artist']
            
            if 'album' in metadata and metadata['album'] and 'ALBUM' not in audio:
                audio['ALBUM'] = metadata['album']
            
            # Save tags
            audio.save()
            self.logger.info(f"Successfully wrote tags to FLAC: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to write FLAC tags: {e}")
            return False
    
    def _write_mp4_tags(self, file_path: str, metadata: Dict[str, Any]) -> bool:
        """Write tags to MP4/M4A file."""
        try:
            audio = MP4(file_path)
            
            # Always write genre (©gen atom)
            if 'genre' in metadata and metadata['genre']:
                audio['©gen'] = metadata['genre']
            
            # Write subgenre as freeform atom
            if 'subgenre' in metadata and metadata['subgenre']:
                audio['----:com.apple.iTunes:SUBGENRE'] = MP4FreeForm(
                    metadata['subgenre'].encode('utf-8')
                )
            
            # Write mood as freeform atom
            if 'mood' in metadata and metadata['mood']:
                audio['----:com.apple.iTunes:MOOD'] = MP4FreeForm(
                    metadata['mood'].encode('utf-8')
                )
            
            # Write basic tags only if they don't exist
            if 'title' in metadata and metadata['title'] and '©nam' not in audio:
                audio['©nam'] = metadata['title']
            
            if 'artist' in metadata and metadata['artist'] and '©ART' not in audio:
                audio['©ART'] = metadata['artist']
            
            if 'album' in metadata and metadata['album'] and '©alb' not in audio:
                audio['©alb'] = metadata['album']
            
            # Save tags
            audio.save()
            self.logger.info(f"Successfully wrote tags to MP4: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to write MP4 tags: {e}")
            return False
    
    def read_genre_tags(self, file_path: str) -> Dict[str, Optional[str]]:
        """
        Read genre-related tags from an audio file.
        
        Args:
            file_path: Path to the audio file
            
        Returns:
            Dictionary with genre, subgenre, and mood values
        """
        result = {
            'genre': None,
            'subgenre': None,
            'mood': None
        }
        
        if not os.path.exists(file_path):
            return result
        
        try:
            file_ext = Path(file_path).suffix.lower()
            
            if file_ext == '.mp3':
                audio = MP3(file_path)
                if audio.tags:
                    # Read genre
                    if 'TCON' in audio.tags:
                        result['genre'] = str(audio.tags['TCON'].text[0]) if audio.tags['TCON'].text else None
                    
                    # Read subgenre from TXXX
                    if 'TXXX:SUBGENRE' in audio.tags:
                        result['subgenre'] = str(audio.tags['TXXX:SUBGENRE'].text[0]) if audio.tags['TXXX:SUBGENRE'].text else None
                    
                    # Read mood from TXXX
                    if 'TXXX:MOOD' in audio.tags:
                        result['mood'] = str(audio.tags['TXXX:MOOD'].text[0]) if audio.tags['TXXX:MOOD'].text else None
            
            elif file_ext == '.flac':
                audio = FLAC(file_path)
                result['genre'] = audio.get('GENRE', [None])[0]
                result['subgenre'] = audio.get('SUBGENRE', [None])[0]
                result['mood'] = audio.get('MOOD', [None])[0]
            
            elif file_ext in ['.m4a', '.mp4', '.m4b', '.m4p']:
                audio = MP4(file_path)
                
                # Read genre
                if '©gen' in audio:
                    result['genre'] = audio['©gen'][0] if audio['©gen'] else None
                
                # Read subgenre from freeform
                if '----:com.apple.iTunes:SUBGENRE' in audio:
                    result['subgenre'] = audio['----:com.apple.iTunes:SUBGENRE'][0].decode('utf-8')
                
                # Read mood from freeform
                if '----:com.apple.iTunes:MOOD' in audio:
                    result['mood'] = audio['----:com.apple.iTunes:MOOD'][0].decode('utf-8')
            
        except Exception as e:
            self.logger.error(f"Failed to read genre tags from {file_path}: {e}")
        
        return result


# Convenience function for direct usage
def write_genre_tags(file_path: str, genre: str, subgenre: Optional[str] = None, mood: Optional[str] = None) -> bool:
    """
    Convenience function to write genre tags to an audio file.
    
    Args:
        file_path: Path to the audio file
        genre: Primary genre (required)
        subgenre: Subgenre (optional)
        mood: Mood (optional)
        
    Returns:
        True if successful, False otherwise
    """
    writer = TagWriter()
    metadata = {'genre': genre}
    
    if subgenre:
        metadata['subgenre'] = subgenre
    if mood:
        metadata['mood'] = mood
    
    return writer.write_tags(file_path, metadata)