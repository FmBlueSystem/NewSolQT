#!/usr/bin/env python3
"""
Benchmark script for MixedInKey performance testing
Compares analysis speed with and without MixedInKey data
"""

import sys
import time
import argparse
import statistics
from pathlib import Path
from typing import List, Dict, Tuple
import json

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from metadata_extractor import MetadataExtractor
from audio_analyzer_mixedinkey import MixedInKeyAwareAnalyzer
from hamms_analyzer import HAMMSAnalyzer
from utils.logger import setup_logger

logger = setup_logger(__name__)


class MixedInKeyBenchmark:
    """Benchmark MixedInKey vs calculated analysis performance"""
    
    def __init__(self):
        self.mik_analyzer = MixedInKeyAwareAnalyzer()
        self.hamms_analyzer = HAMMSAnalyzer()
        self.results = {
            'with_mixedinkey': [],
            'without_mixedinkey': [],
            'files_tested': [],
            'summary': {}
        }
    
    def benchmark_file(self, file_path: str, runs: int = 3) -> Dict:
        """
        Benchmark a single file analysis
        
        Args:
            file_path: Path to audio file
            runs: Number of benchmark runs
            
        Returns:
            Dict with benchmark results
        """
        result = {
            'file': file_path,
            'has_mixedinkey': False,
            'times': [],
            'avg_time': 0,
            'metadata': {}
        }
        
        try:
            # Extract metadata once
            metadata = MetadataExtractor.extract_metadata(file_path, with_pixmap=False)
            result['metadata'] = {
                'title': metadata.get('title', 'Unknown'),
                'artist': metadata.get('artist', 'Unknown'),
                'duration': metadata.get('duration', 0)
            }
            
            # Check if has MixedInKey data
            has_mik = self.mik_analyzer._detect_mixedinkey(metadata)
            result['has_mixedinkey'] = has_mik
            
            # Run benchmark multiple times
            for _ in range(runs):
                start_time = time.perf_counter()
                analysis = self.mik_analyzer.analyze_file(file_path, metadata)
                elapsed = time.perf_counter() - start_time
                result['times'].append(elapsed)
            
            result['avg_time'] = statistics.mean(result['times'])
            result['std_dev'] = statistics.stdev(result['times']) if len(result['times']) > 1 else 0
            result['analysis_source'] = analysis.get('analysis_source', 'unknown')
            
        except Exception as e:
            logger.error(f"Error benchmarking {file_path}: {e}")
            result['error'] = str(e)
        
        return result
    
    def benchmark_directory(self, directory: str, max_files: int = None, 
                          extensions: List[str] = None, runs: int = 3) -> Dict:
        """
        Benchmark all audio files in a directory
        
        Args:
            directory: Path to directory
            max_files: Maximum number of files to test
            extensions: List of file extensions to check
            runs: Number of benchmark runs per file
            
        Returns:
            Dict with benchmark statistics
        """
        if extensions is None:
            extensions = ['.mp3', '.flac', '.m4a', '.wav']
        
        dir_path = Path(directory)
        if not dir_path.exists():
            logger.error(f"Directory does not exist: {directory}")
            return self.results
        
        # Find audio files
        audio_files = []
        for ext in extensions:
            audio_files.extend(dir_path.glob(f'**/*{ext}'))
        
        # Limit number of files if specified
        if max_files:
            audio_files = audio_files[:max_files]
        
        print(f"Benchmarking {len(audio_files)} audio files...")
        print(f"Running {runs} iterations per file\n")
        
        # Benchmark each file
        for i, file_path in enumerate(audio_files, 1):
            print(f"[{i}/{len(audio_files)}] Testing: {file_path.name}")
            
            result = self.benchmark_file(str(file_path), runs)
            self.results['files_tested'].append(result)
            
            if result['has_mixedinkey']:
                self.results['with_mixedinkey'].append(result['avg_time'])
            else:
                self.results['without_mixedinkey'].append(result['avg_time'])
            
            # Show progress
            if result['has_mixedinkey']:
                print(f"  ✓ MixedInKey data found - {result['avg_time']:.3f}s")
            else:
                print(f"  ○ No MixedInKey data - {result['avg_time']:.3f}s")
        
        # Calculate summary statistics
        self._calculate_summary()
        
        return self.results
    
    def _calculate_summary(self):
        """Calculate summary statistics"""
        summary = {}
        
        # Statistics for files with MixedInKey
        if self.results['with_mixedinkey']:
            times_mik = self.results['with_mixedinkey']
            summary['with_mixedinkey'] = {
                'count': len(times_mik),
                'avg_time': statistics.mean(times_mik),
                'median_time': statistics.median(times_mik),
                'min_time': min(times_mik),
                'max_time': max(times_mik),
                'std_dev': statistics.stdev(times_mik) if len(times_mik) > 1 else 0
            }
        
        # Statistics for files without MixedInKey
        if self.results['without_mixedinkey']:
            times_no_mik = self.results['without_mixedinkey']
            summary['without_mixedinkey'] = {
                'count': len(times_no_mik),
                'avg_time': statistics.mean(times_no_mik),
                'median_time': statistics.median(times_no_mik),
                'min_time': min(times_no_mik),
                'max_time': max(times_no_mik),
                'std_dev': statistics.stdev(times_no_mik) if len(times_no_mik) > 1 else 0
            }
        
        # Calculate speedup if both types exist
        if self.results['with_mixedinkey'] and self.results['without_mixedinkey']:
            avg_with = summary['with_mixedinkey']['avg_time']
            avg_without = summary['without_mixedinkey']['avg_time']
            summary['speedup_factor'] = avg_without / avg_with if avg_with > 0 else 0
            summary['time_saved_per_track'] = avg_without - avg_with
            
            # Project savings for large libraries
            for lib_size in [100, 1000, 10000]:
                time_saved_hours = (summary['time_saved_per_track'] * lib_size) / 3600
                summary[f'time_saved_{lib_size}_tracks'] = f"{time_saved_hours:.1f} hours"
        
        self.results['summary'] = summary
    
    def print_report(self):
        """Print benchmark report"""
        print("\n" + "="*60)
        print("MixedInKey Performance Benchmark Report")
        print("="*60)
        
        summary = self.results['summary']
        
        # Report for files with MixedInKey
        if 'with_mixedinkey' in summary:
            stats = summary['with_mixedinkey']
            print(f"\nFiles WITH MixedInKey data: {stats['count']}")
            print(f"  Average time: {stats['avg_time']:.3f}s")
            print(f"  Median time:  {stats['median_time']:.3f}s")
            print(f"  Min time:     {stats['min_time']:.3f}s")
            print(f"  Max time:     {stats['max_time']:.3f}s")
            print(f"  Std dev:      {stats['std_dev']:.3f}s")
        
        # Report for files without MixedInKey
        if 'without_mixedinkey' in summary:
            stats = summary['without_mixedinkey']
            print(f"\nFiles WITHOUT MixedInKey data: {stats['count']}")
            print(f"  Average time: {stats['avg_time']:.3f}s")
            print(f"  Median time:  {stats['median_time']:.3f}s")
            print(f"  Min time:     {stats['min_time']:.3f}s")
            print(f"  Max time:     {stats['max_time']:.3f}s")
            print(f"  Std dev:      {stats['std_dev']:.3f}s")
        
        # Performance comparison
        if 'speedup_factor' in summary:
            print("\n" + "-"*40)
            print("Performance Comparison")
            print("-"*40)
            print(f"Speedup factor: {summary['speedup_factor']:.1f}x faster with MixedInKey")
            print(f"Time saved per track: {summary['time_saved_per_track']:.2f}s")
            
            print("\nProjected time savings for large libraries:")
            for size in [100, 1000, 10000]:
                key = f'time_saved_{size}_tracks'
                if key in summary:
                    print(f"  {size:,} tracks: {summary[key]}")
        
        # Show slowest files
        print("\n" + "-"*40)
        print("Slowest files analyzed:")
        print("-"*40)
        sorted_files = sorted(self.results['files_tested'], 
                            key=lambda x: x['avg_time'], reverse=True)
        for file_info in sorted_files[:5]:
            name = Path(file_info['file']).name
            time_str = f"{file_info['avg_time']:.3f}s"
            source = file_info.get('analysis_source', 'unknown')
            print(f"  {time_str} - {name} ({source})")
        
        print("\n" + "="*60)
    
    def save_report(self, output_file: str):
        """Save benchmark report to JSON file"""
        # Prepare data for JSON serialization
        export_data = {
            'summary': self.results['summary'],
            'total_files': len(self.results['files_tested']),
            'files_with_mixedinkey': len(self.results['with_mixedinkey']),
            'files_without_mixedinkey': len(self.results['without_mixedinkey']),
            'detailed_results': []
        }
        
        # Add detailed results
        for file_result in self.results['files_tested']:
            export_data['detailed_results'].append({
                'file': Path(file_result['file']).name,
                'has_mixedinkey': file_result['has_mixedinkey'],
                'avg_time': file_result['avg_time'],
                'analysis_source': file_result.get('analysis_source', 'unknown')
            })
        
        with open(output_file, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        print(f"\nBenchmark report saved to: {output_file}")
    
    def simulate_library_import(self, total_tracks: int, mixedinkey_percentage: float = 0.7):
        """
        Simulate import time for a music library
        
        Args:
            total_tracks: Total number of tracks in library
            mixedinkey_percentage: Percentage of tracks with MixedInKey data
        """
        print("\n" + "="*60)
        print("Library Import Time Simulation")
        print("="*60)
        
        summary = self.results['summary']
        
        if 'with_mixedinkey' not in summary or 'without_mixedinkey' not in summary:
            print("Error: Need both MixedInKey and non-MixedInKey benchmarks to simulate")
            return
        
        tracks_with_mik = int(total_tracks * mixedinkey_percentage)
        tracks_without_mik = total_tracks - tracks_with_mik
        
        time_with_mik = tracks_with_mik * summary['with_mixedinkey']['avg_time']
        time_without_mik = tracks_without_mik * summary['without_mixedinkey']['avg_time']
        total_time = time_with_mik + time_without_mik
        
        # Compare with all tracks calculated
        time_all_calculated = total_tracks * summary['without_mixedinkey']['avg_time']
        time_saved = time_all_calculated - total_time
        
        print(f"\nLibrary size: {total_tracks:,} tracks")
        print(f"Tracks with MixedInKey: {tracks_with_mik:,} ({mixedinkey_percentage*100:.0f}%)")
        print(f"Tracks without MixedInKey: {tracks_without_mik:,}")
        
        print(f"\nEstimated import time WITH MixedInKey integration:")
        print(f"  Total: {total_time/3600:.1f} hours")
        print(f"  - MixedInKey tracks: {time_with_mik/3600:.1f} hours")
        print(f"  - Calculated tracks: {time_without_mik/3600:.1f} hours")
        
        print(f"\nEstimated import time WITHOUT MixedInKey integration:")
        print(f"  Total: {time_all_calculated/3600:.1f} hours (all calculated)")
        
        print(f"\nTime saved: {time_saved/3600:.1f} hours ({(time_saved/time_all_calculated)*100:.0f}% faster)")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Benchmark MixedInKey performance')
    parser.add_argument('path', help='File or directory to benchmark')
    parser.add_argument('--tracks', type=int, help='Maximum number of tracks to test')
    parser.add_argument('--runs', type=int, default=3, help='Number of benchmark runs per file')
    parser.add_argument('--save', help='Save report to JSON file')
    parser.add_argument('--simulate', type=int, help='Simulate library import for N tracks')
    parser.add_argument('--mik-percentage', type=float, default=0.7,
                       help='Percentage of tracks with MixedInKey for simulation (0.0-1.0)')
    
    args = parser.parse_args()
    
    benchmark = MixedInKeyBenchmark()
    
    path = Path(args.path)
    
    if path.is_file():
        # Single file benchmark
        print(f"Benchmarking single file: {path}")
        result = benchmark.benchmark_file(str(path), args.runs)
        
        print("\n" + "="*60)
        print("Single File Benchmark Result")
        print("="*60)
        print(f"File: {path.name}")
        print(f"Has MixedInKey: {result['has_mixedinkey']}")
        print(f"Average time: {result['avg_time']:.3f}s")
        print(f"Analysis source: {result.get('analysis_source', 'unknown')}")
        
        if len(result['times']) > 1:
            print(f"All times: {[f'{t:.3f}s' for t in result['times']]}")
            print(f"Std deviation: {result['std_dev']:.3f}s")
    
    elif path.is_dir():
        # Directory benchmark
        benchmark.benchmark_directory(str(path), args.tracks, runs=args.runs)
        benchmark.print_report()
        
        if args.save:
            benchmark.save_report(args.save)
        
        if args.simulate:
            benchmark.simulate_library_import(args.simulate, args.mik_percentage)
    
    else:
        print(f"Error: {args.path} is not a valid file or directory")
        sys.exit(1)


if __name__ == '__main__':
    main()