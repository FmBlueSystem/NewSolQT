"""
Feature flag management system for gradual feature rollout.

Provides centralized control over feature availability with
environment variables, configuration files, and runtime toggles.
"""

import os
import json
import logging
from typing import Dict, Any, Optional, Callable
from pathlib import Path
from datetime import datetime
from functools import wraps

logger = logging.getLogger(__name__)


class FeatureFlags:
    """
    Centralized feature flag management.
    
    Supports multiple configuration sources with priority:
    1. Runtime overrides
    2. Environment variables
    3. Configuration file
    4. Default values
    """
    
    # Default feature flags
    DEFAULTS = {
        "ENABLE_SMART_GROUPING": False,
        "ENABLE_AI_ENRICHMENT": True,
        "ENABLE_CACHE": True,
        "ENABLE_ADVANCED_GROUPING": False,
        "ENABLE_LYRICS_ANALYSIS": False,
        "ENABLE_MOOD_VECTORS": False,
        "ENABLE_SIMILARITY_MATRIX": False,
        "ENABLE_BATCH_PROCESSING": True,
        "ENABLE_PARALLEL_ANALYSIS": True,
        "ENABLE_OPENAI_INTEGRATION": False,
        "MAX_GROUPING_ITEMS": 10000,
        "GROUPING_CACHE_TTL": 3600,
        "AI_ANALYSIS_TIMEOUT": 30,
        "BATCH_SIZE": 10
    }
    
    def __init__(self, config_file: Optional[Path] = None):
        """
        Initialize feature flags.
        
        Args:
            config_file: Optional path to JSON config file
        """
        self.config_file = config_file
        self._flags = {}
        self._runtime_overrides = {}
        self._load_flags()
        
        # Track flag usage for analytics
        self._usage_stats = {}
    
    def _load_flags(self):
        """Load flags from all sources."""
        # Start with defaults
        self._flags = self.DEFAULTS.copy()
        
        # Load from config file if provided
        if self.config_file and self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    file_config = json.load(f)
                    self._flags.update(file_config.get("feature_flags", {}))
                    logger.info(f"Loaded feature flags from {self.config_file}")
            except Exception as e:
                logger.error(f"Failed to load config file: {e}")
        
        # Override with environment variables
        for key in self.DEFAULTS:
            env_value = os.getenv(key)
            if env_value is not None:
                # Parse boolean values
                if isinstance(self.DEFAULTS[key], bool):
                    self._flags[key] = env_value.lower() in ("true", "1", "yes", "on")
                # Parse integer values
                elif isinstance(self.DEFAULTS[key], int):
                    try:
                        self._flags[key] = int(env_value)
                    except ValueError:
                        logger.warning(f"Invalid integer value for {key}: {env_value}")
                else:
                    self._flags[key] = env_value
        
        # Apply runtime overrides
        self._flags.update(self._runtime_overrides)
    
    def is_enabled(self, flag_name: str) -> bool:
        """
        Check if a feature flag is enabled.
        
        Args:
            flag_name: Name of the feature flag
            
        Returns:
            True if enabled, False otherwise
        """
        # Track usage
        self._track_usage(flag_name)
        
        # Check runtime overrides first
        if flag_name in self._runtime_overrides:
            value = self._runtime_overrides[flag_name]
        else:
            value = self._flags.get(flag_name, False)
        
        # Convert to boolean if necessary
        if isinstance(value, bool):
            return value
        elif isinstance(value, str):
            return value.lower() in ("true", "1", "yes", "on")
        else:
            return bool(value)
    
    def get_value(self, flag_name: str, default: Any = None) -> Any:
        """
        Get the value of a feature flag.
        
        Args:
            flag_name: Name of the feature flag
            default: Default value if flag not found
            
        Returns:
            Flag value or default
        """
        # Track usage
        self._track_usage(flag_name)
        
        if flag_name in self._runtime_overrides:
            return self._runtime_overrides[flag_name]
        
        return self._flags.get(flag_name, default)
    
    def set_override(self, flag_name: str, value: Any):
        """
        Set a runtime override for a feature flag.
        
        Args:
            flag_name: Name of the feature flag
            value: Override value
        """
        self._runtime_overrides[flag_name] = value
        logger.info(f"Set runtime override: {flag_name} = {value}")
    
    def clear_override(self, flag_name: str):
        """
        Clear a runtime override.
        
        Args:
            flag_name: Name of the feature flag
        """
        if flag_name in self._runtime_overrides:
            del self._runtime_overrides[flag_name]
            logger.info(f"Cleared runtime override: {flag_name}")
    
    def clear_all_overrides(self):
        """Clear all runtime overrides."""
        self._runtime_overrides.clear()
        logger.info("Cleared all runtime overrides")
    
    def get_all_flags(self) -> Dict[str, Any]:
        """
        Get all current flag values.
        
        Returns:
            Dictionary of all flag values
        """
        all_flags = self._flags.copy()
        all_flags.update(self._runtime_overrides)
        return all_flags
    
    def _track_usage(self, flag_name: str):
        """Track flag usage for analytics."""
        if flag_name not in self._usage_stats:
            self._usage_stats[flag_name] = {
                "count": 0,
                "first_accessed": datetime.now().isoformat(),
                "last_accessed": None
            }
        
        self._usage_stats[flag_name]["count"] += 1
        self._usage_stats[flag_name]["last_accessed"] = datetime.now().isoformat()
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """
        Get usage statistics for feature flags.
        
        Returns:
            Dictionary of usage statistics
        """
        return self._usage_stats.copy()
    
    def save_config(self, file_path: Optional[Path] = None):
        """
        Save current flag configuration to file.
        
        Args:
            file_path: Path to save config (uses init path if not provided)
        """
        save_path = file_path or self.config_file
        if not save_path:
            logger.warning("No config file path specified")
            return
        
        config = {
            "feature_flags": self.get_all_flags(),
            "metadata": {
                "saved_at": datetime.now().isoformat(),
                "usage_stats": self._usage_stats
            }
        }
        
        try:
            with open(save_path, 'w') as f:
                json.dump(config, f, indent=2)
            logger.info(f"Saved feature flags to {save_path}")
        except Exception as e:
            logger.error(f"Failed to save config: {e}")


