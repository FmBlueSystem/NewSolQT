"""
Unit tests for individual grouping strategies.
"""

import unittest
from unittest.mock import Mock, patch
import numpy as np

from src.core.grouping.grouping_engine import GroupingConfig
from src.core.grouping.strategies.mood_grouper import MoodGrouper
from src.core.grouping.strategies.year_grouper import YearGrouper
from src.core.grouping.strategies.genre_grouper import GenreGrouper
from src.core.grouping.strategies.lyrics_theme_grouper import LyricsThemeGrouper
from src.core.grouping.strategies.energy_grouper import EnergyGrouper
from src.core.grouping.strategies.tempo_grouper import TempoGrouper


class TestMoodGrouper(unittest.TestCase):
    """Test cases for MoodGrouper strategy."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = GroupingConfig()
        self.grouper = MoodGrouper(self.config)
        
        self.test_tracks = [
            {"id": "1", "title": "Happy Song", "mood": "happy", "mood_confidence": 0.9},
            {"id": "2", "title": "Sad Ballad", "mood": "sad", "mood_confidence": 0.8},
            {"id": "3", "title": "Party Time", "mood": "excited", "mood_confidence": 0.95},
            {"id": "4", "title": "Chill Out", "mood": "relaxed", "mood_confidence": 0.7},
            {"id": "5", "title": "Unknown", "mood": "happy", "mood_confidence": 0.3},
        ]
    
    def test_group_by_category(self):
        """Test category-based mood grouping."""
        result = self.grouper.group(
            self.test_tracks,
            {"clustering_method": "category", "min_confidence": 0.5}
        )
        
        self.assertGreater(len(result.groups), 0)
        
        # Check that low confidence track is separated
        low_conf_group = next(
            (g for g in result.groups if g["id"] == "low_confidence"),
            None
        )
        if low_conf_group:
            self.assertEqual(len(low_conf_group["tracks"]), 1)
            self.assertEqual(low_conf_group["tracks"][0]["id"], "5")
    
    def test_mood_categories_mapping(self):
        """Test mood category mapping."""
        tracks = [
            {"id": "1", "title": "A", "mood": "euphoric", "mood_confidence": 0.9},
            {"id": "2", "title": "B", "mood": "melancholic", "mood_confidence": 0.9},
            {"id": "3", "title": "C", "mood": "angry", "mood_confidence": 0.9},
        ]
        
        result = self.grouper.group(tracks, {"clustering_method": "category"})
        
        # Check that moods are mapped to correct categories
        group_names = [g["name"] for g in result.groups]
        self.assertTrue(any("energetic" in n.lower() for n in group_names))
        self.assertTrue(any("melancholic" in n.lower() or "sad" in n.lower() 
                           for n in group_names))
    
    @patch('sklearn.cluster.KMeans')
    def test_clustering_method(self, mock_kmeans):
        """Test K-means clustering method."""
        # Add mood vectors to tracks
        tracks_with_vectors = [
            {**t, "mood_vector": np.random.rand(10).tolist()}
            for t in self.test_tracks
        ]
        
        # Mock KMeans
        mock_kmeans_instance = Mock()
        mock_kmeans_instance.fit_predict.return_value = np.array([0, 1, 0, 1, 2])
        mock_kmeans_instance.cluster_centers_ = np.random.rand(3, 10)
        mock_kmeans.return_value = mock_kmeans_instance
        
        result = self.grouper.group(
            tracks_with_vectors,
            {"clustering_method": "kmeans", "num_clusters": 3}
        )
        
        self.assertTrue(mock_kmeans.called)
        self.assertGreater(len(result.groups), 0)


class TestYearGrouper(unittest.TestCase):
    """Test cases for YearGrouper strategy."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = GroupingConfig()
        self.grouper = YearGrouper(self.config)
        
        self.test_tracks = [
            {"id": "1", "title": "Old Song", "year": 1985},
            {"id": "2", "title": "90s Hit", "year": 1995},
            {"id": "3", "title": "Millennium", "year": 2000},
            {"id": "4", "title": "Recent", "year": 2020},
            {"id": "5", "title": "New", "year": 2023},
            {"id": "6", "title": "No Year"},  # Missing year
        ]
    
    def test_group_by_year(self):
        """Test grouping by exact year."""
        result = self.grouper.group(
            self.test_tracks,
            {"grouping_mode": "year"}
        )
        
        # Should have one group per unique year plus unknown
        year_groups = [g for g in result.groups if g["id"] != "unknown_year"]
        self.assertEqual(len(year_groups), 5)  # 5 unique years
    
    def test_group_by_decade(self):
        """Test grouping by decade."""
        result = self.grouper.group(
            self.test_tracks,
            {"grouping_mode": "decade"}
        )
        
        # Check decade groups
        decade_groups = [g for g in result.groups if "decade" in g["id"]]
        decades = [g["metadata"]["decade"] for g in decade_groups]
        
        self.assertIn(1980, decades)
        self.assertIn(1990, decades)
        self.assertIn(2000, decades)
        self.assertIn(2020, decades)
    
    def test_group_by_era(self):
        """Test grouping by musical era."""
        result = self.grouper.group(
            self.test_tracks,
            {"grouping_mode": "era"}
        )
        
        # Check era groups exist
        era_names = [g["name"] for g in result.groups]
        self.assertTrue(any("1980s" in n for n in era_names))
        self.assertTrue(any("1990s" in n for n in era_names))
    
    def test_group_by_range(self):
        """Test grouping by year range."""
        result = self.grouper.group(
            self.test_tracks,
            {"grouping_mode": "range", "year_range": 10}
        )
        
        # Check ranges
        for group in result.groups:
            if "range" in group["id"]:
                start = group["metadata"]["start_year"]
                end = group["metadata"]["end_year"]
                self.assertLessEqual(end - start, 10)
    
    def test_sorting(self):
        """Test sort order."""
        result_desc = self.grouper.group(
            self.test_tracks,
            {"grouping_mode": "year", "sort_order": "desc"}
        )
        
        result_asc = self.grouper.group(
            self.test_tracks,
            {"grouping_mode": "year", "sort_order": "asc"}
        )
        
        # Check order is different
        desc_years = [g["metadata"].get("year") for g in result_desc.groups 
                     if g["metadata"].get("year")]
        asc_years = [g["metadata"].get("year") for g in result_asc.groups 
                    if g["metadata"].get("year")]
        
        self.assertNotEqual(desc_years, asc_years)


