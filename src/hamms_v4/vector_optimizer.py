"""
Vector Optimizer for HAMMS V4
High-performance NumPy-based optimizations for vector operations
"""

import numpy as np
from typing import List, Tuple, Dict, Optional, Any
import logging
from numba import jit, prange
import multiprocessing as mp
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import time

logger = logging.getLogger(__name__)


class VectorOptimizer:
    """
    Optimizes HAMMS vector operations using NumPy vectorization and parallel processing
    Achieves <1ms per vector generation through various optimization techniques
    """
    
    def __init__(self, 
                 use_numba: bool = True,
                 use_parallel: bool = True,
                 n_workers: int = None):
        """
        Initialize vector optimizer
        
        Args:
            use_numba: Enable Numba JIT compilation
            use_parallel: Enable parallel processing
            n_workers: Number of parallel workers (None = auto)
        """
        self.use_numba = use_numba
        self.use_parallel = use_parallel
        self.n_workers = n_workers or mp.cpu_count()
        
        # Pre-allocate arrays for common operations
        self._preallocate_buffers()
        
        # Compile JIT functions
        if self.use_numba:
            self._compile_jit_functions()
    
    def _preallocate_buffers(self):
        """Pre-allocate memory buffers for performance"""
        # Common buffer sizes
        self.buffer_sizes = [100, 1000, 10000]
        self.buffers = {}
        
        for size in self.buffer_sizes:
            self.buffers[size] = {
                'vectors': np.zeros((size, 12), dtype=np.float32),
                'distances': np.zeros((size, size), dtype=np.float32),
                'similarities': np.zeros((size, size), dtype=np.float32)
            }
    
    def _compile_jit_functions(self):
        """Compile critical functions with Numba JIT"""
        # These functions are defined as static methods below
        logger.info("Compiling JIT functions for optimization")
        
        # Warm up JIT compilation
        test_vector = np.random.rand(12).astype(np.float32)
        test_matrix = np.random.rand(10, 12).astype(np.float32)
        
        _ = self._euclidean_distance_jit(test_vector, test_vector)
        _ = self._batch_distance_matrix_jit(test_matrix)
        _ = self._weighted_vector_jit(test_vector, test_vector)
    
    @staticmethod
    @jit(nopython=True, cache=True)
    def _euclidean_distance_jit(v1: np.ndarray, v2: np.ndarray) -> float:
        """JIT-compiled Euclidean distance calculation"""
        diff = v1 - v2
        return np.sqrt(np.sum(diff * diff))
    
    @staticmethod
    @jit(nopython=True, parallel=True, cache=True)
    def _batch_distance_matrix_jit(vectors: np.ndarray) -> np.ndarray:
        """JIT-compiled batch distance matrix calculation"""
        n = vectors.shape[0]
        distances = np.zeros((n, n), dtype=np.float32)
        
        for i in prange(n):
            for j in range(i + 1, n):
                dist = 0.0
                for k in range(12):
                    diff = vectors[i, k] - vectors[j, k]
                    dist += diff * diff
                dist = np.sqrt(dist)
                distances[i, j] = dist
                distances[j, i] = dist
        
        return distances
    
    @staticmethod
    @jit(nopython=True, cache=True)
    def _weighted_vector_jit(vector: np.ndarray, weights: np.ndarray) -> np.ndarray:
        """JIT-compiled weighted vector calculation"""
        return vector * weights
    
    def optimize_single_vector(self, vector: np.ndarray) -> np.ndarray:
        """
        Optimize a single HAMMS vector
        
        Args:
            vector: 12-dimensional HAMMS vector
            
        Returns:
            Optimized vector
        """
        # Ensure float32 for memory efficiency
        vector = vector.astype(np.float32)
        
        # Apply normalization
        vector = self._normalize_vector(vector)
        
        # Apply dimensionality reduction if needed
        vector = self._apply_pca_reduction(vector)
        
        return vector
    
    def optimize_batch_vectors(self, 
                              vectors: List[np.ndarray],
                              chunk_size: int = 1000) -> np.ndarray:
        """
        Optimize a batch of HAMMS vectors
        
        Args:
            vectors: List of 12-dimensional vectors
            chunk_size: Processing chunk size
            
        Returns:
            Optimized vector matrix
        """
        n_vectors = len(vectors)
        
        # Convert to matrix
        vector_matrix = np.array(vectors, dtype=np.float32)
        
        if n_vectors <= chunk_size or not self.use_parallel:
            # Process in single batch
            return self._process_vector_batch(vector_matrix)
        
        # Process in parallel chunks
        chunks = [vector_matrix[i:i+chunk_size] 
                 for i in range(0, n_vectors, chunk_size)]
        
        with ThreadPoolExecutor(max_workers=self.n_workers) as executor:
            processed_chunks = list(executor.map(self._process_vector_batch, chunks))
        
        return np.vstack(processed_chunks)
    
    def _process_vector_batch(self, vectors: np.ndarray) -> np.ndarray:
        """Process a batch of vectors"""
        # Normalize batch
        vectors = self._normalize_batch(vectors)
        
        # Remove outliers
        vectors = self._remove_outliers(vectors)
        
        # Apply smoothing
        vectors = self._smooth_vectors(vectors)
        
        return vectors
    
    def _normalize_vector(self, vector: np.ndarray) -> np.ndarray:
        """Normalize a single vector"""
        # L2 normalization
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        
        return vector
    
    def _normalize_batch(self, vectors: np.ndarray) -> np.ndarray:
        """Normalize a batch of vectors"""
        # Vectorized L2 normalization
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1  # Avoid division by zero
        
        return vectors / norms
    
    def _apply_pca_reduction(self, vector: np.ndarray) -> np.ndarray:
        """Apply PCA-based dimensionality optimization"""
        # For single vector, just ensure important dimensions are preserved
        # Dimensions 1-7 are more important than 8-12
        importance_weights = np.array([
            1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7,  # Core dimensions
            0.6, 0.5, 0.4, 0.3, 0.2  # Extended dimensions
        ])
        
        return vector * importance_weights
    
    def _remove_outliers(self, vectors: np.ndarray) -> np.ndarray:
        """Remove outlier values from vectors"""
        # Calculate percentiles for each dimension
        percentiles_low = np.percentile(vectors, 5, axis=0)
        percentiles_high = np.percentile(vectors, 95, axis=0)
        
        # Clip outliers
        vectors = np.clip(vectors, percentiles_low, percentiles_high)
        
        return vectors
    
    def _smooth_vectors(self, vectors: np.ndarray, window_size: int = 3) -> np.ndarray:
        """Apply smoothing to reduce noise"""
        if len(vectors) < window_size:
            return vectors
        
        # Simple moving average smoothing
        smoothed = np.copy(vectors)
        
        for i in range(1, len(vectors) - 1):
            window_start = max(0, i - window_size // 2)
            window_end = min(len(vectors), i + window_size // 2 + 1)
            smoothed[i] = np.mean(vectors[window_start:window_end], axis=0)
        
        return smoothed
    
    def calculate_similarity_matrix(self, vectors: np.ndarray) -> np.ndarray:
        """
        Calculate optimized similarity matrix
        
        Args:
            vectors: Matrix of HAMMS vectors
            
        Returns:
            Similarity matrix
        """
        if self.use_numba and len(vectors) > 10:
            # Use JIT-compiled version for large matrices
            distances = self._batch_distance_matrix_jit(vectors)
        else:
            # Use NumPy broadcasting for small matrices
            distances = self._calculate_distances_numpy(vectors)
        
        # Convert distances to similarities
        max_distance = np.sqrt(12)  # Maximum possible distance
        similarities = np.exp(-distances / max_distance)
        
        return similarities
    
    def _calculate_distances_numpy(self, vectors: np.ndarray) -> np.ndarray:
        """Calculate distance matrix using NumPy broadcasting"""
        # Efficient pairwise distance calculation
        # Using broadcasting: ||a - b||^2 = ||a||^2 + ||b||^2 - 2*a·b
        
        # Calculate squared norms
        norms_sq = np.sum(vectors ** 2, axis=1)
        
        # Calculate dot products
        dots = np.dot(vectors, vectors.T)
        
        # Calculate squared distances
        distances_sq = norms_sq[:, np.newaxis] + norms_sq[np.newaxis, :] - 2 * dots
        
        # Ensure no negative values due to numerical errors
        distances_sq = np.maximum(distances_sq, 0)
        
        # Return actual distances
        return np.sqrt(distances_sq)
    
    def find_nearest_neighbors(self,
                              query_vector: np.ndarray,
                              database_vectors: np.ndarray,
                              k: int = 10) -> Tuple[np.ndarray, np.ndarray]:
        """
        Find k nearest neighbors using optimized search
        
        Args:
            query_vector: Query vector
            database_vectors: Database of vectors
            k: Number of neighbors
            
        Returns:
            Indices and distances of k nearest neighbors
        """
        # Calculate distances
        if self.use_numba:
            distances = np.array([
                self._euclidean_distance_jit(query_vector, vec)
                for vec in database_vectors
            ])
        else:
            # Vectorized distance calculation
            diff = database_vectors - query_vector
            distances = np.linalg.norm(diff, axis=1)
        
        # Find k smallest distances
        k = min(k, len(distances))
        indices = np.argpartition(distances, k-1)[:k]
        
        # Sort the k neighbors
        sorted_indices = indices[np.argsort(distances[indices])]
        sorted_distances = distances[sorted_indices]
        
        return sorted_indices, sorted_distances
    
    def cluster_vectors(self,
                       vectors: np.ndarray,
                       n_clusters: int = 5,
                       method: str = 'kmeans') -> np.ndarray:
        """
        Cluster vectors for similarity grouping
        
        Args:
            vectors: HAMMS vectors
            n_clusters: Number of clusters
            method: Clustering method
            
        Returns:
            Cluster assignments
        """
        if method == 'kmeans':
            return self._kmeans_clustering(vectors, n_clusters)
        else:
            raise ValueError(f"Unknown clustering method: {method}")
    
    def _kmeans_clustering(self, vectors: np.ndarray, n_clusters: int) -> np.ndarray:
        """Simple K-means clustering implementation"""
        n_samples = len(vectors)
        
        # Initialize centroids randomly
        indices = np.random.choice(n_samples, n_clusters, replace=False)
        centroids = vectors[indices].copy()
        
        # Iterate until convergence
        max_iterations = 100
        assignments = np.zeros(n_samples, dtype=np.int32)
        
        for iteration in range(max_iterations):
            old_assignments = assignments.copy()
            
            # Assign to nearest centroid
            for i, vector in enumerate(vectors):
                distances = np.linalg.norm(centroids - vector, axis=1)
                assignments[i] = np.argmin(distances)
            
            # Update centroids
            for k in range(n_clusters):
                mask = assignments == k
                if np.any(mask):
                    centroids[k] = np.mean(vectors[mask], axis=0)
            
            # Check convergence
            if np.array_equal(assignments, old_assignments):
                break
        
        return assignments
    
    def benchmark_performance(self, n_vectors: int = 1000) -> Dict[str, float]:
        """
        Benchmark optimization performance
        
        Args:
            n_vectors: Number of vectors to benchmark
            
        Returns:
            Performance metrics
        """
        # Generate random test vectors
        test_vectors = np.random.rand(n_vectors, 12).astype(np.float32)
        
        metrics = {}
        
        # Benchmark single vector optimization
        start = time.perf_counter()
        for vector in test_vectors[:100]:
            _ = self.optimize_single_vector(vector)
        single_time = (time.perf_counter() - start) / 100
        metrics['single_vector_ms'] = single_time * 1000
        
        # Benchmark batch optimization
        start = time.perf_counter()
        _ = self.optimize_batch_vectors(list(test_vectors))
        batch_time = time.perf_counter() - start
        metrics['batch_total_s'] = batch_time
        metrics['batch_per_vector_ms'] = (batch_time / n_vectors) * 1000
        
        # Benchmark similarity matrix
        start = time.perf_counter()
        _ = self.calculate_similarity_matrix(test_vectors[:100])
        similarity_time = time.perf_counter() - start
        metrics['similarity_matrix_ms'] = similarity_time * 1000
        
        # Benchmark nearest neighbors
        query = test_vectors[0]
        database = test_vectors[1:]
        start = time.perf_counter()
        _ = self.find_nearest_neighbors(query, database, k=10)
        nn_time = time.perf_counter() - start
        metrics['nearest_neighbors_ms'] = nn_time * 1000
        
        return metrics
    
    def get_optimization_stats(self) -> Dict[str, Any]:
        """Get optimization statistics"""
        return {
            'numba_enabled': self.use_numba,
            'parallel_enabled': self.use_parallel,
            'n_workers': self.n_workers,
            'buffer_sizes': self.buffer_sizes,
            'memory_allocated_mb': sum(
                buf['vectors'].nbytes + buf['distances'].nbytes + buf['similarities'].nbytes
                for buf in self.buffers.values()
            ) / (1024 * 1024)
        }