#!/usr/bin/env python3
"""
Test AI enrichment with OpenAI for genre classification and metadata enhancement
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from ai_analysis.metadata_enrichment_openai import MetadataEnrichmentOpenAI
from ai_analysis.genre_classifier_advanced import AdvancedGenreClassifier
from database import MusicDatabase
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_ai_enrichment():
    """Test AI enrichment on tracks in database"""
    
    # Initialize components
    logger.info("🚀 Initializing AI Enrichment System...")
    
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        logger.error("❌ OPENAI_API_KEY not found in environment")
        return
    
    logger.info("✅ OpenAI API key found")
    
    # Initialize enrichment system
    enricher = MetadataEnrichmentOpenAI(api_key=api_key, model="gpt-4")
    genre_classifier = AdvancedGenreClassifier()
    
    if not enricher.enabled:
        logger.error("❌ OpenAI enrichment not enabled")
        return
    
    # Connect to database
    db = MusicDatabase("music_library.db")
    
    # Get tracks from database
    tracks = db.get_all_tracks()[:2]  # Test with first 2 tracks
    
    if not tracks:
        logger.warning("No tracks found in database")
        return
    
    logger.info(f"📊 Found {len(tracks)} tracks to enrich")
    
    for track in tracks:
        logger.info(f"\n🎵 Processing: {track.get('title', 'Unknown')} - {track.get('artist', 'Unknown')}")
        
        # Prepare track data
        track_data = {
            'title': track.get('title', ''),
            'artist': track.get('artist', ''),
            'album': track.get('album', ''),
            'bpm': track.get('bpm', 0),
            'key': track.get('key', ''),
            'energy': track.get('energy', 0),
            'genre': track.get('genre', '')
        }
        
        # Classify genre based on audio features
        if track.get('bpm') and track.get('energy'):
            genre_result = genre_classifier.classify(
                bpm=track.get('bpm', 120),
                energy=track.get('energy', 0.5),
                spectral_centroid=track.get('spectral_centroid', 3000),
                danceability=track.get('danceability', 0.5),
                valence=track.get('valence', 0.5)
            )
            
            logger.info(f"  📁 Genre Classification: {genre_result.get('genre')} - {genre_result.get('subgenre')}")
            logger.info(f"     Confidence: {genre_result.get('confidence', 0):.1%}")
            
            track_data['detected_genre'] = genre_result.get('genre')
            track_data['detected_subgenre'] = genre_result.get('subgenre')
        
        # Prepare HAMMS data if available
        hamms_data = {}
        if track.get('hamms_vector'):
            hamms_data = {
                'vector': track.get('hamms_vector'),
                'cluster': track.get('cluster_id', -1)
            }
        
        # Enrich with OpenAI
        logger.info("  🤖 Sending to OpenAI for enrichment...")
        
        try:
            enriched = enricher.enrich_track(track_data, hamms_data)
            
            if enriched:
                logger.info("  ✅ AI Enrichment successful!")
                logger.info(f"     Genre: {enriched.get('genre', 'N/A')}")
                logger.info(f"     Subgenre: {enriched.get('subgenre', 'N/A')}")
                logger.info(f"     Mood: {enriched.get('mood', 'N/A')}")
                logger.info(f"     Era: {enriched.get('era', 'N/A')}")
                logger.info(f"     Instruments: {enriched.get('instruments', 'N/A')}")
                logger.info(f"     Similar Artists: {enriched.get('similar_artists', 'N/A')}")
                logger.info(f"     Tags: {enriched.get('tags', 'N/A')}")
                
                # Update database with enriched data
                if enriched.get('genre'):
                    db.update_track_metadata(track['id'], {
                        'genre': enriched.get('genre'),
                        'subgenre': enriched.get('subgenre'),
                        'mood': enriched.get('mood'),
                        'era': enriched.get('era'),
                        'ai_enriched': True
                    })
                    logger.info("  💾 Updated database with AI enrichment")
                
            else:
                logger.warning("  ⚠️ No enrichment data returned")
                
        except Exception as e:
            logger.error(f"  ❌ Enrichment failed: {e}")
    
    # Close database
    db.close()
    logger.info("\n✨ AI Enrichment test complete!")

if __name__ == "__main__":
    test_ai_enrichment()