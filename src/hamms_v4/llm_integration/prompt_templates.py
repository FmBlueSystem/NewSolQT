"""
Prompt Templates for HAMMS V4 LLM Analysis

Optimized prompts for consistent and cost-effective LLM responses.
"""

from typing import Dict, Any, Optional
from string import Template


class PromptTemplates:
    """
    Centralized prompt templates for LLM analysis.
    Designed for minimal token usage while maintaining accuracy.
    """
    
    # Sentiment Analysis Templates
    SENTIMENT_SIMPLE = Template("""Rate sentiment of: "$title" by $artist
Lyrics: $lyrics_excerpt
Return single number: -1.0 (negative) to 1.0 (positive)""")
    
    SENTIMENT_DETAILED = Template("""Analyze sentiment of "$title" by $artist
Genre: $genre | Year: $year
Lyrics: $lyrics_excerpt

Consider: emotional tone, energy, message
Rate: -1.0 (very negative) to 1.0 (very positive)
Return only the number""")
    
    # Structure Analysis Templates
    STRUCTURE_SIMPLE = Template("""Rate structure complexity of $genre song:
$lyrics_excerpt
Return: 0.0 (simple) to 1.0 (complex)""")
    
    STRUCTURE_DETAILED = Template("""Analyze structure of "$title" ($genre)
Lyrics: $lyrics_excerpt

Consider: verse/chorus patterns, repetition, narrative
Rate: 0.0 (very simple) to 1.0 (very complex)
Return only the number""")
    
    # Cultural Impact Templates
    CULTURAL_SIMPLE = Template("""Rate cultural impact:
$artist - "$title" ($year)
Return: 0.0 (niche) to 1.0 (mainstream)""")
    
    CULTURAL_DETAILED = Template("""Assess cultural relevance of:
Artist: $artist
Title: "$title"
Genre: $genre
Year: $year
Album: $album

Consider: popularity, influence, recognition
Rate: 0.0 (underground) to 1.0 (iconic)
Return only the number""")
    
    # Energy Analysis Templates (for non-lyrical tracks)
    ENERGY_SEMANTIC = Template("""Analyze energy profile:
Track: "$title" by $artist
Genre: $genre
BPM: $bpm
Key: $key

Rate energy dynamics: 0.0 (calm) to 1.0 (intense)
Return only the number""")
    
    # Mood Analysis Templates
    MOOD_CLASSIFICATION = Template("""Classify mood of "$title":
Genre: $genre
Energy: $energy
Valence: $valence

Choose ONE: calm, warm, driving, aggressive, melancholic, euphoric, mysterious
Return only the mood word""")
    
    # Danceability Enhancement
    DANCEABILITY_CONTEXT = Template("""Rate danceability context:
Track: "$title"
Genre: $genre
BPM: $bpm
Energy: $energy

Consider genre conventions and rhythm
Rate: 0.0 (not danceable) to 1.0 (highly danceable)
Return only the number""")
    
    # Mix Compatibility Analysis
    MIX_COMPATIBILITY = Template("""Rate mixing compatibility:
Track 1: $track1_bpm BPM, $track1_key key, $track1_genre
Track 2: $track2_bpm BPM, $track2_key key, $track2_genre

Consider harmonic and energy flow
Rate: 0.0 (incompatible) to 1.0 (perfect match)
Return only the number""")
    
    # Genre Subgenre Analysis
    GENRE_CLASSIFICATION = Template("""Classify subgenre:
Artist: $artist
Title: "$title"
Year: $year
Main Genre: $genre
Characteristics: $characteristics

Provide specific subgenre within $genre
Return only the subgenre name""")
    
    @classmethod
    def get_sentiment_prompt(
        cls,
        lyrics: str,
        metadata: Dict[str, Any],
        detailed: bool = False
    ) -> str:
        """
        Get sentiment analysis prompt.
        
        Args:
            lyrics: Song lyrics (will be truncated)
            metadata: Track metadata
            detailed: Use detailed template
            
        Returns:
            Formatted prompt string
        """
        # Truncate lyrics to save tokens
        lyrics_excerpt = lyrics[:800] if lyrics else "No lyrics available"
        
        template = cls.SENTIMENT_DETAILED if detailed else cls.SENTIMENT_SIMPLE
        
        return template.safe_substitute(
            title=metadata.get('title', 'Unknown'),
            artist=metadata.get('artist', 'Unknown'),
            genre=metadata.get('genre', 'Unknown'),
            year=metadata.get('year', 'Unknown'),
            lyrics_excerpt=lyrics_excerpt
        )
    
    @classmethod
    def get_structure_prompt(
        cls,
        lyrics: str,
        metadata: Dict[str, Any],
        detailed: bool = False
    ) -> str:
        """
        Get structure analysis prompt.
        
        Args:
            lyrics: Song lyrics (will be truncated)
            metadata: Track metadata
            detailed: Use detailed template
            
        Returns:
            Formatted prompt string
        """
        lyrics_excerpt = lyrics[:800] if lyrics else "No lyrics available"
        
        template = cls.STRUCTURE_DETAILED if detailed else cls.STRUCTURE_SIMPLE
        
        return template.safe_substitute(
            title=metadata.get('title', 'Unknown'),
            genre=metadata.get('genre', 'Unknown'),
            lyrics_excerpt=lyrics_excerpt
        )
    
    @classmethod
    def get_cultural_prompt(
        cls,
        metadata: Dict[str, Any],
        detailed: bool = False
    ) -> str:
        """
        Get cultural impact analysis prompt.
        
        Args:
            metadata: Track metadata
            detailed: Use detailed template
            
        Returns:
            Formatted prompt string
        """
        template = cls.CULTURAL_DETAILED if detailed else cls.CULTURAL_SIMPLE
        
        return template.safe_substitute(
            artist=metadata.get('artist', 'Unknown'),
            title=metadata.get('title', 'Unknown'),
            genre=metadata.get('genre', 'Unknown'),
            year=metadata.get('year', 'Unknown'),
            album=metadata.get('album', 'Unknown')
        )
    
    @classmethod
    def get_energy_prompt(cls, metadata: Dict[str, Any]) -> str:
        """
        Get energy analysis prompt for instrumental tracks.
        
        Args:
            metadata: Track metadata
            
        Returns:
            Formatted prompt string
        """
        return cls.ENERGY_SEMANTIC.safe_substitute(
            title=metadata.get('title', 'Unknown'),
            artist=metadata.get('artist', 'Unknown'),
            genre=metadata.get('genre', 'Unknown'),
            bpm=metadata.get('bpm', 120),
            key=metadata.get('key', 'Unknown')
        )
    
    @classmethod
    def get_mood_prompt(cls, metadata: Dict[str, Any]) -> str:
        """
        Get mood classification prompt.
        
        Args:
            metadata: Track metadata
            
        Returns:
            Formatted prompt string
        """
        # Normalize energy to 0-1 if needed
        energy = metadata.get('energy', 0.5)
        if energy > 1:
            energy = energy / 10.0
        
        return cls.MOOD_CLASSIFICATION.safe_substitute(
            title=metadata.get('title', 'Unknown'),
            genre=metadata.get('genre', 'Unknown'),
            energy=f"{energy:.2f}",
            valence=f"{metadata.get('valence', 0.5):.2f}"
        )
    
    @classmethod
    def get_danceability_prompt(cls, metadata: Dict[str, Any]) -> str:
        """
        Get danceability context analysis prompt.
        
        Args:
            metadata: Track metadata
            
        Returns:
            Formatted prompt string
        """
        energy = metadata.get('energy', 0.5)
        if energy > 1:
            energy = energy / 10.0
        
        return cls.DANCEABILITY_CONTEXT.safe_substitute(
            title=metadata.get('title', 'Unknown'),
            genre=metadata.get('genre', 'Unknown'),
            bpm=metadata.get('bpm', 120),
            energy=f"{energy:.2f}"
        )
    
    @classmethod
    def get_mix_compatibility_prompt(
        cls,
        track1: Dict[str, Any],
        track2: Dict[str, Any]
    ) -> str:
        """
        Get mix compatibility analysis prompt.
        
        Args:
            track1: First track metadata
            track2: Second track metadata
            
        Returns:
            Formatted prompt string
        """
        return cls.MIX_COMPATIBILITY.safe_substitute(
            track1_bpm=track1.get('bpm', 120),
            track1_key=track1.get('key', 'Unknown'),
            track1_genre=track1.get('genre', 'Unknown'),
            track2_bpm=track2.get('bpm', 120),
            track2_key=track2.get('key', 'Unknown'),
            track2_genre=track2.get('genre', 'Unknown')
        )
    
    @classmethod
    def get_genre_classification_prompt(
        cls,
        metadata: Dict[str, Any],
        characteristics: Optional[str] = None
    ) -> str:
        """
        Get genre/subgenre classification prompt.
        
        Args:
            metadata: Track metadata
            characteristics: Optional musical characteristics
            
        Returns:
            Formatted prompt string
        """
        if not characteristics:
            # Build characteristics from available metadata
            chars = []
            if 'bpm' in metadata:
                chars.append(f"{metadata['bpm']} BPM")
            if 'key' in metadata:
                chars.append(f"{metadata['key']} key")
            if 'energy' in metadata:
                energy = metadata['energy']
                if energy > 1:
                    energy = energy / 10.0
                chars.append(f"{energy:.1f} energy")
            characteristics = ", ".join(chars) if chars else "Standard characteristics"
        
        return cls.GENRE_CLASSIFICATION.safe_substitute(
            artist=metadata.get('artist', 'Unknown'),
            title=metadata.get('title', 'Unknown'),
            year=metadata.get('year', 'Unknown'),
            genre=metadata.get('genre', 'Electronic'),
            characteristics=characteristics
        )
    
    @classmethod
    def optimize_prompt(cls, prompt: str, max_tokens: int = 500) -> str:
        """
        Optimize prompt to reduce token count.
        
        Args:
            prompt: Original prompt
            max_tokens: Maximum approximate token count
            
        Returns:
            Optimized prompt
        """
        # Remove extra whitespace
        prompt = ' '.join(prompt.split())
        
        # Estimate tokens (rough: 1 token ≈ 4 chars)
        estimated_tokens = len(prompt) / 4
        
        if estimated_tokens > max_tokens:
            # Truncate to fit
            max_chars = max_tokens * 4
            prompt = prompt[:max_chars] + "..."
        
        return prompt