# Global instance
_feature_flags = None


def get_feature_flags() -> FeatureFlags:
    """Get the global feature flags instance."""
    global _feature_flags
    
    if _feature_flags is None:
        # Try to load config from standard location
        config_path = Path("config/feature_flags.json")
        if not config_path.exists():
            config_path = None
        
        _feature_flags = FeatureFlags(config_path)
    
    return _feature_flags


def feature_flag(flag_name: str, default: bool = False):
    """
    Decorator for feature flag controlled functions.
    
    Args:
        flag_name: Name of the feature flag
        default: Default value if flag not found
    
    Usage:
        @feature_flag("ENABLE_SMART_GROUPING")
        def smart_grouping_function():
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            flags = get_feature_flags()
            
            if not flags.is_enabled(flag_name):
                logger.debug(f"Feature {flag_name} is disabled, skipping {func.__name__}")
                return None
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_feature(flag_name: str):
    """
    Decorator that raises an exception if feature is not enabled.
    
    Args:
        flag_name: Name of the required feature flag
    
    Usage:
        @require_feature("ENABLE_AI_ENRICHMENT")
        def ai_analysis_function():
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            flags = get_feature_flags()
            
            if not flags.is_enabled(flag_name):
                raise RuntimeError(
                    f"Feature {flag_name} is required but not enabled. "
                    f"Set {flag_name}=true to use this functionality."
                )
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


# Convenience functions
def is_smart_grouping_enabled() -> bool:
    """Check if smart grouping is enabled."""
    return get_feature_flags().is_enabled("ENABLE_SMART_GROUPING")


def is_ai_enrichment_enabled() -> bool:
    """Check if AI enrichment is enabled."""
    return get_feature_flags().is_enabled("ENABLE_AI_ENRICHMENT")


def is_cache_enabled() -> bool:
    """Check if caching is enabled."""
    return get_feature_flags().is_enabled("ENABLE_CACHE")


def get_max_grouping_items() -> int:
    """Get maximum number of items for grouping."""
    return get_feature_flags().get_value("MAX_GROUPING_ITEMS", 10000)


def get_cache_ttl() -> int:
    """Get cache TTL in seconds."""
    return get_feature_flags().get_value("GROUPING_CACHE_TTL", 3600)