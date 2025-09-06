#!/usr/bin/env python3
"""
Test that all components work without fallbacks.
This ensures the system fails fast if any requirement is missing.
"""

import os
import sys
from pathlib import Path

def test_requirements():
    """Test all strict requirements after fallback removal."""
    
    print("🔍 Testing Strict Requirements After Fallback Removal")
    print("=" * 60)
    
    errors = []
    warnings = []
    
    # 1. Test OpenAI API Key
    print("\n1. OpenAI API Key:")
    if os.getenv("OPENAI_API_KEY"):
        print("   ✅ OPENAI_API_KEY is set")
    else:
        warnings.append("OPENAI_API_KEY not set - AI features will fail")
        print("   ⚠️  OPENAI_API_KEY not set")
    
    # 2. Test librosa import
    print("\n2. Librosa Audio Library:")
    try:
        import librosa
        print(f"   ✅ librosa installed (version {librosa.__version__})")
    except ImportError:
        errors.append("librosa not installed - audio analysis will fail")
        print("   ❌ librosa not installed")
    
    # 3. Test database writability
    print("\n3. Database Access:")
    db_path = Path.home() / ".tidal_player" / "music_player.db"
    db_dir = db_path.parent
    
    if db_dir.exists():
        if os.access(db_dir, os.W_OK):
            print(f"   ✅ Database directory writable: {db_dir}")
        else:
            errors.append(f"Database directory not writable: {db_dir}")
            print(f"   ❌ Database directory not writable: {db_dir}")
    else:
        print(f"   ℹ️  Database directory will be created: {db_dir}")
    
    # 4. Test PyQt6 import
    print("\n4. PyQt6 GUI Framework:")
    try:
        from PyQt6 import QtCore, QtWidgets, QtGui
        print(f"   ✅ PyQt6 installed")
    except ImportError:
        errors.append("PyQt6 not installed - GUI will not work")
        print("   ❌ PyQt6 not installed")
    
    # 5. Test audio backend
    print("\n5. Audio Backend (PyAudio):")
    try:
        import pyaudio
        p = pyaudio.PyAudio()
        p.terminate()
        print("   ✅ PyAudio installed and working")
    except:
        warnings.append("PyAudio not working - audio playback may fail")
        print("   ⚠️  PyAudio not working")
    
    # 6. Test critical imports from our modules
    print("\n6. Application Modules:")
    modules_to_test = [
        ("src.database", "Database"),
        ("src.metadata_extractor", "Metadata Extractor"),
        ("src.audio_analyzer_real", "Audio Analyzer"),
        ("src.ai_analysis.genre_classifier_advanced", "Genre Classifier"),
        ("src.ai_analysis.structure_detector", "Structure Detector"),
        ("src.ai_analysis.vocal_instrument_analyzer", "Vocal/Instrument Analyzer"),
        ("src.ai_analysis.lyrics_analyzer_openai", "Lyrics Analyzer")
    ]
    
    for module_name, display_name in modules_to_test:
        try:
            __import__(module_name)
            print(f"   ✅ {display_name} imports successfully")
        except Exception as e:
            if "OPENAI_API_KEY" in str(e):
                warnings.append(f"{display_name}: Requires OpenAI API key")
                print(f"   ⚠️  {display_name}: Requires OpenAI API key")
            else:
                errors.append(f"{display_name}: {str(e)}")
                print(f"   ❌ {display_name}: {str(e)}")
    
    # 7. Test for fallback methods (should not exist)
    print("\n7. Fallback Methods Removed:")
    fallback_checks = [
        ("src/ai_analysis/genre_classifier_advanced.py", "_fallback_genre"),
        ("src/ai_analysis/structure_detector.py", "_analyze_fallback"),
        ("src/audio_analyzer_real.py", "_fallback_features"),
        ("src/metadata_extractor.py", "_fallback_artwork_bytes"),
        ("src/ai_analysis/vocal_instrument_analyzer.py", "_fallback_analysis"),
        ("src/ai_analysis/lyrics_analyzer_openai.py", "_fallback_analysis")
    ]
    
    all_removed = True
    for file_path, method_name in fallback_checks:
        full_path = Path(file_path)
        if full_path.exists():
            content = full_path.read_text()
            if f"def {method_name}" in content:
                errors.append(f"Fallback method {method_name} still exists in {file_path}")
                print(f"   ❌ {method_name} still in {file_path}")
                all_removed = False
    
    if all_removed:
        print("   ✅ All fallback methods successfully removed")
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Summary:")
    
    if not errors and not warnings:
        print("✨ All requirements met! System is ready to run.")
        return 0
    
    if warnings:
        print(f"\n⚠️  Warnings ({len(warnings)}):")
        for warning in warnings:
            print(f"   - {warning}")
    
    if errors:
        print(f"\n❌ Errors ({len(errors)}):")
        for error in errors:
            print(f"   - {error}")
        print("\n⛔ System will fail without these requirements!")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(test_requirements())