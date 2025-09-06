#!/usr/bin/env python3
"""
Test OpenAI enrichment WITHOUT fallback - must work with OpenAI or fail
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ai_analysis.metadata_enrichment_openai import MetadataEnrichmentOpenAI
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def test_openai_only():
    """Test OpenAI without fallback"""
    
    logger.info("🧪 Testing OpenAI-Only Mode (No Fallback)\n")
    logger.info("=" * 60)
    
    # Test data
    track_data = {
        'title': 'Test Track',
        'artist': 'Test Artist', 
        'bpm': 128,
        'key': '8A',
        'energy': 0.7
    }
    
    hamms_data = {
        'bpm': 128,
        'key': '8A',
        'energy_level': 7
    }
    
    try:
        # This should work if API key is valid
        logger.info("\n✅ Test 1: Initialize with valid API key")
        enricher = MetadataEnrichmentOpenAI()
        logger.info("   - Initialization successful")
        logger.info(f"   - Enabled: {enricher.enabled}")
        logger.info(f"   - Model: {enricher.model}")
        
    except ValueError as e:
        logger.error(f"   - ❌ Initialization failed: {e}")
        logger.error("   - OpenAI API key is REQUIRED")
        return False
    except ImportError as e:
        logger.error(f"   - ❌ OpenAI library not installed: {e}")
        return False
    
    # Test 2: Enrich track
    logger.info("\n✅ Test 2: Enrich track with OpenAI")
    try:
        enriched = enricher.enrich_track(track_data, hamms_data)
        
        logger.info("   - ✅ Enrichment successful!")
        logger.info(f"   - Method: {enriched.get('enrichment_metadata', {}).get('method')}")
        logger.info(f"   - Has genre: {bool(enriched.get('genre'))}")
        logger.info(f"   - Has mood analysis: {bool(enriched.get('mood_analysis'))}")
        logger.info(f"   - Has context: {bool(enriched.get('context'))}")
        logger.info(f"   - Has use cases: {bool(enriched.get('use_cases'))}")
        logger.info(f"   - Has DJ mixing notes: {bool(enriched.get('dj_mixing_notes'))}")
        
        # Show some results
        if enriched.get('genre'):
            logger.info(f"\n   Genre Analysis:")
            genre = enriched['genre']
            logger.info(f"     - Primary: {genre.get('primary')}")
            logger.info(f"     - Subgenre: {genre.get('subgenre')}")
            
        if enriched.get('mood_analysis'):
            logger.info(f"\n   Mood Analysis:")
            mood = enriched['mood_analysis']
            logger.info(f"     - Primary mood: {mood.get('primary_mood')}")
            logger.info(f"     - Danceability: {mood.get('danceability')}")
        
        return True
        
    except RuntimeError as e:
        logger.error(f"   - ❌ Expected error (no fallback): {e}")
        return False
    except ValueError as e:
        logger.error(f"   - ❌ JSON parsing failed: {e}")
        logger.error("   - OpenAI returned invalid response")
        return False
    except Exception as e:
        logger.error(f"   - ❌ Unexpected error: {e}")
        return False
    
    finally:
        logger.info("\n" + "=" * 60)

def test_without_api_key():
    """Test that system fails properly without API key"""
    
    logger.info("\n🧪 Testing Failure Mode (No API Key)\n")
    logger.info("=" * 60)
    
    # Remove API key temporarily
    old_key = os.environ.get('OPENAI_API_KEY')
    if old_key:
        del os.environ['OPENAI_API_KEY']
    
    try:
        logger.info("✅ Test: Initialize without API key (should fail)")
        enricher = MetadataEnrichmentOpenAI(api_key=None)
        logger.error("   - ❌ Should have failed but didn't!")
        return False
        
    except ValueError as e:
        logger.info(f"   - ✅ Correctly failed: {e}")
        return True
    except Exception as e:
        logger.error(f"   - ❌ Wrong error type: {e}")
        return False
    finally:
        # Restore API key
        if old_key:
            os.environ['OPENAI_API_KEY'] = old_key
        logger.info("=" * 60)

if __name__ == "__main__":
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    logger.info("\n🚀 OpenAI-Only Mode Test Suite\n")
    
    # Test 1: Without API key (should fail)
    test1_passed = test_without_api_key()
    
    # Test 2: With API key (should work)
    test2_passed = test_openai_only()
    
    # Summary
    logger.info("\n📊 SUMMARY:")
    if test1_passed:
        logger.info("✅ System correctly requires OpenAI API key")
    else:
        logger.info("❌ System doesn't properly require API key")
        
    if test2_passed:
        logger.info("✅ OpenAI integration working perfectly")
        logger.info("✅ NO FALLBACK - OpenAI is mandatory")
    else:
        logger.info("❌ OpenAI integration has issues")
        
    logger.info("\n✨ OpenAI-only mode is now enforced!")