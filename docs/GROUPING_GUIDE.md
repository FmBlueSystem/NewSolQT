# Smart Grouping Interface Guide

## Overview

The Smart Grouping Interface is an innovative feature that evolves beyond traditional music organization methods, providing intelligent ways to discover and organize your music library using AI-powered analysis and advanced metadata processing.

## Features

### 🎵 Multiple Grouping Strategies

- **Mood-Based Grouping**: Groups tracks by emotional mood using AI analysis
- **Year/Era Grouping**: Organize by release year, decade, or musical era
- **Genre Classification**: Smart genre mapping with hierarchy support
- **Lyrical Themes**: Group by song themes and lyrical content
- **Energy Levels**: Organize by track energy and intensity
- **Tempo/BPM Ranges**: Group for DJ mixing and workout playlists
- **Musical Key**: Harmonic grouping for seamless mixing
- **Seasonal Themes**: Organize by seasonal associations
- **Acoustic Properties**: Group by instrumental, vocal, or acoustic characteristics

### 🤖 AI-Powered Analysis

- OpenAI GPT-4 integration for metadata enrichment
- Automatic mood detection and classification
- Lyrical theme extraction
- Genre classification with subgenre support
- Confidence scoring for all AI predictions

### ⚡ Performance Optimizations

- Intelligent caching system for instant results
- Parallel processing for large libraries
- Lazy loading for UI components
- Batch processing for AI analysis
- Configurable performance limits

## Quick Start

### 1. Enable the Feature

Set the environment variable:
```bash
export ENABLE_SMART_GROUPING=true
```

Or update `config/feature_flags.json`:
```json
{
  "feature_flags": {
    "ENABLE_SMART_GROUPING": true
  }
}
```

### 2. Run Database Migration

```bash
sqlite3 music_library.db < src/db/migrations/004_add_grouping_metadata.sql
```

### 3. Launch the Application

```bash
python src/music_player.py
```

Navigate to the "Smart Grouping" tab in the UI.

## API Usage

### REST Endpoints

#### Get Available Strategies
```http
GET /api/v2/grouping/strategies
```

Response:
```json
{
  "strategies": [
    {
      "type": "mood",
      "name": "Mood",
      "description": "Groups tracks by emotional mood",
      "requires_ai": true,
      "performance_impact": "high"
    }
  ],
  "count": 10
}
```

#### Group Tracks
```http
POST /api/v2/grouping/group
Content-Type: application/json

{
  "grouping_type": "genre",
  "options": {
    "grouping_level": "main",
    "merge_similar": true
  }
}
```

#### Multi-Grouping
```http
POST /api/v2/grouping/group/multi
Content-Type: application/json

{
  "grouping_types": ["mood", "year", "genre"],
  "options": {
    "mood": {"clustering_method": "category"},
    "year": {"grouping_mode": "decade"}
  }
}
```

### Python SDK Usage

```python
from src.core.grouping import GroupingEngine, GroupingConfig
from src.core.grouping.grouping_engine import GroupingType

# Initialize engine
config = GroupingConfig(max_items=10000, cache_enabled=True)
engine = GroupingEngine(config)

# Get your tracks
tracks = load_tracks_from_database()

# Group by mood
mood_groups = engine.group(
    tracks,
    GroupingType.MOOD,
    {"clustering_method": "category", "min_confidence": 0.7}
)

# Group by multiple strategies
results = engine.group_multi(
    tracks,
    [GroupingType.GENRE, GroupingType.YEAR],
    {
        GroupingType.GENRE: {"grouping_level": "main"},
        GroupingType.YEAR: {"grouping_mode": "decade"}
    }
)
```

## Configuration Options

### Global Settings

| Setting | Default | Description |
|---------|---------|-------------|
| `MAX_GROUPING_ITEMS` | 10000 | Maximum tracks to process |
| `GROUPING_CACHE_TTL` | 3600 | Cache time-to-live (seconds) |
| `MIN_GROUP_SIZE` | 3 | Minimum tracks per group |
| `MAX_GROUPS` | 50 | Maximum number of groups |

### Strategy-Specific Options

#### Mood Grouping
- `clustering_method`: "category" | "kmeans" | "vector_similarity"
- `num_clusters`: Number of clusters for kmeans (3-20)
- `min_confidence`: Minimum confidence threshold (0.0-1.0)

#### Year Grouping
- `grouping_mode`: "year" | "decade" | "era" | "range"
- `year_range`: Years per group in range mode
- `sort_order`: "asc" | "desc"

#### Genre Grouping
- `grouping_level`: "main" | "sub" | "detailed" | "hybrid"
- `merge_similar`: Merge similar genres (boolean)
- `min_group_size`: Minimum tracks per genre group

## UI Components

### GroupingView

Main view component that displays grouped tracks:

```python
from src.ui.components.GroupingView import GroupingView

# Create and add to your layout
grouping_view = GroupingView()
grouping_view.track_selected.connect(on_track_selected)
grouping_view.group_selected.connect(on_group_selected)
```

