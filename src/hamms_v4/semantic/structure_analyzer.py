"""
Structure Analyzer for HAMMS V4

Analyzes song structure complexity (dimension 14) using LLM and pattern analysis.
"""

import re
from typing import Dict, Any, Optional, List, Tuple
from collections import Counter
from utils.logger import setup_logger

logger = setup_logger(__name__)


class StructureAnalyzer:
    """
    Structure complexity analysis for music tracks.
    Provides dimension 14 of HAMMS V4 vector.
    """
    
    # Common song structure patterns
    SIMPLE_PATTERNS = [
        ['verse', 'chorus', 'verse', 'chorus'],
        ['verse', 'chorus', 'verse', 'chorus', 'bridge', 'chorus'],
        ['intro', 'verse', 'chorus', 'verse', 'chorus', 'outro'],
    ]
    
    COMPLEX_PATTERNS = [
        ['intro', 'verse1', 'pre-chorus', 'chorus', 'verse2', 'pre-chorus', 'chorus', 'bridge', 'chorus', 'outro'],
        ['verse1', 'verse2', 'chorus', 'verse3', 'bridge', 'verse4', 'chorus'],
    ]
    
    def __init__(
        self,
        llm_analyzer: Optional[Any] = None,
        use_fallback: bool = True
    ):
        """
        Initialize structure analyzer.
        
        Args:
            llm_analyzer: LLM analyzer instance
            use_fallback: Use pattern-based fallback
        """
        self.llm_analyzer = llm_analyzer
        self.use_fallback = use_fallback
    
    def analyze(
        self,
        lyrics: Optional[str],
        metadata: Dict[str, Any]
    ) -> float:
        """
        Analyze structural complexity.
        
        Args:
            lyrics: Song lyrics
            metadata: Track metadata
            
        Returns:
            Complexity score from 0.0 to 1.0
        """
        # Try LLM analysis first
        if self.llm_analyzer and lyrics:
            try:
                complexity = self.llm_analyzer.analyze_structure(lyrics, metadata)
                logger.debug(f"LLM structure analysis: {complexity:.2f}")
                return complexity
            except Exception as e:
                logger.warning(f"LLM structure analysis failed: {e}")
        
        # Fallback to pattern analysis
        if self.use_fallback:
            if lyrics:
                return self._pattern_complexity(lyrics, metadata)
            else:
                return self._metadata_complexity(metadata)
        
        # Default medium complexity
        return 0.5
    
    def _pattern_complexity(self, lyrics: str, metadata: Dict[str, Any]) -> float:
        """
        Calculate complexity using pattern analysis.
        
        Args:
            lyrics: Song lyrics
            metadata: Track metadata
            
        Returns:
            Complexity score from 0.0 to 1.0
        """
        # Detect song sections
        sections = self._detect_sections(lyrics)
        
        if not sections:
            # No clear structure = either very simple or very complex
            # Use other indicators
            return self._estimate_from_repetition(lyrics)
        
        # Calculate various complexity metrics
        unique_sections = len(set(sections))
        total_sections = len(sections)
        section_diversity = unique_sections / total_sections if total_sections > 0 else 0
        
        # Check for complex patterns
        has_bridge = 'bridge' in sections
        has_pre_chorus = 'pre-chorus' in sections or 'prechorus' in sections
        has_breakdown = 'breakdown' in sections
        has_instrumental = 'instrumental' in sections
        
        # Calculate repetition factor
        repetition = self._calculate_repetition(lyrics)
        
        # Genre-based adjustments
        genre = metadata.get('genre', '').lower()
        genre_complexity = self._genre_complexity(genre)
        
        # Combine factors
        complexity = (
            section_diversity * 0.3 +  # Section variety
            (1 - repetition) * 0.3 +  # Less repetition = more complex
            (has_bridge * 0.1) +
            (has_pre_chorus * 0.1) +
            (has_breakdown * 0.05) +
            (has_instrumental * 0.05) +
            genre_complexity * 0.1
        )
        
        # Scale based on section count
        if total_sections < 4:
            complexity *= 0.7  # Very simple
        elif total_sections > 10:
            complexity *= 1.2  # More complex
        
        return max(0.0, min(1.0, complexity))
    
    def _detect_sections(self, lyrics: str) -> List[str]:
        """
        Detect song sections from lyrics.
        
        Args:
            lyrics: Song lyrics
            
        Returns:
            List of section types
        """
        sections = []
        
        # Common section markers
        markers = {
            r'\[verse.*?\]': 'verse',
            r'\[chorus.*?\]': 'chorus',
            r'\[bridge.*?\]': 'bridge',
            r'\[pre-?chorus.*?\]': 'pre-chorus',
            r'\[outro.*?\]': 'outro',
            r'\[intro.*?\]': 'intro',
            r'\[hook.*?\]': 'hook',
            r'\[breakdown.*?\]': 'breakdown',
            r'\[instrumental.*?\]': 'instrumental',
            r'verse \d+': 'verse',
            r'chorus': 'chorus',
            r'bridge': 'bridge',
        }
        
        lines = lyrics.lower().split('\n')
        
        for line in lines:
            for pattern, section_type in markers.items():
                if re.search(pattern, line):
                    sections.append(section_type)
                    break
        
        # If no markers found, try to detect by repetition patterns
        if not sections:
            sections = self._detect_by_repetition(lyrics)
        
        return sections
    
    def _detect_by_repetition(self, lyrics: str) -> List[str]:
        """
        Detect sections by repetition patterns.
        
        Args:
            lyrics: Song lyrics
            
        Returns:
            List of detected sections
        """
        paragraphs = [p.strip() for p in lyrics.split('\n\n') if p.strip()]
        
        if len(paragraphs) < 2:
            return []
        
        sections = []
        paragraph_hashes = [hash(p) for p in paragraphs]
        
        # Find repeated paragraphs (likely choruses)
        counter = Counter(paragraph_hashes)
        chorus_hashes = {h for h, count in counter.items() if count > 1}
        
        for i, h in enumerate(paragraph_hashes):
            if h in chorus_hashes:
                sections.append('chorus')
            else:
                # Assume verses for unique sections
                sections.append('verse')
        
        return sections
    
    def _calculate_repetition(self, lyrics: str) -> float:
        """
        Calculate repetition factor in lyrics.
        
        Args:
            lyrics: Song lyrics
            
        Returns:
            Repetition factor from 0.0 to 1.0
        """
        lines = [l.strip() for l in lyrics.split('\n') if l.strip()]
        
        if len(lines) < 2:
            return 0.0
        
        # Count repeated lines
        line_counter = Counter(lines)
        repeated_lines = sum(count - 1 for count in line_counter.values() if count > 1)
        
        repetition = repeated_lines / len(lines) if lines else 0
        
        return min(1.0, repetition)
    
    def _estimate_from_repetition(self, lyrics: str) -> float:
        """
        Estimate complexity from repetition when structure unclear.
        
        Args:
            lyrics: Song lyrics
            
        Returns:
            Complexity estimate
        """
        repetition = self._calculate_repetition(lyrics)
        
        # High repetition = simple structure
        # Low repetition = complex or through-composed
        complexity = 1.0 - repetition
        
        # Adjust based on length
        word_count = len(lyrics.split())
        if word_count < 100:
            complexity *= 0.7  # Very short = simple
        elif word_count > 500:
            complexity *= 1.1  # Long = potentially complex
        
        return max(0.0, min(1.0, complexity))
    
    def _metadata_complexity(self, metadata: Dict[str, Any]) -> float:
        """
        Estimate complexity from metadata.
        
        Args:
            metadata: Track metadata
            
        Returns:
            Complexity estimate
        """
        genre = metadata.get('genre', '').lower()
        duration = metadata.get('duration', 180)  # Default 3 minutes
        
        # Base complexity from genre
        complexity = self._genre_complexity(genre)
        
        # Adjust for duration
        if duration < 120:  # Less than 2 minutes
            complexity *= 0.8
        elif duration > 360:  # More than 6 minutes
            complexity *= 1.2
        
        # Adjust for tempo changes (if available)
        tempo_stability = metadata.get('tempo_stability', 0.7)
        if tempo_stability < 0.5:
            complexity += 0.1  # Tempo changes suggest complexity
        
        return max(0.0, min(1.0, complexity))
    
    def _genre_complexity(self, genre: str) -> float:
        """
        Get typical complexity for genre.
        
        Args:
            genre: Genre name
            
        Returns:
            Typical complexity score
        """
        genre_lower = genre.lower()
        
        # Simple genres
        if any(g in genre_lower for g in ['pop', 'house', 'techno', 'minimal']):
            return 0.3
        
        # Medium complexity
        if any(g in genre_lower for g in ['rock', 'hip hop', 'r&b', 'disco']):
            return 0.5
        
        # Complex genres
        if any(g in genre_lower for g in ['progressive', 'jazz', 'classical', 'experimental']):
            return 0.7
        
        # Default medium
        return 0.5
    
    def get_structure_map(self, lyrics: str) -> Dict[str, Any]:
        """
        Get detailed structure map of the song.
        
        Args:
            lyrics: Song lyrics
            
        Returns:
            Dictionary with structure details
        """
        sections = self._detect_sections(lyrics)
        
        if not sections:
            return {
                "sections": [],
                "pattern": "unknown",
                "complexity": self._estimate_from_repetition(lyrics)
            }
        
        # Count section types
        section_counts = Counter(sections)
        
        # Determine pattern type
        pattern = "custom"
        if len(sections) <= 6 and section_counts.get('verse', 0) == 2:
            pattern = "simple_verse_chorus"
        elif 'bridge' in sections:
            pattern = "verse_chorus_bridge"
        elif 'pre-chorus' in sections:
            pattern = "complex_pop"
        
        return {
            "sections": sections,
            "section_counts": dict(section_counts),
            "unique_sections": len(set(sections)),
            "total_sections": len(sections),
            "pattern": pattern,
            "has_bridge": 'bridge' in sections,
            "has_pre_chorus": 'pre-chorus' in sections,
            "repetition_factor": self._calculate_repetition(lyrics)
        }