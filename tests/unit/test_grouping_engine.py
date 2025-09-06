"""
Unit tests for the grouping engine.
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import json
from datetime import datetime

from src.core.grouping import GroupingEngine, GroupingConfig
from src.core.grouping.grouping_engine import GroupingType
from src.core.grouping.strategies.base_grouper import GroupingResult


class TestGroupingEngine(unittest.TestCase):
    """Test cases for GroupingEngine."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = GroupingConfig(
            max_items=100,
            cache_enabled=False,  # Disable cache for testing
            min_group_size=2,
            max_groups=10
        )
        self.engine = GroupingEngine(self.config)
        
        # Create test tracks
        self.test_tracks = [
            {
                "id": f"track_{i}",
                "title": f"Track {i}",
                "artist": f"Artist {i % 5}",
                "genre": ["Electronic", "Rock", "Pop", "Jazz", "Classical"][i % 5],
                "year": 2020 + (i % 4),
                "bpm": 120 + (i % 40),
                "energy": (i % 10) / 10.0,
                "mood": ["happy", "sad", "energetic", "calm", "mysterious"][i % 5],
                "key": ["C", "D", "E", "F", "G"][i % 5]
            }
            for i in range(20)
        ]
    
    def test_initialization(self):
        """Test engine initialization."""
        self.assertIsNotNone(self.engine)
        self.assertEqual(self.engine.config.max_items, 100)
        self.assertFalse(self.engine.config.cache_enabled)
        
        # Check strategies are loaded
        strategies = self.engine.get_available_strategies()
        self.assertGreater(len(strategies), 0)
        
        # Check known strategies exist
        strategy_types = [s["type"] for s in strategies]
        self.assertIn("mood", strategy_types)
        self.assertIn("year", strategy_types)
        self.assertIn("genre", strategy_types)
    
    def test_group_by_genre(self):
        """Test grouping by genre."""
        result = self.engine.group(
            self.test_tracks,
            GroupingType.GENRE,
            {"grouping_level": "main"}
        )
        
        self.assertIsInstance(result, GroupingResult)
        self.assertGreater(len(result.groups), 0)
        
        # Check all tracks are grouped
        total_tracks = sum(len(g["tracks"]) for g in result.groups)
        self.assertEqual(total_tracks, len(self.test_tracks))
        
        # Check groups have expected fields
        for group in result.groups:
            self.assertIn("id", group)
            self.assertIn("name", group)
            self.assertIn("tracks", group)
            self.assertIn("metadata", group)
    
    def test_group_by_year(self):
        """Test grouping by year."""
        result = self.engine.group(
            self.test_tracks,
            GroupingType.YEAR,
            {"grouping_mode": "year"}
        )
        
        self.assertIsInstance(result, GroupingResult)
        self.assertGreater(len(result.groups), 0)
        
        # Check years are correct
        for group in result.groups:
            if group["id"] != "unknown_year":
                year = group["metadata"].get("year")
                self.assertIsNotNone(year)
                self.assertIn(year, [2020, 2021, 2022, 2023])
    
    def test_group_by_energy(self):
        """Test grouping by energy level."""
        result = self.engine.group(
            self.test_tracks,
            GroupingType.ENERGY,
            {"num_levels": 3}
        )
        
        self.assertIsInstance(result, GroupingResult)
        self.assertGreater(len(result.groups), 0)
        self.assertLessEqual(len(result.groups), 3)
    
    def test_max_items_limit(self):
        """Test max items limitation."""
        # Create more tracks than max_items
        many_tracks = self.test_tracks * 10  # 200 tracks
        
        result = self.engine.group(
            many_tracks,
            GroupingType.GENRE,
            {}
        )
        
        # Check that only max_items tracks were processed
        total_tracks = sum(len(g["tracks"]) for g in result.groups)
        self.assertEqual(total_tracks, self.config.max_items)
    
    def test_min_group_size_filter(self):
        """Test minimum group size filtering."""
        # Create tracks that will form small groups
        tracks = [
            {"id": "1", "title": "A", "genre": "Rock"},
            {"id": "2", "title": "B", "genre": "Jazz"},  # Single item group
            {"id": "3", "title": "C", "genre": "Rock"},
            {"id": "4", "title": "D", "genre": "Pop"},
            {"id": "5", "title": "E", "genre": "Pop"},
        ]
        
        result = self.engine.group(
            tracks,
            GroupingType.GENRE,
            {}
        )
        
        # Check that single-item groups are filtered out or in uncategorized
        for group in result.groups:
            if group["id"] != "uncategorized" and group["id"] != "unknown_genre":
                self.assertGreaterEqual(len(group["tracks"]), self.config.min_group_size)
    
    def test_empty_tracks_list(self):
        """Test handling of empty tracks list."""
        result = self.engine.group([], GroupingType.GENRE, {})
        
        self.assertIsInstance(result, GroupingResult)
        self.assertEqual(len(result.groups), 0)
        self.assertIn("error", result.metadata)
    
    def test_tracks_missing_metadata(self):
        """Test handling tracks with missing metadata."""
        tracks = [
            {"id": "1", "title": "Track 1"},  # Missing genre
            {"id": "2", "title": "Track 2", "genre": "Rock"},
            {"id": "3", "title": "Track 3"},  # Missing genre
        ]
        
        result = self.engine.group(tracks, GroupingType.GENRE, {})
        
        # Should have at least an "unknown" group
        group_names = [g["name"] for g in result.groups]
        self.assertTrue(
            any("unknown" in name.lower() or "uncat" in name.lower()
                for name in group_names)
        )
    
    def test_group_multi(self):
        """Test multiple grouping strategies."""
        grouping_types = [GroupingType.GENRE, GroupingType.YEAR]
        
        results = self.engine.group_multi(
            self.test_tracks,
            grouping_types,
            {}
        )
        
        self.assertEqual(len(results), 2)
        self.assertIn(GroupingType.GENRE, results)
        self.assertIn(GroupingType.YEAR, results)
        
        # Check each result is valid
        for grouping_type, result in results.items():
            self.assertIsInstance(result, GroupingResult)
            self.assertGreater(len(result.groups), 0)
    
    def test_invalid_grouping_type(self):
        """Test handling of invalid grouping type."""
        with self.assertRaises(ValueError):
            invalid_type = "invalid_type"
            self.engine.group(self.test_tracks, invalid_type, {})
    
    @patch('src.core.grouping.cache_manager.CacheManager.get')
    @patch('src.core.grouping.cache_manager.CacheManager.set')
    def test_caching(self, mock_cache_set, mock_cache_get):
        """Test caching functionality."""
        # Enable cache for this test
        self.engine.config.cache_enabled = True
        mock_cache_get.return_value = None  # Cache miss
        
        # First call should set cache
        result1 = self.engine.group(
            self.test_tracks,
            GroupingType.GENRE,
            {}
        )
        
        self.assertTrue(mock_cache_set.called)
        
        # Second call should hit cache
        mock_cache_get.return_value = result1
        result2 = self.engine.group(
            self.test_tracks,
            GroupingType.GENRE,
            {}
        )
        
        self.assertEqual(mock_cache_get.call_count, 2)
    
    def test_fallback_on_error(self):
        """Test fallback behavior when grouping fails."""
        # Mock a strategy to raise an error
        with patch.object(
            self.engine._strategies[GroupingType.GENRE],
            'group',
            side_effect=Exception("Test error")
        ):
            result = self.engine.group(
                self.test_tracks,
                GroupingType.GENRE,
                {}
            )
        
        # Should return fallback result
        self.assertIsInstance(result, GroupingResult)
        self.assertEqual(len(result.groups), 1)
        self.assertEqual(result.groups[0]["id"], "all")
        self.assertTrue(result.metadata.get("fallback"))
    
    def test_statistics(self):
        """Test engine statistics."""
        stats = self.engine.get_statistics()
        
        self.assertIn("strategies_loaded", stats)
        self.assertIn("cache_stats", stats)
        self.assertIn("config", stats)
        
        self.assertGreater(stats["strategies_loaded"], 0)
        self.assertEqual(stats["config"]["max_items"], 100)


if __name__ == '__main__':
    unittest.main()