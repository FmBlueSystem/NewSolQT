-- Migration: Add grouping metadata fields
-- Version: 004
-- Date: 2025-09-06
-- Description: Adds new metadata fields required for intelligent grouping functionality

-- Add mood analysis fields to audio_tracks table
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS mood_vector TEXT;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS mood_confidence REAL DEFAULT 0.0;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS lyrics_theme TEXT;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS theme_keywords TEXT;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS theme_confidence REAL DEFAULT 0.0;

-- Add additional audio features for grouping
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS instrumentalness REAL;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS speechiness REAL;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS acousticness REAL;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS liveness REAL;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS valence REAL;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS danceability REAL;

-- Add temporal fields
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS release_date TEXT;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS season TEXT;

-- Add AI analysis metadata
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS ai_analyzed BOOLEAN DEFAULT FALSE;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS ai_analysis_date TEXT;
ALTER TABLE audio_tracks ADD COLUMN IF NOT EXISTS ai_analysis_version TEXT;

-- Create grouping cache table
CREATE TABLE IF NOT EXISTS grouping_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cache_key TEXT UNIQUE NOT NULL,
    grouping_type TEXT NOT NULL,
    result_data TEXT NOT NULL,  -- JSON serialized grouping result
    track_count INTEGER,
    group_count INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    expires_at TEXT,
    hit_count INTEGER DEFAULT 0
);

-- Create grouping history table for user preferences
CREATE TABLE IF NOT EXISTS grouping_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    grouping_type TEXT NOT NULL,
    options TEXT,  -- JSON serialized options
    track_ids TEXT,  -- JSON array of track IDs
    result_summary TEXT,  -- JSON summary of results
    user_rating INTEGER,  -- User satisfaction rating 1-5
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Create saved groupings table
CREATE TABLE IF NOT EXISTS saved_groupings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    grouping_type TEXT NOT NULL,
    groups_data TEXT NOT NULL,  -- JSON serialized groups
    track_count INTEGER,
    group_count INTEGER,
    is_favorite BOOLEAN DEFAULT FALSE,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_tracks_mood ON audio_tracks(mood);
CREATE INDEX IF NOT EXISTS idx_tracks_mood_confidence ON audio_tracks(mood_confidence);
CREATE INDEX IF NOT EXISTS idx_tracks_lyrics_theme ON audio_tracks(lyrics_theme);
CREATE INDEX IF NOT EXISTS idx_tracks_year ON audio_tracks(year);
CREATE INDEX IF NOT EXISTS idx_tracks_genre ON audio_tracks(genre);
CREATE INDEX IF NOT EXISTS idx_tracks_energy ON audio_tracks(energy);
CREATE INDEX IF NOT EXISTS idx_tracks_bpm ON audio_tracks(bpm);
CREATE INDEX IF NOT EXISTS idx_tracks_key ON audio_tracks(key);
CREATE INDEX IF NOT EXISTS idx_tracks_ai_analyzed ON audio_tracks(ai_analyzed);

CREATE INDEX IF NOT EXISTS idx_cache_key ON grouping_cache(cache_key);
CREATE INDEX IF NOT EXISTS idx_cache_type ON grouping_cache(grouping_type);
CREATE INDEX IF NOT EXISTS idx_cache_expires ON grouping_cache(expires_at);

CREATE INDEX IF NOT EXISTS idx_history_type ON grouping_history(grouping_type);
CREATE INDEX IF NOT EXISTS idx_history_created ON grouping_history(created_at);

CREATE INDEX IF NOT EXISTS idx_saved_name ON saved_groupings(name);
CREATE INDEX IF NOT EXISTS idx_saved_favorite ON saved_groupings(is_favorite);

-- Add trigger to update updated_at timestamp
CREATE TRIGGER IF NOT EXISTS update_saved_groupings_timestamp 
AFTER UPDATE ON saved_groupings
BEGIN
    UPDATE saved_groupings SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Migration metadata
INSERT INTO schema_migrations (version, name, applied_at) 
VALUES (4, 'add_grouping_metadata', CURRENT_TIMESTAMP)
ON CONFLICT(version) DO NOTHING;