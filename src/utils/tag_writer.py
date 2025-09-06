#!/usr/bin/env python3
"""
Utility functions to write audio tags safely (no fallbacks).

Writes:
- Genre: standard tag per container (ID3 TCON, FLAC/Vorbis GENRE, MP4 \xa9gen)
- Subgenre: auxiliary tag (ID3 TXXX:SUBGENRE, FLAC/Vorbis SUBGENRE, MP4 freeform ----:com.apple.iTunes:SUBGENRE)
"""

from typing import Optional
from utils.logger import setup_logger

logger = setup_logger(__name__)


def write_genre_and_subgenre(file_path: str, genre: Optional[str], subgenre: Optional[str]) -> bool:
    """Write genre and subgenre into the audio file.

    Returns True if at least genre was written; subgenre is best-effort.
    """
    if not genre and not subgenre:
        return False
    try:
        from mutagen import File as MFile
        from mutagen.id3 import ID3, TCON, TXXX
        from mutagen.flac import FLAC
        from mutagen.mp4 import MP4, MP4FreeForm
    except Exception as e:
        logger.error(f"mutagen not available for writing tags: {e}")
        return False

    try:
        lower = file_path.lower()
        if lower.endswith('.mp3'):
            try:
                tags = ID3(file_path)
            except Exception:
                # If no ID3 header, create one
                tags = ID3()
                tags.save(file_path)
                tags = ID3(file_path)
            if genre:
                tags.setall('TCON', [TCON(encoding=3, text=[str(genre)])])
            if subgenre:
                tags.setall('TXXX', [t for t in tags.getall('TXXX') if t.desc != 'SUBGENRE'])
                tags.add(TXXX(encoding=3, desc='SUBGENRE', text=[str(subgenre)]))
            tags.save(v2_version=3)
            return bool(genre)

        if lower.endswith('.flac'):
            f = FLAC(file_path)
            if genre:
                f['genre'] = [str(genre)]
            if subgenre:
                f['SUBGENRE'] = [str(subgenre)]
            f.save()
            return bool(genre)

        if lower.endswith(('.m4a', '.mp4', '.m4b', '.m4v', '.aac')):
            mp4 = MP4(file_path)
            if genre:
                mp4['\xa9gen'] = [str(genre)]
            if subgenre:
                try:
                    mp4['----:com.apple.iTunes:SUBGENRE'] = [MP4FreeForm(str(subgenre).encode('utf-8'))]
                except Exception:
                    pass
            mp4.save()
            return bool(genre)

        # Vorbis/OGG or other formats supporting dict-like tags
        mf = MFile(file_path)
        if mf is not None and hasattr(mf, 'tags') and mf.tags is not None:
            try:
                if genre:
                    mf.tags['genre'] = [str(genre)]
                if subgenre:
                    mf.tags['SUBGENRE'] = [str(subgenre)]
                mf.save()
                return bool(genre)
            except Exception:
                pass

        logger.warning(f"Unsupported format or tags not writable for: {file_path}")
        return False
    except Exception as e:
        logger.error(f"Failed writing tags for {file_path}: {e}")
        return False


def write_mood(file_path: str, mood: Optional[str]) -> bool:
    """Write MOOD tag to the audio file using format-appropriate frames/atoms.

    Returns True if written, False otherwise.
    """
    if not mood:
        return False
    try:
        from mutagen.id3 import ID3, TXXX
        from mutagen.flac import FLAC
        from mutagen.mp4 import MP4, MP4FreeForm
    except Exception as e:
        logger.error(f"mutagen not available for writing mood: {e}")
        return False

    try:
        lower = file_path.lower()
        if lower.endswith('.mp3'):
            try:
                tags = ID3(file_path)
            except Exception:
                tags = ID3()
                tags.save(file_path)
                tags = ID3(file_path)
            # Replace existing MOOD TXXX
            tags.setall('TXXX', [t for t in tags.getall('TXXX') if t.desc != 'MOOD'])
            tags.add(TXXX(encoding=3, desc='MOOD', text=[str(mood)]))
            tags.save(v2_version=3)
            return True

        if lower.endswith('.flac'):
            f = FLAC(file_path)
            f['MOOD'] = [str(mood)]
            f.save()
            return True

        if lower.endswith(('.m4a', '.mp4', '.m4b', '.m4v', '.aac')):
            mp4 = MP4(file_path)
            try:
                mp4['----:com.apple.iTunes:MOOD'] = [MP4FreeForm(str(mood).encode('utf-8'))]
            except Exception:
                return False
            mp4.save()
            return True

        # Generic tag container (Vorbis/OGG)
        try:
            from mutagen import File as MFile
            mf = MFile(file_path)
            if mf is not None and hasattr(mf, 'tags') and mf.tags is not None:
                mf.tags['MOOD'] = [str(mood)]
                mf.save()
                return True
        except Exception:
            pass

        logger.warning(f"Unsupported format for MOOD: {file_path}")
        return False
    except Exception as e:
        logger.error(f"Failed writing MOOD for {file_path}: {e}")
        return False
