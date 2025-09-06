"""
Performance tests for grouping system with large music libraries.
"""

import unittest
import time
import random
import string
from typing import List, Dict, Any
import numpy as np

from src.core.grouping import GroupingEngine, GroupingConfig
from src.core.grouping.grouping_engine import GroupingType


class TestLargeLibraryPerformance(unittest.TestCase):
    """Performance tests with large track collections."""
    
    @classmethod
    def setUpClass(cls):
        """Set up large test dataset once for all tests."""
        cls.large_library = cls._generate_large_library(10000)
        cls.huge_library = None  # Generated on demand
    
    @staticmethod
    def _generate_large_library(size: int) -> List[Dict[str, Any]]:
        """Generate a large synthetic music library."""
        genres = ["Rock", "Pop", "Electronic", "Jazz", "Classical", "Hip Hop",
                 "Country", "R&B", "Metal", "Folk", "Blues", "Reggae"]
        moods = ["happy", "sad", "energetic", "calm", "angry", "romantic",
                "mysterious", "uplifting", "melancholic", "aggressive"]
        artists = [f"Artist_{i}" for i in range(size // 10)]
        
        tracks = []
        for i in range(size):
            track = {
                "id": f"track_{i}",
                "title": f"Song {''.join(random.choices(string.ascii_letters, k=10))}",
                "artist": random.choice(artists),
                "genre": random.choice(genres),
                "year": random.randint(1960, 2024),
                "bpm": random.randint(60, 200),
                "energy": random.random(),
                "mood": random.choice(moods),
                "mood_confidence": random.random(),
                "key": random.choice(["C", "D", "E", "F", "G", "A", "B"]),
                "duration": random.randint(120, 480),
                "acousticness": random.random(),
                "instrumentalness": random.random(),
                "speechiness": random.random(),
                "liveness": random.random(),
                "valence": random.random(),
            }
            
            # Add mood vector for some tracks
            if random.random() > 0.3:
                track["mood_vector"] = np.random.rand(10).tolist()
            
            # Add lyrics theme for some tracks
            if random.random() > 0.4:
                themes = ["love", "party", "introspection", "social", "nature"]
                track["lyrics_theme"] = random.choice(themes)
            
            tracks.append(track)
        
        return tracks
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = GroupingConfig(
            max_items=50000,
            cache_enabled=True,
            cache_ttl=60
        )
        self.engine = GroupingEngine(self.config)
    
    def test_performance_10k_tracks_genre(self):
        """Test genre grouping performance with 10k tracks."""
        start_time = time.time()
        
        result = self.engine.group(
            self.large_library,
            GroupingType.GENRE,
            {"grouping_level": "main"}
        )
        
        elapsed_time = time.time() - start_time
        
        # Assert performance requirements
        self.assertLess(elapsed_time, 2.0, 
                       f"Genre grouping took {elapsed_time:.2f}s, expected < 2s")
        
        # Verify results
        self.assertGreater(len(result.groups), 0)
        total_tracks = sum(len(g["tracks"]) for g in result.groups)
        self.assertEqual(total_tracks, len(self.large_library))
        
        print(f"Genre grouping 10k tracks: {elapsed_time:.3f}s")
    
    def test_performance_10k_tracks_year(self):
        """Test year grouping performance with 10k tracks."""
        start_time = time.time()
        
        result = self.engine.group(
            self.large_library,
            GroupingType.YEAR,
            {"grouping_mode": "decade"}
        )
        
        elapsed_time = time.time() - start_time
        
        self.assertLess(elapsed_time, 2.0,
                       f"Year grouping took {elapsed_time:.2f}s, expected < 2s")
        
        self.assertGreater(len(result.groups), 0)
        
        print(f"Year grouping 10k tracks: {elapsed_time:.3f}s")
    
    def test_performance_10k_tracks_mood(self):
        """Test mood grouping performance with 10k tracks."""
        start_time = time.time()
        
        result = self.engine.group(
            self.large_library,
            GroupingType.MOOD,
            {"clustering_method": "category", "min_confidence": 0.5}
        )
        
        elapsed_time = time.time() - start_time
        
        # Mood grouping may be slower due to analysis
        self.assertLess(elapsed_time, 3.0,
                       f"Mood grouping took {elapsed_time:.2f}s, expected < 3s")
        
        self.assertGreater(len(result.groups), 0)
        
        print(f"Mood grouping 10k tracks: {elapsed_time:.3f}s")
    
    def test_performance_cache_effectiveness(self):
        """Test cache performance improvement."""
        # First call - no cache
        start_time = time.time()
        result1 = self.engine.group(
            self.large_library[:1000],  # Use subset for faster test
            GroupingType.GENRE,
            {}
        )
        first_call_time = time.time() - start_time
        
        # Second call - should hit cache
        start_time = time.time()
        result2 = self.engine.group(
            self.large_library[:1000],
            GroupingType.GENRE,
            {}
        )
        second_call_time = time.time() - start_time
        
        # Cache should make second call much faster
        self.assertLess(second_call_time, first_call_time * 0.5,
                       f"Cache not effective: {second_call_time:.3f}s vs {first_call_time:.3f}s")
        
        print(f"Cache speedup: {first_call_time/second_call_time:.2f}x")
    
    def test_performance_multi_grouping(self):
        """Test performance of multiple simultaneous groupings."""
        grouping_types = [
            GroupingType.GENRE,
            GroupingType.YEAR,
            GroupingType.ENERGY,
            GroupingType.TEMPO
        ]
        
        start_time = time.time()
        
        results = self.engine.group_multi(
            self.large_library[:5000],  # Use 5k tracks
            grouping_types,
            {}
        )
        
        elapsed_time = time.time() - start_time
        
        # Should complete multiple groupings reasonably fast
        self.assertLess(elapsed_time, 5.0,
                       f"Multi-grouping took {elapsed_time:.2f}s, expected < 5s")
        
        self.assertEqual(len(results), len(grouping_types))
        
        print(f"Multi-grouping (4 types, 5k tracks): {elapsed_time:.3f}s")
    
    def test_performance_50k_tracks(self):
        """Test performance with 50k tracks (if needed)."""
        if not self.huge_library:
            self.huge_library = self._generate_large_library(50000)
        
        start_time = time.time()
        
        result = self.engine.group(
            self.huge_library,
            GroupingType.GENRE,
            {"grouping_level": "main"}
        )
        
        elapsed_time = time.time() - start_time
        
        # More relaxed requirement for huge library
        self.assertLess(elapsed_time, 10.0,
                       f"50k tracks grouping took {elapsed_time:.2f}s, expected < 10s")
        
        print(f"Genre grouping 50k tracks: {elapsed_time:.3f}s")
    
    def test_memory_usage(self):
        """Test memory usage doesn't grow excessively."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        
        # Get initial memory
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform multiple groupings
        for _ in range(5):
            self.engine.group(
                self.large_library[:2000],
                GroupingType.GENRE,
                {}
            )
        
        # Get final memory
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable
        self.assertLess(memory_increase, 100,
                       f"Memory increased by {memory_increase:.1f}MB")
        
        print(f"Memory usage: Initial={initial_memory:.1f}MB, "
              f"Final={final_memory:.1f}MB, Increase={memory_increase:.1f}MB")
    
    def test_degradation_with_size(self):
        """Test how performance degrades with library size."""
        sizes = [1000, 2000, 5000, 10000]
        times = []
        
        for size in sizes:
            tracks = self.large_library[:size]
            
            start_time = time.time()
            self.engine.group(tracks, GroupingType.GENRE, {})
            elapsed = time.time() - start_time
            
            times.append(elapsed)
            
            # Clear cache between tests
            self.engine.clear_cache()
        
        # Check that performance doesn't degrade exponentially
        # Time should grow roughly linearly or sub-linearly
        for i in range(1, len(sizes)):
            size_ratio = sizes[i] / sizes[i-1]
            time_ratio = times[i] / times[i-1]
            
            # Allow up to 2x time for 2x size (linear growth)
            self.assertLess(time_ratio, size_ratio * 1.5,
                           f"Performance degradation too steep at {sizes[i]} tracks")
        
        print("Performance scaling:")
        for size, time_taken in zip(sizes, times):
            print(f"  {size} tracks: {time_taken:.3f}s")


if __name__ == '__main__':
    # Run with verbose output for performance metrics
    unittest.main(verbosity=2)