### GroupCard

Individual card component for each group:

```python
from src.ui.components.GroupCard import GroupCard

# Create a card for a group
card = GroupCard(group_data, compact=False)
card.clicked.connect(lambda: open_group(group_data))
card.play_clicked.connect(lambda: play_group(group_data))
```

### GroupingFilters

Filter panel for refining grouping options:

```python
from src.ui.components.GroupingFilters import GroupingFilters

filters = GroupingFilters()
filters.filters_changed.connect(apply_filters)
```

## AI Integration

### Enabling AI Features

1. Set up OpenAI API key:
```bash
export OPENAI_API_KEY="your-api-key"
```

2. Enable AI features:
```bash
export ENABLE_AI_ENRICHMENT=true
export ENABLE_OPENAI_INTEGRATION=true
```

3. Run enrichment:
```python
from src.core.grouping.ai_integration import GroupingAIIntegration

ai_integration = GroupingAIIntegration()
enriched_tracks = ai_integration.enrich_with_openai(tracks, batch_size=10)
```

## Performance Tips

### For Large Libraries (>10k tracks)

1. **Enable caching**:
```python
config = GroupingConfig(cache_enabled=True, cache_ttl=7200)
```

2. **Use batch processing**:
```bash
export ENABLE_BATCH_PROCESSING=true
export BATCH_SIZE=50
```

3. **Limit initial processing**:
```python
engine.group(tracks[:1000], GroupingType.GENRE)  # Test with subset first
```

### Cache Management

```python
# Clear all cache
engine.clear_cache()

# Clear specific grouping type cache
engine.clear_cache(GroupingType.MOOD)

# Get cache statistics
stats = engine.cache_manager.get_stats()
print(f"Cache hit rate: {stats['hit_rate']:.2%}")
```

## Testing

### Run All Tests
```bash
python run_grouping_tests.py
```

### Run Specific Test Types
```bash
# Unit tests only
python run_grouping_tests.py --type unit

# Performance tests
python run_grouping_tests.py --type performance

# With coverage report
python run_grouping_tests.py --coverage
```

## Troubleshooting

### Common Issues

#### 1. Feature Not Enabled
```
Error: Feature ENABLE_SMART_GROUPING is not enabled
```
**Solution**: Set environment variable or update config file

#### 2. Slow Performance
- Enable caching: `ENABLE_CACHE=true`
- Reduce max items: `MAX_GROUPING_ITEMS=5000`
- Use simpler grouping strategies first

#### 3. Missing Metadata
- Run AI enrichment to fill missing fields
- Use fallback grouping strategies
- Check database migration status

#### 4. Cache Issues
```python
# Clear corrupted cache
engine.cache_manager.clear_all()

# Disable cache temporarily
config.cache_enabled = False
```

## Examples

### Create a Workout Playlist
```python
# Group by energy and tempo for workout
high_energy = engine.group(
    tracks,
    GroupingType.ENERGY,
    {"num_levels": 5}
)

# Get only high energy groups
workout_tracks = [
    track
    for group in high_energy.groups
    if "high" in group["name"].lower()
    for track in group["tracks"]
]

# Further filter by BPM
fast_tempo = engine.group(
    workout_tracks,
    GroupingType.TEMPO,
    {}
)
```

### Discover Music by Mood
```python
# Analyze mood with high confidence
mood_groups = engine.group(
    tracks,
    GroupingType.MOOD,
    {
        "clustering_method": "category",
        "min_confidence": 0.8
    }
)

# Find specific moods
happy_music = next(
    g for g in mood_groups.groups
    if "energetic" in g["name"].lower()
)
```

### Organize by Era and Genre
```python
# Multi-dimensional grouping
results = engine.group_multi(
    tracks,
    [GroupingType.YEAR, GroupingType.GENRE],
    {
        GroupingType.YEAR: {"grouping_mode": "era"},
        GroupingType.GENRE: {"grouping_level": "main"}
    }
)

# Cross-reference results
eighties_rock = [
    track
    for year_group in results[GroupingType.YEAR].groups
    if "1980s" in year_group["name"]
    for track in year_group["tracks"]
    if any(track["id"] in g["tracks"] 
           for g in results[GroupingType.GENRE].groups
           if "Rock" in g["name"])
]
```

## Contributing

See the main project CONTRIBUTING.md for guidelines. For grouping-specific contributions:

1. Add new strategies in `src/core/grouping/strategies/`
2. Implement the `BaseGrouper` interface
3. Add tests in `tests/unit/test_grouping_strategies.py`
4. Update this documentation

## Support

For issues specific to smart grouping:
- Check the [Troubleshooting](#troubleshooting) section
- Review test output: `python run_grouping_tests.py`
- Enable debug logging: `export LOG_LEVEL=DEBUG`

---

*Smart Grouping Interface v1.0.0 - Evolving music discovery beyond traditional boundaries*