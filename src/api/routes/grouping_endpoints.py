"""
REST API endpoints for intelligent music grouping.

Provides endpoints for accessing and managing smart grouping functionality.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from functools import wraps
import json
import os

from flask import Blueprint, request, jsonify, current_app
from werkzeug.exceptions import BadRequest, NotFound

from ...core.grouping import GroupingEngine, GroupingConfig
from ...core.grouping.grouping_engine import GroupingType
from ...utils.db_reader import DatabaseReader

logger = logging.getLogger(__name__)

# Create Blueprint for grouping endpoints
grouping_router = Blueprint('grouping', __name__, url_prefix='/api/v2/grouping')

# Global engine instance (initialized on first request)
_grouping_engine = None


def get_grouping_engine() -> GroupingEngine:
    """Get or create the grouping engine instance."""
    global _grouping_engine
    
    if _grouping_engine is None:
        config = GroupingConfig(
            max_items=int(os.getenv("MAX_GROUPING_ITEMS", 10000)),
            cache_ttl=int(os.getenv("GROUPING_CACHE_TTL", 3600)),
            cache_enabled=True
        )
        _grouping_engine = GroupingEngine(config)
        logger.info("Initialized grouping engine")
    
    return _grouping_engine


def require_feature_flag(flag_name: str):
    """Decorator to check if a feature flag is enabled."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not os.getenv(flag_name, "false").lower() == "true":
                return jsonify({
                    "error": "Feature not enabled",
                    "message": f"The {flag_name} feature is not enabled"
                }), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@grouping_router.route('/strategies', methods=['GET'])
