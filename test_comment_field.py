#!/usr/bin/env python3
"""
Test reading COMMENT field from audio files
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from metadata_extractor import MetadataExtractor
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

def test_comment_extraction():
    """Test extracting COMMENT field from audio files"""
    
    logger.info("🔍 Testing COMMENT field extraction\n")
    logger.info("=" * 60)
    
    # Find audio files
    audio_dir = Path("AudioTest")
    if not audio_dir.exists():
        logger.error(f"Audio directory not found: {audio_dir}")
        return
    
    audio_files = list(audio_dir.glob("*.flac"))[:3]  # Test first 3 files
    
    for audio_file in audio_files:
        logger.info(f"\n📁 File: {audio_file.name}")
        logger.info("-" * 40)
        
        # Extract metadata
        metadata = MetadataExtractor.extract_metadata(str(audio_file), with_pixmap=False)
        
        # Display basic info
        logger.info(f"  Title: {metadata.get('title', 'Unknown')}")
        logger.info(f"  Artist: {metadata.get('artist', 'Unknown')}")
        
        # Check COMMENT field
        if 'comment' in metadata:
            logger.info(f"  ✅ COMMENT field found: {metadata['comment']}")
            
            # Check parsed values
            if 'comment_key' in metadata:
                logger.info(f"     📍 Parsed Key: {metadata['comment_key']}")
            if 'comment_energy' in metadata:
                logger.info(f"     ⚡ Parsed Energy: {metadata['comment_energy']}")
        else:
            logger.info("  ❌ No COMMENT field found")
        
        # Also check direct MixedInKey fields
        if 'INITIALKEY' in metadata:
            logger.info(f"  🎵 INITIALKEY field: {metadata['INITIALKEY']}")
        if 'ENERGYLEVEL' in metadata:
            logger.info(f"  💪 ENERGYLEVEL field: {metadata['ENERGYLEVEL']}")
        if 'BPM' in metadata:
            logger.info(f"  🥁 BPM field: {metadata['BPM']}")
    
    logger.info("\n" + "=" * 60)
    logger.info("\n📊 RESUMEN:")
    logger.info("\nEl campo COMMENT se lee en la ETAPA 1 (Extracción de Metadata)")
    logger.info("Ubicación: metadata_extractor.py, líneas 62-76")
    logger.info("\nContenido típico del COMMENT:")
    logger.info("  - Key musical (ej: '12A')")
    logger.info("  - Nivel de energía (ej: 'Energy 4')")
    logger.info("  - Formato: 'KEY - Energy LEVEL'")

if __name__ == "__main__":
    test_comment_extraction()