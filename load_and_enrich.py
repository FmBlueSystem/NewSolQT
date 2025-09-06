#!/usr/bin/env python3
"""
Load audio files and enrich them with AI
"""

import os
import sys
from pathlib import Path

# Set environment to avoid Qt errors
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from database import MusicDatabase
from metadata_extractor import MetadataExtractor
from audio_analyzer_unified import UnifiedAudioAnalyzer
from ai_analysis.metadata_enrichment_openai import MetadataEnrichmentOpenAI
from ai_analysis.genre_classifier_advanced import AdvancedGenreClassifier
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def load_and_enrich():
    """Load audio files and enrich with AI"""
    
    logger.info("🚀 Starting Audio Load and AI Enrichment Process...")
    
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Initialize components
    db = MusicDatabase("music_library.db")
    analyzer = UnifiedAudioAnalyzer()
    enricher = MetadataEnrichmentOpenAI()
    genre_classifier = AdvancedGenreClassifier()
    
    # Find audio files
    audio_dir = Path("AudioTest")
    if not audio_dir.exists():
        logger.error(f"Audio directory not found: {audio_dir}")
        return
    
    audio_files = list(audio_dir.glob("*.flac"))[:2]  # Process first 2 files
    logger.info(f"📁 Found {len(audio_files)} audio files to process")
    
    for audio_file in audio_files:
        logger.info(f"\n🎵 Processing: {audio_file.name}")
        
        # Step 1: Extract metadata
        logger.info("  📋 Extracting metadata...")
        metadata = MetadataExtractor.extract_metadata(str(audio_file), with_pixmap=False)
        logger.info(f"     Title: {metadata.get('title', 'Unknown')}")
        logger.info(f"     Artist: {metadata.get('artist', 'Unknown')}")
        
        # Step 2: Analyze audio features
        logger.info("  🎧 Analyzing audio features...")
        features = analyzer.analyze_file(str(audio_file), metadata)
        logger.info(f"     BPM: {features.get('bpm', 0):.1f}")
        logger.info(f"     Key: {features.get('key', 'Unknown')}")
        logger.info(f"     Energy: {features.get('energy', 0):.2f}")
        
        # Step 3: Classify genre based on features - SKIPPED for now
        logger.info("  📁 Skipping genre classification...")
        genre_result = {'genre': 'Unknown', 'subgenre': 'Unknown', 'confidence': 0}
        
        # Combine all metadata
        complete_metadata = {**metadata, **features}
        complete_metadata['file_path'] = str(audio_file)
        complete_metadata['detected_genre'] = genre_result.get('genre')
        complete_metadata['detected_subgenre'] = genre_result.get('subgenre')
        
        # Save to database
        track_id = db.add_track(complete_metadata)
        logger.info(f"  💾 Saved to database (ID: {track_id})")
        
        # Step 4: AI Enrichment with OpenAI
        if enricher.enabled:
            logger.info("  🤖 Enriching with OpenAI GPT-4...")
            
            track_data = {
                'title': metadata.get('title', ''),
                'artist': metadata.get('artist', ''),
                'album': metadata.get('album', ''),
                'bpm': features.get('bpm', 0),
                'key': features.get('key', ''),
                'energy': features.get('energy', 0),
                'detected_genre': genre_result.get('genre'),
                'detected_subgenre': genre_result.get('subgenre')
            }
            
            try:
                enriched = enricher.enrich_track(track_data, {})
                
                if enriched:
                    logger.info("     ✅ AI Enrichment successful!")
                    logger.info(f"     AI Genre: {enriched.get('genre', 'N/A')}")
                    logger.info(f"     AI Subgenre: {enriched.get('subgenre', 'N/A')}")
                    logger.info(f"     Mood: {enriched.get('mood', 'N/A')}")
                    logger.info(f"     Era: {enriched.get('era', 'N/A')}")
                    logger.info(f"     Cultural Context: {enriched.get('cultural_context', 'N/A')}")
                    logger.info(f"     Similar Artists: {', '.join(enriched.get('similar_artists', []))}")
                    logger.info(f"     Tags: {', '.join(enriched.get('tags', []))}")
                    
                    # Update database with AI enrichment
                    if track_id and enriched.get('genre'):
                        # Store AI analysis in separate table
                        db.conn.execute("""
                            INSERT OR REPLACE INTO ai_analysis 
                            (track_id, genre, subgenre, mood, era, instruments, 
                             cultural_context, similar_artists, tags, confidence_score)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            track_id,
                            str(enriched.get('genre', {}).get('primary', '')) if isinstance(enriched.get('genre'), dict) else str(enriched.get('genre', '')),
                            enriched.get('genre', {}).get('subgenre', '') if isinstance(enriched.get('genre'), dict) else enriched.get('subgenre', ''),
                            enriched.get('mood', {}).get('primary', '') if isinstance(enriched.get('mood'), dict) else str(enriched.get('mood', '')),
                            str(enriched.get('era', '')),
                            ','.join(enriched.get('instruments', [])) if isinstance(enriched.get('instruments'), list) else str(enriched.get('instruments', '')),
                            str(enriched.get('cultural_context', '')),
                            ','.join(enriched.get('similar_artists', [])) if isinstance(enriched.get('similar_artists'), list) else str(enriched.get('similar_artists', '')),
                            ','.join(enriched.get('tags', [])) if isinstance(enriched.get('tags'), list) else str(enriched.get('tags', '')),
                            float(enriched.get('confidence_scores', {}).get('overall', 0.0)) if isinstance(enriched.get('confidence_scores'), dict) else float(enriched.get('confidence_score', 0.0))
                        ))
                        db.conn.commit()
                        logger.info("     💾 AI enrichment saved to database")
                        
            except Exception as e:
                logger.error(f"     ❌ AI enrichment failed: {e}")
        else:
            logger.warning("  ⚠️ OpenAI enrichment not enabled")
    
    # Show final stats
    track_count = db.conn.execute("SELECT COUNT(*) FROM tracks").fetchone()[0]
    ai_count = db.conn.execute("SELECT COUNT(*) FROM ai_analysis").fetchone()[0]
    
    logger.info(f"\n✨ Process Complete!")
    logger.info(f"   Total tracks in database: {track_count}")
    logger.info(f"   Tracks with AI enrichment: {ai_count}")
    
    db.close()

if __name__ == "__main__":
    load_and_enrich()