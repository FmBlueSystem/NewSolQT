-- Rollback Migration: Remove grouping metadata fields
-- Version: 004
-- Date: 2025-09-06
-- Description: Rollback script to remove grouping metadata changes

-- Drop indexes first
DROP INDEX IF EXISTS idx_tracks_mood;
DROP INDEX IF EXISTS idx_tracks_mood_confidence;
DROP INDEX IF EXISTS idx_tracks_lyrics_theme;
DROP INDEX IF EXISTS idx_tracks_year;
DROP INDEX IF EXISTS idx_tracks_genre;
DROP INDEX IF EXISTS idx_tracks_energy;
DROP INDEX IF EXISTS idx_tracks_bpm;
DROP INDEX IF EXISTS idx_tracks_key;
DROP INDEX IF EXISTS idx_tracks_ai_analyzed;

DROP INDEX IF EXISTS idx_cache_key;
DROP INDEX IF EXISTS idx_cache_type;
DROP INDEX IF EXISTS idx_cache_expires;

DROP INDEX IF EXISTS idx_history_type;
DROP INDEX IF EXISTS idx_history_created;

DROP INDEX IF EXISTS idx_saved_name;
DROP INDEX IF EXISTS idx_saved_favorite;

-- Drop trigger
DROP TRIGGER IF EXISTS update_saved_groupings_timestamp;

-- Drop tables
DROP TABLE IF EXISTS grouping_cache;
DROP TABLE IF EXISTS grouping_history;
DROP TABLE IF EXISTS saved_groupings;

-- Note: SQLite doesn't support dropping columns directly
-- To remove columns from audio_tracks, you would need to:
-- 1. Create a new table without the columns
-- 2. Copy data from old table
-- 3. Drop old table
-- 4. Rename new table

-- For safety, we'll just mark the migration as rolled back
DELETE FROM schema_migrations WHERE version = 4;

-- Log the rollback
INSERT INTO migration_log (action, version, executed_at)
VALUES ('ROLLBACK', 4, CURRENT_TIMESTAMP);