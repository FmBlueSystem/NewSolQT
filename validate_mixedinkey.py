#!/usr/bin/env python3
"""
Validation script for MixedInKey detection
Checks audio files for MixedInKey tags and validates the detection system
"""

import sys
import os
from pathlib import Path
import argparse
import json
from typing import Dict, List, Tuple

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from metadata_extractor import MetadataExtractor
from audio_analyzer_mixedinkey import MixedInKeyAwareAnalyzer
from hamms_analyzer import HAMMSAnalyzer
from utils.logger import setup_logger

logger = setup_logger(__name__)


class MixedInKeyValidator:
    """Validate MixedInKey detection and normalization"""
    
    def __init__(self):
        self.mik_analyzer = MixedInKeyAwareAnalyzer()
        self.hamms_analyzer = HAMMSAnalyzer()
        self.stats = {
            'total_files': 0,
            'with_mixedinkey': 0,
            'without_mixedinkey': 0,
            'errors': 0,
            'files_with_mik': [],
            'files_without_mik': []
        }
    
    def validate_file(self, file_path: str) -> Dict:
        """
        Validate a single audio file for MixedInKey data
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Dict with validation results
        """
        result = {
            'file': file_path,
            'has_mixedinkey': False,
            'tags': {},
            'normalized': {},
            'errors': []
        }
        
        try:
            # Extract metadata
            metadata = MetadataExtractor.extract_metadata(file_path, with_pixmap=False)
            
            # Check for MixedInKey tags
            mik_tags = {}
            if metadata.get('BPM'):
                mik_tags['BPM'] = metadata['BPM']
            if metadata.get('INITIALKEY'):
                mik_tags['INITIALKEY'] = metadata['INITIALKEY']
            if metadata.get('ENERGYLEVEL'):
                mik_tags['ENERGYLEVEL'] = metadata['ENERGYLEVEL']
            
            result['tags'] = mik_tags
            
            # Detect MixedInKey
            has_mik = self.mik_analyzer._detect_mixedinkey(metadata)
            result['has_mixedinkey'] = has_mik
            
            if has_mik:
                # Process and normalize MixedInKey data
                normalized = self.mik_analyzer._process_mixedinkey_data(metadata)
                result['normalized'] = {
                    'bpm': normalized.get('bpm'),
                    'key': normalized.get('key'),
                    'camelot': normalized.get('camelot'),
                    'energy': normalized.get('energy_level')
                }
                
                # Also test HAMMS normalization
                hamms_normalized = self.hamms_analyzer.normalize_mixedinkey_data(metadata)
                result['hamms_normalized'] = hamms_normalized
            
            # Add basic metadata
            result['title'] = metadata.get('title', 'Unknown')
            result['artist'] = metadata.get('artist', 'Unknown')
            result['duration'] = metadata.get('duration', 0)
            
        except Exception as e:
            result['errors'].append(str(e))
            logger.error(f"Error validating {file_path}: {e}")
        
        return result
    
    def validate_directory(self, directory: str, extensions: List[str] = None) -> Dict:
        """
        Validate all audio files in a directory
        
        Args:
            directory: Path to directory
            extensions: List of file extensions to check
            
        Returns:
            Dict with validation statistics
        """
        if extensions is None:
            extensions = ['.mp3', '.flac', '.m4a', '.wav']
        
        dir_path = Path(directory)
        if not dir_path.exists():
            logger.error(f"Directory does not exist: {directory}")
            return self.stats
        
        # Find all audio files
        audio_files = []
        for ext in extensions:
            audio_files.extend(dir_path.glob(f'**/*{ext}'))
        
        logger.info(f"Found {len(audio_files)} audio files to validate")
        
        # Validate each file
        for file_path in audio_files:
            self.stats['total_files'] += 1
            result = self.validate_file(str(file_path))
            
            if result['errors']:
                self.stats['errors'] += 1
            elif result['has_mixedinkey']:
                self.stats['with_mixedinkey'] += 1
                self.stats['files_with_mik'].append({
                    'file': str(file_path.name),
                    'bpm': result['normalized'].get('bpm'),
                    'key': result['normalized'].get('camelot'),
                    'energy': result['normalized'].get('energy')
                })
            else:
                self.stats['without_mixedinkey'] += 1
                self.stats['files_without_mik'].append(str(file_path.name))
            
            # Print progress
            if self.stats['total_files'] % 10 == 0:
                print(f"Processed {self.stats['total_files']} files...")
        
        return self.stats
    
    def print_report(self):
        """Print validation report"""
        print("\n" + "="*60)
        print("MixedInKey Validation Report")
        print("="*60)
        
        print(f"\nTotal files scanned: {self.stats['total_files']}")
        print(f"Files with MixedInKey data: {self.stats['with_mixedinkey']}")
        print(f"Files without MixedInKey data: {self.stats['without_mixedinkey']}")
        print(f"Files with errors: {self.stats['errors']}")
        
        if self.stats['with_mixedinkey'] > 0:
            percentage = (self.stats['with_mixedinkey'] / self.stats['total_files']) * 100
            print(f"\nMixedInKey coverage: {percentage:.1f}%")
        
        # Show sample of files with MixedInKey
        if self.stats['files_with_mik']:
            print("\n" + "-"*40)
            print("Sample files WITH MixedInKey data:")
            print("-"*40)
            for file_info in self.stats['files_with_mik'][:5]:
                print(f"  {file_info['file']}")
                print(f"    BPM: {file_info['bpm']}, Key: {file_info['key']}, Energy: {file_info['energy']}")
        
        # Show sample of files without MixedInKey
        if self.stats['files_without_mik']:
            print("\n" + "-"*40)
            print("Sample files WITHOUT MixedInKey data:")
            print("-"*40)
            for filename in self.stats['files_without_mik'][:5]:
                print(f"  {filename}")
        
        print("\n" + "="*60)
    
    def save_report(self, output_file: str):
        """Save validation report to JSON file"""
        with open(output_file, 'w') as f:
            json.dump(self.stats, f, indent=2)
        print(f"\nReport saved to: {output_file}")
    
    def test_conversion_table(self):
        """Test the Camelot conversion table"""
        print("\n" + "="*60)
        print("Camelot Conversion Table Test")
        print("="*60)
        
        test_keys = ['1A', '1B', '8A', '8B', '12A', '12B']
        
        print("\nMixedInKey Analyzer Conversions:")
        for camelot in test_keys:
            musical = self.mik_analyzer.CAMELOT_TO_KEY.get(camelot)
            print(f"  {camelot} → {musical}")
        
        print("\nHAMMS Analyzer Conversions:")
        for camelot in test_keys:
            musical = self.hamms_analyzer.CAMELOT_TO_KEY.get(camelot)
            print(f"  {camelot} → {musical}")
        
        # Test reverse mapping
        print("\nReverse Mapping (Musical → Camelot):")
        test_musical = ['Am', 'C', 'Em', 'G', 'F#m', 'A']
        for key in test_musical:
            camelot = self.mik_analyzer.KEY_TO_CAMELOT.get(key)
            print(f"  {key} → {camelot}")
    
    def test_single_file(self, file_path: str):
        """Test a single file in detail"""
        print("\n" + "="*60)
        print(f"Detailed Analysis: {Path(file_path).name}")
        print("="*60)
        
        result = self.validate_file(file_path)
        
        print(f"\nFile: {result['file']}")
        print(f"Title: {result['title']}")
        print(f"Artist: {result['artist']}")
        print(f"Duration: {result['duration']:.2f}s" if result['duration'] else "Duration: Unknown")
        
        print(f"\nHas MixedInKey data: {result['has_mixedinkey']}")
        
        if result['tags']:
            print("\nMixedInKey Tags Found:")
            for tag, value in result['tags'].items():
                print(f"  {tag}: {value}")
        
        if result['normalized']:
            print("\nNormalized Data:")
            for key, value in result['normalized'].items():
                print(f"  {key}: {value}")
        
        if result.get('hamms_normalized'):
            print("\nHAMMS Normalized:")
            print(f"  Source: {result['hamms_normalized'].get('analysis_source')}")
            print(f"  Confidence: {result['hamms_normalized'].get('source_confidence')}")
        
        if result['errors']:
            print("\nErrors:")
            for error in result['errors']:
                print(f"  - {error}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Validate MixedInKey detection')
    parser.add_argument('path', help='File or directory to validate')
    parser.add_argument('--save', help='Save report to JSON file')
    parser.add_argument('--test-conversions', action='store_true', 
                       help='Test Camelot conversion table')
    parser.add_argument('--extensions', nargs='+', 
                       default=['.mp3', '.flac', '.m4a', '.wav'],
                       help='File extensions to check')
    
    args = parser.parse_args()
    
    validator = MixedInKeyValidator()
    
    # Test conversion table if requested
    if args.test_conversions:
        validator.test_conversion_table()
        return
    
    path = Path(args.path)
    
    if path.is_file():
        # Single file validation
        validator.test_single_file(str(path))
    elif path.is_dir():
        # Directory validation
        validator.validate_directory(str(path), args.extensions)
        validator.print_report()
        
        if args.save:
            validator.save_report(args.save)
    else:
        print(f"Error: {args.path} is not a valid file or directory")
        sys.exit(1)


if __name__ == '__main__':
    main()