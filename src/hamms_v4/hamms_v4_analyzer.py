#!/usr/bin/env python3
"""
HAMMS V4 Analyzer - 15-Dimensional Extension
Extends HAMMS v3 (12D) to v4 (15D) with semantic dimensions.
Maintains full backward compatibility.
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Union
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hamms_analyzer import HAMMSAnalyzer
from hamms_v4.semantic_analyzer import SemanticAnalyzer
from hamms_v4.weight_manager import WeightManager
from hamms_v4.dimension_13_sentiment import LyricalSentimentAnalyzer
from hamms_v4.dimension_14_structure import StructuralComplexityAnalyzer
from hamms_v4.dimension_15_cultural import CulturalContextAnalyzer


class HAMMSV4Analyzer(HAMMSAnalyzer):
    """
    HAMMS V4 Analyzer extending v3 with semantic dimensions.
    
    Dimensions 1-12: Original HAMMS v3 dimensions
    Dimension 13: Lyrical Sentiment (-1.0 to 1.0)
    Dimension 14: Structural Complexity (0.0 to 1.0)
    Dimension 15: Cultural Context (0.0 to 1.0)
    """
    
    def __init__(self, db_path=None):
        """
        Initialize HAMMS V4 analyzer.
        
        Args:
            db_path: Optional database path
        """
        # Initialize parent class (HAMMS v3)
        super().__init__(db_path)
        
        # Initialize semantic analyzers
        self.semantic_analyzer = SemanticAnalyzer()
        self.weight_manager = WeightManager()
        self.sentiment_analyzer = LyricalSentimentAnalyzer()
        self.structure_analyzer = StructuralComplexityAnalyzer()
        self.cultural_analyzer = CulturalContextAnalyzer()
        
        # Update dimension weights for 15D
        self.DIMENSION_WEIGHTS_V4 = {
            'bpm': 1.3,
            'key': 1.4,
            'energy': 1.2,
            'danceability': 0.9,
            'valence': 0.8,
            'acousticness': 0.6,
            'instrumentalness': 0.5,
            'rhythmic_pattern': 1.1,
            'spectral_centroid': 0.7,
            'tempo_stability': 0.9,
            'harmonic_complexity': 0.8,
            'dynamic_range': 0.6,
            'lyrical_sentiment': 0.7,      # New dimension 13
            'structural_complexity': 0.8,   # New dimension 14
            'cultural_context': 0.6         # New dimension 15
        }
        
        # Update database schema for 15D
        self._update_schema_for_v4()
    
    def _update_schema_for_v4(self):
        """Update database schema to support 15D vectors."""
        try:
            # Add columns for new dimensions if they don't exist
            cursor = self.conn.cursor()
            
            # Check if columns exist
            cursor.execute("PRAGMA table_info(hamms_advanced)")
            columns = [col[1] for col in cursor.fetchall()]
            
            # Add new columns if missing
            if 'lyrical_sentiment' not in columns:
                self.conn.execute('''
                    ALTER TABLE hamms_advanced 
                    ADD COLUMN lyrical_sentiment REAL DEFAULT 0.0
                ''')
            
            if 'structural_complexity' not in columns:
                self.conn.execute('''
                    ALTER TABLE hamms_advanced 
                    ADD COLUMN structural_complexity REAL DEFAULT 0.5
                ''')
            
            if 'cultural_context' not in columns:
                self.conn.execute('''
                    ALTER TABLE hamms_advanced 
                    ADD COLUMN cultural_context REAL DEFAULT 0.5
                ''')
            
            if 'vector_version' not in columns:
                self.conn.execute('''
                    ALTER TABLE hamms_advanced 
                    ADD COLUMN vector_version INTEGER DEFAULT 3
                ''')
            
            self.conn.commit()
            
        except Exception as e:
            # Silently continue if columns already exist or in memory DB
            pass
    
    def calculate_extended_vector_v4(self, track_data: Dict) -> np.ndarray:
        """
        Calculate 15-dimensional HAMMS V4 vector for a track.
        
        Args:
            track_data: Dictionary with track metadata
            
        Returns:
            15-dimensional numpy array
        """
        # Get the first 12 dimensions from parent class
        vector_12d = self.calculate_extended_vector(track_data)
        
        # Calculate semantic dimensions (13-15)
        semantic_dims = self.semantic_analyzer.analyze(track_data)
        
        # Create 15D vector
        vector_15d = np.zeros(15)
        vector_15d[:12] = vector_12d
        
        # Add semantic dimensions
        # Note: Dimension 13 (sentiment) needs normalization from [-1,1] to [0,1] for consistency
        vector_15d[12] = (semantic_dims[13] + 1.0) / 2.0  # Normalize sentiment
        vector_15d[13] = semantic_dims[14]  # Structural complexity
        vector_15d[14] = semantic_dims[15]  # Cultural context
        
        return vector_15d
    
    def calculate_similarity_v4(self, vector1: np.ndarray, vector2: np.ndarray,
                               context: str = 'analysis') -> Dict:
        """
        Calculate similarity between two vectors (12D or 15D).
        
        Args:
            vector1: First vector (12D or 15D)
            vector2: Second vector (12D or 15D)
            context: Context for weight selection ('mixing', 'discovery', 'analysis', 'mood_matching')
            
        Returns:
            Dictionary with similarity metrics
        """
        # Ensure both vectors are 15D
        v1_15d = self._ensure_15d(vector1)
        v2_15d = self._ensure_15d(vector2)
        
        # Get adaptive weights
        weights = self.weight_manager.get_weights(context)
        
        # Calculate weighted similarity
        overall_similarity = self.weight_manager.calculate_similarity(
            v1_15d, v2_15d, weights, context
        )
        
        # Calculate dimension-wise differences
        differences = np.abs(v1_15d - v2_15d)
        
        # Calculate group similarities
        group_similarities = {
            'harmonic': 1.0 - np.mean(differences[:4]),
            'timbral': 1.0 - np.mean(differences[4:9]),
            'rhythmic': 1.0 - np.mean(differences[9:12]),
            'semantic': 1.0 - np.mean(differences[12:15])
        }
        
        # Calculate specific compatibilities for semantic dimensions
        # De-normalize sentiment for compatibility calculation
        sentiment1 = v1_15d[12] * 2.0 - 1.0
        sentiment2 = v2_15d[12] * 2.0 - 1.0
        
        semantic_compatibility = {
            'sentiment': self.sentiment_analyzer.calculate_sentiment_compatibility(
                sentiment1, sentiment2
            ),
            'structure': self.structure_analyzer.calculate_complexity_compatibility(
                v1_15d[13], v2_15d[13]
            ),
            'cultural': self.cultural_analyzer.calculate_cultural_compatibility(
                v1_15d[14], v2_15d[14]
            )
        }
        
        return {
            'overall_similarity': float(overall_similarity),
            'harmonic_similarity': float(group_similarities['harmonic']),
            'timbral_similarity': float(group_similarities['timbral']),
            'rhythmic_similarity': float(group_similarities['rhythmic']),
            'semantic_similarity': float(group_similarities['semantic']),
            'semantic_compatibility': semantic_compatibility,
            'dimension_differences': differences.tolist(),
            'recommended_for_mixing': overall_similarity > 0.75 and group_similarities['harmonic'] > 0.8,
            'recommended_for_discovery': group_similarities['semantic'] > 0.7
        }
    
    def calculate_mix_compatibility_v4(self, track1_data: Dict, track2_data: Dict,
                                      context: str = 'mixing') -> Dict:
        """
        Calculate mix compatibility between two tracks using 15D vectors.
        
        Args:
            track1_data: First track metadata
            track2_data: Second track metadata
            context: Context for analysis
            
        Returns:
            Compatibility analysis
        """
        # Calculate 15D vectors
        vector1 = self.calculate_extended_vector_v4(track1_data)
        vector2 = self.calculate_extended_vector_v4(track2_data)
        
        # Get similarity analysis
        similarity = self.calculate_similarity_v4(vector1, vector2, context)
        
        # Calculate specific mixing factors
        bpm_diff = abs(track1_data.get('bpm', 120) - track2_data.get('bpm', 120))
        key_distance = self.calculate_harmonic_distance(
            track1_data.get('key', 'C'),
            track2_data.get('key', 'C')
        )
        
        # Energy flow analysis
        energy_diff = track2_data.get('energy', 0.5) - track1_data.get('energy', 0.5)
        energy_flow = 'building' if energy_diff > 0.1 else 'maintaining' if abs(energy_diff) <= 0.1 else 'dropping'
        
        # Mood transition analysis
        sentiment_diff = vector2[12] - vector1[12]
        mood_transition = 'uplifting' if sentiment_diff > 0.2 else 'neutral' if abs(sentiment_diff) <= 0.2 else 'darkening'
        
        # Calculate final compatibility score
        compatibility_score = (
            similarity['overall_similarity'] * 0.4 +
            similarity['harmonic_similarity'] * 0.3 +
            similarity['rhythmic_similarity'] * 0.2 +
            similarity['semantic_similarity'] * 0.1
        )
        
        # Adjust for mixing-specific factors
        if bpm_diff <= 5:
            compatibility_score *= 1.1
        elif bpm_diff > 20:
            compatibility_score *= 0.8
        
        if key_distance <= 1:
            compatibility_score *= 1.15
        elif key_distance >= 5:
            compatibility_score *= 0.85
        
        compatibility_score = np.clip(compatibility_score, 0.0, 1.0)
        
        return {
            'compatibility_score': float(compatibility_score),
            'similarity_metrics': similarity,
            'bpm_difference': float(bpm_diff),
            'key_distance': int(key_distance),
            'energy_flow': energy_flow,
            'mood_transition': mood_transition,
            'mix_rating': self._get_mix_rating(compatibility_score),
            'recommendations': self._get_mix_recommendations(
                compatibility_score, bpm_diff, key_distance, similarity
            )
        }
    
    def _ensure_15d(self, vector: np.ndarray) -> np.ndarray:
        """
        Ensure vector is 15-dimensional.
        
        Args:
            vector: Input vector (12D or 15D)
            
        Returns:
            15D vector
        """
        if len(vector) >= 15:
            return vector[:15]
        
        # Pad with neutral values for semantic dimensions
        padded = np.zeros(15)
        padded[:len(vector)] = vector
        
        if len(vector) < 13:
            padded[12] = 0.5   # Neutral sentiment (normalized)
        if len(vector) < 14:
            padded[13] = 0.5   # Medium complexity
        if len(vector) < 15:
            padded[14] = 0.5   # Balanced cultural context
        
        return padded
    
    def _get_mix_rating(self, score: float) -> str:
        """Get human-readable mix rating."""
        if score >= 0.9:
            return "Perfect Match"
        elif score >= 0.8:
            return "Excellent"
        elif score >= 0.7:
            return "Very Good"
        elif score >= 0.6:
            return "Good"
        elif score >= 0.5:
            return "Acceptable"
        else:
            return "Challenging"
    
    def _get_mix_recommendations(self, score: float, bpm_diff: float, 
                                key_distance: int, similarity: Dict) -> List[str]:
        """Generate mixing recommendations."""
        recommendations = []
        
        if score >= 0.8:
            recommendations.append("Smooth transition possible")
        
        if bpm_diff > 10:
            recommendations.append(f"Consider tempo adjustment (BPM diff: {bpm_diff:.1f})")
        
        if key_distance > 3:
            recommendations.append("Use harmonic mixing techniques or pitch adjustment")
        
        if similarity['semantic_similarity'] < 0.5:
            recommendations.append("Different moods - consider as contrast or set divider")
        
        if similarity['harmonic_similarity'] > 0.85:
            recommendations.append("Excellent harmonic match - try long blend")
        
        if similarity['rhythmic_similarity'] > 0.8:
            recommendations.append("Strong rhythmic compatibility - beat matching will be smooth")
        
        return recommendations
    
    def store_vector_v4(self, file_id: str, vector: np.ndarray, track_data: Dict):
        """
        Store 15D vector in database.
        
        Args:
            file_id: File identifier
            vector: 15D vector
            track_data: Track metadata
        """
        try:
            # Ensure vector is 15D
            vector_15d = self._ensure_15d(vector)
            
            # De-normalize sentiment for storage
            sentiment = vector_15d[12] * 2.0 - 1.0
            
            self.conn.execute('''
                INSERT OR REPLACE INTO hamms_advanced 
                (file_id, bpm_normalized, key_position, energy, danceability,
                 valence, acousticness, instrumentalness, rhythmic_pattern,
                 spectral_centroid, tempo_stability, harmonic_complexity,
                 dynamic_range, lyrical_sentiment, structural_complexity,
                 cultural_context, vector_version, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 4, datetime('now'))
            ''', (
                file_id,
                float(vector_15d[0]), float(vector_15d[1]), float(vector_15d[2]),
                float(vector_15d[3]), float(vector_15d[4]), float(vector_15d[5]),
                float(vector_15d[6]), float(vector_15d[7]), float(vector_15d[8]),
                float(vector_15d[9]), float(vector_15d[10]), float(vector_15d[11]),
                float(sentiment),  # Store original sentiment range
                float(vector_15d[13]), float(vector_15d[14])
            ))
            
            self.conn.commit()
            
        except Exception as e:
            logger.error(f"Error storing 15D vector: {e}")
    
    def get_vector_v4(self, file_id: str) -> Optional[np.ndarray]:
        """
        Retrieve 15D vector from database.
        
        Args:
            file_id: File identifier
            
        Returns:
            15D vector or None if not found
        """
        try:
            cursor = self.conn.execute('''
                SELECT bpm_normalized, key_position, energy, danceability,
                       valence, acousticness, instrumentalness, rhythmic_pattern,
                       spectral_centroid, tempo_stability, harmonic_complexity,
                       dynamic_range, lyrical_sentiment, structural_complexity,
                       cultural_context
                FROM hamms_advanced
                WHERE file_id = ?
            ''', (file_id,))
            
            row = cursor.fetchone()
            if row:
                vector = np.array(row[:12])
                
                # Check if we have semantic dimensions
                if len(row) >= 15:
                    # Normalize sentiment from [-1,1] to [0,1]
                    sentiment_normalized = (row[12] + 1.0) / 2.0
                    vector = np.append(vector, [sentiment_normalized, row[13], row[14]])
                else:
                    # Add neutral semantic dimensions
                    vector = self._ensure_15d(vector)
                
                return vector
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving 15D vector: {e}")
            return None


# Create a global instance for easy import
hamms_v4 = None

def get_hamms_v4_analyzer(db_path=None):
    """Get or create the global HAMMS V4 analyzer instance."""
    global hamms_v4
    if hamms_v4 is None:
        hamms_v4 = HAMMSV4Analyzer(db_path)
    return hamms_v4