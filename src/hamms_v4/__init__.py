"""
HAMMS V4 - Advanced LLM-Powered Music Analysis System

This module extends HAMMS V3 with semantic analysis capabilities using
Large Language Models (Claude/OpenAI) for dimensions 13-15.
"""

from .llm_integration.claude_analyzer import ClaudeAnalyzer
from .llm_integration.openai_analyzer import OpenAIAnalyzer
from .llm_integration.cache_manager import CacheManager
from .llm_integration.cost_monitor import CostMonitor
from .semantic.sentiment_analyzer import SentimentAnalyzer
from .semantic.structure_analyzer import StructureAnalyzer
from .semantic.cultural_analyzer import CulturalAnalyzer

__version__ = "4.0.0"
__all__ = [
    "ClaudeAnalyzer",
    "OpenAIAnalyzer",
    "CacheManager",
    "CostMonitor",
    "SentimentAnalyzer",
    "StructureAnalyzer",
    "CulturalAnalyzer",
]