class TestGenreGrouper(unittest.TestCase):
    """Test cases for GenreGrouper strategy."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = GroupingConfig()
        self.grouper = GenreGrouper(self.config)
        
        self.test_tracks = [
            {"id": "1", "title": "Rock Song", "genre": "Alternative Rock"},
            {"id": "2", "title": "Electronic", "genre": "House"},
            {"id": "3", "title": "Pop Hit", "genre": "Synth Pop"},
            {"id": "4", "title": "Jazz Standard", "genre": "Bebop"},
            {"id": "5", "title": "Rock Ballad", "genre": "Classic Rock"},
            {"id": "6", "title": "Dance Track", "genre": "Techno"},
        ]
    
    def test_group_by_main_genre(self):
        """Test grouping by main genre categories."""
        result = self.grouper.group(
            self.test_tracks,
            {"grouping_level": "main", "merge_similar": True}
        )
        
        # Should merge subgenres into main categories
        genre_names = [g["name"] for g in result.groups]
        
        # Rock tracks should be grouped together
        rock_group = next((g for g in result.groups if "Rock" in g["name"]), None)
        if rock_group:
            self.assertEqual(len(rock_group["tracks"]), 2)
    
    def test_group_by_subgenre(self):
        """Test grouping by subgenre."""
        result = self.grouper.group(
            self.test_tracks,
            {"grouping_level": "sub"}
        )
        
        # Should keep subgenres separate
        self.assertGreater(len(result.groups), 3)
    
    def test_genre_hierarchy_mapping(self):
        """Test genre hierarchy mapping."""
        # Test that known subgenres map to correct main genres
        self.assertEqual(
            self.grouper._map_to_main_genre("house"),
            "Electronic"
        )
        self.assertEqual(
            self.grouper._map_to_main_genre("bebop"),
            "Jazz"
        )
        self.assertEqual(
            self.grouper._map_to_main_genre("alternative rock"),
            "Rock"
        )


class TestEnergyGrouper(unittest.TestCase):
    """Test cases for EnergyGrouper strategy."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.config = GroupingConfig()
        self.grouper = EnergyGrouper(self.config)
        
        self.test_tracks = [
            {"id": "1", "title": "Low Energy", "energy": 0.1},
            {"id": "2", "title": "Medium", "energy": 0.5},
            {"id": "3", "title": "High", "energy": 0.8},
            {"id": "4", "title": "Very High", "energy": 0.95},
            {"id": "5", "title": "Another Low", "energy": 0.2},
        ]
    
    def test_standard_energy_levels(self):
        """Test standard energy level grouping."""
        result = self.grouper.group(
            self.test_tracks,
            {"num_levels": 5, "distribution": "equal"}
        )
        
        # Check energy level groups
        for group in result.groups:
            if "energy" in group["id"]:
                energy_range = group["metadata"].get("range")
                if energy_range:
                    # Check tracks fall within range
                    for track in group["tracks"]:
                        self.assertGreaterEqual(track["energy"], energy_range[0])
                        self.assertLess(track["energy"], energy_range[1])
    
    def test_custom_energy_levels(self):
        """Test custom number of energy levels."""
        result = self.grouper.group(
            self.test_tracks,
            {"num_levels": 3, "distribution": "equal"}
        )
        
        energy_groups = [g for g in result.groups if "unknown" not in g["id"]]
        self.assertLessEqual(len(energy_groups), 3)


if __name__ == '__main__':
    unittest.main()