@require_feature_flag("ENABLE_SMART_GROUPING")
def get_available_strategies():
    """
    Get list of available grouping strategies.
    
    Returns:
        JSON response with available strategies and their metadata
    """
    try:
        engine = get_grouping_engine()
        strategies = engine.get_available_strategies()
        
        return jsonify({
            "strategies": strategies,
            "count": len(strategies),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error fetching strategies: {e}")
        return jsonify({"error": str(e)}), 500


@grouping_router.route('/group', methods=['POST'])
@require_feature_flag("ENABLE_SMART_GROUPING")
def group_tracks():
    """
    Group tracks using specified strategy.
    
    Request body:
        {
            "track_ids": [...],  // Optional, if not provided uses all tracks
            "grouping_type": "mood|year|genre|...",
            "options": {...}  // Strategy-specific options
        }
    
    Returns:
        JSON response with grouped tracks
    """
    try:
        data = request.get_json()
        
        if not data:
            raise BadRequest("No data provided")
        
        # Validate grouping type
        grouping_type_str = data.get("grouping_type")
        if not grouping_type_str:
            raise BadRequest("grouping_type is required")
        
        try:
            grouping_type = GroupingType(grouping_type_str)
        except ValueError:
            raise BadRequest(f"Invalid grouping_type: {grouping_type_str}")
        
        # Get tracks
        track_ids = data.get("track_ids")
        tracks = _fetch_tracks(track_ids)
        
        if not tracks:
            return jsonify({
                "groups": [],
                "metadata": {
                    "message": "No tracks found",
                    "timestamp": datetime.now().isoformat()
                }
            })
        
        # Get options
        options = data.get("options", {})
        
        # Perform grouping
        engine = get_grouping_engine()
        result = engine.group(tracks, grouping_type, options)
        
        # Convert result to dict for JSON serialization
        response = result.to_dict()
        response["metadata"]["request"] = {
            "grouping_type": grouping_type_str,
            "track_count": len(tracks),
            "options": options
        }
        
        return jsonify(response)
        
    except BadRequest as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Error grouping tracks: {e}")
        return jsonify({"error": "Internal server error"}), 500


@grouping_router.route('/group/multi', methods=['POST'])
@require_feature_flag("ENABLE_SMART_GROUPING")
def group_tracks_multi():
    """
    Apply multiple grouping strategies to the same track set.
    
    Request body:
        {
            "track_ids": [...],
            "grouping_types": ["mood", "year", ...],
            "options": {
                "mood": {...},
                "year": {...}
            }
        }
    
    Returns:
        JSON response with multiple grouping results
    """
    try:
        data = request.get_json()
        
        if not data:
            raise BadRequest("No data provided")
        
        # Validate grouping types
        grouping_types_str = data.get("grouping_types", [])
        if not grouping_types_str:
            raise BadRequest("grouping_types is required")
        
        grouping_types = []
        for type_str in grouping_types_str:
            try:
                grouping_types.append(GroupingType(type_str))
            except ValueError:
                raise BadRequest(f"Invalid grouping_type: {type_str}")
        
        # Get tracks
        track_ids = data.get("track_ids")
        tracks = _fetch_tracks(track_ids)
        
        if not tracks:
            return jsonify({
                "results": {},
                "metadata": {
                    "message": "No tracks found",
                    "timestamp": datetime.now().isoformat()
                }
            })
        
        # Get options
        options = {}
        if "options" in data:
            for type_str, type_options in data["options"].items():
                try:
                    grouping_type = GroupingType(type_str)
                    options[grouping_type] = type_options
                except ValueError:
                    pass  # Ignore invalid types in options
        
        # Perform multi-grouping
        engine = get_grouping_engine()
        results = engine.group_multi(tracks, grouping_types, options)
        
        # Convert results to dict
        response = {
            "results": {},
            "metadata": {
                "track_count": len(tracks),
                "grouping_types": grouping_types_str,
                "timestamp": datetime.now().isoformat()
            }
        }
        
        for grouping_type, result in results.items():
            response["results"][grouping_type.value] = result.to_dict()
        
        return jsonify(response)
        
    except BadRequest as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Error in multi-grouping: {e}")
        return jsonify({"error": "Internal server error"}), 500


@grouping_router.route('/cache/stats', methods=['GET'])
@require_feature_flag("ENABLE_SMART_GROUPING")
def get_cache_stats():
    """
    Get cache statistics.
    
    Returns:
        JSON response with cache statistics
    """
    try:
        engine = get_grouping_engine()
        stats = engine.cache_manager.get_stats()
        
        return jsonify({
            "cache": stats,
            "engine": engine.get_statistics(),
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error fetching cache stats: {e}")
        return jsonify({"error": str(e)}), 500


@grouping_router.route('/cache/clear', methods=['POST'])
@require_feature_flag("ENABLE_SMART_GROUPING")
def clear_cache():
    """
    Clear grouping cache.
    
    Request body (optional):
        {
            "grouping_type": "mood"  // Clear specific type only
        }
    
    Returns:
        JSON response confirming cache clear
    """
    try:
        data = request.get_json() or {}
        grouping_type_str = data.get("grouping_type")
        
        engine = get_grouping_engine()
        
        if grouping_type_str:
            try:
                grouping_type = GroupingType(grouping_type_str)
                engine.clear_cache(grouping_type)
                message = f"Cleared cache for {grouping_type_str}"
            except ValueError:
                raise BadRequest(f"Invalid grouping_type: {grouping_type_str}")
        else:
            engine.clear_cache()
            message = "Cleared all cache"
        
        return jsonify({
            "success": True,
            "message": message,
            "timestamp": datetime.now().isoformat()
        })
        
    except BadRequest as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Error clearing cache: {e}")
        return jsonify({"error": str(e)}), 500


@grouping_router.route('/library/overview', methods=['GET'])
@require_feature_flag("ENABLE_SMART_GROUPING")
def get_library_overview():
    """
    Get overview of library grouping possibilities.
    
    Returns:
        JSON response with library metadata statistics
    """
    try:
        # Get all tracks
        tracks = _fetch_tracks(None)
        
        # Analyze metadata availability
        metadata_stats = _analyze_metadata_availability(tracks)
        
        # Get quick grouping previews
        engine = get_grouping_engine()
        preview_groups = {}
        
        # Try a few quick groupings
        for grouping_type in [GroupingType.GENRE, GroupingType.YEAR, GroupingType.ENERGY]:
            try:
                result = engine.group(tracks[:100], grouping_type, {})  # Sample for speed
                preview_groups[grouping_type.value] = {
                    "group_count": len(result.groups),
                    "sample_groups": [g["name"] for g in result.groups[:5]]
                }
            except:
                preview_groups[grouping_type.value] = {"error": "Not available"}
        
        return jsonify({
            "library": {
                "total_tracks": len(tracks),
                "metadata_availability": metadata_stats,
                "preview_groups": preview_groups
            },
            "timestamp": datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error getting library overview: {e}")
        return jsonify({"error": str(e)}), 500


def _fetch_tracks(track_ids: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """
    Fetch tracks from database.
    
    Args:
        track_ids: Optional list of specific track IDs to fetch
        
    Returns:
        List of track dictionaries
    """
    try:
        db_reader = DatabaseReader()
        
        if track_ids:
            # Fetch specific tracks
            tracks = []
            for track_id in track_ids:
                track = db_reader.get_track_by_id(track_id)
                if track:
                    tracks.append(track)
        else:
            # Fetch all tracks
            tracks = db_reader.get_all_tracks()
        
        return tracks
        
    except Exception as e:
        logger.error(f"Error fetching tracks: {e}")
        return []


def _analyze_metadata_availability(tracks: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Analyze what metadata is available in the track collection.
    
    Args:
        tracks: List of track dictionaries
        
    Returns:
        Statistics about metadata availability
    """
    if not tracks:
        return {}
    
    fields = [
        "genre", "year", "bpm", "key", "energy", "mood",
        "lyrics_theme", "instrumentalness", "speechiness",
        "acousticness", "liveness", "mood_vector"
    ]
    
    stats = {}
    for field in fields:
        count = sum(1 for t in tracks if field in t and t[field] is not None)
        stats[field] = {
            "available": count,
            "percentage": round(count / len(tracks) * 100, 1)
        }
    
    return stats


# Error handlers
@grouping_router.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({"error": "Endpoint not found"}), 404


@grouping_router.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal error: {error}")
    return jsonify({"error": "Internal server error"}), 500