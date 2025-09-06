"""
HAMMS V4 API Router
High-performance endpoints for music analysis and mixing
"""

import time
import asyncio
from typing import List, Optional, Dict, Any
import logging

from fastapi import APIRouter, HTTPException, Query, Body, Depends, BackgroundTasks
from fastapi.responses import JSONResponse
import numpy as np

from src.api.models.hamms_v4 import (
    TrackAnalysisRequest,
    TrackAnalysisResponse,
    MixCompatibilityRequest,
    MixCompatibilityResponse,
    BatchAnalysisRequest,
    BatchAnalysisResponse,
    DJSetRequest,
    DJSetResponse,
    SearchRequest,
    SearchResponse,
    HAMMSV4Vector,
    SystemMetrics
)
from src.api.core.redis_client import redis_manager, cache_result
from src.api.services.hamms_service import HAMMSService
from src.api.services.llm_service import LLMService
from src.api.core.config import settings

logger = logging.getLogger(__name__)

# Create router
router = APIRouter()

# Initialize services
hamms_service = HAMMSService()
llm_service = LLMService()


@router.post("/analyze", response_model=TrackAnalysisResponse)
async def analyze_track(
    request: TrackAnalysisRequest,
    background_tasks: BackgroundTasks
) -> TrackAnalysisResponse:
    """
    Analyze a single track with HAMMS V4
    
    Features:
    - 15-dimensional vector analysis
    - LLM metadata enrichment
    - Structure detection
    - Cultural context analysis
    
    Performance:
    - Cached results: <50ms
    - New analysis: <500ms
    """
    start_time = time.time()
    
    try:
        # Generate cache key
        cache_key = redis_manager.generate_key(
            "hamms:v4:analysis",
            file_id=request.file_id,
            file_path=request.file_path,
            force=request.force_recalculate
        )
        
        # Check cache unless forced recalculation
        if not request.force_recalculate:
            cached_result = await redis_manager.get(cache_key)
            if cached_result:
                logger.info(f"Cache hit for {cache_key}")
                cached_result['processing_time_ms'] = (time.time() - start_time) * 1000
                return TrackAnalysisResponse(**cached_result)
        
        # Perform analysis
        logger.info(f"Analyzing track: {request.file_id or request.file_path}")
        
        # Core HAMMS analysis
        hamms_result = await hamms_service.analyze_track(
            file_path=request.file_path,
            file_id=request.file_id,
            metadata=request.metadata
        )
        
        # Parallel enrichment tasks
        tasks = []
        
        if request.include_llm_enrichment and settings.LLM_ENABLED:
            tasks.append(llm_service.enrich_metadata(hamms_result))
        
        if request.include_structure:
            tasks.append(hamms_service.detect_structure(hamms_result))
        
        if request.include_cultural:
            tasks.append(hamms_service.analyze_cultural_context(hamms_result))
        
        # Execute enrichment in parallel
        if tasks:
            enrichment_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for i, result in enumerate(enrichment_results):
                if isinstance(result, Exception):
                    logger.error(f"Enrichment task {i} failed: {result}")
                else:
                    hamms_result.update(result)
        
        # Create response
        response = TrackAnalysisResponse(
            track_id=request.file_id,
            file_path=request.file_path,
            vector=HAMMSV4Vector(**hamms_result['vector']),
            vector_raw=hamms_result['vector_raw'],
            title=hamms_result.get('title'),
            artist=hamms_result.get('artist'),
            album=hamms_result.get('album'),
            genre=hamms_result.get('genre'),
            year=hamms_result.get('year'),
            duration=hamms_result.get('duration'),
            structure=hamms_result.get('structure'),
            transition_points=hamms_result.get('transition_points'),
            cultural_context=hamms_result.get('cultural_context'),
            llm_enrichment=hamms_result.get('llm_enrichment'),
            confidence=hamms_result.get('confidence', 0.8),
            source=hamms_result.get('source', 'calculated'),
            processing_time_ms=(time.time() - start_time) * 1000
        )
        
        # Cache result
        await redis_manager.set(cache_key, response.dict(), ttl=settings.REDIS_TTL_SECONDS)
        
        # Background task to update database
        background_tasks.add_task(
            hamms_service.save_to_database,
            response.dict()
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Track analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compatibility", response_model=MixCompatibilityResponse)
async def check_compatibility(
    request: MixCompatibilityRequest
) -> MixCompatibilityResponse:
    """
    Check mixing compatibility between two tracks
    
    Features:
    - Harmonic compatibility (Camelot Wheel)
    - BPM matching with tempo flexibility
    - Energy flow analysis
    - Mood compatibility
    - Cultural coherence
    
    Performance: <30ms for cached pairs
    """
    start_time = time.time()
    
    try:
        # Generate cache key for compatibility
        cache_key = redis_manager.generate_key(
            "hamms:v4:compatibility",
            track1_id=request.track1_id,
            track2_id=request.track2_id,
            track1_vector=request.track1_vector,
            track2_vector=request.track2_vector
        )
        
        # Check cache
        cached_result = await redis_manager.get(cache_key)
        if cached_result:
            return MixCompatibilityResponse(**cached_result)
        
        # Calculate compatibility
        result = await hamms_service.calculate_compatibility(
            track1_id=request.track1_id,
            track2_id=request.track2_id,
            track1_vector=request.track1_vector,
            track2_vector=request.track2_vector,
            track1_metadata=request.track1_metadata,
            track2_metadata=request.track2_metadata
        )
        
        # Determine transition recommendations
        transition_recommendations = hamms_service.get_transition_recommendations(
            result['harmonic_score'],
            result['rhythmic_score'],
            result['energy_score']
        )
        
        # Create response
        response = MixCompatibilityResponse(
            compatibility_score=result['compatibility_score'],
            harmonic_score=result['harmonic_score'],
            rhythmic_score=result['rhythmic_score'],
            energy_score=result['energy_score'],
            mood_score=result.get('mood_score', 0.5),
            cultural_score=result.get('cultural_score', 0.5),
            bpm_compatible=result['bpm_compatible'],
            key_compatible=result['key_compatible'],
            energy_compatible=result['energy_compatible'],
            mood_compatible=result.get('mood_compatible', True),
            transition_type=transition_recommendations['type'],
            optimal_transition=transition_recommendations['optimal'],
            transition_bars=transition_recommendations['bars'],
            crossfader_curve=transition_recommendations['curve'],
            recommended_effects=transition_recommendations.get('effects', []),
            eq_adjustments=transition_recommendations.get('eq', {}),
            rating=result['rating'],
            confidence=result.get('confidence', 0.85)
        )
        
        # Cache result
        await redis_manager.set(cache_key, response.dict(), ttl=300)  # 5 min cache
        
        return response
        
    except Exception as e:
        logger.error(f"Compatibility check failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch", response_model=BatchAnalysisResponse)
async def batch_analyze(
    request: BatchAnalysisRequest,
    background_tasks: BackgroundTasks
) -> BatchAnalysisResponse:
    """
    Analyze multiple tracks in batch
    
    Features:
    - Parallel processing
    - Progress tracking
    - Partial failure handling
    
    Performance: ~100ms per track with parallelization
    """
    start_time = time.time()
    results = []
    errors = []
    
    try:
        # Process tracks
        if request.parallel_processing:
            # Create tasks for parallel processing
            semaphore = asyncio.Semaphore(request.max_concurrent)
            
            async def analyze_with_semaphore(track_request):
                async with semaphore:
                    try:
                        return await analyze_track(track_request, background_tasks)
                    except Exception as e:
                        return {"error": str(e), "track": track_request.dict()}
            
            # Execute all analyses in parallel
            tasks = [analyze_with_semaphore(track) for track in request.tracks]
            results_raw = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for result in results_raw:
                if isinstance(result, dict) and "error" in result:
                    errors.append(result)
                elif isinstance(result, Exception):
                    errors.append({"error": str(result)})
                else:
                    results.append(result)
        else:
            # Sequential processing
            for track in request.tracks:
                try:
                    result = await analyze_track(track, background_tasks)
                    results.append(result)
                except Exception as e:
                    errors.append({
                        "error": str(e),
                        "track": track.dict()
                    })
        
        # Create response
        response = BatchAnalysisResponse(
            results=results,
            total_tracks=len(request.tracks),
            successful=len(results),
            failed=len(errors),
            processing_time_ms=(time.time() - start_time) * 1000,
            errors=errors if errors else None
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Batch analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/dj-set", response_model=DJSetResponse)
async def generate_dj_set(
    request: DJSetRequest
) -> DJSetResponse:
    """
    Generate an optimized DJ set
    
    Features:
    - Energy curve following
    - Harmonic mixing optimization
    - Genre coherence
    - Smooth transitions
    
    Performance: <1s for typical set generation
    """
    start_time = time.time()
    
    try:
        # Generate cache key
        cache_key = redis_manager.generate_key(
            "hamms:v4:djset",
            duration=request.duration_minutes,
            curve=request.energy_curve,
            start=request.starting_track_id,
            end=request.ending_track_id,
            genres=request.genre_filter,
            bpm=request.bpm_range
        )
        
        # Check cache for similar requests
        cached_result = await redis_manager.get(cache_key)
        if cached_result:
            return DJSetResponse(**cached_result)
        
        # Generate DJ set
        result = await hamms_service.generate_dj_set(
            duration_minutes=request.duration_minutes,
            energy_curve=request.energy_curve.value,
            starting_track_id=request.starting_track_id,
            ending_track_id=request.ending_track_id,
            genre_filter=request.genre_filter,
            bpm_range=request.bpm_range,
            key_filter=request.key_filter,
            exclude_tracks=request.exclude_tracks,
            max_tracks=request.max_tracks
        )
        
        # Calculate set statistics
        total_duration = sum(t.get('duration', 300) for t in result['tracks']) / 60
        energy_progression = [t['vector']['energy'] for t in result['tracks']]
        
        # Calculate average compatibility between consecutive tracks
        compatibilities = []
        for i in range(len(result['tracks']) - 1):
            compat = await hamms_service.calculate_compatibility(
                track1_id=result['tracks'][i].get('track_id'),
                track2_id=result['tracks'][i + 1].get('track_id')
            )
            compatibilities.append(compat['compatibility_score'])
        
        avg_compatibility = np.mean(compatibilities) if compatibilities else 0.0
        
        # Generate transition details
        transitions = []
        for i in range(len(result['tracks']) - 1):
            transition = {
                "from_track": i,
                "to_track": i + 1,
                "compatibility": compatibilities[i] if i < len(compatibilities) else 0,
                "type": result['transitions'][i]['type'] if i < len(result.get('transitions', [])) else 'blend',
                "duration_bars": result['transitions'][i].get('bars', 32) if i < len(result.get('transitions', [])) else 32
            }
            transitions.append(transition)
        
        # Determine set rating
        if avg_compatibility >= 0.85:
            set_rating = "🔥 Outstanding Set"
        elif avg_compatibility >= 0.75:
            set_rating = "✨ Excellent Set"
        elif avg_compatibility >= 0.65:
            set_rating = "👍 Good Set"
        else:
            set_rating = "⚡ Experimental Set"
        
        # Create response
        response = DJSetResponse(
            tracks=[TrackAnalysisResponse(**track) for track in result['tracks']],
            total_duration_minutes=total_duration,
            energy_progression=energy_progression,
            average_compatibility=avg_compatibility,
            transitions=transitions,
            set_rating=set_rating,
            visualization_data={
                "energy_curve": energy_progression,
                "bpm_progression": [t['vector']['bpm'] for t in result['tracks']],
                "key_progression": [t['vector']['key'] for t in result['tracks']]
            }
        )
        
        # Cache result for 10 minutes
        await redis_manager.set(cache_key, response.dict(), ttl=600)
        
        return response
        
    except Exception as e:
        logger.error(f"DJ set generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search", response_model=SearchResponse)
async def search_tracks(
    request: SearchRequest
) -> SearchResponse:
    """
    Search tracks with various filters
    
    Features:
    - Text search
    - Vector similarity search
    - Multi-field filtering
    - Relevance ranking
    
    Performance: <100ms for most queries
    """
    start_time = time.time()
    
    try:
        # Perform search
        results = await hamms_service.search_tracks(
            query=request.query,
            vector_similarity=request.vector_similarity,
            filters=request.filters,
            limit=request.limit,
            offset=request.offset,
            sort_by=request.sort_by,
            sort_order=request.sort_order
        )
        
        # Create response
        response = SearchResponse(
            results=[TrackAnalysisResponse(**track) for track in results['tracks']],
            total_results=results['total'],
            limit=request.limit,
            offset=request.offset,
            query_time_ms=(time.time() - start_time) * 1000
        )
        
        return response
        
    except Exception as e:
        logger.error(f"Search failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics", response_model=SystemMetrics)
async def get_metrics() -> SystemMetrics:
    """
    Get system performance metrics
    
    Returns current system performance statistics
    """
    try:
        metrics = await hamms_service.get_system_metrics()
        redis_stats = await redis_manager.get_stats()
        
        # Calculate cache hit rate
        hits = redis_stats.get('keyspace_hits', 0)
        misses = redis_stats.get('keyspace_misses', 0)
        cache_hit_rate = hits / (hits + misses) if (hits + misses) > 0 else 0
        
        return SystemMetrics(
            requests_per_second=metrics.get('rps', 0),
            average_latency_ms=metrics.get('avg_latency', 0),
            p50_latency_ms=metrics.get('p50_latency', 0),
            p95_latency_ms=metrics.get('p95_latency', 0),
            p99_latency_ms=metrics.get('p99_latency', 0),
            cache_hit_rate=cache_hit_rate,
            active_connections=redis_stats.get('connected_clients', 0),
            queued_requests=metrics.get('queued_requests', 0),
            error_rate=metrics.get('error_rate', 0),
            uptime_seconds=metrics.get('uptime', 0)
        )
        
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/cache")
async def clear_cache(
    pattern: Optional[str] = Query(None, description="Cache key pattern to clear")
) -> Dict[str, Any]:
    """
    Clear cache entries
    
    Invalidate cached results matching the pattern
    """
    try:
        if pattern:
            deleted = await redis_manager.invalidate_pattern(f"hamms:v4:{pattern}")
            message = f"Cleared {deleted} cache entries matching pattern: {pattern}"
        else:
            deleted = await redis_manager.invalidate_pattern("hamms:v4:*")
            message = f"Cleared all {deleted} HAMMS V4 cache entries"
        
        return {
            "success": True,
            "message": message,
            "deleted_count": deleted
        }
        
    except Exception as e:
        logger.error(f"Cache clear failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))