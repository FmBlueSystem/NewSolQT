"""
HAMMS V4 - 15-Dimensional Extension

High-Accuracy Music Matching System v4.0
Extends HAMMS from 12D to 15D with semantic dimensions.
"""

from .semantic_analyzer import SemanticAnalyzer
from .weight_manager import WeightManager
from .dimension_13_sentiment import LyricalSentimentAnalyzer
from .dimension_14_structure import StructuralComplexityAnalyzer
from .dimension_15_cultural import CulturalContextAnalyzer

__version__ = "4.0.0"
__all__ = [
    "SemanticAnalyzer",
    "WeightManager",
    "LyricalSentimentAnalyzer",
    "StructuralComplexityAnalyzer",
    "CulturalContextAnalyzer"
]