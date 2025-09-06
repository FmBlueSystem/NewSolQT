#!/usr/bin/env python3
"""
Remove ALL fallback methods from the project
Makes all components mandatory - no fallbacks
"""

import os
import re
from pathlib import Path

def remove_fallbacks():
    """Remove all fallback methods and references"""
    
    changes = []
    
    # 1. Genre Classifier - remove _fallback_genre
    genre_file = Path("src/ai_analysis/genre_classifier_advanced.py")
    if genre_file.exists():
        content = genre_file.read_text()
        # Remove fallback call
        content = re.sub(
            r'best_genre = cls\._fallback_genre\(bpm, energy\)',
            'raise ValueError("No genre match found - classification failed")',
            content
        )
        # Remove fallback method
        content = re.sub(
            r'@staticmethod\s+def _fallback_genre.*?return ".*?"',
            '',
            content, 
            flags=re.DOTALL
        )
        genre_file.write_text(content)
        changes.append("✅ Removed fallback from Genre Classifier")
    
    # 2. Structure Detector - remove _analyze_fallback
    structure_file = Path("src/ai_analysis/structure_detector.py")
    if structure_file.exists():
        content = structure_file.read_text()
        content = re.sub(
            r'return self\._analyze_fallback\(filepath\)',
            'raise ImportError("librosa is required for structure detection")',
            content
        )
        # Remove method
        content = re.sub(
            r'def _analyze_fallback\(self.*?\n        \}',
            '',
            content,
            flags=re.DOTALL
        )
        structure_file.write_text(content)
        changes.append("✅ Removed fallback from Structure Detector")
    
    # 3. Audio Analyzer Real - remove _fallback_features
    audio_real = Path("src/audio_analyzer_real.py")
    if audio_real.exists():
        content = audio_real.read_text()
        content = re.sub(
            r'return self\._fallback_features\(file_path, metadata\)',
            'raise  # Re-raise the exception',
            content
        )
        # Remove method
        content = re.sub(
            r'def _fallback_features\(self.*?return features',
            '',
            content,
            flags=re.DOTALL
        )
        audio_real.write_text(content)
        changes.append("✅ Removed fallback from Audio Analyzer Real")
    
    # 4. Metadata Extractor - remove _fallback_artwork_bytes
    metadata_file = Path("src/metadata_extractor.py")
    if metadata_file.exists():
        content = metadata_file.read_text()
        # Remove fallback calls
        content = re.sub(
            r'fb = MetadataExtractor\._fallback_artwork_bytes\(\)',
            'fb = None',
            content
        )
        # Remove method
        content = re.sub(
            r'@staticmethod\s+def _fallback_artwork_bytes\(\):.*?return None',
            '',
            content,
            flags=re.DOTALL
        )
        metadata_file.write_text(content)
        changes.append("✅ Removed artwork fallback from Metadata Extractor")
    
    # 5. Music Player - remove fallback for VU meter and mix compatibility
    player_file = Path("src/music_player.py")
    if player_file.exists():
        content = player_file.read_text()
        # Remove VU meter fallback
        content = re.sub(
            r'# Fallback: Use volume-based simulation for VU meter.*?self\.vu_meter\.set_levels\(l_db, r_db\)',
            '# No fallback - require real audio data\n        raise RuntimeError("Real audio probe required for VU meter")',
            content,
            flags=re.DOTALL
        )
        # Remove mix compatibility fallback
        content = re.sub(
            r'# Fallback sequential.*?self\.play_next_track\(\)',
            '# No fallback - fail if no compatible track\n        raise RuntimeError("No compatible track found")',
            content,
            flags=re.DOTALL
        )
        player_file.write_text(content)
        changes.append("✅ Removed VU meter and mix fallbacks from Music Player")
    
    # 6. Audio Features - remove fallback_bpm parameter
    features_file = Path("src/ai_analysis/features.py")
    if features_file.exists():
        content = features_file.read_text()
        content = re.sub(
            r'fallback_bpm: Optional\[float\] = None',
            '',
            content
        )
        content = re.sub(
            r'if fallback_bpm is not None:.*?tempo = float\(fallback_bpm\)',
            'if tempo is None:\n            raise ValueError("Could not detect BPM")',
            content,
            flags=re.DOTALL
        )
        features_file.write_text(content)
        changes.append("✅ Removed fallback_bpm from Audio Features")
    
    # 7. Database - remove in-memory fallback
    db_file = Path("src/database.py")
    if db_file.exists():
        content = db_file.read_text()
        content = re.sub(
            r'# Fallback to in-memory database.*?logger\.warning.*?\n',
            '# No fallback - require writable database\n                raise\n',
            content,
            flags=re.DOTALL
        )
        db_file.write_text(content)
        changes.append("✅ Removed in-memory fallback from Database")
    
    # 8. Remove test_fallbacks.py as it's no longer needed
    test_file = Path("test_fallbacks.py")
    if test_file.exists():
        test_file.unlink()
        changes.append("✅ Removed test_fallbacks.py (no longer needed)")
    
    return changes

if __name__ == "__main__":
    print("🚀 Removing ALL fallback methods from the project...")
    print("=" * 60)
    
    results = remove_fallbacks()
    
    print("\n📊 Results:")
    for change in results:
        print(f"  {change}")
    
    print("\n✨ All fallback methods removed!")
    print("⚠️  WARNING: The system now requires ALL components to work")
    print("    - OpenAI API key is mandatory")
    print("    - librosa must be installed")
    print("    - All audio files must have proper metadata")
    print("    - Database must be writable")