#!/usr/bin/env python3
"""
Test script for AI Genre Enhancement PR implementation.
Tests all the key components of the strict AI enrichment system.
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

def test_imports():
    """Test that all required modules can be imported."""
    print("Testing imports...")
    try:
        from ai_analysis.metadata_enrichment_openai import MetadataEnrichmentOpenAI
        print("✓ AI enrichment module imported")
    except Exception as e:
        print(f"✗ Failed to import AI enrichment: {e}")
        return False
    
    try:
        from utils.tag_writer import TagWriter
        print("✓ Tag writer module imported")
    except Exception as e:
        print(f"✗ Failed to import tag writer: {e}")
        return False
    
    try:
        from database import MusicDatabase
        print("✓ Database module imported")
    except Exception as e:
        print(f"✗ Failed to import database: {e}")
        return False
    
    return True

def test_ai_enrichment_strict():
    """Test that AI enrichment is strict (no fallback)."""
    print("\nTesting strict AI enrichment...")
    
    from ai_analysis.metadata_enrichment_openai import MetadataEnrichmentOpenAI
    
    # Test without API key
    os.environ.pop('OPENAI_API_KEY', None)
    enricher = MetadataEnrichmentOpenAI()
    
    if not enricher.enabled:
        print("✓ AI enrichment disabled without API key")
    else:
        print("✗ AI enrichment should be disabled without API key")
        return False
    
    # Test that it raises exception (no fallback)
    try:
        result = enricher.enrich_track({}, {})
        print("✗ Should have raised exception without API key")
        return False
    except Exception as e:
        if "mandatory" in str(e).lower() or "api key" in str(e).lower():
            print("✓ Raises exception for mandatory AI enrichment")
        else:
            print(f"✗ Unexpected exception: {e}")
            return False
    
    return True

def test_genre_normalization():
    """Test genre normalization logic."""
    print("\nTesting genre normalization...")
    
    from ai_analysis.metadata_enrichment_openai import MetadataEnrichmentOpenAI
    
    # Create enricher (API key not needed for normalization test)
    enricher = MetadataEnrichmentOpenAI()
    
    # Test normalization cases
    test_cases = [
        ({'genre': {'primary': 'Pop Disco', 'subgenre': ''}}, 'Disco'),
        ({'genre': {'primary': 'Disco Pop', 'subgenre': ''}}, 'Disco'),
        ({'genre': {'primary': 'Dance Pop', 'subgenre': ''}}, 'Dance'),
        ({'genre': {'primary': 'rnb', 'subgenre': ''}}, 'R&B'),
        ({'genre': {'primary': 'soft rock', 'subgenre': ''}}, 'Soft Rock'),
        ({'genre': {'primary': 'Pop', 'subgenre': 'post-disco'}}, 'Disco'),
    ]
    
    all_passed = True
    for data, expected in test_cases:
        normalized = enricher._normalize_genres(data.copy())
        actual = normalized['genre']['primary']
        if actual == expected:
            print(f"✓ '{data['genre']['primary']}' → '{expected}'")
        else:
            print(f"✗ '{data['genre']['primary']}' → '{actual}' (expected '{expected}')")
            all_passed = False
    
    return all_passed

def test_tag_writer():
    """Test tag writer module."""
    print("\nTesting tag writer...")
    
    try:
        from utils.tag_writer import TagWriter, write_genre_tags
        
        # Test instantiation
        writer = TagWriter()
        print("✓ Tag writer instantiated")
        
        # Test convenience function exists
        if callable(write_genre_tags):
            print("✓ Convenience function available")
        else:
            print("✗ Convenience function not callable")
            return False
        
        return True
    except Exception as e:
        print(f"✗ Tag writer test failed: {e}")
        return False

def test_database_schema():
    """Test database schema has required columns."""
    print("\nTesting database schema...")
    
    import sqlite3
    import tempfile
    
    # Create temporary database
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as tmp:
        db_path = tmp.name
    
    try:
        from database import MusicDatabase
        db = MusicDatabase(db_path)
        
        # Check tracks table columns
        conn = sqlite3.connect(db_path)
        cursor = conn.execute('PRAGMA table_info(tracks)')
        track_cols = {row[1] for row in cursor.fetchall()}
        
        required_track_cols = ['date_added', 'comment', 'label', 'play_count', 
                               'rating', 'last_modified', 'danceability', 'valence',
                               'acousticness', 'instrumentalness', 'tempo_stability']
        
        missing_track = [col for col in required_track_cols if col not in track_cols]
        if missing_track:
            print(f"✗ Missing track columns: {missing_track}")
            return False
        else:
            print("✓ All required track columns present")
        
        # Check ai_analysis table columns
        cursor = conn.execute('PRAGMA table_info(ai_analysis)')
        ai_cols = {row[1] for row in cursor.fetchall()}
        
        required_ai_cols = ['genre', 'subgenre', 'mood', 'context_tags', 
                            'language', 'explicit', 'energy_profile']
        
        missing_ai = [col for col in required_ai_cols if col not in ai_cols]
        if missing_ai:
            print(f"✗ Missing ai_analysis columns: {missing_ai}")
            return False
        else:
            print("✓ All required ai_analysis columns present")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"✗ Database schema test failed: {e}")
        return False
    finally:
        # Clean up
        try:
            os.unlink(db_path)
        except:
            pass

def test_analytics_strict():
    """Test that analytics uses only AI data."""
    print("\nTesting strict analytics...")
    
    try:
        from analytics.metrics import LibraryMetrics
        
        # Check the SQL query doesn't use tracks.genre
        import inspect
        source = inspect.getsource(LibraryMetrics.distribution_genre)
        
        # Check for the correct strict implementation
        if 'FROM ai_analysis' in source and 'LEFT JOIN' not in source and 'COALESCE' not in source:
            print("✓ Genre distribution uses only AI analysis")
            return True
        else:
            print("✗ Genre distribution should only use ai_analysis table")
            return False
        
    except Exception as e:
        print(f"✗ Analytics test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("=" * 60)
    print("AI Genre Enhancement Test Suite")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("Strict AI Enrichment", test_ai_enrichment_strict),
        ("Genre Normalization", test_genre_normalization),
        ("Tag Writer", test_tag_writer),
        ("Database Schema", test_database_schema),
        ("Analytics Strict Mode", test_analytics_strict),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, passed))
        except Exception as e:
            print(f"\n✗ Test '{name}' crashed: {e}")
            results.append((name, False))
    
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    
    passed_count = sum(1 for _, passed in results if passed)
    total_count = len(results)
    
    for name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed_count}/{total_count} tests passed")
    
    if passed_count == total_count:
        print("\n🎉 All tests passed! The AI Genre Enhancement is ready.")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please review the implementation.")
        return 1

if __name__ == "__main__":
    sys.exit(main())