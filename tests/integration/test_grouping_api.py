"""
Integration tests for grouping REST API endpoints.
"""

import unittest
import json
import os
from unittest.mock import patch, MagicMock

# Mock Flask app for testing
from flask import Flask
from src.api.routes.grouping_endpoints import grouping_router


class TestGroupingAPI(unittest.TestCase):
    """Test cases for grouping API endpoints."""
    
    def setUp(self):
        """Set up test client."""
        self.app = Flask(__name__)
        self.app.register_blueprint(grouping_router)
        self.client = self.app.test_client()
        
        # Enable feature flag for testing
        os.environ["ENABLE_SMART_GROUPING"] = "true"
        
        # Mock database reader
        self.mock_tracks = [
            {
                "id": f"track_{i}",
                "title": f"Track {i}",
                "artist": f"Artist {i % 3}",
                "genre": ["Rock", "Pop", "Jazz"][i % 3],
                "year": 2020 + (i % 3),
                "energy": (i % 10) / 10.0,
                "mood": ["happy", "sad", "calm"][i % 3]
            }
            for i in range(10)
        ]
    
    def tearDown(self):
        """Clean up after tests."""
        # Reset environment variable
        if "ENABLE_SMART_GROUPING" in os.environ:
            del os.environ["ENABLE_SMART_GROUPING"]
    
    def test_get_strategies(self):
        """Test getting available strategies."""
        response = self.client.get('/api/v2/grouping/strategies')
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("strategies", data)
        self.assertIn("count", data)
        self.assertGreater(data["count"], 0)
        
        # Check strategy structure
        strategy = data["strategies"][0]
        self.assertIn("type", strategy)
        self.assertIn("name", strategy)
        self.assertIn("description", strategy)
    
    def test_feature_flag_disabled(self):
        """Test that endpoints are blocked when feature flag is disabled."""
        os.environ["ENABLE_SMART_GROUPING"] = "false"
        
        response = self.client.get('/api/v2/grouping/strategies')
        
        self.assertEqual(response.status_code, 403)
        data = json.loads(response.data)
        self.assertIn("error", data)
        self.assertIn("not enabled", data["message"])
    
    @patch('src.api.routes.grouping_endpoints._fetch_tracks')
    def test_group_tracks(self, mock_fetch):
        """Test grouping tracks endpoint."""
        mock_fetch.return_value = self.mock_tracks
        
        request_data = {
            "grouping_type": "genre",
            "options": {"grouping_level": "main"}
        }
        
        response = self.client.post(
            '/api/v2/grouping/group',
            data=json.dumps(request_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("groups", data)
        self.assertIn("metadata", data)
        self.assertGreater(len(data["groups"]), 0)
    
    def test_group_tracks_invalid_type(self):
        """Test grouping with invalid type."""
        request_data = {
            "grouping_type": "invalid_type",
            "options": {}
        }
        
        response = self.client.post(
            '/api/v2/grouping/group',
            data=json.dumps(request_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn("error", data)
    
    def test_group_tracks_missing_type(self):
        """Test grouping without specifying type."""
        request_data = {
            "options": {}
        }
        
        response = self.client.post(
            '/api/v2/grouping/group',
            data=json.dumps(request_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertIn("error", data)
        self.assertIn("required", data["error"])
    
    @patch('src.api.routes.grouping_endpoints._fetch_tracks')
    def test_group_multi(self, mock_fetch):
        """Test multiple grouping strategies."""
        mock_fetch.return_value = self.mock_tracks
        
        request_data = {
            "grouping_types": ["genre", "year"],
            "options": {
                "genre": {"grouping_level": "main"},
                "year": {"grouping_mode": "year"}
            }
        }
        
        response = self.client.post(
            '/api/v2/grouping/group/multi',
            data=json.dumps(request_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("results", data)
        self.assertIn("genre", data["results"])
        self.assertIn("year", data["results"])
    
    def test_cache_stats(self):
        """Test cache statistics endpoint."""
        response = self.client.get('/api/v2/grouping/cache/stats')
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("cache", data)
        self.assertIn("engine", data)
        
        # Check cache stats structure
        cache_stats = data["cache"]
        self.assertIn("hits", cache_stats)
        self.assertIn("misses", cache_stats)
        self.assertIn("size", cache_stats)
    
    def test_clear_cache(self):
        """Test cache clearing endpoint."""
        response = self.client.post(
            '/api/v2/grouping/cache/clear',
            data=json.dumps({}),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertTrue(data["success"])
        self.assertIn("message", data)
    
    def test_clear_cache_specific_type(self):
        """Test clearing cache for specific grouping type."""
        request_data = {"grouping_type": "genre"}
        
        response = self.client.post(
            '/api/v2/grouping/cache/clear',
            data=json.dumps(request_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertTrue(data["success"])
        self.assertIn("genre", data["message"])
    
    @patch('src.api.routes.grouping_endpoints._fetch_tracks')
    def test_library_overview(self, mock_fetch):
        """Test library overview endpoint."""
        mock_fetch.return_value = self.mock_tracks
        
        response = self.client.get('/api/v2/grouping/library/overview')
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("library", data)
        
        library = data["library"]
        self.assertIn("total_tracks", library)
        self.assertIn("metadata_availability", library)
        self.assertIn("preview_groups", library)
        
        # Check metadata availability
        metadata = library["metadata_availability"]
        self.assertIn("genre", metadata)
        self.assertIn("year", metadata)
    
    def test_no_data_provided(self):
        """Test endpoint with no data provided."""
        response = self.client.post(
            '/api/v2/grouping/group',
            data="",
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 400)
    
    @patch('src.api.routes.grouping_endpoints._fetch_tracks')
    def test_empty_tracks(self, mock_fetch):
        """Test grouping with no tracks."""
        mock_fetch.return_value = []
        
        request_data = {
            "grouping_type": "genre",
            "options": {}
        }
        
        response = self.client.post(
            '/api/v2/grouping/group',
            data=json.dumps(request_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertEqual(len(data["groups"]), 0)
        self.assertIn("No tracks found", data["metadata"]["message"])


if __name__ == '__main__':
    unittest.main()